"""
HFLEngineRAF — driver for the RAF baseline (Yang et al. [14], Appendix F).

RAF differs structurally from the uniform-mode engine:
  * Resources are randomly allocated *once* at training start (Section VI.B fn).
  * From that allocation, the per-device l1_{i,j} and per-edge l2_i are fixed
    by ``compute_raf_schedule`` (Appendix F Steps 1-4) and held for the run.
  * The schedule is *not* adaptive — RAF performs no parameter estimation.
  * Within one cloud interval, edge i runs l2_i edge rounds, each consisting
    of l1_{i,j} local epochs per device followed by an edge aggregation.
    Different edges may run a different number of edge rounds in the same
    cloud interval, but each edge's training is internally consistent.
  * The cloud aggregation closes the interval after all edges have finished
    their own l2_i rounds and uploaded.

Per-cloud-interval bookkeeping uses the closed-form bounds from RAFSchedule
together with the system model in ``resources.model``:

  T_interval = max_i ( l2_i · T^{round}_i + T_i^comm )    (Eq.22 generalised)
  E_{i,j}    = l2_i · ( E_{i,j}^comm + l1_{i,j} · E_{i,j}^comp )   (Eq.23 generalised)

Algorithm 1 lines 6-12 still apply: if T_interval > T^r or any device's
per-interval E exceeds its E^r, the run stops.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Callable, Dict, List, Optional

import torch
from torch import nn
from torch.utils.data import DataLoader

from src.controllers.fixed_schedule import FixedScheduleController
from src.controllers.raf import RAFSchedule, compute_raf_schedule
from src.hfl.engine import CloudContext, IntervalRecord
from src.hfl.parameters import (
    ParameterDict,
    clone_state_dict,
    deepcopy_state,
    load_state_dict,
    weighted_average_state_dicts,
)
from src.hfl.training import TrainConfig, train_local_model
from src.resources.allocation import random_allocation
from src.resources.model import (
    BITS_PER_MB,
    GIGA,
    MEGA,
    ChannelSpec,
    ResourceAllocation,
    backhaul_time_s,
    channel_gain,
)


class HFLEngineRAF:
    """Algorithm 1 + Appendix F driver."""

    def __init__(
        self,
        *,
        model_family: str,                       # SVM | CNN-MNIST | CNN-CIFAR
        cloud: CloudContext,
        channel: ChannelSpec,
        model_factory: Callable[[], nn.Module],
        device: str,
        loss_fn_factory: Callable[[], nn.Module],
        learning_rate: float,
        learning_rate_decay: float,
        initial_time_budget_s: float,
        initial_energy_budget_j: Dict[str, float],
        test_loader: DataLoader,
        rng: Optional[random.Random] = None,
    ) -> None:
        self.cloud = cloud
        self.channel = channel
        self.device = device
        self.test_loader = test_loader
        self._lr = learning_rate
        self._lr_decay = learning_rate_decay
        self._model_family = model_family

        self.model = model_factory().to(device)
        self.criterion = loss_fn_factory().to(device)

        # One-shot random allocation per Section VI.B footnote 2.
        self.rng = rng or random.Random()
        self.allocations: Dict[str, ResourceAllocation] = {}
        for e in cloud.edges:
            for a in random_allocation(
                edge=e.spec,
                devices=[d.spec for d in e.devices],
                rng=self.rng,
            ):
                self.allocations[a.device_id] = a

        # One-shot RAF schedule per Appendix F.
        self.schedule: RAFSchedule = compute_raf_schedule(
            devices=[d.spec for d in cloud.all_devices()],
            allocations=self.allocations,
            edges={e.spec.edge_id: e.spec for e in cloud.edges},
            channel=channel,
        )

        # Budget bookkeeping shares the FixedScheduleController API; the
        # l1/l2 fields on the controller are ignored — the engine reads from
        # ``self.schedule`` directly.
        self.controller = FixedScheduleController(
            l1=1,
            l2=1,
            initial_time_budget_s=initial_time_budget_s,
            initial_energy_budget_j=initial_energy_budget_j,
        )

        # Parameter state
        self.cloud_state: ParameterDict = clone_state_dict(self.model)
        self.edge_states: Dict[str, ParameterDict] = {
            e.spec.edge_id: deepcopy_state(self.cloud_state) for e in cloud.edges
        }
        self.device_states: Dict[str, ParameterDict] = {
            d.spec.device_id: deepcopy_state(self.cloud_state)
            for e in cloud.edges
            for d in e.devices
        }

    # ----- public entry --------------------------------------------------

    def run(self, *, max_intervals: Optional[int] = None) -> List[IntervalRecord]:
        records: List[IntervalRecord] = []
        eta = self._lr

        while not self.controller.is_exhausted():
            if max_intervals is not None and len(records) >= max_intervals:
                break

            cloud_time, device_energies = self._compute_interval_costs()
            if cloud_time > self.controller.remaining_time_s:
                break
            if any(e > self.controller.remaining_energy_j[d] for d, e in device_energies.items()):
                break

            # One cloud interval — run each edge's l2_i edge rounds independently
            for edge_ctx in self.cloud.edges:
                l2_i = self.schedule.l2_per_edge[edge_ctx.spec.edge_id]
                for _ in range(l2_i):
                    self._train_edge_round(edge_ctx, eta)
                    self._edge_aggregate_one(edge_ctx, broadcast_back=True)

            # Cloud aggregation closes the interval
            self._cloud_aggregate()
            test_loss, test_acc = self._evaluate()

            self.controller.consume_interval_resources(
                cloud_interval_time_s=cloud_time,
                device_energies_j=device_energies,
            )
            self._broadcast_global()

            records.append(
                IntervalRecord(
                    cloud_interval=self.controller.cloud_interval,
                    l1=int(round(sum(self.schedule.l1_per_device.values()) / len(self.schedule.l1_per_device))),
                    l2=int(round(sum(self.schedule.l2_per_edge.values()) / len(self.schedule.l2_per_edge))),
                    interval_time_s=cloud_time,
                    interval_energy_total_j=float(sum(device_energies.values())),
                    interval_energy_per_device_j=dict(device_energies),
                    test_loss=test_loss,
                    test_accuracy=test_acc,
                    learning_rate=eta,
                    rho=float("nan"),
                    beta=float("nan"),
                    delta=float("nan"),
                    Delta=float("nan"),
                    next_l1=int(round(sum(self.schedule.l1_per_device.values()) / len(self.schedule.l1_per_device))),
                    next_l2=int(round(sum(self.schedule.l2_per_edge.values()) / len(self.schedule.l2_per_edge))),
                    resource_policy="random",
                    p1ra_objective=None,
                    p1ra_solver_status=None,
                )
            )
            eta *= self._lr_decay

        return records

    # ----- per-interval cost (T_interval and E_{i,j}) --------------------

    def _compute_interval_costs(self) -> tuple[float, Dict[str, float]]:
        """T_interval = max_i (l2_i · T^{round}_i + T_i^comm); E per Eq.23 generalised."""
        cloud_time = 0.0
        device_energies: Dict[str, float] = {}
        for edge_ctx in self.cloud.edges:
            edge_id = edge_ctx.spec.edge_id
            l2_i = self.schedule.l2_per_edge[edge_id]
            t_round = self.schedule.edge_round_time_s[edge_id]
            t_backhaul = backhaul_time_s(edge_ctx.spec, edge_ctx.devices[0].spec.model_size_mb)
            edge_total = l2_i * t_round + t_backhaul
            cloud_time = max(cloud_time, edge_total)
            for d in edge_ctx.devices:
                a = self.allocations[d.spec.device_id]
                l1_ij = self.schedule.l1_per_device[d.spec.device_id]
                h = channel_gain(d.spec.distance_m)
                snr = d.spec.tx_power_w * h / self.channel.noise_power_w
                log_factor = math.log2(1.0 + snr)
                t_comm = (d.spec.model_size_mb * BITS_PER_MB) / (a.bandwidth_mhz * MEGA * log_factor)
                e_comm = d.spec.tx_power_w * t_comm
                e_comp = (
                    d.spec.kappa
                    * d.spec.cycles_per_sample_g
                    * d.spec.num_samples
                    * (a.cpu_freq_ghz ** 2)
                    * (GIGA ** 3)
                )
                device_energies[d.spec.device_id] = l2_i * (e_comm + l1_ij * e_comp)
        return cloud_time, device_energies

    # ----- training / aggregation ---------------------------------------

    def _train_edge_round(self, edge_ctx, lr: float) -> None:
        """One edge round at edge i: each device j trains for its own l1_{i,j} epochs."""
        for d in edge_ctx.devices:
            l1_ij = self.schedule.l1_per_device[d.spec.device_id]
            cfg = TrainConfig(
                architecture_name="",
                learning_rate=lr,
                device=self.device,
                local_epochs=l1_ij,
                model_family=self._model_family,
            )
            new_state = train_local_model(
                model=self.model,
                initial_state=self.device_states[d.spec.device_id],
                train_loader=d.data_loader,
                config=cfg,
            )
            self.device_states[d.spec.device_id] = new_state

    def _edge_aggregate_one(self, edge_ctx, *, broadcast_back: bool) -> None:
        states = [self.device_states[d.spec.device_id] for d in edge_ctx.devices]
        weights = [float(d.spec.num_samples) for d in edge_ctx.devices]
        new_state = weighted_average_state_dicts(states, weights)
        self.edge_states[edge_ctx.spec.edge_id] = new_state
        if broadcast_back:
            for d in edge_ctx.devices:
                self.device_states[d.spec.device_id] = deepcopy_state(new_state)

    def _cloud_aggregate(self) -> None:
        states = [self.edge_states[e.spec.edge_id] for e in self.cloud.edges]
        weights = [float(sum(d.spec.num_samples for d in e.devices)) for e in self.cloud.edges]
        self.cloud_state = weighted_average_state_dicts(states, weights)

    def _broadcast_global(self) -> None:
        for e in self.cloud.edges:
            self.edge_states[e.spec.edge_id] = deepcopy_state(self.cloud_state)
            for d in e.devices:
                self.device_states[d.spec.device_id] = deepcopy_state(self.cloud_state)

    # ----- evaluation ---------------------------------------------------

    def _evaluate(self) -> tuple[float, float]:
        load_state_dict(self.model, self.cloud_state)
        self.model.eval()
        total_loss = 0.0
        total_correct = 0
        total_samples = 0
        with torch.no_grad():
            for inputs, targets in self.test_loader:
                inputs = inputs.to(self.device)
                targets = targets.to(self.device)
                outputs = self.model(inputs)
                loss = self.criterion(outputs, targets)
                bsz = targets.size(0)
                total_loss += loss.item() * bsz
                total_correct += (outputs.argmax(dim=1) == targets).sum().item()
                total_samples += bsz
        n = max(total_samples, 1)
        return total_loss / n, total_correct / n
