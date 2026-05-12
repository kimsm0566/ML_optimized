"""
HFLEngineParallel — vmap-based device-parallel driver for AHFLP / uniform baselines.

Mathematically identical to ``HFLEngine`` (paper Algorithm 1, Section IV/V), but
processes all devices in lock-step on the GPU using ``torch.func.vmap`` +
``torch.func.grad`` + ``torch.func.functional_call``. This converts ~50 small
sequential per-device forward/backward passes into a single batched call,
saturating the GPU and giving ~5-10× wall-clock speedup over the sequential
engine without changing any of the paper-faithful equations.

Device parameters are stored stacked along a leading device dimension:
  ``params_stacked[name]`` has shape ``(D, *param_shape)``
where ``D`` = total devices. The same convention applies to per-device data
(``data_x[d]`` is device d's training tensor).

Constraints (relative to the sequential engine):
  * Devices must share the same model architecture and the same number of
    local samples (paper Section VI uses a uniform 1200/device).
  * Models must be functional under ``functional_call`` — no BatchNorm running
    stats, no Dropout (or dropout state must be deterministic). The paper's
    CNN-MNIST and SVM both qualify; the CIFAR model has Dropout and falls back
    to the sequential engine through ``core.py``'s dispatch.
  * RAF uses per-device l1 (heterogeneous schedule) — also stays on the
    sequential engine (``HFLEngineRAF``).

Per-cloud-interval flow honours Algorithm 1 exactly the same as ``HFLEngine``:
  1. resource allocation (P1-RA or random)               line 4
  2. feasibility check                                   lines 6-12
  3. l2 - 1 full edge rounds (broadcast back)            lines 19-27
  4. final edge round (preserve w_{i,j})                 line 28
  5. Device / Edge / Cloud Estimation (vmap'd)           lines 33-40
  6. cloud aggregation                                   line 39
  7. evaluation
  8. controller picks next (l1, l2)                      line 44
  9. broadcast new global w
 10. η decay
"""
from __future__ import annotations

import math
import random
from collections import OrderedDict
from typing import Callable, Dict, List, Optional, Tuple

import torch
import torch.nn.functional as F
from torch import nn
from torch.func import functional_call, grad, vmap
from torch.utils.data import DataLoader

from src.controllers.adaptive import AHFLPController
from src.controllers.fixed_schedule import FixedScheduleController
from src.hfl.convergence import ConvergenceParameters
from src.hfl.engine import CloudContext
from src.hfl.parameters import ParameterDict, clone_state_dict, deepcopy_state, load_state_dict
from src.metrics.records import IntervalRecord
from src.resources.allocation import P1RAResult, random_allocation, solve_p1_ra
from src.resources.model import (
    ChannelSpec,
    ResourceAllocation,
    device_interval_energy_j,
    edge_interval_time_s,
)


_ADAPTIVE_MODES = {"AHFLP", "O&R"}
_FIXED_MODES = {"F&O", "F&R"}
_P1RA_MODES = {"AHFLP", "F&O"}
_RANDOM_MODES = {"O&R", "F&R"}


# ---------------------------------------------------------------------------
# Functional-loss wrapper
# ---------------------------------------------------------------------------


def _make_loss_fn(model_template: nn.Module, model_family: str) -> Callable:
    """Stateless per-device loss function suitable for vmap+grad."""
    if model_family == "SVM":
        loss_op = F.multi_margin_loss      # hinge loss, paper Section VI.A
    else:
        loss_op = F.cross_entropy

    def loss_fn(params: Dict[str, torch.Tensor], x: torch.Tensor, y: torch.Tensor) -> torch.Tensor:
        logits = functional_call(model_template, params, (x,))
        return loss_op(logits, y, reduction="mean")

    return loss_fn


# ---------------------------------------------------------------------------
# Stacked state helpers
# ---------------------------------------------------------------------------


