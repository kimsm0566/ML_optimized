"""
Device/Edge/Cloud parameter estimation for AHFLP.

Implements Algorithm 1 parameter estimation procedures from the paper.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List

import torch
from torch import nn
from torch.utils.data import DataLoader

from src.hfl.convergence import (
    ConvergenceParameters,
    EstimationState,
    estimate_cloud_parameters,
    estimate_device_parameters,
    estimate_edge_parameters,
    update_estimation_state,
)
from src.hfl.parameters import clone_state_dict, load_state_dict


@dataclass
class EstimationConfig:
    """Configuration for parameter estimation."""
    # Estimation frequency
    estimate_every_local_rounds: int = 1
    # Smoothing factor for exponential moving average
    smoothing_factor: float = 0.1
    # Minimum values to prevent numerical issues
    min_rho: float = 0.01
    min_beta: float = 0.01
    min_delta: float = 0.001
    min_Delta: float = 0.001


@dataclass
class DeviceEstimationResult:
    """Result of device-level parameter estimation."""
    device_id: str
    rho: float  # ρ - continuity parameter
    beta: float  # β - smoothness parameter
    loss_value: float
    gradient_norm: float


@dataclass
class EdgeEstimationResult:
    """Result of edge-level parameter estimation."""
    edge_id: str
    delta: float  # δ - device-edge gradient divergence
    device_count: int
    avg_gradient_divergence: float


@dataclass
class CloudEstimationResult:
    """Result of cloud-level parameter estimation."""
    Delta: float  # Δ - edge-cloud gradient divergence
    edge_count: int
    avg_gradient_divergence: float


class ParameterEstimator:
    """Manages parameter estimation across the hierarchical FL system."""
    
    def __init__(self, config: EstimationConfig = None):
        self.config = config or EstimationConfig()
        self.estimation_state = EstimationState(
            device_rho={},
            device_beta={},
            edge_delta={},
            cloud_Delta=0.1,
            global_rho=0.1,
            global_beta=0.1,
            global_delta=0.01,
            global_Delta=0.01,
        )
        
    def estimate_device_parameters(
        self,
        *,
        device_id: str,
        model: nn.Module,
        global_state: Dict[str, torch.Tensor],
        local_state: Dict[str, torch.Tensor],
        data_loader: DataLoader,
        criterion: nn.Module,
        device: str,
    ) -> DeviceEstimationResult:
        """
        Perform device-level parameter estimation.
        
        This estimates ρ (continuity) and β (smoothness) parameters
        by analyzing the relationship between model parameters and gradients.
        """
        # Compute gradient at global model
        load_state_dict(model, global_state)
        model.eval()
        global_gradients = self._compute_gradients(model, data_loader, criterion, device)
        global_loss = self._compute_loss(model, data_loader, criterion, device)
        
        # Compute gradient at local model  
        load_state_dict(model, local_state)
        model.eval()
        local_gradients = self._compute_gradients(model, data_loader, criterion, device)
        local_loss = self._compute_loss(model, data_loader, criterion, device)
        
        # Use convergence module's estimation function
        rho_est, beta_est = estimate_device_parameters(
            global_model=global_state,
            local_model=local_state,
            local_gradients=local_gradients,
        )
        
        # Apply smoothing and bounds
        if device_id in self.estimation_state.device_rho:
            old_rho = self.estimation_state.device_rho[device_id]
            old_beta = self.estimation_state.device_beta[device_id]
            rho_est = (1 - self.config.smoothing_factor) * old_rho + self.config.smoothing_factor * rho_est
            beta_est = (1 - self.config.smoothing_factor) * old_beta + self.config.smoothing_factor * beta_est
        
        rho_est = max(self.config.min_rho, rho_est)
        beta_est = max(self.config.min_beta, beta_est)
        
        # Compute gradient norm for diagnostics
        gradient_norm = 0.0
        for grad_tensor in local_gradients.values():
            gradient_norm += torch.norm(grad_tensor).item() ** 2
        gradient_norm = gradient_norm ** 0.5
        
        return DeviceEstimationResult(
            device_id=device_id,
            rho=rho_est,
            beta=beta_est,
            loss_value=local_loss,
            gradient_norm=gradient_norm,
        )
    
    def estimate_edge_parameters(
        self,
        *,
        edge_id: str,
        device_gradients: Dict[str, Dict[str, torch.Tensor]],
        edge_gradient: Dict[str, torch.Tensor],
    ) -> EdgeEstimationResult:
        """
        Perform edge-level parameter estimation.
        
        This estimates δ (device-edge gradient divergence) by comparing
        individual device gradients to the aggregated edge gradient.
        """
        # Use convergence module's estimation function
        delta_est = estimate_edge_parameters(
            device_gradients=device_gradients,
            edge_gradient=edge_gradient,
        )
        
        # Apply smoothing if we have previous estimates
        if edge_id in self.estimation_state.edge_delta:
            old_delta = self.estimation_state.edge_delta[edge_id]
            delta_est = (1 - self.config.smoothing_factor) * old_delta + self.config.smoothing_factor * delta_est
        
        delta_est = max(self.config.min_delta, delta_est)
        
        # Compute average divergence for diagnostics
        avg_divergence = 0.0
        if device_gradients:
            for device_grad in device_gradients.values():
                divergence = 0.0
                for key in edge_gradient:
                    diff = device_grad[key] - edge_gradient[key]
                    divergence += torch.norm(diff).item() ** 2
                avg_divergence += divergence ** 0.5
            avg_divergence /= len(device_gradients)
        
        return EdgeEstimationResult(
            edge_id=edge_id,
            delta=delta_est,
            device_count=len(device_gradients),
            avg_gradient_divergence=avg_divergence,
        )
    
    def estimate_cloud_parameters(
        self,
        *,
        edge_gradients: Dict[str, Dict[str, torch.Tensor]],
        cloud_gradient: Dict[str, torch.Tensor],
    ) -> CloudEstimationResult:
        """
        Perform cloud-level parameter estimation.
        
        This estimates Δ (edge-cloud gradient divergence) by comparing
        individual edge gradients to the aggregated cloud gradient.
        """
        # Use convergence module's estimation function
        Delta_est = estimate_cloud_parameters(
            edge_gradients=edge_gradients,
            cloud_gradient=cloud_gradient,
        )
        
        # Apply smoothing
        old_Delta = self.estimation_state.cloud_Delta
        Delta_est = (1 - self.config.smoothing_factor) * old_Delta + self.config.smoothing_factor * Delta_est
        Delta_est = max(self.config.min_Delta, Delta_est)
        
        # Compute average divergence for diagnostics
        avg_divergence = 0.0
        if edge_gradients:
            for edge_grad in edge_gradients.values():
                divergence = 0.0
                for key in cloud_gradient:
                    diff = edge_grad[key] - cloud_gradient[key]
                    divergence += torch.norm(diff).item() ** 2
                avg_divergence += divergence ** 0.5
            avg_divergence /= len(edge_gradients)
        
        return CloudEstimationResult(
            Delta=Delta_est,
            edge_count=len(edge_gradients),
            avg_gradient_divergence=avg_divergence,
        )
    
    def update_estimates(
        self,
        *,
        device_results: List[DeviceEstimationResult],
        edge_results: List[EdgeEstimationResult],
        cloud_result: CloudEstimationResult,
    ) -> ConvergenceParameters:
        """
        Update the global estimation state and return current convergence parameters.
        
        Args:
            device_results: Device estimation results
            edge_results: Edge estimation results  
            cloud_result: Cloud estimation result
            
        Returns:
            ConvergenceParameters for use in AHFLP optimization
        """
        # Convert results to format expected by update_estimation_state
        device_estimates = {
            result.device_id: (result.rho, result.beta) 
            for result in device_results
        }
        edge_estimates = {
            result.edge_id: result.delta
            for result in edge_results
        }
        
        # Update state
        self.estimation_state = update_estimation_state(
            self.estimation_state,
            device_estimates=device_estimates,
            edge_estimates=edge_estimates,
            cloud_estimate=cloud_result.Delta,
        )
        
        # Return parameters for convergence analysis
        # Use average devices per edge (assuming uniform distribution)
        avg_devices_per_edge = len(device_estimates) // max(len(edge_estimates), 1)
        
        return ConvergenceParameters(
            rho=self.estimation_state.global_rho,
            beta=self.estimation_state.global_beta,
            delta=self.estimation_state.global_delta,
            Delta=self.estimation_state.global_Delta,
            eta=0.001,  # Will be set by learning rate schedule
            devices_per_edge=max(1, avg_devices_per_edge),
        )
    
    def get_current_parameters(self, eta: float = 0.001) -> ConvergenceParameters:
        """Get current convergence parameters without updating."""
        # Estimate devices per edge
        device_count = len(self.estimation_state.device_rho)
        edge_count = len(self.estimation_state.edge_delta) or 1
        devices_per_edge = max(1, device_count // edge_count)
        
        return ConvergenceParameters(
            rho=self.estimation_state.global_rho,
            beta=self.estimation_state.global_beta,
            delta=self.estimation_state.global_delta,
            Delta=self.estimation_state.global_Delta,
            eta=eta,
            devices_per_edge=devices_per_edge,
        )
    
    def _compute_gradients(
        self,
        model: nn.Module,
        data_loader: DataLoader,
        criterion: nn.Module,
        device: str,
    ) -> Dict[str, torch.Tensor]:
        """Compute gradients for parameter estimation."""
        model.train()
        model.zero_grad()
        
        total_loss = 0.0
        total_samples = 0
        
        for inputs, targets in data_loader:
            inputs = inputs.to(device)
            targets = targets.to(device)
            
            outputs = model(inputs)
            loss = criterion(outputs, targets)
            
            # Accumulate gradients
            batch_size = inputs.size(0)
            (loss * batch_size).backward()
            
            total_loss += loss.item() * batch_size
            total_samples += batch_size
        
        # Extract gradients
        gradients = {}
        for name, param in model.named_parameters():
            if param.grad is not None:
                gradients[name] = param.grad.clone() / total_samples
        
        return gradients
    
    def _compute_loss(
        self,
        model: nn.Module,
        data_loader: DataLoader,
        criterion: nn.Module, 
        device: str,
    ) -> float:
        """Compute average loss for parameter estimation."""
        model.eval()
        total_loss = 0.0
        total_samples = 0
        
        with torch.no_grad():
            for inputs, targets in data_loader:
                inputs = inputs.to(device)
                targets = targets.to(device)
                
                outputs = model(inputs)
                loss = criterion(outputs, targets)
                
                batch_size = inputs.size(0)
                total_loss += loss.item() * batch_size
                total_samples += batch_size
        
        return total_loss / max(total_samples, 1)