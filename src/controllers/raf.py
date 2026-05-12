"""
RAF baseline (Yang et al. [14]) — Appendix F of Su et al. 2025.

RAF is *weak synchronisation*: each device chooses its own number of local
training epochs ``l1_{i,j}`` that fits within the per-edge straggler's single-
round budget, and each EPS chooses its own cloud-aggregation period ``l2_i``
that fits within the per-cloud straggler's edge-round budget. Resources
(``f_{i,j}``, ``b_{i,j}``) are *randomly allocated* exactly as in O&R / F&R
(Section VI.B footnote 2).

Appendix F procedure (verbatim mapping):

  Step 1:  T^{l1}_i = max_j ( T^comp_{i,j} + T^comm_{i,j} )         per-edge straggler time
           E^{l1}_i = max_j ( E^comp_{i,j} + E^comm_{i,j} )         per-edge straggler energy

  Step 2:  l1T(i,j) = ⌊ ( T^{l1}_i − T^comm_{i,j} ) / T^comp_{i,j} ⌋
           l1E(i,j) = ⌊ ( E^{l1}_i − E^comm_{i,j} ) / E^comp_{i,j} ⌋

  Step 3:  l1_{i,j} = min{ l1T(i,j), l1E(i,j) }

  Step 4:  Apply the same time/energy ratio idea at the EPS level to get l2_i.
           In the absence of an explicit EPS-energy term (paper ignores it,
           Eq.10 footnote), we adopt the natural reading:

             T^{round}_i = max_j ( l1_{i,j}·T^comp_{i,j} + T^comm_{i,j} )
             E^{round}_i = max_j ( l1_{i,j}·E^comp_{i,j} + E^comm_{i,j} )
             T^{l2}      = max_i ( T^{round}_i + T_i^comm )
             E^{l2}      = max_i ( E^{round}_i )
             l2T(i) = ⌊ (T^{l2} − T_i^comm) / T^{round}_i ⌋
             l2E(i) = ⌊  E^{l2}            / E^{round}_i ⌋
             l2_i   = min{ l2T(i), l2E(i) }

           This mirrors Step 2-3 exactly, at the next level of the hierarchy.

The schedule is computed once at training start from the (random) initial
allocation and held fixed for the whole run — RAF is not adaptive.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, List

from src.resources.model import (
    BITS_PER_MB,
    GIGA,
    MEGA,
    ChannelSpec,
    DeviceSpec,
    EdgeSpec,
    ResourceAllocation,
    backhaul_time_s,
    channel_gain,
)


@dataclass(frozen=True)
class RAFSchedule:
    """Per-device l1 and per-edge l2 from Appendix F, plus diagnostic times."""

    l1_per_device: Dict[str, int]
    l2_per_edge: Dict[str, int]
    edge_straggler_time_s: Dict[str, float]    # T^{l1}_i (Step 1)
    edge_straggler_energy_j: Dict[str, float]  # E^{l1}_i (Step 1)
    edge_round_time_s: Dict[str, float]        # T^{round}_i with per-device l1 (Step 4)
    cloud_round_time_s: float                  # T^{l2}            (Step 4)


def compute_raf_schedule(
    *,
    devices: List[DeviceSpec],
    allocations: Dict[str, ResourceAllocation],
    edges: Dict[str, EdgeSpec],
    channel: ChannelSpec,
) -> RAFSchedule:
    if not devices:
        raise ValueError("RAF requires at least one device")

    # Per-device per-epoch / per-upload primitives, computed under random allocations.
    t_comp: Dict[str, float] = {}
    t_comm: Dict[str, float] = {}
    e_comp: Dict[str, float] = {}
    e_comm: Dict[str, float] = {}
    for d in devices:
        if d.device_id not in allocations:
            raise KeyError(f"missing allocation for device {d.device_id}")
        a = allocations[d.device_id]
        h = channel_gain(d.distance_m)
        snr = d.tx_power_w * h / channel.noise_power_w
        log_factor = math.log2(1.0 + snr)
        t_comp[d.device_id] = d.cycles_per_sample_g * d.num_samples / a.cpu_freq_ghz
        t_comm[d.device_id] = (d.model_size_mb * BITS_PER_MB) / (a.bandwidth_mhz * MEGA * log_factor)
        e_comp[d.device_id] = (
            d.kappa * d.cycles_per_sample_g * d.num_samples * (a.cpu_freq_ghz ** 2) * (GIGA ** 3)
        )
        e_comm[d.device_id] = d.tx_power_w * t_comm[d.device_id]

    by_edge: Dict[str, List[DeviceSpec]] = {}
    for d in devices:
        by_edge.setdefault(d.edge_id, []).append(d)

    # Step 1: T^{l1}_i and E^{l1}_i — per-edge straggler
    T_l1: Dict[str, float] = {}
    E_l1: Dict[str, float] = {}
    for edge_id, edge_devs in by_edge.items():
        T_l1[edge_id] = max(t_comp[d.device_id] + t_comm[d.device_id] for d in edge_devs)
        E_l1[edge_id] = max(e_comp[d.device_id] + e_comm[d.device_id] for d in edge_devs)

    # Steps 2-3: per-device l1_{i,j} = min{ l1T(i,j), l1E(i,j) }
    l1_per_device: Dict[str, int] = {}
    for d in devices:
        budget_T = T_l1[d.edge_id] - t_comm[d.device_id]
        budget_E = E_l1[d.edge_id] - e_comm[d.device_id]
        l1T = int(math.floor(budget_T / t_comp[d.device_id])) if t_comp[d.device_id] > 0 else 1
        l1E = int(math.floor(budget_E / e_comp[d.device_id])) if e_comp[d.device_id] > 0 else 1
        l1_per_device[d.device_id] = max(1, min(l1T, l1E))

    # Step 4 inputs: actual edge-round time and energy with per-device l1
    T_round: Dict[str, float] = {}
    E_round: Dict[str, float] = {}
    for edge_id, edge_devs in by_edge.items():
        T_round[edge_id] = max(
            l1_per_device[d.device_id] * t_comp[d.device_id] + t_comm[d.device_id]
            for d in edge_devs
        )
        E_round[edge_id] = max(
            l1_per_device[d.device_id] * e_comp[d.device_id] + e_comm[d.device_id]
            for d in edge_devs
        )

    # Step 4 strrucure mirrors Steps 1-3 at the EPS level.
    T_l2 = max(
        T_round[eid] + backhaul_time_s(edges[eid], by_edge[eid][0].model_size_mb)
        for eid in by_edge
    )
    E_l2 = max(E_round.values())

    l2_per_edge: Dict[str, int] = {}
    for edge_id in by_edge:
        T_backhaul = backhaul_time_s(edges[edge_id], by_edge[edge_id][0].model_size_mb)
        budget_T = T_l2 - T_backhaul
        l2T = int(math.floor(budget_T / T_round[edge_id])) if T_round[edge_id] > 0 else 1
        l2E = int(math.floor(E_l2 / E_round[edge_id])) if E_round[edge_id] > 0 else 1
        l2_per_edge[edge_id] = max(1, min(l2T, l2E))

    return RAFSchedule(
        l1_per_device=l1_per_device,
        l2_per_edge=l2_per_edge,
        edge_straggler_time_s=T_l1,
        edge_straggler_energy_j=E_l1,
        edge_round_time_s=T_round,
        cloud_round_time_s=T_l2,
    )
