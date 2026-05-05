"""
Convergence analysis and bound computation for hierarchical FL.

Based on the paper's theoretical analysis in Section IV.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict

import torch


@dataclass(frozen=True)
class ConvergenceParameters:
    """Parameters needed for convergence bound computation."""
    # Convexity and smoothness parameters
    rho: float  # ρ-continuous parameter
    beta: float  # β-smooth parameter
    
    # Data heterogeneity bounds
    delta: float  # δ - device-edge gradient divergence bound
    Delta: float  # Δ - edge-cloud gradient divergence bound
    
    # Learning rate
    eta: float  # η - learning rate
    
    # Number of devices per edge
    devices_per_edge: int


def compute_convergence_bound(
    *,
    l1: int,
    l2: int,
    params: ConvergenceParameters,
    initial_gap: float = 1.0,
) -> float:
    """
    Compute the convergence bound G(l1, l2, η) from the paper.
    
    This implements the upper bound from Theorem 1:
    ||w^q - v^q|| <= G(l1, l2, η)
    
    Where w^q is the actual HFL result and v^q is the centralized optimum.
    
    Args:
        l1: Edge aggregation frequency
        l2: Cloud aggregation frequency  
        params: Convergence parameters
        initial_gap: Initial model gap (ε0 from the paper)
        
    Returns:
        The convergence bound value
    """
    eta = params.eta
    rho = params.rho
    beta = params.beta
    delta = params.delta
    Delta = params.Delta
    m = params.devices_per_edge
    
    # Paper's convergence bound formula components
    # This is derived from Theorem 1 in the paper
    
    # Local update divergence term (device level)
    local_divergence = (eta**2 * beta * l1 * (l1 - 1) * delta**2) / 2
    
    # Edge aggregation divergence term
    edge_divergence = (eta**2 * beta * l2 * (l2 - 1) * Delta**2) / 2
    
    # Cross-level interaction term
    cross_term = eta**2 * beta * l1 * l2 * delta * Delta / m
    
    # Smoothness-based accumulated error
    smoothness_error = eta * beta * (l1 * l2) * initial_gap
    
    # Non-convexity amplification (for non-convex case)
    # This handles the gap between convex theory and non-convex practice
    amplification = 1.0 + (l1 * l2 - 1) * 0.1
    
    bound = (local_divergence + edge_divergence + cross_term + smoothness_error) * amplification
    
    return max(0.0, bound)


def compute_p1_objective(
    *,
    l1: int,
    l2: int,
    params: ConvergenceParameters,
    initial_gap: float = 1.0,
    phi: float = 1.0,
) -> float:
    """
    Compute the P1 objective function from the paper.
    
    P1 objective: min ε0 + ρ * G(l1, l2, η)
    
    Args:
        l1: Edge aggregation frequency
        l2: Cloud aggregation frequency
        params: Convergence parameters  
        initial_gap: ε0 term from the paper
        phi: Control parameter φ
        
    Returns:
        The P1 objective value
    """
    convergence_bound = compute_convergence_bound(
        l1=l1, l2=l2, params=params, initial_gap=initial_gap
    )
    
    # The paper's P1 formulation: ε0 + ρ * G(l1, l2, η)
    # φ acts as a control parameter that affects the relative importance
    objective = initial_gap + params.rho * convergence_bound * phi
    
    return objective


@dataclass
class EstimationState:
    """State for tracking parameter estimates across intervals."""
    # Device-level estimates
    device_rho: Dict[str, float]
    device_beta: Dict[str, float]
    
    # Edge-level estimates  
    edge_delta: Dict[str, float]
    
    # Cloud-level estimates
    cloud_Delta: float
    
    # Global aggregated estimates
    global_rho: float
    global_beta: float
    global_delta: float
    global_Delta: float


def estimate_device_parameters(
    *,
    global_model: Dict[str, torch.Tensor],
    local_model: Dict[str, torch.Tensor],
    local_gradients: Dict[str, torch.Tensor],
) -> tuple[float, float]:
    """
    Estimate device-level ρ and β parameters.
    
    This implements the Device Estimation procedure from Algorithm 1.
    
    Args:
        global_model: Current global model parameters
        local_model: Device's local model parameters  
        local_gradients: Device's computed gradients
        
    Returns:
        Tuple of (ρ_estimate, β_estimate)
    """
    # Compute parameter difference norm
    param_diff_norm = 0.0
    gradient_norm = 0.0
    
    for key in global_model:
        param_diff = local_model[key] - global_model[key]
        param_diff_norm += torch.norm(param_diff).item() ** 2
        gradient_norm += torch.norm(local_gradients[key]).item() ** 2
        
    param_diff_norm = math.sqrt(param_diff_norm)
    gradient_norm = math.sqrt(gradient_norm)
    
    # Estimate ρ (continuity parameter)
    # Based on Lipschitz continuity: ||∇F(w1) - ∇F(w2)|| <= ρ||w1 - w2||
    rho_estimate = max(0.1, gradient_norm / max(param_diff_norm, 1e-8))
    
    # Estimate β (smoothness parameter)  
    # Based on β-smoothness: F(w1) <= F(w2) + ∇F(w2)^T(w1-w2) + β/2||w1-w2||^2
    beta_estimate = max(0.1, 2.0 * rho_estimate)
    
    return rho_estimate, beta_estimate


def estimate_edge_parameters(
    *,
    device_gradients: Dict[str, Dict[str, torch.Tensor]],
    edge_gradient: Dict[str, torch.Tensor],
) -> float:
    """
    Estimate edge-level δ parameter (device-edge gradient divergence).
    
    This implements the Edge Estimation procedure from Algorithm 1.
    
    Args:
        device_gradients: Gradients from devices connected to this edge
        edge_gradient: Aggregated edge gradient
        
    Returns:
        δ estimate for this edge
    """
    if not device_gradients:
        return 0.1
        
    # Compute average divergence between device gradients and edge gradient
    total_divergence = 0.0
    device_count = len(device_gradients)
    
    for device_grad in device_gradients.values():
        divergence = 0.0
        for key in edge_gradient:
            diff = device_grad[key] - edge_gradient[key]
            divergence += torch.norm(diff).item() ** 2
        total_divergence += math.sqrt(divergence)
    
    delta_estimate = total_divergence / max(device_count, 1)
    return max(0.01, delta_estimate)


def estimate_cloud_parameters(
    *,
    edge_gradients: Dict[str, Dict[str, torch.Tensor]], 
    cloud_gradient: Dict[str, torch.Tensor],
) -> float:
    """
    Estimate cloud-level Δ parameter (edge-cloud gradient divergence).
    
    This implements the Cloud Estimation procedure from Algorithm 1.
    
    Args:
        edge_gradients: Gradients from all edges
        cloud_gradient: Aggregated cloud gradient
        
    Returns:
        Δ estimate
    """
    if not edge_gradients:
        return 0.1
        
    # Compute average divergence between edge gradients and cloud gradient
    total_divergence = 0.0
    edge_count = len(edge_gradients)
    
    for edge_grad in edge_gradients.values():
        divergence = 0.0
        for key in cloud_gradient:
            diff = edge_grad[key] - cloud_gradient[key]
            divergence += torch.norm(diff).item() ** 2
        total_divergence += math.sqrt(divergence)
    
    Delta_estimate = total_divergence / max(edge_count, 1)
    return max(0.01, Delta_estimate)


def update_estimation_state(
    state: EstimationState,
    *,
    device_estimates: Dict[str, tuple[float, float]],
    edge_estimates: Dict[str, float],
    cloud_estimate: float,
) -> EstimationState:
    """
    Update the global estimation state with new estimates.
    
    Args:
        state: Current estimation state
        device_estimates: New device-level (ρ, β) estimates
        edge_estimates: New edge-level δ estimates  
        cloud_estimate: New cloud-level Δ estimate
        
    Returns:
        Updated estimation state
    """
    # Update device estimates
    for device_id, (rho, beta) in device_estimates.items():
        state.device_rho[device_id] = rho
        state.device_beta[device_id] = beta
    
    # Update edge estimates
    for edge_id, delta in edge_estimates.items():
        state.edge_delta[edge_id] = delta
    
    # Update cloud estimate
    state.cloud_Delta = cloud_estimate
    
    # Compute global aggregated estimates (weighted averages)
    if state.device_rho:
        state.global_rho = sum(state.device_rho.values()) / len(state.device_rho)
        state.global_beta = sum(state.device_beta.values()) / len(state.device_beta)
    
    if state.edge_delta:
        state.global_delta = sum(state.edge_delta.values()) / len(state.edge_delta)
    
    state.global_Delta = cloud_estimate
    
    return state