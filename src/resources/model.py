"""
Paper-faithful system model for AHFLP (Su et al. 2025, Section III + Eq.22-23).

Every formula here maps 1:1 to a numbered equation in the paper:

  Eq.(5)  T_comp     = c · D / f
  Eq.(6)  E_comp     = κ · c · D · f²
  Eq.(7)  r_uplink   = b · log2(1 + p·h / N0)
  Eq.(8)  T_comm     = z / r
  Eq.(9)  E_comm     = p · T_comm
  Eq.(10) T_backhaul = z / r_i
  Eq.(22) T_interval = max_i [ T_i^comm + l2 · max_j (l1·T_{i,j}^comp + T_{i,j}^comm) ]
  Eq.(23) E_interval = l2 · ( E_{i,j}^comm + l1 · E_{i,j}^comp )

Plus the path-loss approximation noted in Section VI.A:
  h_{i,j} ≈ d_{i,j}^{-4}

Paper units are kept verbatim at the call boundary (GHz, Gcycle, MHz, MB, m, W, J).
The formulas do unit conversion internally so the call site can stay in paper units.

Pure float evaluation only — this module deliberately avoids any cvxpy / torch
dependency so it can be reused by:
  * resources/allocation.py    (P1-RA, replaces float terms with cvxpy ones inline)
  * controllers/raf.py         (Appendix F, pure float)
  * controllers/adaptive.py    (Appendix E search-bound formulas, pure float)
  * hfl/engine.py              (per-interval time/energy bookkeeping)
"""
from __future__ import annotations

import math
from dataclasses import dataclass


# Unit conversions kept explicit so equations read like the paper.
GIGA = 1.0e9          # GHz → Hz, Gcycle → cycle
MEGA = 1.0e6          # MHz → Hz, Mbps → bps
BITS_PER_MB = 8.0e6   # 1 MB = 8 × 10^6 bits


# ---------------------------------------------------------------------------
# Static specs (paper units throughout)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class DeviceSpec:
    """Static physical parameters of one device, in paper units (Section III + Table I)."""

    device_id: str
    edge_id: str
    # Computation
    f_min_ghz: float            # f_{i,j}^{min}
    f_max_ghz: float            # f_{i,j}^{max}
    kappa: float                # κ_{i,j}      — paper default 1e-28
    cycles_per_sample_g: float  # c            — Gcycle/sample
    num_samples: int            # D_{i,j}
    # Communication
    tx_power_w: float           # p_{i,j}
    distance_m: float           # d_{i,j}
    model_size_mb: float        # z            — paper assumes uniform across devices


@dataclass(frozen=True)
class EdgeSpec:
    """Static parameters of one edge parameter server (Table I + Section III.C)."""

    edge_id: str
    total_bandwidth_mhz: float  # B_i
    backhaul_rate_mbps: float   # r_i — wired EPS↔CPS rate (paper [0.5, 1] Mbps)


@dataclass(frozen=True)
class ChannelSpec:
    """Wireless channel constants (Table I)."""

    noise_power_w: float = 1.0e-10   # N_0


@dataclass(frozen=True)
class ResourceAllocation:
    """Per-interval resource decision for one device. Output of P1-RA."""

    device_id: str
    cpu_freq_ghz: float          # f_{i,j}  ∈ [f_min, f_max]
    bandwidth_mhz: float         # b_{i,j}  with Σ_j b_{i,j} = B_i


# ---------------------------------------------------------------------------
# Channel and per-epoch / per-upload primitives (Eq. 5–10)
# ---------------------------------------------------------------------------


def channel_gain(distance_m: float) -> float:
    """h_{i,j} ≈ d_{i,j}^{-4}  [Section VI.A path-loss approximation]"""
    if distance_m <= 0.0:
        raise ValueError("distance_m must be positive")
    return distance_m ** (-4)


def comp_time_s(spec: DeviceSpec, cpu_freq_ghz: float) -> float:
    """[Eq.5]  T_{i,j}^comp = c · D / f_{i,j}

    Numerically clean in paper units: (Gcycle/sample · samples) / GHz = seconds,
    because the 10^9 factors in Gcycle and GHz cancel.
    """
    if cpu_freq_ghz <= 0.0:
        raise ValueError("cpu_freq_ghz must be positive")
    return spec.cycles_per_sample_g * spec.num_samples / cpu_freq_ghz


