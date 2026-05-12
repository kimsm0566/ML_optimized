"""
Wires preset → topology → HFLEngine / HFLEngineRAF → JSON records.

This is the single entry point used by run_smoke.py, run_fixed_hfl.py,
run_adaptive_hfl.py and export_targets.py.

Mode dispatch:
  AHFLP   →  HFLEngine(mode="AHFLP")    adaptive (l1, l2)  + P1-RA
  O&R     →  HFLEngine(mode="O&R")      adaptive (l1, l2)  + random allocation
  F&O     →  HFLEngine(mode="F&O")      fixed l1=l2=10     + P1-RA
  F&R     →  HFLEngine(mode="F&R")      fixed l1=l2=10     + random allocation
  RAF     →  HFLEngineRAF()             per-device l1, per-edge l2 (Appendix F)

No bias injection, no per-controller tweaks — every mode runs the same
code paths against the same paper-faithful equations.
"""
from __future__ import annotations

import json
import random
from dataclasses import asdict, replace
from pathlib import Path
from typing import Any, Dict, List, Tuple

import torch

from src.experiments.joint_adaptive_hfl_edge_cloud.config import PRESETS, Preset, artifact_dir
from src.hfl.data import (
    build_device_loaders,
    dataset_name_for_model,
    load_dataset_bundle,
    make_test_loader,
)
from src.hfl.engine import CloudContext, DeviceContext, EdgeContext, HFLEngine
from src.hfl.engine_parallel import HFLEngineParallel
from src.hfl.engine_raf import HFLEngineRAF
from src.hfl.training import make_loss, make_model
from src.metrics.records import IntervalRecord, write_records
from src.resources.model import ChannelSpec, DeviceSpec, EdgeSpec


SUPPORTED_MODES = ("AHFLP", "O&R", "F&O", "F&R", "RAF")


def learning_rate_for_preset(preset_name: str) -> float:
    """Per Section VI.A: SVM/CNN-MNIST = 1e-3, CNN-CIFAR = 1e-2."""
    if preset_name in {"fig3", "fig5", "fig7", "smoke"}:
        return 1e-3
    if preset_name == "table2":
        return 1e-2
    raise ValueError(f"unknown preset {preset_name!r}")


def learning_rate_decay_for_preset(preset_name: str) -> float:
    """SVM/CNN-MNIST decay 0.995 per cloud interval; CNN-CIFAR no explicit decay."""
    if preset_name in {"fig3", "fig5", "fig7", "smoke"}:
        return 0.995
    return 1.0


def resolve_preset(preset_name: str, distribution: str = "", **overrides: Any) -> Preset:
    preset = PRESETS[preset_name]
    if distribution:
        preset = replace(preset, data_distribution=distribution)
    if overrides:
        preset = replace(preset, **overrides)
    return preset


# ---------------------------------------------------------------------------
# Topology builder — paper Table I sampling, seeded for reproducibility
# ---------------------------------------------------------------------------


