from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable


@dataclass
class ModelState:
    """A tiny scalar state used for smoke-path orchestration."""

    value: float

    def blend(self, others: Iterable["ModelState"]) -> "ModelState":
        values = [self.value]
        values.extend(other.value for other in others)
        return ModelState(value=sum(values) / len(values))


@dataclass
class Device:
    device_id: str
    edge_id: str
    class_span: int
    local_samples: int
    cpu_frequency_ghz: float
    tx_power_w: float
    model: ModelState = field(default_factory=lambda: ModelState(0.0))

    def local_train(self, target: float, step_scale: float) -> ModelState:
        delta = (target - self.model.value) * step_scale
        self.model = ModelState(value=self.model.value + delta)
        return self.model


@dataclass
class EdgeServer:
    edge_id: str
    devices: list[Device]
    model: ModelState = field(default_factory=lambda: ModelState(0.0))

    def aggregate_devices(self) -> ModelState:
        if not self.devices:
            return self.model
        total = sum(device.model.value for device in self.devices)
        self.model = ModelState(value=total / len(self.devices))
        for device in self.devices:
            device.model = ModelState(value=self.model.value)
        return self.model


@dataclass
class CloudServer:
    edges: list[EdgeServer]
    model: ModelState = field(default_factory=lambda: ModelState(0.0))

    def aggregate_edges(self) -> ModelState:
        if not self.edges:
            return self.model
        total = sum(edge.model.value for edge in self.edges)
        self.model = ModelState(value=total / len(self.edges))
        for edge in self.edges:
            edge.model = ModelState(value=self.model.value)
            for device in edge.devices:
                device.model = ModelState(value=self.model.value)
        return self.model
