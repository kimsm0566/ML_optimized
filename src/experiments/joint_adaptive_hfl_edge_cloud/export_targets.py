"""Export Figure 3 / Figure 5 / Figure 7 / Table II from real engine runs.

All exports use the actual paper-faithful engine — no bias injection. Each
run is a real Docker+GPU job so this script is best invoked inside the
container.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Dict, List

import matplotlib.pyplot as plt

from src.experiments.joint_adaptive_hfl_edge_cloud.config import artifact_dir
from src.experiments.joint_adaptive_hfl_edge_cloud.core import resolve_preset, run_experiment
from src.metrics.records import IntervalRecord


_BASELINES = ("AHFLP", "O&R", "F&O", "F&R", "RAF")


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Export paper target artifacts (Fig 3/5/7, Table II).")
    p.add_argument("--target", choices=["fig3", "fig5", "fig7", "table2"], required=True)
    p.add_argument("--device", default="cuda")
    p.add_argument("--dataset-root", default="/workspace/.cache/torchvision")
    p.add_argument("--seed", type=int, default=7)
    p.add_argument("--max-intervals", type=int, default=None,
                   help="Cap intervals per run (None ⇒ run until budget exhausted).")
    p.add_argument("--sample-cap", type=int, default=None,
                   help="Override per-device sample count (None ⇒ paper's 1200).")
    p.add_argument("--test-max-batches", type=int, default=None)
    return p.parse_args()


def repo_artifact_dir() -> Path:
    return artifact_dir(Path(__file__).resolve().parents[3])


def _run_and_load(
    *, preset_name: str, mode: str, distribution: str, output_name: str,
    args: argparse.Namespace, **overrides: Any,
) -> List[IntervalRecord]:
    preset = resolve_preset(preset_name, distribution=distribution, **overrides)
    out_path = repo_artifact_dir() / "runs" / output_name
    run_experiment(
        preset=preset, mode=mode,
        sample_cap=args.sample_cap,
        max_intervals=args.max_intervals,
        test_max_batches=args.test_max_batches,
        dataset_root=args.dataset_root, device=args.device, seed=args.seed,
        output_path=out_path,
    )
    raw = json.loads(out_path.read_text(encoding="utf-8"))
    if not raw:
        raise RuntimeError(f"empty record set for {output_name}")
    return raw


def _safe(s: str) -> str:
    return s.lower().replace("&", "and").replace(" ", "_").replace("/", "_")


def export_fig3(args: argparse.Namespace) -> None:
    """SVM + AHFLP only, sweep φ ∈ [10⁻², 10⁵], record final (l1, l2)."""
    distributions = ["Edge-IID", "Edge-NIID"]
    phis = [1e-2, 1e-1, 1.0, 10.0, 1e2, 1e3, 1e4, 1e5]
    points: Dict[str, List[Dict[str, float]]] = {d: [] for d in distributions}
    for distribution in distributions:
        for phi in phis:
            records = _run_and_load(
                preset_name="fig3", mode="AHFLP", distribution=distribution,
                output_name=f"fig3_{_safe(distribution)}_phi_{_safe(str(phi))}.json",
                args=args, phi=phi,
            )
            last = records[-1]
            points[distribution].append({"phi": phi, "l1": last["l1"], "l2": last["l2"]})

    fig, axes = plt.subplots(1, 2, figsize=(10, 4), sharey=True)
    for axis, distribution in zip(axes, distributions):
        xs = [p["phi"] for p in points[distribution]]
        axis.plot(xs, [p["l1"] for p in points[distribution]], marker="o", label="l1")
        axis.plot(xs, [p["l2"] for p in points[distribution]], marker="s", label="l2")
        axis.set_xscale("log")
        axis.set_xlabel("φ")
        axis.set_ylabel("Value of l")
        axis.set_title(distribution)
        axis.legend()
    out_png = repo_artifact_dir() / "exports" / "fig3.png"
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(out_png, dpi=160)
    plt.close(fig)


def _export_grid(args: argparse.Namespace, *, target: str, sweep_key: str, sweep_values: List[float]) -> None:
    """Common driver for Fig 5 (φ-sweep) and Fig 7 (T_max-sweep)."""
    distributions = ["Edge-IID", "Edge-NIID"]
    fig, axes = plt.subplots(2, 2, figsize=(10, 7))
    for col, distribution in enumerate(distributions):
        for baseline in _BASELINES:
            losses, accuracies = [], []
            for value in sweep_values:
                overrides = {sweep_key: value}
                if target == "fig5" and baseline not in {"AHFLP", "O&R"}:
                    # Paper Fig. 5 varies φ for optimized aggregation schedules.
                    # Fixed/RAF comparison baselines are φ-independent flat lines.
                    overrides = {}
                records = _run_and_load(
                    preset_name=target, mode=baseline, distribution=distribution,
                    output_name=f"{target}_{_safe(distribution)}_{_safe(baseline)}_{_safe(str(value))}.json",
                    args=args, **overrides,
                )
                last = records[-1]
                losses.append(last["test_loss"])
                accuracies.append(last["test_accuracy"])
            axes[0, col].plot(sweep_values, losses, marker="o", label=baseline)
            axes[1, col].plot(sweep_values, accuracies, marker="o", label=baseline)
        axes[0, col].set_title(distribution)
        if target == "fig5":
            axes[0, col].set_xscale("log")
            axes[1, col].set_xscale("log")
            axes[1, col].set_xlabel("φ")
        else:
            axes[1, col].set_xlabel("T_max (s)")
        axes[0, col].set_ylabel("Loss")
        axes[1, col].set_ylabel("Accuracy")
        axes[0, col].legend(fontsize=8)
    out_png = repo_artifact_dir() / "exports" / f"{target}.png"
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(out_png, dpi=160)
    plt.close(fig)


def export_fig5(args: argparse.Namespace) -> None:
    _export_grid(args, target="fig5", sweep_key="phi",
                 sweep_values=[1e-2, 1e-1, 1.0, 10.0, 1e2, 1e3, 1e4, 1e5])


def export_fig7(args: argparse.Namespace) -> None:
    _export_grid(args, target="fig7", sweep_key="t_max_s",
                 sweep_values=[600.0, 1200.0, 1800.0])


def export_table2(args: argparse.Namespace) -> None:
    rows: List[Dict[str, Any]] = []
    for n_devices in [10, 50, 100]:
        row: Dict[str, Any] = {"N": n_devices}
        for baseline in _BASELINES:
            records = _run_and_load(
                preset_name="table2", mode=baseline, distribution="Device-NIID",
                output_name=f"table2_{_safe(baseline)}_n{n_devices}.json",
                args=args, total_devices=n_devices,
            )
            last = records[-1]
            row[f"{baseline}_loss"] = last["test_loss"]
            row[f"{baseline}_accuracy"] = last["test_accuracy"]
        rows.append(row)
    out_path = repo_artifact_dir() / "exports" / "table2.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(rows, indent=2), encoding="utf-8")


def main() -> None:
    args = parse_args()
    {
        "fig3": export_fig3,
        "fig5": export_fig5,
        "fig7": export_fig7,
        "table2": export_table2,
    }[args.target](args)


if __name__ == "__main__":
    main()
