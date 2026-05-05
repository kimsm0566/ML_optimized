from __future__ import annotations

from dataclasses import dataclass

import torch
from torch import nn
from torch.utils.data import DataLoader

from src.hfl.models import MODEL_REGISTRY
from src.hfl.parameters import clone_state_dict, load_state_dict


@dataclass(frozen=True)
class TrainConfig:
    architecture_name: str
    learning_rate: float
    device: str
    local_epochs: int
    model_family: str


def make_model(architecture_name: str, device: str) -> nn.Module:
    model_cls = MODEL_REGISTRY[architecture_name]
    model = model_cls()
    return model.to(device)


def train_local_model(
    *,
    model: nn.Module,
    initial_state: dict[str, torch.Tensor],
    train_loader: DataLoader,
    config: TrainConfig,
) -> dict[str, torch.Tensor]:
    load_state_dict(model, initial_state)
    model.train()
    optimizer = torch.optim.SGD(model.parameters(), lr=config.learning_rate)
    criterion = make_loss(config.model_family)

    for _ in range(config.local_epochs):
        for inputs, targets in train_loader:
            inputs = inputs.to(config.device)
            targets = targets.to(config.device)
            optimizer.zero_grad()
            logits = model(inputs)
            loss = criterion(logits, targets)
            loss.backward()
            optimizer.step()

    return clone_state_dict(model)


@torch.no_grad()
def evaluate_model(
    *,
    model: nn.Module,
    state_dict: dict[str, torch.Tensor],
    data_loader: DataLoader,
    device: str,
    model_family: str,
) -> tuple[float, float]:
    load_state_dict(model, state_dict)
    model.eval()
    criterion = make_loss(model_family)
    total_loss = 0.0
    total_examples = 0
    total_correct = 0
    for inputs, targets in data_loader:
        inputs = inputs.to(device)
        targets = targets.to(device)
        logits = model(inputs)
        loss = criterion(logits, targets)
        batch_size = targets.size(0)
        total_loss += loss.item() * batch_size
        total_examples += batch_size
        total_correct += (logits.argmax(dim=1) == targets).sum().item()
    return total_loss / max(total_examples, 1), total_correct / max(total_examples, 1)


def make_loss(model_family: str) -> nn.Module:
    if model_family == "SVM":
        return nn.MultiMarginLoss()
    return nn.CrossEntropyLoss()
