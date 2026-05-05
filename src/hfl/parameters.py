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
