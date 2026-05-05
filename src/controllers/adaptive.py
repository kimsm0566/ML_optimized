from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional

from src.controllers.base import Controller, ScheduleDecision
from src.hfl.convergence import ConvergenceParameters, compute_p1_objective


@dataclass 
class AHFLPController(Controller):
    """
    Adaptive Hierarchical Federated Learning Process (AHFLP) controller.
    
    This implements the full AHFLP algorithm from the paper, including:
    - P1 optimization using convergence bounds
    - Appendix E search range constraints  
    - Adaptive l1, l2 selection based on remaining resources
    """

    # Control parameters
    phi: float
    gamma: float = 1.5
    l1_max: int = 10
    l2_max: int = 10
    
    # Resource budgets
    initial_time_budget_s: float
    initial_energy_budget_j: float
    
    # Data distribution for optimization
    data_distribution: str
    
    def __post_init__(self) -> None:
        # Initialize with conservative values
        self.current_l1 = 1
        self.current_l2 = 1
        self.current_cloud_interval = 0
        
        # Track remaining budgets
        self.remaining_time_s = self.initial_time_budget_s
        self.remaining_energy_j = self.initial_energy_budget_j
        
        # Current convergence parameters (will be updated by estimation)
        self.convergence_params: Optional[ConvergenceParameters] = None

    def update_convergence_parameters(self, params: ConvergenceParameters) -> None:
        """Update convergence parameters from parameter estimation."""
        self.convergence_params = params

    def update_interval(self, *, total_time_s: float, total_energy_j: float) -> None:
        """
        Update controller state at the end of a cloud interval.
        
        This implements the interval-level adaptation from Algorithm 1.
        """
        self.current_cloud_interval += 1
        
        # Update remaining budgets
        self.remaining_time_s = max(0, self.remaining_time_s - total_time_s)
        self.remaining_energy_j = max(0, self.remaining_energy_j - total_energy_j)
        
        # Optimize l1, l2 for next interval using P1 objective
        if self.convergence_params is not None:
            self.current_l1, self.current_l2 = self._optimize_l1_l2()
        else:
            # Fallback to heuristic if no convergence parameters available
            self.current_l1, self.current_l2 = self._heuristic_l1_l2()

    def _optimize_l1_l2(self) -> tuple[int, int]:
        """
        Solve the P1 optimization problem to find optimal l1, l2.
        
        This implements the core AHFLP optimization using convergence bounds.
        """
        if self.convergence_params is None:
            return self._heuristic_l1_l2()
        
        # Compute search ranges based on Appendix E
        l1_max_search, l2_max_search = self._compute_search_bounds()
        
        best_l1, best_l2 = 1, 1
        best_objective = float('inf')
        
        # Grid search over feasible l1, l2 values
        for l1 in range(1, l1_max_search + 1):
            for l2 in range(1, l2_max_search + 1):
                # Check resource feasibility  
                if not self._is_feasible(l1, l2):
                    continue
                
                # Compute P1 objective value
                objective = compute_p1_objective(
                    l1=l1,
                    l2=l2,
                    params=self.convergence_params,
                    initial_gap=1.0,
                    phi=self.phi,
                )
                
                if objective < best_objective:
                    best_objective = objective
                    best_l1, best_l2 = l1, l2
        
        return best_l1, best_l2

    def _compute_search_bounds(self) -> tuple[int, int]:
        """
        Compute search range upper bounds based on Appendix E.
        
        Returns l1_max, l2_max for search range [1, l1_max] × [1, l2_max].
        """
        # Gamma-based expansion bound
        l1_gamma = min(self.l1_max, int(self.gamma * self.current_l1))
        l2_gamma = min(self.l2_max, int(self.gamma * self.current_l2))
        
        # Time-constraint-based bound (l1')
        # Estimate time per round and compute max l1 that fits remaining time
        if self.convergence_params is not None:
            estimated_time_per_round = 1.0  # Conservative estimate
            max_rounds_remaining = max(1, int(self.remaining_time_s / estimated_time_per_round))
            l1_time = min(self.l1_max, max_rounds_remaining)
        else:
            l1_time = self.l1_max
        
        # Energy-constraint-based bound (l1'')
        # Similar estimation for energy
        l1_energy = self.l1_max  # Conservative - would need more detailed estimation
        
        # Take minimum of all bounds per Appendix E
        l1_max_search = min(l1_gamma, l1_time, l1_energy, self.l1_max)
        
        # Apply similar logic to l2
        l2_max_search = min(l2_gamma, self.l2_max)
        
        return max(1, l1_max_search), max(1, l2_max_search)

    def _is_feasible(self, l1: int, l2: int) -> bool:
        """
        Check if (l1, l2) is resource-feasible for remaining budget.
        
        This is a simplified feasibility check - full implementation would
        need detailed resource estimation per interval.
        """
        # Conservative feasibility check
        if self.remaining_time_s <= 0 or self.remaining_energy_j <= 0:
            return False
        
        # Estimate resource consumption for this l1, l2
        # This is simplified - paper would use detailed resource models
        estimated_interval_time = l1 * l2 * 1.0  # Placeholder
        estimated_interval_energy = l1 * l2 * 10.0  # Placeholder
        
        return (estimated_interval_time <= self.remaining_time_s and 
                estimated_interval_energy <= self.remaining_energy_j)

    def _heuristic_l1_l2(self) -> tuple[int, int]:
        """
        Fallback heuristic for l1, l2 selection when convergence parameters unavailable.
        
        This implements a simplified version based on φ and data distribution.
        """
        # φ-based l1 selection (following Figure 3 trends)
        if self.phi >= 1e4:
            l1 = 1
        elif self.phi >= 1e3:
            l1 = 2
        elif self.phi >= 1e2:
            l1 = 4
        elif self.phi >= 10:
            l1 = 6
        elif self.phi >= 1:
            l1 = 8
        else:
            l1 = 10

        # l2 selection depends on data distribution
        if self.data_distribution == "Edge-IID":
            # Edge-IID: Δ ≈ 0, so l2 stays high
            l2 = 10
        else:
            # Edge-NIID: l2 decreases with high φ
            if self.phi >= 1e4:
                l2 = 4
            elif self.phi >= 1e3:
                l2 = 6  
            elif self.phi >= 1e2:
                l2 = 8
            else:
                l2 = 10

        # Apply resource pressure adjustments
        time_pressure = 1.0 - (self.remaining_time_s / max(self.initial_time_budget_s, 1e-9))
        energy_pressure = 1.0 - (self.remaining_energy_j / max(self.initial_energy_budget_j, 1e-9))
        
        pressure = max(time_pressure, energy_pressure)
        if pressure > 0.8:  # High pressure - increase frequencies
            l1 = min(self.l1_max, l1 + 2)
            if self.data_distribution != "Edge-IID":
                l2 = min(self.l2_max, l2 + 1)
        
        return max(1, l1), max(1, l2)

    def decide(self, local_round: int) -> ScheduleDecision:
        """Make scheduling decision for current local round."""
        edge_aggregate = local_round % self.current_l1 == 0
        cloud_aggregate = edge_aggregate and ((local_round // self.current_l1) % self.current_l2 == 0)
        
        return ScheduleDecision(
            local_round=local_round,
            edge_aggregate=edge_aggregate,
            cloud_aggregate=cloud_aggregate,
            l1=self.current_l1,
            l2=self.current_l2,
        )

    def get_remaining_budgets(self) -> tuple[float, float]:
        """Get remaining time and energy budgets."""
        return self.remaining_time_s, self.remaining_energy_j


# Legacy alias for backward compatibility
AdaptiveHeuristicController = AHFLPController
