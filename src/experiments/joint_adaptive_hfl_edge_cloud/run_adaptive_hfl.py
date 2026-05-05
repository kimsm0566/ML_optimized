from __future__ import annotations

import argparse
import json

from src.experiments.joint_adaptive_hfl_edge_cloud.config import PRESETS
from src.experiments.joint_adaptive_hfl_edge_cloud.core import resolve_preset, run_hierarchical_experiment


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run adaptive hierarchical FL.")
    parser.add_argument("--preset", choices=sorted(PRESETS), default="fig3")
    parser.add_argument("--distribution", default="")
    parser.add_argument("--phi", type=float, default=None)
    parser.add_argument("--t-max", type=float, default=None)
    parser.add_argument("--devices", type=int, default=None)
    parser.add_argument("--local-rounds", type=int, default=20)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--local-epochs", type=int, default=1)
    parser.add_argument("--sample-cap", type=int, default=120)
    parser.add_argument("--max-test-batches", type=int, default=5)
    parser.add_argument("--dataset-root", default="/workspace/.cache/torchvision")
    parser.add_argument("--device", default="cuda")
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--output-name", default="")
    return parser.parse_args()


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
    summary = run_hierarchical_experiment(
        preset=preset,
        controller_kind="adaptive",
        local_rounds=args.local_rounds,
        batch_size=args.batch_size,
        local_epochs=args.local_epochs,
        sample_cap=args.sample_cap,
        max_test_batches=args.max_test_batches,
        dataset_root=args.dataset_root,
        device=args.device,
        seed=args.seed,
        output_name=args.output_name or f"{preset.name}_adaptive_{preset.data_distribution.lower().replace('/', '_')}.json",
    )
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
