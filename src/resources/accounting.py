from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ResourceSnapshot:
    compute_time_s: float
    communication_time_s: float
    total_time_s: float
    energy_j: float


def estimate_local_resource_use(
    *,
    cycles_giga: float,
    cpu_frequency_ghz: float,
    model_size_mb: float,
    uplink_rate_mbps: float,
    tx_power_w: float,
) -> ResourceSnapshot:
    compute_time_s = cycles_giga / max(cpu_frequency_ghz, 1e-9)
    communication_time_s = (model_size_mb * 8.0) / max(uplink_rate_mbps, 1e-9)
    total_time_s = compute_time_s + communication_time_s
    energy_j = (tx_power_w * communication_time_s) + (tx_power_w * 0.25 * compute_time_s)
    return ResourceSnapshot(
        compute_time_s=compute_time_s,
        communication_time_s=communication_time_s,
        total_time_s=total_time_s,
        energy_j=energy_j,
    )
