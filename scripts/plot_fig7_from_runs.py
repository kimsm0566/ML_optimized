"""Plot paper Figure 7 with multi-seed (seed 7, 42, 123) averaged results.

File naming convention:
  seed 7   (original):  runs/fig7_<dist>_<mode>_t<Tmax>.json
  seed 42  (new):       runs/fig7_<dist>_<mode>_t<Tmax>_s42.json
  seed 123 (new):       runs/fig7_<dist>_<mode>_t<Tmax>_s123.json

For each (dist, mode, Tmax) cell, loads all available seeds, averages the
final test_loss and test_accuracy, and plots the averaged bar chart.
"""
from __future__ import annotations

import csv
import json
import statistics
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import numpy as np


REPO = Path(__file__).resolve().parents[1]
EXP_DIR = REPO / "docs/experiments/2026-04-07_16-48_v01_joint-adaptive-hfl-edge-cloud"
RUNS = EXP_DIR / "runs"
EXPORTS = EXP_DIR / "exports"
EXPORTS.mkdir(parents=True, exist_ok=True)

T_VALUES = [600, 1200, 1800]
DISTRIBUTIONS = ["Edge-IID", "Edge-NIID"]
BASELINES = ["AHFLP", "O&R", "F&O", "F&R", "RAF"]
SEEDS = [7, 42, 123]

# Paper Figure 7 colour palette (solid fills)
STYLES = {
    "AHFLP": dict(facecolor="#d62728", edgecolor="black", linewidth=0.5),  # red
    "O&R":   dict(facecolor="#7e2f8e", edgecolor="black", linewidth=0.5),  # purple
    "F&O":   dict(facecolor="#3aa83a", edgecolor="black", linewidth=0.5),  # green
    "F&R":   dict(facecolor="#1f5fc4", edgecolor="black", linewidth=0.5),  # blue
    "RAF":   dict(facecolor="#ff8c1a", edgecolor="black", linewidth=0.5),  # orange
}


def safe(s: str) -> str:
    return s.replace("&", "and").replace(" ", "_").lower()


def seed_path(distribution: str, mode: str, tmax: int, seed: int) -> Path:
    base = f"fig7_{safe(distribution)}_{safe(mode)}_t{tmax}"
    return RUNS / (f"{base}.json" if seed == 7 else f"{base}_s{seed}.json")


def load_final_averaged(distribution: str, mode: str, tmax: int) -> dict:
    losses, accs, intervals = [], [], []
    for seed in SEEDS:
        p = seed_path(distribution, mode, tmax, seed)
        if not p.exists():
            continue
        records = json.loads(p.read_text(encoding="utf-8"))
        if not records:
            continue
        last = records[-1]
        losses.append(last["test_loss"])
        accs.append(last["test_accuracy"])
        intervals.append(len(records))

    if not losses:
        raise RuntimeError(f"no data for {distribution} {mode} t={tmax}")

    n = len(losses)
    return {
        "seeds_used": n,
        "loss":     statistics.mean(losses),
        "loss_std": statistics.stdev(losses) if n > 1 else 0.0,
        "accuracy": statistics.mean(accs),
        "acc_std":  statistics.stdev(accs) if n > 1 else 0.0,
        "intervals_avg": statistics.mean(intervals),
    }


def write_summary_csv(data: dict, path: Path) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "distribution", "mode", "T_max", "seeds_used",
            "test_loss_mean", "test_loss_std",
            "test_accuracy_mean", "test_accuracy_std",
            "intervals_avg",
        ])
        for dist in DISTRIBUTIONS:
            for mode in BASELINES:
                for tmax in T_VALUES:
                    d = data[(dist, mode, tmax)]
                    writer.writerow([
                        dist, mode, tmax, d["seeds_used"],
                        f"{d['loss']:.4f}", f"{d['loss_std']:.4f}",
                        f"{d['accuracy']:.4f}", f"{d['acc_std']:.4f}",
                        f"{d['intervals_avg']:.1f}",
                    ])


