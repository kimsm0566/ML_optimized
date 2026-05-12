"""Per-interval record schema and JSON writer."""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List, Optional


@dataclass
class IntervalRecord:
    """One row per cloud aggregation, written by HFLEngine / HFLEngineRAF."""

    cloud_interval: int
    l1: int
    l2: int
    interval_time_s: float                          # T = max_i T_i  (Eq.22)
    interval_energy_total_j: float                  # Σ E_{i,j}
    interval_energy_per_device_j: Dict[str, float]  # E_{i,j} per device (Eq.23)
    test_loss: float
    test_accuracy: float
    learning_rate: float
    rho: float                                      # NaN for fixed modes
    beta: float
    delta: float
    Delta: float
    next_l1: int
    next_l2: int
    resource_policy: str                            # "p1ra" | "random"
    p1ra_objective: Optional[float]
    p1ra_solver_status: Optional[str]


def write_records(path: Path, records: List[IntervalRecord]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = [asdict(record) for record in records]
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
