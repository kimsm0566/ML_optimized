from __future__ import annotations

from dataclasses import dataclass

from src.controllers.base import Controller, ScheduleDecision


@dataclass
class FixedFrequencyController(Controller):
    l1: int
    l2: int

    def decide(self, local_round: int) -> ScheduleDecision:
        edge_aggregate = local_round % self.l1 == 0
        cloud_aggregate = edge_aggregate and ((local_round // self.l1) % self.l2 == 0)
        return ScheduleDecision(
            local_round=local_round,
            edge_aggregate=edge_aggregate,
            cloud_aggregate=cloud_aggregate,
            l1=self.l1,
            l2=self.l2,
        )
