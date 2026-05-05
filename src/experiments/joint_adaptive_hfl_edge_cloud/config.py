from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


EXPERIMENT_ID = "2026-04-07_16-48_v01_joint-adaptive-hfl-edge-cloud"


@dataclass(frozen=True)
class Preset:
    name: str
    model_family: str
    data_distribution: str
    total_devices: int
    total_edges: int
    local_samples_per_device: int
    l1: int
    l2: int
    phi: float
    t_max_s: float
    lambda_time: float
    model_size_mb: float
    cycles_giga: float
    uplink_rate_mbps: float
    architecture_name: str
    notes: str


def artifact_dir(repo_root: Path) -> Path:
    return repo_root / "docs" / "experiments" / EXPERIMENT_ID


PRESETS = {
    "fig3": Preset(
        name="fig3",
        model_family="SVM",
        data_distribution="Edge-IID/Edge-NIID",
        total_devices=50,
        total_edges=5,
        local_samples_per_device=1200,
        l1=10,
        l2=10,
        phi=10.0,
        t_max_s=60.0,
        lambda_time=0.5,
        model_size_mb=0.25,
        cycles_giga=1e-5,
        uplink_rate_mbps=0.75,
        architecture_name="LinearSVM",
        notes="Source-backed setup target for Figure 3.",
    ),
    "fig5": Preset(
        name="fig5",
        model_family="CNN-MNIST",
        data_distribution="Edge-IID/Edge-NIID",
        total_devices=50,
        total_edges=5,
        local_samples_per_device=1200,
        l1=10,
        l2=10,
        phi=10.0,
        t_max_s=600.0,
        lambda_time=0.5,
        model_size_mb=2.5,
        cycles_giga=1e-4,
        uplink_rate_mbps=0.75,
        architecture_name="McMahanCNNMnist",
        notes="Source-backed setup target for Figure 5.",
    ),
    "fig7": Preset(
        name="fig7",
        model_family="CNN-MNIST",
        data_distribution="Edge-IID/Edge-NIID",
        total_devices=50,
        total_edges=5,
        local_samples_per_device=1200,
        l1=10,
        l2=10,
        phi=10.0,
        t_max_s=600.0,
        lambda_time=0.5,
        model_size_mb=2.5,
        cycles_giga=1e-4,
        uplink_rate_mbps=0.75,
        architecture_name="McMahanCNNMnist",
        notes="Source-backed setup target for Figure 7.",
    ),
    "table2": Preset(
        name="table2",
        model_family="CNN-CIFAR",
        data_distribution="Device-NIID",
        total_devices=10,
        total_edges=5,
        local_samples_per_device=1200,
        l1=10,
        l2=10,
        phi=0.1,
        t_max_s=600.0,
        lambda_time=0.5,
        model_size_mb=1.8,
        cycles_giga=9e-5,
        uplink_rate_mbps=0.75,
        architecture_name="SuClientSelectionCifar",
        notes="Source-backed setup target for Table II.",
    ),
    "smoke": Preset(
        name="smoke",
        model_family="SVM",
        data_distribution="Edge-IID",
        total_devices=10,
        total_edges=2,
        local_samples_per_device=120,
        l1=2,
        l2=2,
        phi=10.0,
        t_max_s=30.0,
        lambda_time=0.5,
        model_size_mb=0.25,
        cycles_giga=1e-5,
        uplink_rate_mbps=0.75,
        architecture_name="LinearSVM",
        notes="Non-claim smoke preset for local orchestration checks.",
    ),
}
