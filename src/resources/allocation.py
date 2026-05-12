"""
Per-edge convex resource-allocation problem (P1-RA) for AHFLP.

Implements Section V.A of the paper:

  Eq.(24) P1-RA objective:  min  λ_i^T·T_i + Σ_j λ_{i,j}^E · E_{i,j}
  Eq.(25) constraints:      C5: f_min ≤ f_{i,j} ≤ f_max
                            C6: 0 ≤ b_{i,j} ≤ B_i
                            C7: Σ_j b_{i,j} = B_i
  Eq.(26) edge time:        T_i = T_i^comm + l2 · max_j ( l1·T_{i,j}^comp + T_{i,j}^comm )
  Eq.(27)-(31) the convex decomposition Theorem 3 relies on
  + per-interval feasibility from P1: T ≤ T^r,  E_{i,j} ≤ E_{i,j}^r

Energy-weight rule from Section V.A text:

  λ_i^T + Σ_j λ_{i,j}^E = 1
  λ_{i,j}^E / λ_{i,j'}^E = E_{i,j'}^r / E_{i,j}^r

i.e. devices with less remaining energy carry larger weight.

For the random-allocation baselines (O&R, F&R, RAF — Section VI.B footnote 2),
``random_allocation`` provides the paper's specified distribution:
``f_{i,j}`` uniform in its feasible range, ``b_{i,j} = B_i / N_i`` (uniform).
"""
from __future__ import annotations

import math
import random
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


@dataclass
class P1RAResult:
    """Output of one P1-RA solve at the start of a cloud interval."""

    edge_id: str
    allocations: List[ResourceAllocation]
    edge_time_s: float                       # T_i achieved
    device_energies_j: Dict[str, float]      # E_{i,j} achieved
    objective_value: float
    solver_status: str


def compute_energy_weights(
    *,
    lambda_time: float,
    remaining_energy_j: Dict[str, float],
) -> Dict[str, float]:
    """λ_{i,j}^E from Section V.A text.

      λ_i^T + Σ_j λ_{i,j}^E = 1
      λ_{i,j}^E ∝ 1 / E_{i,j}^r       (smaller remaining energy → larger weight)

    Returns the per-device dict.
    """
    if not 0.0 <= lambda_time <= 1.0:
        raise ValueError(f"lambda_time must lie in [0, 1], got {lambda_time}")
    energy_share = 1.0 - lambda_time
    inv = {dev: 1.0 / max(rem, 1e-9) for dev, rem in remaining_energy_j.items()}
    total = sum(inv.values())
    return {dev: energy_share * (inv_v / total) for dev, inv_v in inv.items()}


