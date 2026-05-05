from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass
class IntervalRecord:
    cloud_interval: int
    local_round: int
    l1: int
    l2: int
    loss: float
    accuracy: float
    total_time_s: float
    total_energy_j: float
    aggregated_edges: int
    aggregated_devices: int


def write_records(path: Path, records: list[IntervalRecord]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = [asdict(record) for record in records]
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
