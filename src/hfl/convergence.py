"""
Paper-faithful convergence math for the joint adaptive HFL paper.

All formulas in this module trace directly to:

  Su et al. 2025, "Joint Adaptive Aggregation and Resource Allocation for
  Hierarchical Federated Learning Systems Based on Edge-Cloud Collaboration",
  IEEE TCC, 13(1):369-382. DOI 10.1109/TCC.2025.3530681.

Equation references in docstrings refer to the published paper.
"""
from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class ConvergenceParameters:
    """Estimated parameters needed by P1's objective.

    Field meanings follow the paper:
      rho   ρ-continuity constant of F (Lemma 1).
      beta  β-smoothness constant of F.
      delta δ device-edge gradient divergence, Eq.(14) aggregated.
      Delta Δ edge-cloud gradient divergence, Eq.(15) aggregated.
      eta   η learning rate of the current cloud interval.
    """

    rho: float
    beta: float
    delta: float
    Delta: float
    eta: float
    devices_per_edge: int = 1


def H(x: float, y: float, *, eta: float, beta: float) -> float:
    """[Eq.18] H(x, y, η) = (y/β)·((ηβ+1)^x − 1) − η·y·x"""
    return (y / beta) * ((eta * beta + 1.0) ** x - 1.0) - eta * y * x


def G(
    l1: int,
    l2: int,
    *,
    eta: float,
    beta: float,
    delta: float,
    Delta: float,
) -> float:
    """[Eq.17, Appendix B Eq.52] G(l1, l2, η) =
        H(l1·l2, Δ, η) + [1 + (l1/2)·l2² + l2 − 2]·H(l1, δ, η)

    G upper-bounds ‖w^q − v^q‖ for the q-th cloud interval (Theorem 1).
    The coefficient is the polynomial form spelled out in Appendix B Eq.(52);
    the main-text Eq.(17) typesets the same expression but its layout is
    ambiguous between (1 + l1/2)^l2 and (l1/2)·l2² — the appendix proof
    settles it as the latter.
    """
    coeff = 1.0 + (l1 / 2.0) * (l2 ** 2) + l2 - 2.0
    return H(l1 * l2, Delta, eta=eta, beta=beta) + coeff * H(l1, delta, eta=eta, beta=beta)


def epsilon_zero(
    l1: int,
    l2: int,
    *,
    eta: float,
    phi: float,
    rho: float,
    g_value: float,
) -> float:
    """[Eq.21] ε0 = (1 + √(1 + 4·η·φ·ρ·G(l1,l2,η))) / (2·l1·l2·η·φ)

    Lemma 2 then gives the per-interval bound F(w^q) − F(w*) ≤ ε0 + ρ·G.
    """
    discriminant = 1.0 + 4.0 * eta * phi * rho * g_value
    if discriminant < 0.0:
        discriminant = 0.0
    return (1.0 + math.sqrt(discriminant)) / (2.0 * l1 * l2 * eta * phi)


def compute_p1_objective(
    *,
    l1: int,
    l2: int,
    params: ConvergenceParameters,
    phi: float,
    initial_gap: float | None = None,  # deprecated, kept for caller compat
) -> float:
    """P1 objective [Eq.24, with Lemma 2 Eq.20]:  min ε0 + ρ·G(l1, l2, η).

    The ``initial_gap`` keyword is accepted but ignored — Lemma 2 closes
    the form for ε0 directly from G. Caller will be cleaned up in the
    AHFLPController refactor.
    """
    del initial_gap  # ε0 is closed-form in G; no external initial gap needed.
    g_value = G(
        l1,
        l2,
        eta=params.eta,
        beta=params.beta,
        delta=params.delta,
        Delta=params.Delta,
    )
    eps0 = epsilon_zero(
        l1,
        l2,
        eta=params.eta,
        phi=phi,
        rho=params.rho,
        g_value=g_value,
    )
    return eps0 + params.rho * g_value


def compute_convergence_bound(
    *,
    l1: int,
    l2: int,
    params: ConvergenceParameters,
    initial_gap: float | None = None,  # deprecated, kept for compat
) -> float:
    """Backwards-compat wrapper that returns G(l1, l2, η) only.

    Older code paths called this expecting "the convergence bound";
    the paper's bound is G itself (Eq.17), so we now return G.
    """
    del initial_gap
    return G(
        l1,
        l2,
        eta=params.eta,
        beta=params.beta,
        delta=params.delta,
        Delta=params.Delta,
    )


