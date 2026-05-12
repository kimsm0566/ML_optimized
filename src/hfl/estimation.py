"""
Paper-faithful parameter estimation for AHFLP (Su et al. 2025, Algorithm 1).

All formulas trace to the paper:

  Device Estimation:    Eq.(32)–(33)   ρ_{i,j}, β_{i,j}
  Edge Estimation:      Eq.(34)–(35)   ∇F_i(w),  δ_{i,j}
  Cloud Estimation:     Eq.(36)–(37)   ∇F(w),    Δ_i
  Weighted aggregation: Eq.(38)–(41)   ρ, β, δ, Δ

The estimator runs once per cloud interval, just before the cloud aggregation,
using the global model w from the start of the interval (i.e. w^{q-1}) and
the device's locally-trained model w_{i,j}. The same dataset is used for both
forward passes on each device, matching the paper:

  "each device computes F_{i,j}(w_{i,j}) and F_{i,j}(w) using the same data."
"""
from __future__ import annotations

import math
from collections import OrderedDict
from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Tuple

import torch
from torch import nn
from torch.utils.data import DataLoader

from src.hfl.convergence import ConvergenceParameters
from src.hfl.parameters import ParameterDict, load_state_dict


@dataclass(frozen=True)
class EstimationConfig:
    """Numerical floor for ‖w_{i,j} − w‖ to keep Eq.(32)/(33) well-defined."""

    min_param_diff: float = 1e-8


@dataclass
class DeviceEstimationResult:
    """Per-device output of Eq.(32)–(33), plus the gradient at w needed by Edge Estimation."""

    device_id: str
    edge_id: str
    num_samples: int                 # D_{i,j}
    rho: float                       # ρ_{i,j}, Eq.(32)
    beta: float                      # β_{i,j}, Eq.(33)
    loss_at_global: float            # F_{i,j}(w)
    loss_at_local: float             # F_{i,j}(w_{i,j})
    grad_at_global: ParameterDict    # ∇F_{i,j}(w)


@dataclass
class EdgeEstimationResult:
    """Per-edge output of Eq.(34)–(35)."""

    edge_id: str
    num_samples: int                          # D_i = Σ_j D_{i,j}
    grad_at_global: ParameterDict             # ∇F_i(w), Eq.(34)
    delta_per_device: Dict[str, float]        # δ_{i,j}, Eq.(35)
    device_results: List[DeviceEstimationResult]


@dataclass
class CloudEstimationResult:
    """Cloud-level outputs and the four global aggregates per Eq.(36)–(41)."""

    grad_at_global: ParameterDict             # ∇F(w), Eq.(36)
    Delta_per_edge: Dict[str, float]          # Δ_i, Eq.(37)
    rho: float                                # ρ, Eq.(40)
    beta: float                               # β, Eq.(41)
    delta: float                              # δ, Eq.(39)
    Delta: float                              # Δ, Eq.(38)
    total_samples: int                        # D


