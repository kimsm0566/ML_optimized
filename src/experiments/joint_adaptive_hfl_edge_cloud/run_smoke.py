"""Tiny smoke run for orchestration sanity (small data + short budget)."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.experiments.joint_adaptive_hfl_edge_cloud.config import PRESETS, artifact_dir
from src.experiments.joint_adaptive_hfl_edge_cloud.core import (
    SUPPORTED_MODES,
    resolve_preset,
    run_experiment,
)


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Smoke run: small data, short budget, real engine.")
    p.add_argument("--preset", choices=sorted(PRESETS), default="smoke")
    p.add_argument("--mode", choices=list(SUPPORTED_MODES), default="AHFLP")
    p.add_argument("--max-intervals", type=int, default=2)
    p.add_argument("--test-max-batches", type=int, default=4)
    p.add_argument("--dataset-root", default="/workspace/.cache/torchvision")
    p.add_argument("--device", default="cuda")
    p.add_argument("--seed", type=int, default=7)
    p.add_argument("--output-name", default="")
    return p.parse_args()


def main() -> None:
    args = parse_args()
    preset = resolve_preset(args.preset)
    safe_mode = args.mode.lower().replace("&", "and")
    output_name = args.output_name or f"{preset.name}_{safe_mode}_smoke.json"
    repo_root = Path(__file__).resolve().parents[3]
    output_path = artifact_dir(repo_root) / "runs" / output_name
    summary = run_experiment(
        preset=preset, mode=args.mode,
        max_intervals=args.max_intervals,
        test_max_batches=args.test_max_batches,
        dataset_root=args.dataset_root, device=args.device, seed=args.seed,
        output_path=output_path,
    )
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
