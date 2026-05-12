"""
Fixed (l1, l2) controller used by F&O and F&R baselines.

Mirrors AHFLPController's bookkeeping API (``consume_interval_resources``,
``is_exhausted``, ``cloud_interval``) so the engine can drive both modes
through a common interface — but with no estimation, no Appendix E search,
no P1 grid search.

Per Section VI.B, F&O and F&R both use l1=l2=10 (Table I's l1max, l2max).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict


@dataclass
class FixedScheduleController:
    l1: int
    l2: int
    initial_time_budget_s: float
    initial_energy_budget_j: Dict[str, float]

    cloud_interval: int = 0
    remaining_time_s: float = field(init=False)
    remaining_energy_j: Dict[str, float] = field(init=False)

    def __post_init__(self) -> None:
        self.remaining_time_s = self.initial_time_budget_s
        self.remaining_energy_j = dict(self.initial_energy_budget_j)

    def consume_interval_resources(
        self,
        *,
        cloud_interval_time_s: float,
        device_energies_j: Dict[str, float],
    ) -> None:
        self.remaining_time_s -= cloud_interval_time_s
        for dev_id, energy in device_energies_j.items():
            if dev_id not in self.remaining_energy_j:
                raise KeyError(f"unknown device {dev_id} in energy update")
            self.remaining_energy_j[dev_id] -= energy
        self.cloud_interval += 1

    def is_exhausted(self) -> bool:
        if self.remaining_time_s <= 0.0:
            return True
        return any(e <= 0.0 for e in self.remaining_energy_j.values())
