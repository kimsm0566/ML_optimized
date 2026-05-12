"""
CPS-side AHFLP controller (Su et al. 2025, Algorithm 1 + Appendix E).

Holds (l1, l2) and remaining T^r / E^r across cloud intervals, and at the end
of each interval picks the next (l1, l2) by minimising the P1 objective
(ε0 + ρG, Lemma 2 Eq.20-21) inside the Appendix E search range.

Search-range upper bounds (Appendix E):

  l1m = min( γ·l1, l1max, l1', l1'' )
  l2m = min( γ·l2, l2max, l2', l2'' )

with l1', l1'', l2', l2'' from the boundary forms Eq.(42)-(45) — see
``appendix_e_search_bounds`` below.

This file deliberately does not implement a per-local-round ``decide()`` /
``ScheduleDecision`` API. The new engine (Step 7) drives aggregation directly
from (l1, l2) via Algorithm 1's three-stage loop.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Dict, List, Tuple

from src.hfl.convergence import ConvergenceParameters, compute_p1_objective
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


# ---------------------------------------------------------------------------
# Appendix E search-range bounds, Eq.(42)-(45)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class SearchBounds:
    """Per-(l1, l2) search-range upper bound, broken down for diagnostics."""

    l1_max: int                  # final min(γl1, l1_max, l1', l1'')
    l2_max: int                  # final min(γl2, l2_max, l2', l2'')
    l1_time: int                 # ⌊l1' from Eq.42⌋
    l1_energy: int               # ⌊l1'' from Eq.43⌋
    l2_time: int                 # ⌊l2' from Eq.44⌋
    l2_energy: int               # ⌊l2'' from Eq.45⌋


def appendix_e_search_bounds(
    *,
    devices: List[DeviceSpec],
    allocations: Dict[str, ResourceAllocation],
    edges: Dict[str, EdgeSpec],
    channel: ChannelSpec,
    current_l1: int,
    current_l2: int,
    remaining_time_s: float,
    remaining_energy_j: Dict[str, float],
    gamma: float,
    l1_max_cap: int,
    l2_max_cap: int,
) -> SearchBounds:
    """Compute (l1m, l2m) per Appendix E.

    Per Appendix E text, l1, l2, F, B of the next interval are approximated
    with the current values (the CPS cannot know them in advance).
    """
    l1_time_bound = math.inf
    l1_energy_bound = math.inf
    l2_time_bound = math.inf
    l2_energy_bound = math.inf

    for d in devices:
        edge = edges[d.edge_id]
        alloc = allocations[d.device_id]
        h = channel_gain(d.distance_m)
        snr = d.tx_power_w * h / channel.noise_power_w
        log_factor = math.log2(1.0 + snr)

        T_backhaul = backhaul_time_s(edge, d.model_size_mb)                              # T_i^comm  [Eq.10]
        T_comp = d.cycles_per_sample_g * d.num_samples / alloc.cpu_freq_ghz              # T^comp    [Eq.5]
        T_comm = (d.model_size_mb * BITS_PER_MB) / (alloc.bandwidth_mhz * MEGA * log_factor)  # T^comm    [Eq.8]
        E_comp = (
            d.kappa
            * d.cycles_per_sample_g
            * d.num_samples
            * (alloc.cpu_freq_ghz ** 2)
            * (GIGA ** 3)
        )                                                                                # E^comp    [Eq.6]
        E_comm = d.tx_power_w * T_comm                                                   # E^comm    [Eq.9]
        E_r = remaining_energy_j[d.device_id]

        # Eq.42 — boundary T = T^r:  l1' = ((T^r − T_i^comm) − l2·T^comm) / (l2·T^comp)
        denom = current_l2 * T_comp
        if denom > 0.0:
            numer = (remaining_time_s - T_backhaul) - current_l2 * T_comm
            l1_time_bound = min(l1_time_bound, numer / denom)

        # Eq.43 — boundary E_{i,j} = E^r:  l1'' = (E^r − l2·E^comm) / (l2·E^comp)
        denom = current_l2 * E_comp
        if denom > 0.0:
            numer = E_r - current_l2 * E_comm
            l1_energy_bound = min(l1_energy_bound, numer / denom)

        # Eq.44 — boundary T = T^r:  l2' = (T^r − T_i^comm) / (l1·T^comp + T^comm)
        denom = current_l1 * T_comp + T_comm
        if denom > 0.0:
            numer = remaining_time_s - T_backhaul
            l2_time_bound = min(l2_time_bound, numer / denom)

        # Eq.45 — boundary E_{i,j} = E^r:  l2'' = E^r / (E^comm + l1·E^comp)
        denom = E_comm + current_l1 * E_comp
        if denom > 0.0:
            numer = E_r
            l2_energy_bound = min(l2_energy_bound, numer / denom)

    l1_time_int = max(1, int(math.floor(l1_time_bound)) if math.isfinite(l1_time_bound) else l1_max_cap)
    l1_energy_int = max(1, int(math.floor(l1_energy_bound)) if math.isfinite(l1_energy_bound) else l1_max_cap)
    l2_time_int = max(1, int(math.floor(l2_time_bound)) if math.isfinite(l2_time_bound) else l2_max_cap)
    l2_energy_int = max(1, int(math.floor(l2_energy_bound)) if math.isfinite(l2_energy_bound) else l2_max_cap)

    l1m = max(1, min(int(math.floor(gamma * current_l1)), l1_max_cap, l1_time_int, l1_energy_int))
    l2m = max(1, min(int(math.floor(gamma * current_l2)), l2_max_cap, l2_time_int, l2_energy_int))

    return SearchBounds(
        l1_max=l1m,
        l2_max=l2m,
        l1_time=l1_time_int,
        l1_energy=l1_energy_int,
        l2_time=l2_time_int,
        l2_energy=l2_energy_int,
    )


# ---------------------------------------------------------------------------
# AHFLP controller
# ---------------------------------------------------------------------------


@dataclass
class AHFLPController:
    """Algorithm 1 + Appendix E controller. Owns mutable interval state."""

    # Required, no defaults
    phi: float                                  # control parameter for ε0+ρG
    initial_time_budget_s: float                # T^max
    initial_energy_budget_j: Dict[str, float]   # E^max_{i,j} per device

    # Tunable (paper does not fix γ; common heuristic value)
    gamma: float = 2.0
    l1_max: int = 10                            # paper Table I
    l2_max: int = 10                            # paper Table I

    # Mutable interval state
    l1: int = 1                                 # initialized to 1, Algorithm 1 line 5
    l2: int = 1
    cloud_interval: int = 0
    remaining_time_s: float = field(init=False)
    remaining_energy_j: Dict[str, float] = field(init=False)

    def __post_init__(self) -> None:
        self.remaining_time_s = self.initial_time_budget_s
        self.remaining_energy_j = dict(self.initial_energy_budget_j)

    # -- Resource bookkeeping -----------------------------------------------

    def consume_interval_resources(
        self,
        *,
        cloud_interval_time_s: float,
        device_energies_j: Dict[str, float],
    ) -> None:
        """After an interval finishes, subtract its actual T and E_{i,j}.

        ``cloud_interval_time_s`` is T = max_i T_i (Eq.22), already aggregated
        across edges by the engine.
        """
        self.remaining_time_s -= cloud_interval_time_s
        for dev_id, energy in device_energies_j.items():
            if dev_id not in self.remaining_energy_j:
                raise KeyError(f"unknown device {dev_id} in energy update")
            self.remaining_energy_j[dev_id] -= energy
        self.cloud_interval += 1

    # -- Stop condition (Algorithm 1 lines 6-12) -----------------------------

    def is_exhausted(self) -> bool:
        """True iff time or any device energy budget is non-positive."""
        if self.remaining_time_s <= 0.0:
            return True
        return any(e <= 0.0 for e in self.remaining_energy_j.values())

    # -- (l1, l2) selection (Algorithm 1 line 44) ----------------------------

    def select_next_schedule(
        self,
        *,
        params: ConvergenceParameters,
        device_specs: List[DeviceSpec],
        edges: Dict[str, EdgeSpec],
        latest_allocations: Dict[str, ResourceAllocation],
        channel: ChannelSpec,
    ) -> Tuple[int, int, SearchBounds]:
        """Pick the next (l1, l2) by minimising P1 objective inside Appendix E bounds."""
        bounds = appendix_e_search_bounds(
            devices=device_specs,
            allocations=latest_allocations,
            edges=edges,
            channel=channel,
            current_l1=self.l1,
            current_l2=self.l2,
            remaining_time_s=self.remaining_time_s,
            remaining_energy_j=self.remaining_energy_j,
            gamma=self.gamma,
            l1_max_cap=self.l1_max,
            l2_max_cap=self.l2_max,
        )

        best_l1, best_l2 = 1, 1
        best_obj = math.inf
        for cand_l1 in range(1, bounds.l1_max + 1):
            for cand_l2 in range(1, bounds.l2_max + 1):
                obj = compute_p1_objective(
                    l1=cand_l1, l2=cand_l2, params=params, phi=self.phi
                )
                if obj < best_obj:
                    best_obj = obj
                    best_l1, best_l2 = cand_l1, cand_l2

        self.l1 = best_l1
        self.l2 = best_l2
        return best_l1, best_l2, bounds


