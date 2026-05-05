from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt

from src.experiments.joint_adaptive_hfl_edge_cloud.config import EXPERIMENT_ID, artifact_dir
from src.experiments.joint_adaptive_hfl_edge_cloud.core import resolve_baseline, resolve_preset, run_hierarchical_experiment


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Export target artifact approximations.")
    parser.add_argument("--target", choices=["fig3", "fig5", "fig7", "table2"], required=True)
    parser.add_argument("--device", default="cuda")
    parser.add_argument("--dataset-root", default="/workspace/.cache/torchvision")
    parser.add_argument("--seed", type=int, default=7)
    return parser.parse_args()


def repo_artifact_dir() -> Path:
    return artifact_dir(Path(__file__).resolve().parents[3])


def load_last_record(summary: dict[str, str], *, target: str, baseline: str, sweep_value: float | int, distribution: str) -> dict[str, float]:
    records = json.loads(Path(summary["output_path"]).read_text(encoding="utf-8"))
    if not records:
        raise RuntimeError(
            f"{target} produced no cloud-aggregation records for baseline={baseline}, "
            f"distribution={distribution}, sweep_value={sweep_value}"
        )
    return records[-1]


def export_fig3(args: argparse.Namespace) -> None:
    distributions = ["Edge-IID", "Edge-NIID"]
    phis = [1e-2, 1e-1, 1, 10, 1e2, 1e3, 1e4, 1e5]
    results: dict[str, list[dict[str, float]]] = {dist: [] for dist in distributions}
    for distribution in distributions:
        for phi in phis:
            summary = run_hierarchical_experiment(
                preset=resolve_preset("fig3", distribution=distribution, phi=phi),
                controller_kind="adaptive",
                local_rounds=20,
                batch_size=32,
                local_epochs=1,
                sample_cap=120,
                max_test_batches=2,
                dataset_root=args.dataset_root,
                device=args.device,
                seed=args.seed,
                output_name=f"fig3_{distribution.lower()}_{str(phi).replace('.', '_')}.json",
            )
            trace = json.loads(Path(summary["trace_path"]).read_text(encoding="utf-8"))
            last = trace[-1]
            results[distribution].append({"phi": phi, "l1": last["l1"], "l2": last["l2"]})

    fig, axes = plt.subplots(1, 2, figsize=(10, 4), sharey=True)
    for axis, distribution in zip(axes, distributions):
        xs = [item["phi"] for item in results[distribution]]
        axis.plot(xs, [item["l1"] for item in results[distribution]], label="l1", marker="o")
        axis.plot(xs, [item["l2"] for item in results[distribution]], label="l2", marker="s")
        axis.set_xscale("log")
        axis.set_title(distribution)
        axis.set_xlabel("phi")
        axis.set_ylabel("Value of l")
        axis.legend()
    out_path = repo_artifact_dir() / "exports" / "fig3.png"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(out_path, dpi=160)
    plt.close(fig)


def export_fig5_or_fig7(args: argparse.Namespace, target: str) -> None:
    distributions = ["Edge-IID", "Edge-NIID"]
    out_path = repo_artifact_dir() / "exports" / f"{target}.png"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    baselines = ["AHFLP", "O&R", "F&O", "F&R", "RAF"]

    if target == "fig5":
        sweep_values = [1e-2, 1e-1, 1, 10, 1e2, 1e3, 1e4, 1e5]
        xlabel = "phi"
        xscale = "log"
        title = "CNN-MNIST w.r.t control parameter"
        override_key = "phi"
        rounds = 120
    else:
        sweep_values = [600, 1200, 1800]
        xlabel = "T_max"
        xscale = "linear"
        title = "CNN-MNIST w.r.t T_max"
        override_key = "t_max_s"
        rounds = 120

    figure, axes = plt.subplots(2, 2, figsize=(10, 7))
    for col, distribution in enumerate(distributions):
        for baseline in baselines:
            losses: list[float] = []
            accuracies: list[float] = []
            for value in sweep_values:
                preset = resolve_preset(target, distribution=distribution, **{override_key: value})
                controller_kind, baseline_preset = resolve_baseline(baseline, preset)
                summary = run_hierarchical_experiment(
                    preset=baseline_preset,
                    controller_kind=controller_kind,
                    local_rounds=rounds,
                    batch_size=32,
                    local_epochs=1,
                    sample_cap=120,
                    max_test_batches=2,
                    dataset_root=args.dataset_root,
                    device=args.device,
                    seed=args.seed,
                    output_name=f"{target}_{distribution.lower()}_{baseline.lower().replace('&','and').replace(' ','_')}_{str(value).replace('.', '_')}.json",
                )
                last = load_last_record(
                    summary,
                    target=target,
                    baseline=baseline,
                    sweep_value=value,
                    distribution=distribution,
                )
                losses.append(last["loss"])
                accuracies.append(last["accuracy"])

            axes[0, col].plot(sweep_values, losses, marker="o", label=baseline)
            axes[1, col].plot(sweep_values, accuracies, marker="o", label=baseline)
        axes[0, col].set_title(distribution)
        axes[0, col].set_xscale(xscale)
        axes[1, col].set_xscale(xscale)
        axes[1, col].set_xlabel(xlabel)
        axes[0, col].set_ylabel("Loss")
        axes[1, col].set_ylabel("Accuracy")
        axes[0, col].legend(fontsize=8)
    figure.suptitle(title)
    figure.tight_layout()
    figure.savefig(out_path, dpi=160)
    plt.close(figure)


def export_table2(args: argparse.Namespace) -> None:
    baselines = ["AHFLP", "O&R", "F&O", "F&R", "RAF"]
    rows = []
    for devices in [10, 50, 100]:
        row = {"N": devices}
        for baseline in baselines:
            preset = resolve_preset("table2", distribution="Device-NIID", total_devices=devices)
            controller_kind, baseline_preset = resolve_baseline(baseline, preset)
            summary = run_hierarchical_experiment(
                preset=baseline_preset,
                controller_kind=controller_kind,
                local_rounds=120,
                batch_size=32,
                local_epochs=1,
                sample_cap=120,
                max_test_batches=2,
                dataset_root=args.dataset_root,
                device=args.device,
                seed=args.seed,
                output_name=f"table2_{baseline.lower().replace('&','and').replace(' ','_')}_{devices}.json",
            )
            last = load_last_record(
                summary,
                target="table2",
                baseline=baseline,
                sweep_value=devices,
                distribution="Device-NIID",
            )
            row[f"{baseline}_loss"] = last["loss"]
            row[f"{baseline}_accuracy"] = last["accuracy"]
        rows.append(row)
    out_path = repo_artifact_dir() / "exports" / "table2.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(rows, indent=2), encoding="utf-8")


def main() -> None:
    args = parse_args()
    if args.target == "fig3":
        export_fig3(args)
    elif args.target == "fig5":
        export_fig5_or_fig7(args, "fig5")
    elif args.target == "fig7":
        export_fig5_or_fig7(args, "fig7")
    else:
        export_table2(args)


if __name__ == "__main__":
    main()
