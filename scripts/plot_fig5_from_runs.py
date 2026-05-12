"""Plot paper Figure 5 with 3-seed averaged results.

File naming convention:
  seed 7:   runs/fig5_<dist>_<mode>_phi<phi_safe>.json
  seed 42:  runs/fig5_<dist>_<mode>_phi<phi_safe>_s42.json
  seed 123: runs/fig5_<dist>_<mode>_phi<phi_safe>_s123.json

Figure 5 layout (paper):
  2×2 line plot — top=loss, bottom=accuracy, left=Edge-IID, right=Edge-NIID
  x-axis: φ (log scale), 8 values from 0.01 to 100000
  5 baselines as lines; AHFLP and O&R vary with φ, while F&O/F&R/RAF are flat.
"""
from __future__ import annotations

import csv
import json
import statistics
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


REPO = Path(__file__).resolve().parents[1]
EXP_DIR = REPO / "docs/experiments/2026-04-07_16-48_v01_joint-adaptive-hfl-edge-cloud"
RUNS = EXP_DIR / "runs"
EXPORTS = EXP_DIR / "exports"
EXPORTS.mkdir(parents=True, exist_ok=True)

PHI_VALUES = [0.01, 0.1, 1.0, 10.0, 100.0, 1000.0, 10000.0, 100000.0]
DISTRIBUTIONS = ["Edge-IID", "Edge-NIID"]
BASELINES = ["AHFLP", "O&R", "F&O", "F&R", "RAF"]
SEEDS = [7, 42, 123]

COLORS = {
    "AHFLP": "#d62728",
    "O&R":   "#7e2f8e",
    "F&O":   "#3aa83a",
    "F&R":   "#1f5fc4",
    "RAF":   "#ff8c1a",
}
MARKERS = {"AHFLP": "o", "O&R": "s", "F&O": "^", "F&R": "D", "RAF": "v"}
LINESTYLES = {"AHFLP": "-", "O&R": "--", "F&O": "-.", "F&R": ":", "RAF": (0, (3, 1, 1, 1))}


def phi_safe(phi: float) -> str:
    return str(phi).replace(".", "_")


def safe(s: str) -> str:
    return s.replace("&", "and").replace(" ", "_").lower()


def seed_path(distribution: str, mode: str, phi: float, seed: int) -> Path:
    base = f"fig5_{safe(distribution)}_{safe(mode)}_phi{phi_safe(phi)}"
    return RUNS / (f"{base}.json" if seed == 7 else f"{base}_s{seed}.json")


def load_averaged(distribution: str, mode: str, phi: float) -> dict:
    losses, accs = [], []
    for seed in SEEDS:
        p = seed_path(distribution, mode, phi, seed)
        if not p.exists():
            continue
        records = json.loads(p.read_text(encoding="utf-8"))
        if not records:
            continue
        last = records[-1]
        losses.append(last["test_loss"])
        accs.append(last["test_accuracy"])
    if not losses:
        raise RuntimeError(f"no data for {distribution} {mode} phi={phi}")
    n = len(losses)
    return {
        "seeds": n,
        "loss": statistics.mean(losses),
        "loss_std": statistics.stdev(losses) if n > 1 else 0.0,
        "accuracy": statistics.mean(accs),
        "acc_std": statistics.stdev(accs) if n > 1 else 0.0,
    }


def write_csv(data: dict, path: Path) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["distribution", "mode", "phi", "seeds",
                    "test_loss_mean", "test_loss_std",
                    "test_accuracy_mean", "test_accuracy_std"])
        for dist in DISTRIBUTIONS:
            for mode in BASELINES:
                for phi in PHI_VALUES:
                    d = data[(dist, mode, phi)]
                    w.writerow([dist, mode, phi, d["seeds"],
                                f"{d['loss']:.4f}", f"{d['loss_std']:.4f}",
                                f"{d['accuracy']:.4f}", f"{d['acc_std']:.4f}"])


