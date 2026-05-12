from __future__ import annotations

from collections import OrderedDict

import torch
from torch import nn


ParameterDict = OrderedDict[str, torch.Tensor]


def clone_state_dict(model: nn.Module) -> ParameterDict:
    return OrderedDict((name, tensor.detach().clone()) for name, tensor in model.state_dict().items())


def load_state_dict(model: nn.Module, state_dict: ParameterDict) -> None:
    model.load_state_dict(OrderedDict((name, tensor.detach().clone()) for name, tensor in state_dict.items()))


def average_state_dicts(state_dicts: list[ParameterDict]) -> ParameterDict:
    if not state_dicts:
        raise ValueError("state_dicts must not be empty")
    names = state_dicts[0].keys()
    averaged: ParameterDict = OrderedDict()
    for name in names:
        stacked = torch.stack([state_dict[name].float() for state_dict in state_dicts], dim=0)
        averaged[name] = stacked.mean(dim=0).to(state_dicts[0][name].dtype)
    return averaged


def weighted_average_state_dicts(
    state_dicts: list[ParameterDict],
    weights: list[float],
) -> ParameterDict:
    """[Eq.2,3] Sample-weighted FedAvg: w̄ = Σ_k (D_k / D) · w_k."""
    if not state_dicts:
        raise ValueError("state_dicts must not be empty")
    if len(state_dicts) != len(weights):
        raise ValueError(f"length mismatch: {len(state_dicts)} states vs {len(weights)} weights")
    total = float(sum(weights))
    if total <= 0.0:
        raise ValueError(f"weights must sum to a positive value, got {total}")
    names = state_dicts[0].keys()
    averaged: ParameterDict = OrderedDict()
    for name in names:
        ref_dtype = state_dicts[0][name].dtype
        acc: torch.Tensor | None = None
        for state, w in zip(state_dicts, weights):
            term = state[name].float() * (float(w) / total)
            acc = term if acc is None else acc + term
        averaged[name] = acc.to(ref_dtype)  # type: ignore[union-attr]
    return averaged


def deepcopy_state(state: ParameterDict) -> ParameterDict:
    """Tensor-level deep copy for snapshot semantics."""
    return OrderedDict((k, v.detach().clone()) for k, v in state.items())