def _stack_replicated(state: ParameterDict, num_devices: int, device: str) -> Dict[str, torch.Tensor]:
    """Broadcast a single state dict to (D, *shape) per parameter."""
    out: Dict[str, torch.Tensor] = {}
    for k, v in state.items():
        v = v.detach().to(device)
        out[k] = v.unsqueeze(0).expand(num_devices, *v.shape).contiguous()
    return out


def _device_subset_mean(stacked: Dict[str, torch.Tensor], indices: torch.Tensor) -> Dict[str, torch.Tensor]:
    """Average parameters over a subset of device indices. Returns a single (un-stacked) state."""
    return {k: v[indices].mean(dim=0) for k, v in stacked.items()}


def _state_to_dict(d: Dict[str, torch.Tensor]) -> ParameterDict:
    """Convert a plain dict (CUDA tensors) into ParameterDict (OrderedDict, CPU clones for safety)."""
    return OrderedDict((k, v.detach().clone()) for k, v in d.items())


# ---------------------------------------------------------------------------
# Engine
# ---------------------------------------------------------------------------


class HFLEngineParallel:
    """vmap-based Algorithm 1 driver for uniform (l1, l2) modes."""

    def __init__(
        self,
        *,
        mode: str,
        model_family: str,
        cloud: CloudContext,
        channel: ChannelSpec,
        model_factory: Callable[[], nn.Module],
        device: str,
        learning_rate: float,
        learning_rate_decay: float,
        initial_time_budget_s: float,
        initial_energy_budget_j: Dict[str, float],
        test_loader: DataLoader,
        # Adaptive (AHFLP, O&R)
        phi: float = 1.0,
        gamma: float = 2.0,
        l1_max: int = 10,
        l2_max: int = 10,
        # Fixed (F&O, F&R)
        fixed_l1: int = 10,
        fixed_l2: int = 10,
        # Resource policy
        lambda_time: float = 0.5,
        rng: Optional[random.Random] = None,
        batch_size: int = 32,
    ) -> None:
        if mode not in _ADAPTIVE_MODES | _FIXED_MODES:
            raise ValueError(f"unsupported mode {mode!r}")

        self.mode = mode
        self.model_family = model_family
        self.cloud = cloud
        self.channel = channel
        self.device = device
        self.lambda_time = lambda_time
        self.rng = rng or random.Random()
        self.batch_size = batch_size

        # Materialise the model template once. Subsequent forwards use functional_call.
        self.model_template = model_factory().to(device)
        self.model_template.eval()  # parameters live in functional_call's params dict

        self.loss_fn = _make_loss_fn(self.model_template, model_family)
        self.grad_fn = grad(self.loss_fn)

        # Pre-flatten device list and validate uniformity
        self.devices = cloud.all_devices()
        self.D = len(self.devices)
        self.device_indices = {d.spec.device_id: i for i, d in enumerate(self.devices)}
        nsamples = {len(d.data_loader.dataset) for d in self.devices}
        if len(nsamples) > 1:
            raise ValueError(
                f"HFLEngineParallel requires uniform device sample counts; got {sorted(nsamples)}"
            )
        self.N_per_device = nsamples.pop()
        self.num_batches = math.ceil(self.N_per_device / self.batch_size)

        # Build per-edge device-index tensors
        self.edge_to_indices: Dict[str, torch.Tensor] = {}
        for edge_ctx in cloud.edges:
            idx = [self.device_indices[d.spec.device_id] for d in edge_ctx.devices]
            self.edge_to_indices[edge_ctx.spec.edge_id] = torch.tensor(idx, device=device, dtype=torch.long)

        # Pre-load per-device data tensors onto GPU (D, N, *input), (D, N)
        self.data_x, self.data_y = self._gather_device_data()

        # Initial cloud state from a fresh model
        init_state = clone_state_dict(self.model_template)
        self.cloud_state: ParameterDict = init_state
        self.edge_states: Dict[str, ParameterDict] = {
            e.spec.edge_id: deepcopy_state(init_state) for e in cloud.edges
        }
        # Stacked device parameters
        self.params_stacked: Dict[str, torch.Tensor] = _stack_replicated(init_state, self.D, device)

        # Controller selection
        self._lr = learning_rate
        self._lr_decay = learning_rate_decay
        self._model_family = model_family
        self._adaptive = mode in _ADAPTIVE_MODES
        if self._adaptive:
            self.controller = AHFLPController(
                phi=phi,
                initial_time_budget_s=initial_time_budget_s,
                initial_energy_budget_j=initial_energy_budget_j,
                gamma=gamma,
                l1_max=l1_max,
                l2_max=l2_max,
            )
        else:
            self.controller = FixedScheduleController(
                l1=fixed_l1,
                l2=fixed_l2,
                initial_time_budget_s=initial_time_budget_s,
                initial_energy_budget_j=initial_energy_budget_j,
            )

        self.test_loader = test_loader

    # --------------------------------------------------------------- run loop

    def run(self, *, max_intervals: Optional[int] = None) -> List[IntervalRecord]:
        records: List[IntervalRecord] = []
        eta = self._lr

        while not self.controller.is_exhausted():
            if max_intervals is not None and len(records) >= max_intervals:
                break

            l1, l2 = self.controller.l1, self.controller.l2

            try:
                allocations, edge_times, device_energies, p1ra_obj, p1ra_status = self._allocate(l1, l2)
            except RuntimeError:
                break

            cloud_time = max(edge_times.values())
            global_at_start = deepcopy_state(self.cloud_state)
            global_stacked = _stack_replicated(global_at_start, self.D, self.device)

            # l2 - 1 full edge rounds (broadcast back)
            for _ in range(max(0, l2 - 1)):
                self._train_local_round(l1, eta)
                self._edge_aggregate(broadcast_back=True)
            # Final local training round (no edge agg yet)
            self._train_local_round(l1, eta)

            # Estimation (adaptive modes only)
            convergence_params: Optional[ConvergenceParameters] = None
            if self._adaptive:
                convergence_params = self._run_estimation_parallel(
                    global_stacked=global_stacked, eta=eta,
                )

            # Final edge agg without broadcasting back to devices
            self._edge_aggregate(broadcast_back=False)
            self._cloud_aggregate()

            test_loss, test_acc = self._evaluate()

            self.controller.consume_interval_resources(
                cloud_interval_time_s=cloud_time,
                device_energies_j=device_energies,
            )

            if self._adaptive:
                assert convergence_params is not None
                next_l1, next_l2, _bounds = self.controller.select_next_schedule(
                    params=convergence_params,
                    device_specs=[d.spec for d in self.devices],
                    edges={e.spec.edge_id: e.spec for e in self.cloud.edges},
                    latest_allocations=allocations,
                    channel=self.channel,
                )
            else:
                next_l1, next_l2 = self.controller.l1, self.controller.l2

            self._broadcast_global()

            records.append(
                IntervalRecord(
                    cloud_interval=self.controller.cloud_interval,
                    l1=l1,
                    l2=l2,
                    interval_time_s=cloud_time,
                    interval_energy_total_j=float(sum(device_energies.values())),
                    interval_energy_per_device_j=dict(device_energies),
                    test_loss=test_loss,
                    test_accuracy=test_acc,
                    learning_rate=eta,
                    rho=convergence_params.rho if convergence_params else float("nan"),
                    beta=convergence_params.beta if convergence_params else float("nan"),
                    delta=convergence_params.delta if convergence_params else float("nan"),
                    Delta=convergence_params.Delta if convergence_params else float("nan"),
                    next_l1=next_l1,
                    next_l2=next_l2,
                    resource_policy=("p1ra" if self.mode in _P1RA_MODES else "random"),
                    p1ra_objective=p1ra_obj,
                    p1ra_solver_status=p1ra_status,
                )
            )
            eta *= self._lr_decay

        return records

    # -------------------------------------------------------- data preparation

    def _gather_device_data(self) -> Tuple[torch.Tensor, torch.Tensor]:
        """Build (D, N, *input) and (D, N) tensors on GPU."""
        per_device_x: List[torch.Tensor] = []
        per_device_y: List[torch.Tensor] = []
        for d in self.devices:
            xs, ys = [], []
            for x, y in d.data_loader:
                xs.append(x)
                ys.append(y)
            X = torch.cat(xs, dim=0)[: self.N_per_device]
            Y = torch.cat(ys, dim=0)[: self.N_per_device]
            per_device_x.append(X)
            per_device_y.append(Y)
        data_x = torch.stack(per_device_x, dim=0).to(self.device)
        data_y = torch.stack(per_device_y, dim=0).to(self.device)
        return data_x, data_y

    # ------------------------------------------------------- resource allocation

    def _allocate(
        self, l1: int, l2: int
    ) -> Tuple[
        Dict[str, ResourceAllocation],
        Dict[str, float],
        Dict[str, float],
        Optional[float],
        Optional[str],
    ]:
        allocations: Dict[str, ResourceAllocation] = {}
        edge_times: Dict[str, float] = {}
        device_energies: Dict[str, float] = {}
        p1ra_obj: Optional[float] = None
        p1ra_status: Optional[str] = None

        for edge_ctx in self.cloud.edges:
            edge_specs = [d.spec for d in edge_ctx.devices]
            if self.mode in _P1RA_MODES:
                result: P1RAResult = solve_p1_ra(
                    edge=edge_ctx.spec,
                    devices=edge_specs,
                    channel=self.channel,
                    remaining_time_s=self.controller.remaining_time_s,
                    remaining_energy_j={
                        d.spec.device_id: self.controller.remaining_energy_j[d.spec.device_id]
                        for d in edge_ctx.devices
                    },
                    lambda_time=self.lambda_time,
                    l1=l1,
                    l2=l2,
                )
                for alloc in result.allocations:
                    allocations[alloc.device_id] = alloc
                edge_times[edge_ctx.spec.edge_id] = result.edge_time_s
                device_energies.update(result.device_energies_j)
                p1ra_obj = (p1ra_obj or 0.0) + result.objective_value
                p1ra_status = result.solver_status
            else:
                raw = random_allocation(edge=edge_ctx.spec, devices=edge_specs, rng=self.rng)
                for alloc in raw:
                    allocations[alloc.device_id] = alloc
                edge_times[edge_ctx.spec.edge_id] = edge_interval_time_s(
                    edge_ctx.spec,
                    [(d.spec, allocations[d.spec.device_id]) for d in edge_ctx.devices],
                    self.channel, l1=l1, l2=l2,
                )
                for d in edge_ctx.devices:
                    device_energies[d.spec.device_id] = device_interval_energy_j(
                        d.spec, allocations[d.spec.device_id], self.channel, l1=l1, l2=l2,
                    )

        if self.mode in _RANDOM_MODES:
            t = max(edge_times.values())
            if t > self.controller.remaining_time_s:
                raise RuntimeError(f"random alloc infeasible: T={t:.1f} > T^r={self.controller.remaining_time_s:.1f}")
            for dev_id, e in device_energies.items():
                if e > self.controller.remaining_energy_j[dev_id]:
                    raise RuntimeError(
                        f"random alloc infeasible: dev {dev_id} E={e:.2f} > E^r={self.controller.remaining_energy_j[dev_id]:.2f}"
                    )

        return allocations, edge_times, device_energies, p1ra_obj, p1ra_status

    # ------------------------------------------------------ training (vmap'd)

    def _train_local_round(self, l1: int, lr: float) -> None:
        """l1 local epochs, all D devices in lock-step on GPU."""
        for _ in range(l1):
            # Per-device shuffle: (D, N) indices
            perms = torch.stack(
                [torch.randperm(self.N_per_device, device=self.device) for _ in range(self.D)],
                dim=0,
            )
            for batch_idx in range(self.num_batches):
                start = batch_idx * self.batch_size
                end = min(start + self.batch_size, self.N_per_device)
                cols = perms[:, start:end]                                      # (D, B)
                rows = torch.arange(self.D, device=self.device).unsqueeze(1)    # (D, 1)
                bx = self.data_x[rows, cols]                                    # (D, B, *input)
                by = self.data_y[rows, cols]                                    # (D, B)
                # vmap'd per-device gradient
                grads = vmap(self.grad_fn, in_dims=(0, 0, 0))(self.params_stacked, bx, by)
                # SGD step in-place
                with torch.no_grad():
                    for k in self.params_stacked:
                        self.params_stacked[k] = self.params_stacked[k] - lr * grads[k]

    # --------------------------------------------------------- aggregation

    def _edge_aggregate(self, *, broadcast_back: bool) -> None:
        """Per-edge mean over device params (uniform sample count → simple mean)."""
        for edge_id, idx in self.edge_to_indices.items():
            edge_state = _device_subset_mean(self.params_stacked, idx)
            self.edge_states[edge_id] = _state_to_dict(edge_state)
            if broadcast_back:
                with torch.no_grad():
                    for k, v in edge_state.items():
                        self.params_stacked[k][idx] = v.unsqueeze(0).expand(idx.numel(), *v.shape)

    def _cloud_aggregate(self) -> None:
        """Mean over edges (uniform device count per edge → simple mean)."""
        keys = list(next(iter(self.edge_states.values())).keys())
        edge_ids = list(self.edge_states.keys())
        new_state: ParameterDict = OrderedDict()
        for k in keys:
            stacked = torch.stack([self.edge_states[eid][k].to(self.device) for eid in edge_ids], dim=0)
            new_state[k] = stacked.mean(dim=0).cpu()
        self.cloud_state = new_state

    def _broadcast_global(self) -> None:
        """Push cloud_state to all edges and all device slots."""
        for eid in self.edge_states:
            self.edge_states[eid] = deepcopy_state(self.cloud_state)
        self.params_stacked = _stack_replicated(self.cloud_state, self.D, self.device)

    # ------------------------------------------------------ estimation (vmap'd)

    def _run_estimation_parallel(
        self,
        *,
        global_stacked: Dict[str, torch.Tensor],
        eta: float,
    ) -> ConvergenceParameters:
        """Compute paper Eq.(32)-(41) using vmap. Returns global ρ, β, δ, Δ."""
        # Per-device average loss + average gradient at two states.
        loss_local, grad_local = self._per_device_loss_and_grad(self.params_stacked)
        loss_global, grad_global = self._per_device_loss_and_grad(global_stacked)

        # Per-device ‖w_{i,j} − w‖  (Eq.32/33 denominator)
        param_diff_sq = torch.zeros(self.D, device=self.device)
        for k in self.params_stacked:
            diff = (self.params_stacked[k] - global_stacked[k]).reshape(self.D, -1)
            param_diff_sq += (diff * diff).sum(dim=1)
        param_diff = torch.clamp(param_diff_sq.sqrt(), min=1e-8)            # (D,)

        # Per-device ρ_{i,j} = |F_local − F_global| / ‖w_{i,j} − w‖   (Eq.32)
        rho_per = (loss_local - loss_global).abs() / param_diff               # (D,)

        # Per-device β_{i,j} = ‖∇F_local − ∇F_global‖ / ‖w_{i,j} − w‖ (Eq.33)
        grad_diff_sq = torch.zeros(self.D, device=self.device)
        for k in grad_local:
            diff = (grad_local[k] - grad_global[k]).reshape(self.D, -1)
            grad_diff_sq += (diff * diff).sum(dim=1)
        beta_per = grad_diff_sq.sqrt() / param_diff                           # (D,)

        # Edge gradient ∇F_i = mean over devices in edge i, of ∇F_{i,j}(w)  (Eq.34)
        # (uniform sample count → simple mean)
        edge_grads: Dict[str, Dict[str, torch.Tensor]] = {}
        for eid, idx in self.edge_to_indices.items():
            edge_grads[eid] = {k: v[idx].mean(dim=0) for k, v in grad_global.items()}

        # δ_{i,j} = ‖∇F_{i,j}(w) − ∇F_i(w)‖                              (Eq.35)
        delta_per = torch.zeros(self.D, device=self.device)
        for eid, idx in self.edge_to_indices.items():
            edge_grad = edge_grads[eid]
            sq = torch.zeros(idx.numel(), device=self.device)
            for k, eg in edge_grad.items():
                diff = (grad_global[k][idx] - eg.unsqueeze(0)).reshape(idx.numel(), -1)
                sq += (diff * diff).sum(dim=1)
            delta_per[idx] = sq.sqrt()

        # Cloud gradient ∇F = mean over edges (uniform devices per edge) (Eq.36)
        cloud_grad: Dict[str, torch.Tensor] = {}
        edge_keys = list(edge_grads.keys())
        for k in next(iter(edge_grads.values())):
            cloud_grad[k] = torch.stack([edge_grads[eid][k] for eid in edge_keys], dim=0).mean(dim=0)

        # Δ_i = ‖∇F_i(w) − ∇F(w)‖                                         (Eq.37)
        Delta_per_edge: Dict[str, float] = {}
        for eid in edge_keys:
            sq = 0.0
            for k, cg in cloud_grad.items():
                diff = (edge_grads[eid][k] - cg).reshape(-1)
                sq += float((diff * diff).sum().item())
            Delta_per_edge[eid] = math.sqrt(sq)

        # Eq.38-41: weighted aggregation. With uniform D_{i,j} = N_per_device:
        rho = float(rho_per.mean().item())
        beta = float(beta_per.mean().item())
        delta = float(delta_per.mean().item())
        Delta = float(sum(Delta_per_edge.values()) / len(Delta_per_edge))

        return ConvergenceParameters(
            rho=rho, beta=beta, delta=delta, Delta=Delta, eta=eta,
            devices_per_edge=max(1, self.D // max(1, len(self.cloud.edges))),
        )

    def _per_device_loss_and_grad(
        self, params_stacked: Dict[str, torch.Tensor]
    ) -> Tuple[torch.Tensor, Dict[str, torch.Tensor]]:
        """Average loss (D,) and average gradient (D, *param_shape) over each device's full data."""
        loss_acc = torch.zeros(self.D, device=self.device)
        grad_acc: Dict[str, torch.Tensor] = {k: torch.zeros_like(v) for k, v in params_stacked.items()}

        loss_vmap = vmap(self.loss_fn, in_dims=(0, 0, 0))
        grad_vmap = vmap(self.grad_fn, in_dims=(0, 0, 0))

        for batch_idx in range(self.num_batches):
            start = batch_idx * self.batch_size
            end = min(start + self.batch_size, self.N_per_device)
            batch_weight = (end - start) / self.N_per_device
            bx = self.data_x[:, start:end]                                  # (D, B, *input) — non-shuffled
            by = self.data_y[:, start:end]                                  # (D, B)
            with torch.no_grad():
                # vmap-of-loss returns per-device scalar
                losses = loss_vmap(params_stacked, bx, by)                  # (D,)
            loss_acc += losses * batch_weight

            grads = grad_vmap(params_stacked, bx, by)
            with torch.no_grad():
                for k in grad_acc:
                    grad_acc[k] += grads[k] * batch_weight

        return loss_acc, grad_acc

    # ----------------------------------------------------------- evaluation

    def _evaluate(self) -> Tuple[float, float]:
        load_state_dict(self.model_template, self.cloud_state)
        self.model_template.eval()
        criterion = nn.MultiMarginLoss() if self.model_family == "SVM" else nn.CrossEntropyLoss()
        total_loss = 0.0
        total_correct = 0
        total_samples = 0
        with torch.no_grad():
            for inputs, targets in self.test_loader:
                inputs = inputs.to(self.device)
                targets = targets.to(self.device)
                outputs = self.model_template(inputs)
                loss = criterion(outputs, targets)
                bsz = targets.size(0)
                total_loss += loss.item() * bsz
                total_correct += (outputs.argmax(dim=1) == targets).sum().item()
                total_samples += bsz
        n = max(total_samples, 1)
        return total_loss / n, total_correct / n
