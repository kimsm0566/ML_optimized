from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ScheduleDecision:
    local_round: int
    edge_aggregate: bool
    cloud_aggregate: bool
    l1: int
    l2: int


class Controller:
    def decide(self, local_round: int) -> ScheduleDecision:
        raise NotImplementedError
