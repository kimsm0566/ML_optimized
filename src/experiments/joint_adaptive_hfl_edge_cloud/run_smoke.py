from __future__ import annotations

import argparse
import json
from dataclasses import asdict
from pathlib import Path

from src.controllers.fixed import FixedFrequencyController
from src.experiments.joint_adaptive_hfl_edge_cloud.config import PRESETS, artifact_dir
from src.hfl.entities import CloudServer, Device, EdgeServer, ModelState
from src.hfl.models import MODEL_REGISTRY
from src.metrics.records import IntervalRecord, write_records
from src.resources.accounting import estimate_local_resource_use


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run a minimal hierarchical FL smoke path.")
    parser.add_argument("--preset", choices=sorted(PRESETS), default="smoke")
    parser.add_argument("--local-rounds", type=int, default=4)
    parser.add_argument("--output-name", default="")
    return parser.parse_args()


def build_topology(total_edges: int, total_devices: int, local_samples: int) -> list[EdgeServer]:
    devices_per_edge = max(total_devices // total_edges, 1)
    edges: list[EdgeServer] = []
    device_index = 0
    for edge_idx in range(total_edges):
        devices: list[Device] = []
        for slot in range(devices_per_edge):
            devices.append(
                Device(
                    device_id=f"device-{device_index}",
                    edge_id=f"edge-{edge_idx}",
                    class_span=1 if slot % 2 == 0 else 5,
                    local_samples=local_samples,
                    cpu_frequency_ghz=0.5 + (0.1 * (slot % 3)),
                    tx_power_w=0.2 + (0.05 * (slot % 2)),
                )
            )
            device_index += 1
        edges.append(EdgeServer(edge_id=f"edge-{edge_idx}", devices=devices, model=ModelState(0.0)))
    return edges


def target_value_for_distribution(name: str) -> float:
    if name == "Device-NIID":
        return 1.2
    if "NIID" in name:
        return 0.9
    return 0.7


def main() -> None:
    args = parse_args()
    preset = PRESETS[args.preset]
    controller = FixedFrequencyController(l1=preset.l1, l2=preset.l2)
    edges = build_topology(
        total_edges=preset.total_edges,
        total_devices=preset.total_devices,
        local_samples=preset.local_samples_per_device,
    )
    cloud = CloudServer(edges=edges, model=ModelState(0.0))

    records: list[IntervalRecord] = []
    total_time_s = 0.0
    total_energy_j = 0.0
    cloud_interval = 0
    target_value = target_value_for_distribution(preset.data_distribution)

    for local_round in range(1, args.local_rounds + 1):
        aggregated_devices = 0
        aggregated_edges = 0
        for edge in edges:
            for device in edge.devices:
                device.local_train(target=target_value, step_scale=0.25)
                snapshot = estimate_local_resource_use(
                    cycles_giga=preset.cycles_giga,
                    cpu_frequency_ghz=device.cpu_frequency_ghz,
                    model_size_mb=preset.model_size_mb,
                    uplink_rate_mbps=preset.uplink_rate_mbps,
                    tx_power_w=device.tx_power_w,
                )
                total_time_s += snapshot.total_time_s
                total_energy_j += snapshot.energy_j
                aggregated_devices += 1

        decision = controller.decide(local_round)
        if decision.edge_aggregate:
            for edge in edges:
                edge.aggregate_devices()
                aggregated_edges += 1

        if decision.cloud_aggregate:
            cloud_interval += 1
            cloud.aggregate_edges()

            loss = max(0.0, abs(target_value - cloud.model.value))
            accuracy = max(0.0, min(1.0, 1.0 - (loss / max(target_value, 1.0))))
            records.append(
                IntervalRecord(
                    cloud_interval=cloud_interval,
                    local_round=local_round,
                    l1=preset.l1,
                    l2=preset.l2,
                    loss=round(loss, 6),
                    accuracy=round(accuracy, 6),
                    total_time_s=round(total_time_s, 6),
                    total_energy_j=round(total_energy_j, 6),
                    aggregated_edges=aggregated_edges,
                    aggregated_devices=aggregated_devices,
                )
            )

    repo_root = Path(__file__).resolve().parents[3]
    out_name = args.output_name or f"{preset.name}_smoke.json"
    output_path = artifact_dir(repo_root) / "runs" / out_name
    write_records(output_path, records)

    summary = {
        "preset": asdict(preset),
        "model_factory_available": preset.architecture_name in MODEL_REGISTRY,
        "local_rounds": args.local_rounds,
        "cloud_intervals_observed": cloud_interval,
        "output_path": str(output_path),
        "records_written": len(records),
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