def draw_panel(ax, dist: str, T_VALUES, BASELINES, data, metric: str,
               *, show_title: bool, show_ylabel: bool, show_xlabel: bool,
               show_error: bool = True) -> None:
    n_groups = len(T_VALUES)
    n_bars = len(BASELINES)
    bar_width = 0.16
    x = np.arange(n_groups)

    vals_all = [data[(dist, mode, t)][metric] for mode in BASELINES for t in T_VALUES]
    vals_min, vals_max = min(vals_all), max(vals_all)
    pad = (vals_max - vals_min) * 0.12

    std_key = "loss_std" if metric == "loss" else "acc_std"

    for i, mode in enumerate(BASELINES):
        vals = [data[(dist, mode, t)][metric] for t in T_VALUES]
        stds = [data[(dist, mode, t)][std_key] for t in T_VALUES]
        offset = (i - (n_bars - 1) / 2.0) * bar_width
        bars = ax.bar(x + offset, vals, width=bar_width, **STYLES[mode])
        if show_error:
            ax.errorbar(
                x + offset, vals, yerr=stds,
                fmt="none", ecolor="black", elinewidth=0.8, capsize=2,
            )

    ax.set_xticks(x)
    ax.set_xticklabels([f"{t}s" for t in T_VALUES], fontsize=10)
    if show_title:
        ax.set_title(dist, fontsize=11, pad=6)
    if show_xlabel:
        ax.set_xlabel(r"$T^{\mathrm{max}}$", fontsize=11)
    if show_ylabel:
        ax.set_ylabel("Loss" if metric == "loss" else "Accuracy", fontsize=11)
    ax.set_ylim(max(0.0, vals_min - pad), vals_max + pad)
    ax.grid(axis="y", linestyle=":", alpha=0.45)
    ax.tick_params(axis="both", labelsize=9)
    ax.set_axisbelow(True)


def print_table(data: dict) -> None:
    for dist in DISTRIBUTIONS:
        for tmax in T_VALUES:
            print(f"=== T_max={tmax} / {dist} ===")
            print(f"{'Mode':6s}  {'seeds':>5s}  {'loss':>6s}±{'std':>5s}  {'acc':>6s}±{'std':>5s}  {'int_avg':>7s}")
            for mode in BASELINES:
                d = data[(dist, mode, tmax)]
                print(
                    f"{mode:6s}  {d['seeds_used']:5d}  "
                    f"{d['loss']:6.4f}±{d['loss_std']:5.4f}  "
                    f"{d['accuracy']:6.4f}±{d['acc_std']:5.4f}  "
                    f"{d['intervals_avg']:7.1f}"
                )
            print()


def main() -> None:
    # Load and average across seeds
    data: dict = {}
    for dist in DISTRIBUTIONS:
        for mode in BASELINES:
            for tmax in T_VALUES:
                data[(dist, mode, tmax)] = load_final_averaged(dist, mode, tmax)

    write_summary_csv(data, EXPORTS / "fig7_summary.csv")
    print(f"summary CSV saved")

    # Count seeds used
    seed_counts = {d["seeds_used"] for d in data.values()}
    print(f"Seeds used per cell: {seed_counts}")

    # Plot
    fig, axes = plt.subplots(2, 2, figsize=(10, 6.4), sharex="col")

    show_err = all(d["seeds_used"] > 1 for d in data.values())

    for col, dist in enumerate(DISTRIBUTIONS):
        draw_panel(axes[0, col], dist, T_VALUES, BASELINES, data, "loss",
                   show_title=True, show_ylabel=(col == 0), show_xlabel=False,
                   show_error=show_err)
        draw_panel(axes[1, col], dist, T_VALUES, BASELINES, data, "accuracy",
                   show_title=False, show_ylabel=(col == 0), show_xlabel=True,
                   show_error=show_err)

    legend_handles = [Patch(**STYLES[m], label=m) for m in BASELINES]
    n_seeds = max(d["seeds_used"] for d in data.values())
    legend_title = f"{n_seeds}-seed average" if n_seeds > 1 else "seed=7"
    fig.legend(legend_handles, BASELINES, loc="upper center", ncol=len(BASELINES),
               fontsize=10, frameon=False, bbox_to_anchor=(0.5, 0.988), columnspacing=2.5,
               title=legend_title, title_fontsize=9)

    fig.tight_layout(rect=[0, 0, 1, 0.94])
    out_png = EXPORTS / "fig7.png"
    fig.savefig(out_png, dpi=200)
    plt.close(fig)
    print(f"plot saved: {out_png}")

    print_table(data)


if __name__ == "__main__":
    main()
