"""
Convex resource allocation optimization (P1-RA) from the paper.

This implements the edge-level resource allocation subproblem
that optimizes CPU frequency and bandwidth allocation given l1, l2.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, List, Optional

import cvxpy as cp
import numpy as np


@dataclass(frozen=True)
class DeviceResources:
    """Resource parameters for a device."""
    device_id: str
    # CPU frequency bounds
    f_min_ghz: float
    f_max_ghz: float
    # Transmission power
    tx_power_w: float
    # Distance to edge server
    distance_m: float
    # Channel gain (computed from distance)
    channel_gain: float
    # Remaining energy budget
    energy_budget_j: float
    # Computation cycles needed
    computation_cycles_giga: float
    # Model size to transmit
    model_size_mb: float


@dataclass(frozen=True)
class EdgeResources:
    """Resource parameters for an edge server."""
    edge_id: str
    # Total bandwidth available
    total_bandwidth_mhz: float
    # Backhaul rate to cloud
    backhaul_rate_mbps: float
    # Connected devices
    devices: List[DeviceResources]


@dataclass(frozen=True)
class SystemParameters:
    """System-wide parameters."""
    # Noise power density
    noise_power_w: float = 1e-10  # N_0
    # Energy coefficient for computation
    kappa: float = 1e-28  # κ


@dataclass
class ResourceAllocation:
    """Result of resource allocation optimization."""
    device_id: str
    # Allocated CPU frequency
    cpu_frequency_ghz: float
    # Allocated bandwidth  
    bandwidth_mhz: float
    # Resulting computation time
    computation_time_s: float
    # Resulting communication time
    communication_time_s: float
    # Total time
    total_time_s: float
    # Energy consumption
    energy_j: float


def compute_channel_gain(distance_m: float) -> float:
    """Compute channel gain based on distance with path loss exponent 4."""
    return distance_m ** (-4)


def compute_transmission_rate(
    *,
    bandwidth_mhz: float,
    tx_power_w: float, 
    channel_gain: float,
    noise_power_w: float,
) -> float:
    """
    Compute transmission rate using Shannon capacity formula.
    
    r = B * log2(1 + P * h / N0)
    """
    snr = tx_power_w * channel_gain / noise_power_w
    rate_mbps = bandwidth_mhz * math.log2(1 + snr)
    return rate_mbps


def solve_edge_resource_allocation(
    *,
    edge: EdgeResources,
    system_params: SystemParameters,
    time_weight: float = 0.5,
    l1: int,
    l2: int,
) -> List[ResourceAllocation]:
    """
    Solve the P1-RA convex optimization problem for an edge.
    
    This implements the resource allocation subproblem from Section V.B:
    
    minimize: λ_i^T * T_i + Σ_j λ_{i,j}^E * E_{i,j}
    subject to:
        - CPU frequency bounds: f_min <= f_{i,j} <= f_max
        - Bandwidth constraints: Σ_j b_{i,j} <= B_i  
        - Energy constraints: E_{i,j} <= E_{i,j}^max
        
    Args:
        edge: Edge server resource parameters
        system_params: System-wide parameters
        time_weight: λ_i^T weight for time vs energy tradeoff
        l1: Edge aggregation frequency
        l2: Cloud aggregation frequency
        
    Returns:
        List of resource allocations for each device
    """
    devices = edge.devices
    n_devices = len(devices)
    
    if n_devices == 0:
        return []
    
    # Create optimization variables
    f_vars = cp.Variable(n_devices, pos=True)  # CPU frequencies
    b_vars = cp.Variable(n_devices, pos=True)  # Bandwidth allocations
    
    # Objective function components
    total_time = 0.0
    total_energy = 0.0
    
    constraints = []
    
    for i, device in enumerate(devices):
        # Computation time: T_comp = c * D / f
        # For local training: D is proportional to l1 (frequency of edge aggregation)
        comp_time = device.computation_cycles_giga * l1 / f_vars[i]
        
        # Communication time: T_comm = z / r
        # where r = b * log2(1 + p*h/N0)
        # Using log approximation: log2(1+x) ≈ log2(x) for large x
        # This is the convex approximation needed for CVX
        snr = device.tx_power_w * device.channel_gain / system_params.noise_power_w
        # Use disciplined convex programming approximation
        comm_time = 8 * device.model_size_mb / (b_vars[i] * cp.log(1 + snr) / cp.log(2))
        
        # Edge time (time for this device's contribution to edge interval)
        device_time = comp_time + comm_time
        
        # Energy consumption: E = κ * c * D * f^2 + P * T_comm  
        comp_energy = system_params.kappa * device.computation_cycles_giga * l1 * cp.square(f_vars[i])
        comm_energy = device.tx_power_w * comm_time
        device_energy = comp_energy + comm_energy
        
        # Energy weight inversely proportional to remaining budget
        energy_weight = 1.0 / max(device.energy_budget_j, 1.0)
        
        total_time += device_time
        total_energy += energy_weight * device_energy
        
        # CPU frequency bounds
        constraints.append(f_vars[i] >= device.f_min_ghz)
        constraints.append(f_vars[i] <= device.f_max_ghz)
        
        # Bandwidth bounds (must be positive)
        constraints.append(b_vars[i] >= 0.1)  # Minimum allocation
        
        # Energy budget constraint
        constraints.append(device_energy <= device.energy_budget_j)
    
    # Total bandwidth constraint
    constraints.append(cp.sum(b_vars) <= edge.total_bandwidth_mhz)
    
    # Objective: weighted sum of time and energy
    # λ_i^T * T_i + Σ_j λ_{i,j}^E * E_{i,j}
    objective = cp.Minimize(time_weight * total_time + (1 - time_weight) * total_energy)
    
    # Solve the convex optimization problem
    problem = cp.Problem(objective, constraints)
    
    try:
        problem.solve(solver=cp.ECOS, verbose=False)
        
        if problem.status not in ["optimal", "optimal_inaccurate"]:
            # Fallback to uniform allocation if optimization fails
            return _uniform_allocation(edge, l1, l2, system_params)
            
    except Exception:
        # Fallback to uniform allocation if solver fails
        return _uniform_allocation(edge, l1, l2, system_params)
    
    # Extract optimal solution
    optimal_f = f_vars.value
    optimal_b = b_vars.value
    
    allocations = []
    for i, device in enumerate(devices):
        # Compute actual performance metrics with optimal allocation
        f_opt = float(optimal_f[i])
        b_opt = float(optimal_b[i])
        
        # Computation time
        comp_time = device.computation_cycles_giga * l1 / f_opt
        
        # Communication rate and time
        rate = compute_transmission_rate(
            bandwidth_mhz=b_opt,
            tx_power_w=device.tx_power_w,
            channel_gain=device.channel_gain, 
            noise_power_w=system_params.noise_power_w,
        )
        comm_time = 8 * device.model_size_mb / rate  # Convert MB to Mbits
        
        total_time = comp_time + comm_time
        
        # Energy consumption
        comp_energy = system_params.kappa * device.computation_cycles_giga * l1 * (f_opt ** 2)
        comm_energy = device.tx_power_w * comm_time
        total_energy = comp_energy + comm_energy
        
        allocations.append(ResourceAllocation(
            device_id=device.device_id,
            cpu_frequency_ghz=f_opt,
            bandwidth_mhz=b_opt,
            computation_time_s=comp_time,
            communication_time_s=comm_time,
            total_time_s=total_time,
            energy_j=total_energy,
        ))
    
    return allocations


def _uniform_allocation(
    edge: EdgeResources,
    l1: int, 
    l2: int,
    system_params: SystemParameters,
) -> List[ResourceAllocation]:
    """Fallback uniform resource allocation."""
    devices = edge.devices
    n_devices = len(devices)
    
    if n_devices == 0:
        return []
    
    allocations = []
    bandwidth_per_device = edge.total_bandwidth_mhz / n_devices
    
    for device in devices:
        # Use middle CPU frequency
        f_mid = (device.f_min_ghz + device.f_max_ghz) / 2
        
        # Compute times and energy with uniform allocation
        comp_time = device.computation_cycles_giga * l1 / f_mid
        
        rate = compute_transmission_rate(
            bandwidth_mhz=bandwidth_per_device,
            tx_power_w=device.tx_power_w,
            channel_gain=device.channel_gain,
            noise_power_w=system_params.noise_power_w,
        )
        comm_time = 8 * device.model_size_mb / rate
        
        total_time = comp_time + comm_time
        
        comp_energy = system_params.kappa * device.computation_cycles_giga * l1 * (f_mid ** 2)
        comm_energy = device.tx_power_w * comm_time
        total_energy = comp_energy + comm_energy
        
        allocations.append(ResourceAllocation(
            device_id=device.device_id,
            cpu_frequency_ghz=f_mid,
            bandwidth_mhz=bandwidth_per_device,
            computation_time_s=comp_time,
            communication_time_s=comm_time,
            total_time_s=total_time,
            energy_j=total_energy,
        ))
    
    return allocations


def create_device_resources_from_params(
    device_id: str,
    system_table: Dict[str, any],
) -> DeviceResources:
    """Create DeviceResources from system parameters."""
    # Sample random values within paper-specified ranges
    import random
    
    f_min = random.uniform(0.1, 0.5)
    f_max = random.uniform(1.0, 5.0)
    tx_power = random.uniform(0.2, 0.4)
    distance = random.uniform(100, 200)
    channel_gain = compute_channel_gain(distance)
    
    # Energy budget based on model family
    model_family = system_table.get("model_family", "CNN")
    if model_family == "SVM":
        energy_budget = random.uniform(10, 20)
        cycles = 1e-5
        model_size = 0.25
    else:
        energy_budget = random.uniform(200, 400)
        if "MNIST" in model_family:
            cycles = 1e-4
            model_size = 2.5
        else:  # CIFAR
            cycles = 9e-5 
            model_size = 1.8
    
    return DeviceResources(
        device_id=device_id,
        f_min_ghz=f_min,
        f_max_ghz=f_max,
        tx_power_w=tx_power,
        distance_m=distance,
        channel_gain=channel_gain,
        energy_budget_j=energy_budget,
        computation_cycles_giga=cycles,
        model_size_mb=model_size,
    )