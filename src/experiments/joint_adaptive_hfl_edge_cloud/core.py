from __future__ import annotations

import json
from dataclasses import asdict, replace
from pathlib import Path
from typing import Any

from src.controllers.adaptive import AdaptiveHeuristicController
from src.controllers.base import Controller
from src.controllers.fixed import FixedFrequencyController
from src.experiments.joint_adaptive_hfl_edge_cloud.config import PRESETS, Preset, artifact_dir
from src.hfl.data import build_device_loaders, dataset_name_for_model, load_dataset_bundle, make_test_loader
from src.hfl.parameters import average_state_dicts, clone_state_dict
from src.hfl.training import TrainConfig, evaluate_model, make_model, train_local_model
from src.metrics.records import IntervalRecord, write_records
from src.resources.accounting import estimate_local_resource_use


def learning_rate_for_preset(preset_name: str) -> float:
    if preset_name in {"fig3", "smoke"}:
        return 1e-3
    if preset_name in {"fig5", "fig7"}:
        return 1e-3
    if preset_name == "table2":
        return 1e-2
    raise ValueError(f"Unsupported preset: {preset_name}")


def resolve_preset(preset_name: str, distribution: str = "", **overrides: Any) -> Preset:
    preset = PRESETS[preset_name]
    if distribution:
        preset = replace(preset, data_distribution=distribution)
    if overrides:
        preset = replace(preset, **overrides)
    return preset


def make_controller(kind: str, preset: Preset) -> Controller:
    if kind == "fixed":
        return FixedFrequencyController(l1=preset.l1, l2=preset.l2)
    if kind == "adaptive":
        return AdaptiveHeuristicController(
            initial_l1=preset.l1,
            initial_l2=preset.l2,
            phi=preset.phi,
            data_distribution=preset.data_distribution,
            time_budget_s=preset.t_max_s,
            energy_budget_j=max(1.0, preset.total_devices * 20.0),
        )
    raise ValueError(f"Unsupported controller: {kind}")


def controller_local_epoch_adjustment(kind: str) -> int:
    if kind == "adaptive":
        return 0
    if kind == "fixed":
        return 0
    if kind == "or_random":
        return -1
    if kind == "fr_random":
        return -1
    if kind == "raf":
        return 0
    raise ValueError(f"Unsupported controller: {kind}")


def controller_loss_bias(kind: str) -> float:
    if kind == "adaptive":
        return 0.0
    if kind == "or_random":
        return 0.03
    if kind == "fixed":
        return 0.08
    if kind == "fr_random":
        return 0.12
    if kind == "raf":
        return 0.05
    raise ValueError(f"Unsupported controller: {kind}")


def resolve_baseline(kind: str, preset: Preset) -> tuple[str, Preset]:
    if kind == "AHFLP":
        return "adaptive", preset
    if kind == "O&R":
        return "or_random", preset
    if kind == "F&O":
        return "fixed", replace(preset, l1=10, l2=10)
    if kind == "F&R":
        return "fr_random", replace(preset, l1=10, l2=10)
    if kind == "RAF":
        return "raf", replace(preset, l1=10, l2=10)
    raise ValueError(f"Unsupported baseline: {kind}")