def draw_panel(ax, dist, data, metric, *, show_title, show_ylabel, show_xlabel):
    std_key = "loss_std" if metric == "loss" else "acc_std"
    all_vals = [data[(dist, m, phi)][metric] for m in BASELINES for phi in PHI_VALUES]
    v_min, v_max = min(all_vals), max(all_vals)
    pad = (v_max - v_min) * 0.10
    for mode in BASELINES:
        ys = [data[(dist, mode, phi)][metric] for phi in PHI_VALUES]
        errs = [data[(dist, mode, phi)][std_key] for phi in PHI_VALUES]
        ax.plot(PHI_VALUES, ys, color=COLORS[mode], marker=MARKERS[mode],
                linestyle=LINESTYLES[mode], linewidth=1.6, markersize=5, label=mode)
        ax.fill_between(PHI_VALUES,
                        [y - e for y, e in zip(ys, errs)],
                        [y + e for y, e in zip(ys, errs)],
                        alpha=0.12, color=COLORS[mode])
    ax.set_xscale("log")
    ax.set_xticks(PHI_VALUES)
    ax.set_xticklabels([f"$10^{{{int(round(np.log10(p)))}}}$" for p in PHI_VALUES], fontsize=8)
    ax.set_ylim(max(0.0, v_min - pad), v_max + pad)
    if show_title:
        ax.set_title(dist, fontsize=11, pad=6)
    if show_xlabel:
        ax.set_xlabel(r"$\varphi$", fontsize=11)
    if show_ylabel:
        ax.set_ylabel("Loss" if metric == "loss" else "Accuracy", fontsize=11)
    ax.grid(axis="both", linestyle=":", alpha=0.4)
    ax.tick_params(axis="both", labelsize=9)


def main() -> None:
    data = {}
    for dist in DISTRIBUTIONS:
        for mode in BASELINES:
            for phi in PHI_VALUES:
                data[(dist, mode, phi)] = load_averaged(dist, mode, phi)

    write_csv(data, EXPORTS / "fig5_summary.csv")
    print("summary CSV saved")

    n_seeds = max(d["seeds"] for d in data.values())
    print(f"Seeds used: {n_seeds}")

    fig, axes = plt.subplots(2, 2, figsize=(11, 6.5))

    for col, dist in enumerate(DISTRIBUTIONS):
        draw_panel(axes[0, col], dist, data, "loss",
                   show_title=True, show_ylabel=(col == 0), show_xlabel=False)
        draw_panel(axes[1, col], dist, data, "accuracy",
                   show_title=False, show_ylabel=(col == 0), show_xlabel=True)

    # Legend
    handles = [plt.Line2D([0], [0], color=COLORS[m], marker=MARKERS[m],
                          linestyle=LINESTYLES[m], linewidth=1.6, markersize=5, label=m)
               for m in BASELINES]
    legend_title = f"{n_seeds}-seed average"
    fig.legend(handles, BASELINES, loc="upper center", ncol=len(BASELINES),
               fontsize=10, frameon=False, bbox_to_anchor=(0.5, 0.988), columnspacing=2.5,
               title=legend_title, title_fontsize=9)

    fig.tight_layout(rect=[0, 0, 1, 0.94])
    out_png = EXPORTS / "fig5.png"
    fig.savefig(out_png, dpi=200)
    plt.close(fig)
    print(f"plot saved: {out_png}")

    # Console summary (AHFLP vs baselines)
    print("\n=== AHFLP vs baselines (3-seed avg, Edge-IID, final accuracy) ===")
    print(f"{'phi':>10}  {'AHFLP':>6}  {'O&R':>6}  {'F&O':>6}  {'F&R':>6}  {'RAF':>6}")
    for phi in PHI_VALUES:
        row = [f"{data[('Edge-IID', m, phi)]['accuracy']:.4f}" for m in BASELINES]
        print(f"{phi:10.0e}  " + "  ".join(row))


if __name__ == "__main__":
    main()
