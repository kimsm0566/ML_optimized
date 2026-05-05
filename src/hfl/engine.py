"""
Hierarchical FL engine with full AHFLP implementation.

This integrates all the paper-based components:
- Convergence analysis and P1 optimization
- Convex resource allocation (P1-RA)  
- Device/Edge/Cloud parameter estimation
- AHFLP controller with proper formulas
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional

import torch
from torch import nn
from torch.utils.data import DataLoader

from src.controllers.adaptive import AHFLPController
from src.controllers.base import Controller
from src.hfl.estimation import EstimationConfig, ParameterEstimator
from src.hfl.parameters import average_state_dicts, clone_state_dict, load_state_dict
from src.hfl.training import TrainConfig, evaluate_model, train_local_model
from src.metrics.records import IntervalRecord
from src.resources.allocation import (
    DeviceResources,
    EdgeResources,
    ResourceAllocation,
    SystemParameters,
    create_device_resources_from_params,
    solve_edge_resource_allocation,
)


@dataclass
class HierarchicalFLConfig:
    """Configuration for hierarchical FL with AHFLP."""
    # System topology
    total_edges: int
    total_devices: int
    
    # Learning configuration  
    train_config: TrainConfig
    
    # Resource budgets
    total_time_budget_s: float
    total_energy_budget_j: float
    
    # Controller parameters
    phi: float
    data_distribution: str
    
    # Estimation configuration
    estimation_config: EstimationConfig
    
    # System parameters
    system_params: SystemParameters


@dataclass
class DeviceState:
    """State for a device in hierarchical FL."""
    device_id: str
    edge_id: str
    model_state: Dict[str, torch.Tensor]
    data_loader: DataLoader
    resources: DeviceResources
    allocation: Optional[ResourceAllocation] = None


@dataclass
class EdgeState:
    """State for an edge server in hierarchical FL."""
    edge_id: str
    model_state: Dict[str, torch.Tensor]
    devices: List[DeviceState]
    resources: EdgeResources


@dataclass
class CloudState:
    """State for the cloud server in hierarchical FL."""
    model_state: Dict[str, torch.Tensor]
    edges: List[EdgeState]


class HierarchicalFLEngine:
    """
    Full hierarchical FL engine implementing AHFLP from the paper.
    
    This combines:
    - Device/Edge/Cloud parameter estimation
    - P1 convergence bound optimization  
    - P1-RA convex resource allocation
    - AHFLP adaptive scheduling
    """
    
    def __init__(self, config: HierarchicalFLConfig):
        self.config = config
        
        # Initialize parameter estimator
        self.estimator = ParameterEstimator(config.estimation_config)
        
        # Initialize AHFLP controller
        self.controller = AHFLPController(
            phi=config.phi,
            initial_time_budget_s=config.total_time_budget_s,
            initial_energy_budget_j=config.total_energy_budget_j,
            data_distribution=config.data_distribution,
        )
        
        # State tracking
        self.cloud_state: Optional[CloudState] = None
        self.current_local_round = 0
        self.records: List[IntervalRecord] = []
        
    def initialize(
        self,
        *,
        model: nn.Module,
        device_loaders: Dict[str, DataLoader],
        device_to_edge_mapping: Dict[str, str],
    ) -> None:
        """Initialize the hierarchical FL system."""
        # Create initial global model state
        global_state = clone_state_dict(model)
        
        # Initialize device states
        devices_by_edge: Dict[str, List[DeviceState]] = {}
        
        for device_id, data_loader in device_loaders.items():
            edge_id = device_to_edge_mapping[device_id]
            
            # Create device resources
            device_resources = create_device_resources_from_params(
                device_id=device_id,
                system_table={
                    "model_family": self.config.train_config.model_family,
                },
            )
            
            device_state = DeviceState(
                device_id=device_id,
                edge_id=edge_id,
                model_state=clone_state_dict(model),
                data_loader=data_loader,
                resources=device_resources,
            )
            
            if edge_id not in devices_by_edge:
                devices_by_edge[edge_id] = []
            devices_by_edge[edge_id].append(device_state)
        
        # Initialize edge states
        edges = []
        for edge_id, edge_devices in devices_by_edge.items():
            edge_resources = EdgeResources(
                edge_id=edge_id,
                total_bandwidth_mhz=60.0,  # From Table I: B_i = 60 MHz
                backhaul_rate_mbps=0.75,  # From Table I: r_i = [0.5, 1] Mbps
                devices=[d.resources for d in edge_devices],
            )
            
            edge_state = EdgeState(
                edge_id=edge_id,
                model_state=clone_state_dict(model),
                devices=edge_devices,
                resources=edge_resources,
            )
            edges.append(edge_state)
        
        # Initialize cloud state
        self.cloud_state = CloudState(
            model_state=global_state,
            edges=edges,
        )
    
    def run_local_round(
        self,
        *,
        model: nn.Module,
        criterion: nn.Module,
        device: str,
    ) -> None:
        """Execute one local round of training."""
        if self.cloud_state is None:
            raise RuntimeError("Must call initialize() first")
        
        self.current_local_round += 1
        decision = self.controller.decide(self.current_local_round)
        
        # Step 1: Local training on all devices
        all_devices = []
        for edge in self.cloud_state.edges:
            all_devices.extend(edge.devices)
        
        for device_state in all_devices:
            # Train local model
            new_state = train_local_model(
                model=model,
                initial_state=device_state.model_state,
                train_loader=device_state.data_loader,
                config=self.config.train_config,
            )
            device_state.model_state = new_state
        
        # Step 2: Edge aggregation (if needed)
        if decision.edge_aggregate:
            self._perform_edge_aggregation()
        
        # Step 3: Cloud aggregation (if needed)  
        if decision.cloud_aggregate:
            self._perform_cloud_aggregation(model, criterion, device)
            
    def _perform_edge_aggregation(self) -> None:
        """Perform edge-level aggregation."""
        for edge in self.cloud_state.edges:
            # Aggregate device models within this edge
            device_states = [d.model_state for d in edge.devices]
            edge.model_state = average_state_dicts(device_states)
            
            # Update device models with edge aggregate
            for device_state in edge.devices:
                device_state.model_state = edge.model_state
    
    def _perform_cloud_aggregation(
        self,
        model: nn.Module,
        criterion: nn.Module, 
        device: str,
    ) -> None:
        """Perform cloud-level aggregation with full AHFLP procedure."""
        # Step 1: Aggregate edge models
        edge_states = [e.model_state for e in self.cloud_state.edges]
        self.cloud_state.model_state = average_state_dicts(edge_states)
        
        # Step 2: Update all edge and device models
        for edge in self.cloud_state.edges:
            edge.model_state = self.cloud_state.model_state
            for device_state in edge.devices:
                device_state.model_state = self.cloud_state.model_state
        
        # Step 3: Parameter estimation (full AHFLP procedure)
        self._perform_parameter_estimation(model, criterion, device)
        
        # Step 4: Resource allocation optimization (P1-RA)
        self._perform_resource_allocation()
        
        # Step 5: Record interval metrics
        self._record_interval_metrics(model, criterion, device)
        
        # Step 6: Update AHFLP controller
        total_time, total_energy = self._compute_total_resource_usage()
        self.controller.update_interval(
            total_time_s=total_time,
            total_energy_j=total_energy,
        )
    
    def _perform_parameter_estimation(
        self,
        model: nn.Module,
        criterion: nn.Module,
        device: str,
    ) -> None:
        """Perform Device/Edge/Cloud parameter estimation."""
        device_results = []
        edge_results = []
        
        # Device estimation
        for edge in self.cloud_state.edges:
            for device_state in edge.devices:
                result = self.estimator.estimate_device_parameters(
                    device_id=device_state.device_id,
                    model=model,
                    global_state=self.cloud_state.model_state,
                    local_state=device_state.model_state,
                    data_loader=device_state.data_loader,
                    criterion=criterion,
                    device=device,
                )
                device_results.append(result)
        
        # Edge estimation  
        for edge in self.cloud_state.edges:
            # Compute device gradients for this edge
            device_gradients = {}
            for device_state in edge.devices:
                load_state_dict(model, device_state.model_state)
                gradients = self._compute_gradients(model, device_state.data_loader, criterion, device)
                device_gradients[device_state.device_id] = gradients
            
            # Compute edge gradient
            load_state_dict(model, edge.model_state)
            edge_gradient = self._compute_average_gradients(model, edge.devices, criterion, device)
            
            result = self.estimator.estimate_edge_parameters(
                edge_id=edge.edge_id,
                device_gradients=device_gradients,
                edge_gradient=edge_gradient,
            )
            edge_results.append(result)
        
        # Cloud estimation
        edge_gradients = {}
        for edge in self.cloud_state.edges:
            load_state_dict(model, edge.model_state)
            gradients = self._compute_average_gradients(model, edge.devices, criterion, device)
            edge_gradients[edge.edge_id] = gradients
        
        load_state_dict(model, self.cloud_state.model_state)
        cloud_gradient = self._compute_global_gradients(model, criterion, device)
        
        cloud_result = self.estimator.estimate_cloud_parameters(
            edge_gradients=edge_gradients,
            cloud_gradient=cloud_gradient,
        )
        
        # Update estimation state and controller
        convergence_params = self.estimator.update_estimates(
            device_results=device_results,
            edge_results=edge_results,
            cloud_result=cloud_result,
        )
        
        # Update learning rate in convergence parameters
        convergence_params.eta = self.config.train_config.learning_rate
        
        self.controller.update_convergence_parameters(convergence_params)
    
    def _perform_resource_allocation(self) -> None:
        """Perform convex resource allocation (P1-RA) for each edge."""
        current_decision = self.controller.decide(self.current_local_round)
        
        for edge in self.cloud_state.edges:
            # Solve P1-RA for this edge
            allocations = solve_edge_resource_allocation(
                edge=edge.resources,
                system_params=self.config.system_params,
                time_weight=0.5,  # λ_i^T from paper
                l1=current_decision.l1,
                l2=current_decision.l2,
            )
            
            # Update device allocations
            allocation_by_id = {a.device_id: a for a in allocations}
            for device_state in edge.devices:
                if device_state.device_id in allocation_by_id:
                    device_state.allocation = allocation_by_id[device_state.device_id]
    
    def _record_interval_metrics(
        self,
        model: nn.Module,
        criterion: nn.Module,
        device: str,
    ) -> None:
        """Record metrics for the current cloud interval."""
        # Evaluate current global model
        # Note: This would need a test loader - simplified for now
        current_decision = self.controller.decide(self.current_local_round)
        total_time, total_energy = self._compute_total_resource_usage()
        
        # Create interval record
        record = IntervalRecord(
            cloud_interval=self.controller.current_cloud_interval,
            local_round=self.current_local_round,
            l1=current_decision.l1,
            l2=current_decision.l2,
            loss=0.0,  # Would compute with test set
            accuracy=0.0,  # Would compute with test set
            total_time_s=total_time,
            total_energy_j=total_energy,
            aggregated_edges=len(self.cloud_state.edges),
            aggregated_devices=sum(len(e.devices) for e in self.cloud_state.edges),
        )
        
        self.records.append(record)
    
    def _compute_total_resource_usage(self) -> tuple[float, float]:
        """Compute total time and energy usage across all devices."""
        total_time = 0.0
        total_energy = 0.0
        
        for edge in self.cloud_state.edges:
            for device_state in edge.devices:
                if device_state.allocation:
                    total_time += device_state.allocation.total_time_s
                    total_energy += device_state.allocation.energy_j
        
        return total_time, total_energy
    
    def _compute_gradients(
        self,
        model: nn.Module,
        data_loader: DataLoader,
        criterion: nn.Module,
        device: str,
    ) -> Dict[str, torch.Tensor]:
        """Compute gradients for a single data loader."""
        model.train()
        model.zero_grad()
        
        total_samples = 0
        for inputs, targets in data_loader:
            inputs = inputs.to(device)
            targets = targets.to(device)
            
            outputs = model(inputs)
            loss = criterion(outputs, targets)
            
            batch_size = inputs.size(0)
            (loss * batch_size).backward()
            total_samples += batch_size
        
        # Extract gradients
        gradients = {}
        for name, param in model.named_parameters():
            if param.grad is not None:
                gradients[name] = param.grad.clone() / total_samples
        
        return gradients
    
    def _compute_average_gradients(
        self,
        model: nn.Module,
        devices: List[DeviceState],
        criterion: nn.Module,
        device: str,
    ) -> Dict[str, torch.Tensor]:
        """Compute average gradients across multiple devices."""
        if not devices:
            return {}
        
        all_gradients = []
        for device_state in devices:
            load_state_dict(model, device_state.model_state)
            gradients = self._compute_gradients(model, device_state.data_loader, criterion, device)
            all_gradients.append(gradients)
        
        # Average the gradients
        if not all_gradients:
            return {}
        
        avg_gradients = {}
        for key in all_gradients[0]:
            tensors = [grads[key] for grads in all_gradients]
            avg_gradients[key] = torch.stack(tensors).mean(dim=0)
        
        return avg_gradients
    
    def _compute_global_gradients(
        self,
        model: nn.Module,
        criterion: nn.Module,
        device: str,
    ) -> Dict[str, torch.Tensor]:
        """Compute global gradients across all devices."""
        all_devices = []
        for edge in self.cloud_state.edges:
            all_devices.extend(edge.devices)
        
        return self._compute_average_gradients(model, all_devices, criterion, device)