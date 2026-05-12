"""
HFLEngine — Algorithm 1 driver for uniform (l1, l2) modes.

Modes:
  AHFLP   adaptive (l1, l2) + P1-RA convex resource allocation  (paper proposal)
  O&R     adaptive (l1, l2) + random  allocation                (Section VI.B)
  F&O     fixed l1 = l2 = 10        + P1-RA                     (Section VI.B)
  F&R     fixed l1 = l2 = 10        + random  allocation        (Section VI.B)

RAF (weak-sync, per-device l1) lives in a separate engine module added
in Step 7b of the rebuild.

Per-interval flow honours Algorithm 1 in spirit and detail:

  1. resource allocation (P1-RA or random)            line 4 in Algorithm 1
  2. check feasibility against remaining T^r, E^r     lines 6-12
  3. l2 - 1 edge rounds, each with l1 local epochs    lines 19-27
       — each round broadcasts edge agg back to devices
  4. final edge round                                 line 28
       — DOES NOT overwrite w_{i,j} with w_i; needed by Device Estimation
  5. Device / Edge / Cloud Estimation                 lines 33-40
       — only for adaptive modes (AHFLP, O&R)
  6. cloud aggregation                                line 39
  7. evaluate global model on test loader
  8. controller picks next (l1, l2)                   line 44
       — only for adaptive modes
  9. broadcast new global w to devices and edges      line 41
 10. apply η decay (Section VI.A: ×0.995 per cloud interval)
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional

import torch
from torch import nn
from torch.utils.data import DataLoader

from src.controllers.adaptive import AHFLPController
from src.controllers.fixed_schedule import FixedScheduleController
from src.hfl.estimation import (
    DeviceEstimationResult,
    EdgeEstimationResult,
    EstimationConfig,
    ParameterEstimator,
)
from src.hfl.parameters import (
    ParameterDict,
    clone_state_dict,
    deepcopy_state,
    load_state_dict,
    weighted_average_state_dicts,
)
from src.hfl.training import TrainConfig, evaluate_model, train_local_model
from src.metrics.records import IntervalRecord
from src.resources.allocation import P1RAResult, random_allocation, solve_p1_ra
from src.resources.model import (
    ChannelSpec,
    DeviceSpec,
    EdgeSpec,
    ResourceAllocation,
    cloud_interval_time_s,
    device_interval_energy_j,
    edge_interval_time_s,
)


# ---------------------------------------------------------------------------
# Topology containers
# ---------------------------------------------------------------------------


@dataclass
class DeviceContext:
    spec: DeviceSpec
    data_loader: DataLoader


@dataclass
class EdgeContext:
    spec: EdgeSpec
    devices: List[DeviceContext]


@dataclass
class CloudContext:
    edges: List[EdgeContext]

    def all_devices(self) -> List[DeviceContext]:
        return [d for e in self.edges for d in e.devices]


# ---------------------------------------------------------------------------
# Mode dispatch helpers
# ---------------------------------------------------------------------------

_ADAPTIVE_MODES = {"AHFLP", "O&R"}
_FIXED_MODES = {"F&O", "F&R"}
_P1RA_MODES = {"AHFLP", "F&O"}
_RANDOM_MODES = {"O&R", "F&R"}


# ---------------------------------------------------------------------------
# Engine
# ---------------------------------------------------------------------------


class HFLEngine:
    """Algorithm 1 driver for uniform (l1, l2) modes."""

    def __init__(
        self,
        *,
        mode: str,
        model_family: str,                       # SVM | CNN-MNIST | CNN-CIFAR — picks loss
        cloud: CloudContext,
        channel: ChannelSpec,
        model_factory: Callable[[], nn.Module],
        device: str,
        loss_fn_factory: Callable[[], nn.Module],
        learning_rate: float,
        learning_rate_decay: float,
        initial_time_budget_s: float,
        initial_energy_budget_j: Dict[str, float],
        test_loader: DataLoader,
        # AHFLP / O&R only
        phi: float = 1.0,
        gamma: float = 2.0,
        l1_max: int = 10,
        l2_max: int = 10,
        # F&O / F&R only
        fixed_l1: int = 10,
        fixed_l2: int = 10,
        # Resource-allocation policy
        lambda_time: float = 0.5,
        rng: Optional[random.Random] = None,
        # Estimation knobs
        estimation_config: Optional[EstimationConfig] = None,
    ) -> None:
        if mode not in _ADAPTIVE_MODES | _FIXED_MODES:
            raise ValueError(f"unsupported mode {mode!r}; expected one of {_ADAPTIVE_MODES | _FIXED_MODES}")

        self.mode = mode
        self.cloud = cloud
        self.channel = channel
        self.device = device
        self.lambda_time = lambda_time
        self.rng = rng or random.Random()

        # Model and loss live as templates; we materialise them once and
        # reuse parameter buffers across load_state_dict calls.
        self.model = model_factory().to(device)
        self.criterion = loss_fn_factory().to(device)
        self.test_loader = test_loader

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

        self.estimator = ParameterEstimator(estimation_config)

        # State: cloud / edge / device parameter dicts
        self.cloud_state: ParameterDict = clone_state_dict(self.model)
        self.edge_states: Dict[str, ParameterDict] = {
            e.spec.edge_id: deepcopy_state(self.cloud_state) for e in cloud.edges
        }
        self.device_states: Dict[str, ParameterDict] = {
            d.spec.device_id: deepcopy_state(self.cloud_state)
            for e in cloud.edges
            for d in e.devices
        }

    # ----- public entry --------------------------------------------------

    def run(self, *, max_intervals: Optional[int] = None) -> List[IntervalRecord]:
        records: List[IntervalRecord] = []
        eta = self._lr

        while not self.controller.is_exhausted():
            if max_intervals is not None and len(records) >= max_intervals:
                break

            l1, l2 = self.controller.l1, self.controller.l2

            # Step 1: resource allocation (and feasibility check)
            try:
                allocations, edge_times, device_energies, p1ra_obj, p1ra_status = self._allocate(l1, l2)
            except RuntimeError as exc:
                # Algorithm 1 lines 6-12: stop learning if budget can't be met.
                self._stop_reason = str(exc)
                break

            cloud_time = max(edge_times.values())

            # Step 2: snapshot global w^{q-1} for Device Estimation
            global_at_start = deepcopy_state(self.cloud_state)

            # Step 3: l2 - 1 full edge rounds (broadcast back), then a final
            #          local-training round whose local states are preserved
            #          for Device Estimation.
            for _ in range(max(0, l2 - 1)):
                self._train_local_round(l1, eta)
                self._edge_aggregate(broadcast_back=True)
            self._train_local_round(l1, eta)   # final local training, no broadcast yet

            # Step 4: Estimation (adaptive modes only)
            convergence_params = None
            if self._adaptive:
                convergence_params = self._run_estimation(
                    global_at_start=global_at_start,
                    eta=eta,
                )

            # Step 5: final edge aggregation (do NOT broadcast back to devices)
            self._edge_aggregate(broadcast_back=False)

            # Step 6: cloud aggregation
            self._cloud_aggregate()

            # Step 7: evaluation on global test set
            test_loss, test_acc = self._evaluate()

            # Step 8: bookkeeping
            self.controller.consume_interval_resources(
                cloud_interval_time_s=cloud_time,
                device_energies_j=device_energies,
            )

            # Step 9: pick next (l1, l2) for adaptive modes
            if self._adaptive:
                assert convergence_params is not None
                next_l1, next_l2, _bounds = self.controller.select_next_schedule(
                    params=convergence_params,
                    device_specs=[d.spec for d in self.cloud.all_devices()],
                    edges={e.spec.edge_id: e.spec for e in self.cloud.edges},
                    latest_allocations=allocations,
                    channel=self.channel,
                )
            else:
                next_l1, next_l2 = self.controller.l1, self.controller.l2

            # Step 10: broadcast new global w to devices and edges for next round
            self._broadcast_global()

            # Step 11: record + LR decay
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

    # ----- allocation ----------------------------------------------------

    def _allocate(
        self, l1: int, l2: int
    ) -> tuple[
        Dict[str, ResourceAllocation],
        Dict[str, float],
        Dict[str, float],
        Optional[float],
        Optional[str],
    ]:
        """Returns (allocations, edge_times, device_energies, p1ra_objective, p1ra_status)."""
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
                # Aggregate diagnostics across edges (sum of per-edge objectives)
                p1ra_obj = (p1ra_obj or 0.0) + result.objective_value
                p1ra_status = result.solver_status
            else:
                # Random allocation, then compute T_i and E_{i,j} from the system model.
                raw = random_allocation(edge=edge_ctx.spec, devices=edge_specs, rng=self.rng)
                for alloc in raw:
                    allocations[alloc.device_id] = alloc
                t_i = edge_interval_time_s(
                    edge_ctx.spec,
                    [(d.spec, allocations[d.spec.device_id]) for d in edge_ctx.devices],
                    self.channel,
                    l1=l1,
                    l2=l2,
                )
                edge_times[edge_ctx.spec.edge_id] = t_i
                for d in edge_ctx.devices:
                    e_ij = device_interval_energy_j(
                        d.spec,
                        allocations[d.spec.device_id],
                        self.channel,
                        l1=l1,
                        l2=l2,
                    )
                    device_energies[d.spec.device_id] = e_ij

        # Feasibility check (random modes — P1-RA enforced these as constraints)
        if self.mode in _RANDOM_MODES:
            t = max(edge_times.values())
            if t > self.controller.remaining_time_s:
                raise RuntimeError(
                    f"random allocation infeasible: T={t:.1f}s > T^r={self.controller.remaining_time_s:.1f}s"
                )
            for dev_id, e in device_energies.items():
                if e > self.controller.remaining_energy_j[dev_id]:
                    raise RuntimeError(
                        f"random allocation infeasible: device {dev_id} E={e:.2f}J > E^r={self.controller.remaining_energy_j[dev_id]:.2f}J"
                    )

        return allocations, edge_times, device_energies, p1ra_obj, p1ra_status

    # ----- training and aggregation -------------------------------------

    def _train_local_round(self, l1: int, lr: float) -> None:
        """All devices run l1 local epochs in parallel, starting from current device state."""
        # train_local_model expects model to be loaded with initial_state inside;
        # it returns the new state. We reuse the SAME nn.Module across devices.
        cfg = TrainConfig(
            architecture_name="",          # unused — model already materialised
            learning_rate=lr,
            device=self.device,
            local_epochs=l1,
            model_family=self._model_family,
        )
        for ctx in self.cloud.all_devices():
            new_state = train_local_model(
                model=self.model,
                initial_state=self.device_states[ctx.spec.device_id],
                train_loader=ctx.data_loader,
                config=cfg,
            )
            self.device_states[ctx.spec.device_id] = new_state

    def _edge_aggregate(self, *, broadcast_back: bool) -> None:
        """[Eq.2 weighted FedAvg] per edge; optionally broadcast result to devices."""
        for edge_ctx in self.cloud.edges:
            states = [self.device_states[d.spec.device_id] for d in edge_ctx.devices]
            weights = [float(d.spec.num_samples) for d in edge_ctx.devices]
            edge_state = weighted_average_state_dicts(states, weights)
            self.edge_states[edge_ctx.spec.edge_id] = edge_state
            if broadcast_back:
                for d in edge_ctx.devices:
                    self.device_states[d.spec.device_id] = deepcopy_state(edge_state)

    def _cloud_aggregate(self) -> None:
        """[Eq.3 weighted FedAvg] over edges, weighted by D_i."""
        states = [self.edge_states[e.spec.edge_id] for e in self.cloud.edges]
        weights = [float(sum(d.spec.num_samples for d in e.devices)) for e in self.cloud.edges]
        self.cloud_state = weighted_average_state_dicts(states, weights)

    def _broadcast_global(self) -> None:
        """Push the new cloud_state down to all edges and devices for the next interval."""
        for e in self.cloud.edges:
            self.edge_states[e.spec.edge_id] = deepcopy_state(self.cloud_state)
            for d in e.devices:
                self.device_states[d.spec.device_id] = deepcopy_state(self.cloud_state)

    # ----- estimation ----------------------------------------------------

    def _run_estimation(self, *, global_at_start: ParameterDict, eta: float):
        """Algorithm 1 lines 33-40 — Device → Edge → Cloud Estimation."""
        device_results_by_edge: Dict[str, List[DeviceEstimationResult]] = {}

        for edge_ctx in self.cloud.edges:
            results: List[DeviceEstimationResult] = []
            for d in edge_ctx.devices:
                r = self.estimator.estimate_device(
                    device_id=d.spec.device_id,
                    edge_id=d.spec.edge_id,
                    model=self.model,
                    global_state=global_at_start,
                    local_state=self.device_states[d.spec.device_id],
                    data_loader=d.data_loader,
                    criterion=self.criterion,
                    device=self.device,
                )
                results.append(r)
            device_results_by_edge[edge_ctx.spec.edge_id] = results

        edge_results: List[EdgeEstimationResult] = []
        for edge_ctx in self.cloud.edges:
            er = self.estimator.estimate_edge(
                edge_id=edge_ctx.spec.edge_id,
                device_results=device_results_by_edge[edge_ctx.spec.edge_id],
            )
            edge_results.append(er)

        cloud_result = self.estimator.estimate_cloud(edge_results)

        return self.estimator.to_convergence_parameters(
            cloud_result,
            eta=eta,
            devices_per_edge=max(1, len(self.cloud.all_devices()) // max(1, len(self.cloud.edges))),
        )

    # ----- evaluation ----------------------------------------------------

    def _evaluate(self) -> tuple[float, float]:
        load_state_dict(self.model, self.cloud_state)
        self.model.eval()
        total_loss = 0.0
        total_correct = 0
        total_samples = 0
        with torch.no_grad():
            for inputs, targets in self.test_loader:
                inputs = inputs.to(self.device)
                targets = targets.to(self.device)
                outputs = self.model(inputs)
                loss = self.criterion(outputs, targets)
                bsz = targets.size(0)
                total_loss += loss.item() * bsz
                total_correct += (outputs.argmax(dim=1) == targets).sum().item()
                total_samples += bsz
        n = max(total_samples, 1)
        return total_loss / n, total_correct / n