class ParameterEstimator:
    """Stateless per-interval estimator. Algorithm 1 lines 33–40."""

    def __init__(self, config: EstimationConfig | None = None) -> None:
        self.config = config or EstimationConfig()

    # ---- Device Estimation, Eq.(32)–(33) -----------------------------------

    def estimate_device(
        self,
        *,
        device_id: str,
        edge_id: str,
        model: nn.Module,
        global_state: ParameterDict,
        local_state: ParameterDict,
        data_loader: DataLoader,
        criterion: nn.Module,
        device: str,
    ) -> DeviceEstimationResult:
        loss_global, grad_global = _loss_and_grad(model, global_state, data_loader, criterion, device)
        loss_local, grad_local = _loss_and_grad(model, local_state, data_loader, criterion, device)

        param_diff = max(_l2_norm_of_diff(local_state, global_state), self.config.min_param_diff)

        # Eq.(32) — ρ_{i,j} = |F_{i,j}(w_{i,j}) − F_{i,j}(w)| / ‖w_{i,j} − w‖
        rho_ij = abs(loss_local - loss_global) / param_diff
        # Eq.(33) — β_{i,j} = ‖∇F_{i,j}(w_{i,j}) − ∇F_{i,j}(w)‖ / ‖w_{i,j} − w‖
        beta_ij = _l2_norm_of_diff(grad_local, grad_global) / param_diff

        num_samples = len(data_loader.dataset)  # D_{i,j}

        return DeviceEstimationResult(
            device_id=device_id,
            edge_id=edge_id,
            num_samples=num_samples,
            rho=rho_ij,
            beta=beta_ij,
            loss_at_global=loss_global,
            loss_at_local=loss_local,
            grad_at_global=grad_global,
        )

    # ---- Edge Estimation, Eq.(34)–(35) -------------------------------------

    def estimate_edge(
        self,
        *,
        edge_id: str,
        device_results: List[DeviceEstimationResult],
    ) -> EdgeEstimationResult:
        if not device_results:
            raise ValueError(f"Edge {edge_id} has no device estimation results.")

        # Eq.(34) — ∇F_i(w) = Σ_j D_{i,j} · ∇F_{i,j}(w) / D_i
        edge_grad = _weighted_grad_average(
            (r.num_samples, r.grad_at_global) for r in device_results
        )
        # Eq.(35) — δ_{i,j} = ‖∇F_{i,j}(w) − ∇F_i(w)‖
        delta_per_device = {
            r.device_id: _l2_norm_of_diff(r.grad_at_global, edge_grad)
            for r in device_results
        }
        d_i = sum(r.num_samples for r in device_results)

        return EdgeEstimationResult(
            edge_id=edge_id,
            num_samples=d_i,
            grad_at_global=edge_grad,
            delta_per_device=delta_per_device,
            device_results=device_results,
        )

    # ---- Cloud Estimation, Eq.(36)–(41) ------------------------------------

    def estimate_cloud(
        self,
        edge_results: List[EdgeEstimationResult],
    ) -> CloudEstimationResult:
        if not edge_results:
            raise ValueError("No edge estimation results.")

        # Eq.(36) — ∇F(w) = Σ_i D_i · ∇F_i(w) / D
        cloud_grad = _weighted_grad_average(
            (e.num_samples, e.grad_at_global) for e in edge_results
        )
        # Eq.(37) — Δ_i = ‖∇F_i(w) − ∇F(w)‖
        Delta_per_edge = {
            e.edge_id: _l2_norm_of_diff(e.grad_at_global, cloud_grad)
            for e in edge_results
        }
        d_total = sum(e.num_samples for e in edge_results)

        # Eq.(38) — Δ = Σ_i D_i Δ_i / D
        Delta_global = sum(e.num_samples * Delta_per_edge[e.edge_id] for e in edge_results) / d_total

        # Eq.(39)-(41) — δ, ρ, β as Σ_i Σ_j D_{i,j} · {δ_{i,j}, ρ_{i,j}, β_{i,j}} / D
        delta_global = 0.0
        rho_global = 0.0
        beta_global = 0.0
        for e in edge_results:
            for d in e.device_results:
                w = d.num_samples / d_total
                delta_global += w * e.delta_per_device[d.device_id]
                rho_global += w * d.rho
                beta_global += w * d.beta

        return CloudEstimationResult(
            grad_at_global=cloud_grad,
            Delta_per_edge=Delta_per_edge,
            rho=rho_global,
            beta=beta_global,
            delta=delta_global,
            Delta=Delta_global,
            total_samples=d_total,
        )

    # ---- Convenience -------------------------------------------------------

    def to_convergence_parameters(
        self,
        cloud_result: CloudEstimationResult,
        *,
        eta: float,
        devices_per_edge: int = 1,
    ) -> ConvergenceParameters:
        """Pack the four global aggregates plus the current η into a P1 input."""
        return ConvergenceParameters(
            rho=cloud_result.rho,
            beta=cloud_result.beta,
            delta=cloud_result.delta,
            Delta=cloud_result.Delta,
            eta=eta,
            devices_per_edge=devices_per_edge,
        )


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _loss_and_grad(
    model: nn.Module,
    state: ParameterDict,
    loader: DataLoader,
    criterion: nn.Module,
    device: str,
) -> Tuple[float, ParameterDict]:
    """Sample-weighted average loss and average gradient over the full loader."""
    load_state_dict(model, state)
    model.train()
    model.zero_grad(set_to_none=True)

    total_loss = 0.0
    total_samples = 0
    for inputs, targets in loader:
        inputs = inputs.to(device)
        targets = targets.to(device)
        outputs = model(inputs)
        loss = criterion(outputs, targets)  # batch-mean by default
        batch_size = inputs.size(0)
        (loss * batch_size).backward()
        total_loss += loss.item() * batch_size
        total_samples += batch_size

    n = max(total_samples, 1)
    grads: ParameterDict = OrderedDict()
    for name, param in model.named_parameters():
        if param.grad is None:
            grads[name] = torch.zeros_like(param.detach())
        else:
            grads[name] = param.grad.detach().clone() / n
    return total_loss / n, grads


def _weighted_grad_average(items: Iterable[Tuple[int, ParameterDict]]) -> ParameterDict:
    materialized = list(items)
    total = sum(w for w, _ in materialized)
    if total == 0:
        return OrderedDict()
    keys = list(materialized[0][1].keys())
    out: ParameterDict = OrderedDict()
    for k in keys:
        acc: torch.Tensor | None = None
        for w, g in materialized:
            term = g[k].detach() * (float(w) / float(total))
            acc = term if acc is None else acc + term
        out[k] = acc  # type: ignore[assignment]
    return out


def _l2_norm_of_diff(a: ParameterDict, b: ParameterDict) -> float:
    sq = 0.0
    for k in a:
        diff = (a[k] - b[k]).detach()
        sq += float(torch.sum(diff * diff).item())
    return math.sqrt(sq)
