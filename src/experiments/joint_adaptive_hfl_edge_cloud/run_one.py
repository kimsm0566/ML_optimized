"""Generic single-run entry — arbitrary preset, mode, distribution, output name.

Used by the figure-export launcher script. For one-off interactive runs prefer
``run_adaptive_hfl.py`` / ``run_fixed_hfl.py`` / ``run_smoke.py``.
"""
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
    p = argparse.ArgumentParser(description="Generic single AHFLP / baseline run.")
    p.add_argument("--preset", choices=sorted(PRESETS), required=True)
    p.add_argument("--mode", choices=list(SUPPORTED_MODES), required=True)
    p.add_argument("--distribution", default="")
    p.add_argument("--phi", type=float, default=None)
    p.add_argument("--t-max", type=float, default=None)
    p.add_argument("--devices", type=int, default=None)
    p.add_argument("--batch-size", type=int, default=32)
    p.add_argument("--sample-cap", type=int, default=None)
    p.add_argument("--max-intervals", type=int, default=None)
    p.add_argument("--test-max-batches", type=int, default=None)
    p.add_argument("--dataset-root", default="/workspace/.cache/torchvision")
    p.add_argument("--device", default="cuda")
    p.add_argument("--seed", type=int, default=7)
    p.add_argument("--output-name", required=True)
    return p.parse_args()


def main() -> None:
    args = parse_args()
    overrides = {}
    if args.phi is not None:
        overrides["phi"] = args.phi
    if args.t_max is not None:
        overrides["t_max_s"] = args.t_max
    if args.devices is not None:
        overrides["total_devices"] = args.devices
    preset = resolve_preset(args.preset, distribution=args.distribution, **overrides)
    repo_root = Path(__file__).resolve().parents[3]
    output_path = artifact_dir(repo_root) / "runs" / args.output_name
    summary = run_experiment(
        preset=preset, mode=args.mode,
        batch_size=args.batch_size, sample_cap=args.sample_cap,
        max_intervals=args.max_intervals,
        test_max_batches=args.test_max_batches,
        dataset_root=args.dataset_root, device=args.device, seed=args.seed,
        output_path=output_path,
    )
    print(json.dumps(summary, indent=2), flush=True)


if __name__ == "__main__":
    main()
