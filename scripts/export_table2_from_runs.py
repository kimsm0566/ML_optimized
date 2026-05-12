"""Aggregate Table II runs into CSV and JSON summaries."""
from __future__ import annotations

import csv
import json
import statistics
from pathlib import Path


REPO = Path(__file__).resolve().parents[1]
EXP_DIR = REPO / "docs/experiments/2026-04-07_16-48_v01_joint-adaptive-hfl-edge-cloud"
RUNS = EXP_DIR / "runs"
EXPORTS = EXP_DIR / "exports"
EXPORTS.mkdir(parents=True, exist_ok=True)

DEVICE_COUNTS = [10, 50, 100]
BASELINES = ["AHFLP", "O&R", "F&O", "F&R", "RAF"]
SEEDS = [7, 42, 123]


def safe(mode: str) -> str:
    return mode.replace("&", "and").lower()


def run_path(devices: int, mode: str, seed: int) -> Path:
    return RUNS / f"table2_n{devices}_{safe(mode)}_s{seed}.json"


def load_cell(devices: int, mode: str) -> dict:
    losses, accs, intervals = [], [], []
    missing = []
    for seed in SEEDS:
        path = run_path(devices, mode, seed)
        if not path.exists():
            missing.append(str(path))
            continue
        records = json.loads(path.read_text(encoding="utf-8"))
        if not records:
            missing.append(f"{path} (empty)")
            continue
        last = records[-1]
        losses.append(last["test_loss"])
        accs.append(last["test_accuracy"])
        intervals.append(len(records))
    if missing:
        raise RuntimeError(f"missing Table II data for N={devices} mode={mode}: {missing}")
    return {
        "N": devices,
        "mode": mode,
        "seeds": len(losses),
        "test_loss_mean": statistics.mean(losses),
        "test_loss_std": statistics.stdev(losses) if len(losses) > 1 else 0.0,
        "test_accuracy_mean": statistics.mean(accs),
        "test_accuracy_std": statistics.stdev(accs) if len(accs) > 1 else 0.0,
        "intervals_avg": statistics.mean(intervals),
    }


def main() -> None:
    rows = [load_cell(n, mode) for n in DEVICE_COUNTS for mode in BASELINES]

    csv_path = EXPORTS / "table2_summary.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    json_path = EXPORTS / "table2_summary.json"
    json_path.write_text(json.dumps(rows, indent=2), encoding="utf-8")

    print(f"summary CSV saved: {csv_path}")
    print(f"summary JSON saved: {json_path}")
    for n in DEVICE_COUNTS:
        print(f"=== N={n} ===")
        for row in [r for r in rows if r["N"] == n]:
            print(
                f"{row['mode']:6s} loss={row['test_loss_mean']:.4f}"
                f"+/-{row['test_loss_std']:.4f} acc={row['test_accuracy_mean']:.4f}"
                f"+/-{row['test_accuracy_std']:.4f} intervals={row['intervals_avg']:.1f}"
            )


if __name__ == "__main__":
    main()