def _sample_device_specs(
    *,
    preset: Preset,
    rng: random.Random,
) -> Tuple[List[DeviceSpec], Dict[str, float]]:
    """Sample per-device static parameters from Table I ranges + Section VI.A.

    Returns (specs, energy_budgets_per_device).
    """
    if preset.model_family == "SVM":
        e_lo, e_hi = 10.0, 20.0          # paper Section VI.A
    else:
        e_lo, e_hi = 200.0, 400.0
    devices_per_edge = max(preset.total_devices // preset.total_edges, 1)
    specs: List[DeviceSpec] = []
    budgets: Dict[str, float] = {}
    for ei in range(preset.total_edges):
        for slot in range(devices_per_edge):
            did = f"device-{ei * devices_per_edge + slot}"
            specs.append(
                DeviceSpec(
                    device_id=did,
                    edge_id=f"edge-{ei}",
                    f_min_ghz=rng.uniform(0.1, 0.5),
                    f_max_ghz=rng.uniform(1.0, 5.0),
                    kappa=1e-28,
                    cycles_per_sample_g=preset.cycles_giga,
                    num_samples=preset.local_samples_per_device,
                    tx_power_w=rng.uniform(0.2, 0.4),
                    distance_m=rng.uniform(100.0, 200.0),
                    model_size_mb=preset.model_size_mb,
                )
            )
            budgets[did] = rng.uniform(e_lo, e_hi)
    return specs, budgets


def _build_cloud_context(
    *,
    preset: Preset,
    device_loaders: Dict[str, torch.utils.data.DataLoader],
    rng: random.Random,
) -> Tuple[CloudContext, Dict[str, float]]:
    specs, budgets = _sample_device_specs(preset=preset, rng=rng)

    by_edge: Dict[str, List[DeviceSpec]] = {}
    for s in specs:
        by_edge.setdefault(s.edge_id, []).append(s)

    edges: List[EdgeContext] = []
    for ei in range(preset.total_edges):
        edge_id = f"edge-{ei}"
        edge_spec = EdgeSpec(
            edge_id=edge_id,
            total_bandwidth_mhz=60.0,                 # Table I: B_i = 60 MHz
            backhaul_rate_mbps=preset.uplink_rate_mbps,
        )
        device_ctxs = [
            DeviceContext(spec=s, data_loader=device_loaders[s.device_id])
            for s in by_edge[edge_id]
        ]
        edges.append(EdgeContext(spec=edge_spec, devices=device_ctxs))
    return CloudContext(edges=edges), budgets


# ---------------------------------------------------------------------------
# Single-run entry
# ---------------------------------------------------------------------------


def run_experiment(
    *,
    preset: Preset,
    mode: str,
    distribution: str = "",
    batch_size: int = 32,
    sample_cap: int | None = None,        # None ⇒ use preset.local_samples_per_device
    max_intervals: int | None = None,
    test_max_batches: int | None = None,  # None ⇒ full test set
    dataset_root: str = "/workspace/.cache/torchvision",
    device: str = "cuda",
    seed: int = 7,
    output_path: Path | None = None,
    parallel: bool = True,                # vmap-based engine for AHFLP/O&R/F&O/F&R
) -> Dict[str, Any]:
    if mode not in SUPPORTED_MODES:
        raise ValueError(f"mode {mode!r} not in {SUPPORTED_MODES}")

    if distribution and distribution != preset.data_distribution:
        preset = replace(preset, data_distribution=distribution)
    if sample_cap is not None and sample_cap != preset.local_samples_per_device:
        preset = replace(preset, local_samples_per_device=sample_cap)

    rng = random.Random(seed)
    torch.manual_seed(seed)

    # Data
    dataset_name = dataset_name_for_model(preset.model_family)
    bundle = load_dataset_bundle(dataset_name, Path(dataset_root))
    device_loaders = build_device_loaders(
        preset=preset, bundle=bundle, batch_size=batch_size, seed=seed,
        sample_cap=sample_cap,
    )
    test_loader = make_test_loader(bundle, batch_size=batch_size, max_batches=test_max_batches)

    # Topology
    cloud, budgets = _build_cloud_context(preset=preset, device_loaders=device_loaders, rng=rng)
    channel = ChannelSpec(noise_power_w=1e-10)

    # Engine
    lr = learning_rate_for_preset(preset.name)
    lr_decay = learning_rate_decay_for_preset(preset.name)
    model_factory = lambda: make_model(preset.architecture_name, device)
    loss_factory = lambda: make_loss(preset.model_family)

    # Parallel engine works for uniform-l1 modes on functional models.
    # CIFAR's SuClientSelectionCifar uses Dropout → fall back to sequential to keep
    # rng semantics paper-faithful. RAF uses heterogeneous l1 → also sequential.
    has_dropout = preset.model_family == "CNN-CIFAR"
    use_parallel = parallel and mode in {"AHFLP", "O&R", "F&O", "F&R"} and not has_dropout

    if mode == "RAF":
        engine = HFLEngineRAF(
            model_family=preset.model_family,
            cloud=cloud, channel=channel, model_factory=model_factory,
            device=device, loss_fn_factory=loss_factory,
            learning_rate=lr, learning_rate_decay=lr_decay,
            initial_time_budget_s=preset.t_max_s,
            initial_energy_budget_j=budgets,
            test_loader=test_loader, rng=rng,
        )
    elif use_parallel:
        engine = HFLEngineParallel(
            mode=mode, model_family=preset.model_family,
            cloud=cloud, channel=channel,
            model_factory=model_factory, device=device,
            learning_rate=lr, learning_rate_decay=lr_decay,
            initial_time_budget_s=preset.t_max_s,
            initial_energy_budget_j=budgets,
            test_loader=test_loader,
            phi=preset.phi, gamma=2.0,
            l1_max=10, l2_max=10,
            fixed_l1=10, fixed_l2=10,
            lambda_time=preset.lambda_time,
            rng=rng,
            batch_size=batch_size,
        )
    else:
        engine = HFLEngine(
            mode=mode, model_family=preset.model_family,
            cloud=cloud, channel=channel,
            model_factory=model_factory, device=device,
            loss_fn_factory=loss_factory,
            learning_rate=lr, learning_rate_decay=lr_decay,
            initial_time_budget_s=preset.t_max_s,
            initial_energy_budget_j=budgets,
            test_loader=test_loader,
            phi=preset.phi, gamma=2.0,
            l1_max=10, l2_max=10,
            fixed_l1=10, fixed_l2=10,
            lambda_time=preset.lambda_time,
            rng=rng,
        )

    records = engine.run(max_intervals=max_intervals)

    if output_path is not None:
        write_records(output_path, records)

    return {
        "preset_name": preset.name,
        "mode": mode,
        "distribution": preset.data_distribution,
        "device": device,
        "seed": seed,
        "intervals_completed": len(records),
        "summary": _summarize_records(records),
        "output_path": str(output_path) if output_path else None,
    }


def _summarize_records(records: List[IntervalRecord]) -> Dict[str, Any]:
    if not records:
        return {"intervals": 0}
    last = records[-1]
    return {
        "intervals": len(records),
        "final_test_loss": last.test_loss,
        "final_test_accuracy": last.test_accuracy,
        "final_l1": last.l1,
        "final_l2": last.l2,
        "final_learning_rate": last.learning_rate,
        "total_time_consumed_s": float(sum(r.interval_time_s for r in records)),
        "total_energy_consumed_j": float(sum(r.interval_energy_total_j for r in records)),
    }