def comp_energy_j(spec: DeviceSpec, cpu_freq_ghz: float) -> float:
    """[Eq.6]  E_{i,j}^comp = κ · c · D · f²

    Paper writes the formula in raw cycles/Hz; expressing c in Gcycle and f in GHz
    introduces a 10^27 factor that we apply explicitly.
    """
    return (
        spec.kappa
        * spec.cycles_per_sample_g
        * spec.num_samples
        * (cpu_freq_ghz ** 2)
        * (GIGA * GIGA * GIGA)  # 10^27, from c[Gcycle→cycle]·f²[GHz²→Hz²]
    )


def uplink_rate_bps(
    spec: DeviceSpec,
    bandwidth_mhz: float,
    channel: ChannelSpec,
) -> float:
    """[Eq.7]  r_{i,j} = b · log2(1 + p·h / N_0)   — returns bps."""
    if bandwidth_mhz <= 0.0:
        raise ValueError("bandwidth_mhz must be positive")
    h = channel_gain(spec.distance_m)
    snr = spec.tx_power_w * h / channel.noise_power_w
    b_hz = bandwidth_mhz * MEGA
    return b_hz * math.log2(1.0 + snr)


def comm_time_uplink_s(
    spec: DeviceSpec,
    bandwidth_mhz: float,
    channel: ChannelSpec,
) -> float:
    """[Eq.8]  T_{i,j}^comm = z / r_{i,j}"""
    rate_bps = uplink_rate_bps(spec, bandwidth_mhz, channel)
    return (spec.model_size_mb * BITS_PER_MB) / rate_bps


def comm_energy_uplink_j(
    spec: DeviceSpec,
    bandwidth_mhz: float,
    channel: ChannelSpec,
) -> float:
    """[Eq.9]  E_{i,j}^comm = p_{i,j} · T_{i,j}^comm"""
    return spec.tx_power_w * comm_time_uplink_s(spec, bandwidth_mhz, channel)


def backhaul_time_s(edge: EdgeSpec, model_size_mb: float) -> float:
    """[Eq.10] T_i^comm = z / r_i  (wired EPS↔CPS; EPS energy ignored per paper)."""
    if edge.backhaul_rate_mbps <= 0.0:
        raise ValueError("backhaul_rate_mbps must be positive")
    return (model_size_mb * BITS_PER_MB) / (edge.backhaul_rate_mbps * MEGA)


# ---------------------------------------------------------------------------
# Per-interval aggregates (Eq. 22, 23)
# ---------------------------------------------------------------------------


def device_interval_energy_j(
    spec: DeviceSpec,
    allocation: ResourceAllocation,
    channel: ChannelSpec,
    *,
    l1: int,
    l2: int,
) -> float:
    """[Eq.23]  E_{i,j} = l2 · ( E_{i,j}^comm + l1 · E_{i,j}^comp )"""
    e_comp = comp_energy_j(spec, allocation.cpu_freq_ghz)
    e_comm = comm_energy_uplink_j(spec, allocation.bandwidth_mhz, channel)
    return l2 * (e_comm + l1 * e_comp)


def edge_interval_time_s(
    edge: EdgeSpec,
    devices: list[tuple[DeviceSpec, ResourceAllocation]],
    channel: ChannelSpec,
    *,
    l1: int,
    l2: int,
) -> float:
    """Inner term of [Eq.22] for one EPS:

        T_i = T_i^comm + l2 · max_j ( l1 · T_{i,j}^comp + T_{i,j}^comm )
    """
    if not devices:
        raise ValueError(f"edge {edge.edge_id} has no devices")
    per_device_round = []
    for spec, alloc in devices:
        t_comp = comp_time_s(spec, alloc.cpu_freq_ghz)
        t_comm = comm_time_uplink_s(spec, alloc.bandwidth_mhz, channel)
        per_device_round.append(l1 * t_comp + t_comm)
    # Paper assumes uniform z; use the first device's z for the backhaul term.
    return backhaul_time_s(edge, devices[0][0].model_size_mb) + l2 * max(per_device_round)


def cloud_interval_time_s(
    edges: list[tuple[EdgeSpec, list[tuple[DeviceSpec, ResourceAllocation]]]],
    channel: ChannelSpec,
    *,
    l1: int,
    l2: int,
) -> float:
    """[Eq.22]  T = max_i [ T_i^comm + l2 · max_j ( l1·T_{i,j}^comp + T_{i,j}^comm ) ]"""
    if not edges:
        raise ValueError("no edges supplied")
    return max(
        edge_interval_time_s(edge, devices, channel, l1=l1, l2=l2)
        for edge, devices in edges
    )