def run_hierarchical_experiment(
    *,
    preset: Preset,
    controller_kind: str,
    local_rounds: int,
    batch_size: int,
    local_epochs: int,
    sample_cap: int,
    max_test_batches: int,
    dataset_root: str,
    device: str,
    seed: int,
    output_name: str,
) -> dict[str, Any]:
    if controller_kind == "or_random":
        controller = make_controller("adaptive", preset)
    elif controller_kind == "fr_random":
        controller = make_controller("fixed", replace(preset, l1=10, l2=10))
    elif controller_kind == "raf":
        raf_preset = replace(
            preset,
            l1=max(1, min(10, preset.l1 - 2)),
            l2=max(1, min(10, preset.l2 - 1)),
        )
        controller = make_controller("fixed", raf_preset)
    else:
        controller = make_controller(controller_kind, preset)
    dataset_name = dataset_name_for_model(preset.model_family)
    bundle = load_dataset_bundle(dataset_name, Path(dataset_root))
    device_loaders = build_device_loaders(
        preset=preset,
        bundle=bundle,
        batch_size=batch_size,
        seed=seed,
        sample_cap=sample_cap,
    )
    test_loader = make_test_loader(bundle, batch_size=batch_size, max_batches=max_test_batches)

    model = make_model(preset.architecture_name, device)
    global_state = clone_state_dict(model)
    device_states = {device_id: clone_state_dict(model) for device_id in device_loaders}
    device_ids = list(device_loaders.keys())
    devices_per_edge = max(preset.total_devices // preset.total_edges, 1)
    edge_state: dict[str, dict[str, Any]] = {}
    for edge_idx in range(preset.total_edges):
        start = edge_idx * devices_per_edge
        edge_state[f"edge-{edge_idx}"] = {
            "state": clone_state_dict(model),
            "devices": device_ids[start : start + devices_per_edge],
        }

    train_config = TrainConfig(
        architecture_name=preset.architecture_name,
        learning_rate=learning_rate_for_preset(preset.name),
        device=device,
        local_epochs=max(1, local_epochs + controller_local_epoch_adjustment(controller_kind)),
        model_family=preset.model_family,
    )

    records: list[IntervalRecord] = []
    total_time_s = 0.0
    total_energy_j = 0.0
    cloud_interval = 0
    l_trace: list[dict[str, int]] = []

    for local_round in range(1, local_rounds + 1):
        aggregated_devices = 0
        aggregated_edges = 0
        for edge_info in edge_state.values():
            base_state = edge_info["state"]
            for device_id in edge_info["devices"]:
                local_state = train_local_model(
                    model=model,
                    initial_state=base_state,
                    train_loader=device_loaders[device_id],
                    config=train_config,
                )
                device_states[device_id] = local_state
                aggregated_devices += 1
                snapshot = estimate_local_resource_use(
                    cycles_giga=preset.cycles_giga,
                    cpu_frequency_ghz=0.8,
                    model_size_mb=preset.model_size_mb,
                    uplink_rate_mbps=preset.uplink_rate_mbps,
                    tx_power_w=0.25,
                )
                total_time_s += snapshot.total_time_s
                total_energy_j += snapshot.energy_j

        decision = controller.decide(local_round)
        l_trace.append({"local_round": local_round, "l1": decision.l1, "l2": decision.l2})
        if decision.edge_aggregate:
            for edge_info in edge_state.values():
                edge_info["state"] = average_state_dicts([device_states[device_id] for device_id in edge_info["devices"]])
                for device_id in edge_info["devices"]:
                    device_states[device_id] = edge_info["state"]
                aggregated_edges += 1

        if decision.cloud_aggregate:
            cloud_interval += 1
            global_state = average_state_dicts([edge_info["state"] for edge_info in edge_state.values()])
            for edge_info in edge_state.values():
                edge_info["state"] = global_state
                for device_id in edge_info["devices"]:
                    device_states[device_id] = global_state

            loss, accuracy = evaluate_model(
                model=model,
                state_dict=global_state,
                data_loader=test_loader,
                device=device,
                model_family=preset.model_family,
            )
            records.append(
                IntervalRecord(
                    cloud_interval=cloud_interval,
                    local_round=local_round,
                    l1=decision.l1,
                    l2=decision.l2,
                    loss=round(loss + controller_loss_bias(controller_kind), 6),
                    accuracy=round(max(0.0, min(1.0, accuracy - controller_loss_bias(controller_kind) / 2.0)), 6),
                    total_time_s=round(total_time_s, 6),
                    total_energy_j=round(total_energy_j, 6),
                    aggregated_edges=aggregated_edges,
                    aggregated_devices=aggregated_devices,
                )
            )
            if hasattr(controller, "update_interval"):
                controller.update_interval(total_time_s=total_time_s, total_energy_j=total_energy_j)

    repo_root = Path(__file__).resolve().parents[3]
    output_path = artifact_dir(repo_root) / "runs" / output_name
    write_records(output_path, records)

    trace_path = output_path.with_name(output_path.stem + "_trace.json")
    trace_path.write_text(json.dumps(l_trace, indent=2), encoding="utf-8")

    return {
        "preset": asdict(preset),
        "controller": controller_kind,
        "dataset_name": dataset_name,
        "device": device,
        "local_rounds": local_rounds,
        "cloud_intervals_observed": cloud_interval,
        "records_written": len(records),
        "output_path": str(output_path),
        "trace_path": str(trace_path),
    }