def solve_p1_ra(
    *,
    edge: EdgeSpec,
    devices: List[DeviceSpec],
    channel: ChannelSpec,
    remaining_time_s: float,
    remaining_energy_j: Dict[str, float],
    lambda_time: float,
    l1: int,
    l2: int,
    solver: str = "CLARABEL",
) -> P1RAResult:
    """Solve [Eq.24-31] for one EPS.

    Raises ``RuntimeError`` if the solver reports infeasibility — Algorithm 1
    lines 6-12 say the learning process must end in that case (the engine will
    catch and stop).
    """
    import cvxpy as cp  # heavy import; only needed for this convex solve

    n = len(devices)
    if n == 0:
        raise ValueError(f"edge {edge.edge_id} has no devices")
    if remaining_time_s <= 0.0:
        raise RuntimeError(
            f"edge {edge.edge_id}: remaining_time={remaining_time_s} ≤ 0; "
            f"P1-RA infeasible per Algorithm 1 lines 6-12"
        )
    for dev in devices:
        if remaining_energy_j.get(dev.device_id, 0.0) <= 0.0:
            raise RuntimeError(
                f"device {dev.device_id}: remaining_energy ≤ 0; "
                f"P1-RA infeasible per Algorithm 1 lines 6-12"
            )

    # Optimisation variables
    f = cp.Variable(n, pos=True)   # f_{i,j} in GHz
    b = cp.Variable(n, pos=True)   # b_{i,j} in MHz

    # log2(1 + p·h/N0) is constant per device given physical specs (Eq.7).
    log_factors = []
    for d in devices:
        h = channel_gain(d.distance_m)
        snr = d.tx_power_w * h / channel.noise_power_w
        log_factors.append(math.log2(1.0 + snr))

    # Per-device convex expressions in cvxpy
    z_bits = [d.model_size_mb * BITS_PER_MB for d in devices]
    # T_comp = c·D / f                                  [Eq.5]   convex via inv_pos
    t_comp = [d.cycles_per_sample_g * d.num_samples * cp.inv_pos(f[i]) for i, d in enumerate(devices)]
    # T_comm = z / (b·MEGA · log2(1+SNR))               [Eq.7-8] convex via inv_pos
    t_comm = [z_bits[i] / (MEGA * log_factors[i]) * cp.inv_pos(b[i]) for i in range(n)]
    # E_comp = κ·c·D·f²·1e27                            [Eq.6]   convex via square
    e_comp = [
        d.kappa * d.cycles_per_sample_g * d.num_samples * (GIGA ** 3) * cp.square(f[i])
        for i, d in enumerate(devices)
    ]
    # E_comm = p · T_comm                               [Eq.9]
    e_comm = [devices[i].tx_power_w * t_comm[i] for i in range(n)]
    # Per-cloud-interval energy E_{i,j}                 [Eq.23]
    e_interval = [l2 * (e_comm[i] + l1 * e_comp[i]) for i in range(n)]
    # Per-device round time inside max_j                [inner of Eq.22]
    per_device_round = [l1 * t_comp[i] + t_comm[i] for i in range(n)]
    edge_round_max = cp.maximum(*per_device_round)
    t_backhaul = backhaul_time_s(edge, devices[0].model_size_mb)
    edge_time = t_backhaul + l2 * edge_round_max         # T_i             [Eq.26]

    constraints: List = []
    for i, d in enumerate(devices):
        constraints.append(f[i] >= d.f_min_ghz)              # C5 lower
        constraints.append(f[i] <= d.f_max_ghz)              # C5 upper
        constraints.append(b[i] >= 0.0)                      # C6 lower
        constraints.append(e_interval[i] <= remaining_energy_j[d.device_id])  # P1's C2
    constraints.append(cp.sum(b) == edge.total_bandwidth_mhz)  # C7
    constraints.append(edge_time <= remaining_time_s)          # P1's C1

    # Objective: λ_i^T·T_i + Σ_j λ_{i,j}^E · E_{i,j}        [Eq.24]
    energy_weights = compute_energy_weights(
        lambda_time=lambda_time,
        remaining_energy_j={d.device_id: remaining_energy_j[d.device_id] for d in devices},
    )
    weighted_energy = sum(energy_weights[d.device_id] * e_interval[i] for i, d in enumerate(devices))
    objective = cp.Minimize(lambda_time * edge_time + weighted_energy)

    problem = cp.Problem(objective, constraints)
    try:
        problem.solve(solver=solver, verbose=False)
    except cp.SolverError as exc:
        raise RuntimeError(f"P1-RA solver error on edge {edge.edge_id}: {exc}") from exc

    if problem.status not in {"optimal", "optimal_inaccurate"}:
        raise RuntimeError(
            f"P1-RA infeasible on edge {edge.edge_id}: status={problem.status}; "
            f"per Algorithm 1 lines 6-12 the learning process should stop"
        )

    f_opt = f.value
    b_opt = b.value
    allocations = [
        ResourceAllocation(
            device_id=d.device_id,
            cpu_freq_ghz=float(f_opt[i]),
            bandwidth_mhz=float(b_opt[i]),
        )
        for i, d in enumerate(devices)
    ]
    energies = {d.device_id: float(e_interval[i].value) for i, d in enumerate(devices)}

    return P1RAResult(
        edge_id=edge.edge_id,
        allocations=allocations,
        edge_time_s=float(edge_time.value),
        device_energies_j=energies,
        objective_value=float(problem.value),
        solver_status=problem.status,
    )


def random_allocation(
    *,
    edge: EdgeSpec,
    devices: List[DeviceSpec],
    rng: random.Random | None = None,
) -> List[ResourceAllocation]:
    """Random-resource baseline used by O&R, F&R, RAF (Section VI.B footnote 2).

    "The CPU frequency of each device is randomly selected from its feasible
    range, and the wireless bandwidth is evenly distributed to each device."
    """
    if not devices:
        return []
    rng = rng or random.Random()
    even_b = edge.total_bandwidth_mhz / len(devices)
    return [
        ResourceAllocation(
            device_id=d.device_id,
            cpu_freq_ghz=rng.uniform(d.f_min_ghz, d.f_max_ghz),
            bandwidth_mhz=even_b,
        )
        for d in devices
    ]
