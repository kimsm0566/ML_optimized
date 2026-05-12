from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

import torch
from torch.utils.data import DataLoader, Dataset, Subset
from torchvision import datasets, transforms

from src.experiments.joint_adaptive_hfl_edge_cloud.config import Preset


@dataclass(frozen=True)
class DatasetBundle:
    train_dataset: Dataset
    test_dataset: Dataset
    input_channels: int
    num_classes: int


def load_dataset_bundle(dataset_name: str, root: Path) -> DatasetBundle:
    root.mkdir(parents=True, exist_ok=True)
    if dataset_name == "MNIST":
        transform = transforms.Compose(
            [
                transforms.ToTensor(),
                transforms.Normalize((0.1307,), (0.3081,)),
            ]
        )
        train = datasets.MNIST(root=str(root), train=True, download=True, transform=transform)
        test = datasets.MNIST(root=str(root), train=False, download=True, transform=transform)
        return DatasetBundle(train_dataset=train, test_dataset=test, input_channels=1, num_classes=10)

    if dataset_name == "CIFAR-10":
        transform = transforms.Compose(
            [
                transforms.ToTensor(),
                transforms.Normalize((0.4914, 0.4822, 0.4465), (0.2470, 0.2435, 0.2616)),
            ]
        )
        train = datasets.CIFAR10(root=str(root), train=True, download=True, transform=transform)
        test = datasets.CIFAR10(root=str(root), train=False, download=True, transform=transform)
        return DatasetBundle(train_dataset=train, test_dataset=test, input_channels=3, num_classes=10)

    raise ValueError(f"Unsupported dataset: {dataset_name}")


def dataset_name_for_model(model_family: str) -> str:
    if model_family in {"SVM", "CNN-MNIST"}:
        return "MNIST"
    if model_family == "CNN-CIFAR":
        return "CIFAR-10"
    raise ValueError(f"Unsupported model family: {model_family}")


def make_test_loader(bundle: DatasetBundle, batch_size: int, max_batches: int | None = None) -> DataLoader:
    if max_batches is None:
        return DataLoader(bundle.test_dataset, batch_size=batch_size, shuffle=False)
    limited_indices = list(range(min(len(bundle.test_dataset), batch_size * max_batches)))
    subset = Subset(bundle.test_dataset, limited_indices)
    return DataLoader(subset, batch_size=batch_size, shuffle=False)


def build_device_loaders(
    preset: Preset,
    bundle: DatasetBundle,
    batch_size: int,
    seed: int,
    sample_cap: int | None = None,
) -> dict[str, DataLoader]:
    device_indices = partition_training_data(
        preset=preset,
        labels=_labels_from_dataset(bundle.train_dataset),
        seed=seed,
        sample_cap=sample_cap,
    )
    return {
        device_id: DataLoader(Subset(bundle.train_dataset, indices), batch_size=batch_size, shuffle=True)
        for device_id, indices in device_indices.items()
    }


def partition_training_data(
    *,
    preset: Preset,
    labels: list[int],
    seed: int,
    sample_cap: int | None = None,
) -> dict[str, list[int]]:
    generator = torch.Generator().manual_seed(seed)
    total_devices = preset.total_devices
    total_edges = preset.total_edges
    device_ids = [f"device-{idx}" for idx in range(total_devices)]
    devices_per_edge = max(total_devices // total_edges, 1)
    target_samples = sample_cap or preset.local_samples_per_device

    by_class: dict[int, list[int]] = defaultdict(list)
    for index, label in enumerate(labels):
        by_class[int(label)].append(index)
    for indices in by_class.values():
        perm = torch.randperm(len(indices), generator=generator).tolist()
        shuffled = [indices[idx] for idx in perm]
        indices[:] = shuffled

    cursors = {klass: 0 for klass in by_class}

    def take_from_class(klass: int, count: int, allow_replacement: bool) -> list[int]:
        available = by_class[klass]
        if not available:
            raise ValueError(f"class {klass} has no samples")
        cursor = cursors[klass]
        if cursor + count <= len(available):
            selected = available[cursor : cursor + count]
            cursors[klass] = cursor + count
            return selected
        if not allow_replacement:
            selected = available[cursor:]
            cursors[klass] = len(available)
            return selected
        extra_count = count
        choices = torch.randint(0, len(available), (extra_count,), generator=generator).tolist()
        return [available[idx] for idx in choices]

    partitions: dict[str, list[int]] = {}
    if preset.data_distribution == "Edge-IID":
        for edge_idx in range(total_edges):
            class_cycle = list(range(10))
            for offset in range(devices_per_edge):
                device_id = device_ids[(edge_idx * devices_per_edge) + offset]
                klass = class_cycle[offset % 10]
                partitions[device_id] = take_from_class(klass, target_samples, allow_replacement=True)
        return partitions

    if preset.data_distribution == "Edge-NIID":
        # Maximum-separation class assignment for 5 edges (standard for all paper experiments).
        # F&R [8] and Su et al. both say "each edge 10 clients with 5 classes, edges non-IID."
        # Key fix: edge 0 and edge 1 are COMPLETELY DISJOINT ({0-4} vs {5-9}),
        # which creates maximum edge-level gradient divergence (Δ) and matches
        # the paper's observed Edge-NIID scale (loss 2.8-3.2, acc 0.35-0.50).
        # With the old stride-2 rotation, adjacent edges shared 3 classes, keeping Δ too small.
        _NIID_5EDGE = [
            [0, 1, 2, 3, 4],   # edge 0: lower 5 classes only
            [5, 6, 7, 8, 9],   # edge 1: upper 5 classes only  (0 overlap with edge 0)
            [0, 2, 5, 7, 9],   # edge 2: mix (2 overlap with 0, 3 with 1, 0 with 3)
            [1, 3, 4, 6, 8],   # edge 3: mix (3 overlap with 0, 2 with 1, 0 with 2)
            [2, 4, 5, 7, 8],   # edge 4: mix (2 overlap with 0, 3 with 1)
        ]
        for edge_idx in range(total_edges):
            if total_edges == 5:
                edge_classes = _NIID_5EDGE[edge_idx]
            else:
                # Fallback for non-standard edge counts: larger stride for less overlap
                stride = max(2, 10 // total_edges)
                start = (edge_idx * stride) % 10
                edge_classes = [(start + shift) % 10 for shift in range(5)]
            for offset in range(devices_per_edge):
                device_id = device_ids[(edge_idx * devices_per_edge) + offset]
                klass = edge_classes[offset % len(edge_classes)]
                partitions[device_id] = take_from_class(klass, target_samples, allow_replacement=True)
        return partitions

    if preset.data_distribution == "Device-NIID":
        base_probs = torch.ones(10)
        for device_id in device_ids:
            class_counts = torch.multinomial(base_probs, target_samples, replacement=True, generator=generator)
            counts_per_class = torch.bincount(class_counts, minlength=10)
            indices: list[int] = []
            for klass, count in enumerate(counts_per_class.tolist()):
                if count:
                    indices.extend(take_from_class(klass, count, allow_replacement=True))
            partitions[device_id] = indices
        return partitions

    raise ValueError(f"Unsupported data distribution: {preset.data_distribution}")


def _labels_from_dataset(dataset: Dataset) -> list[int]:
    targets = getattr(dataset, "targets")
    if isinstance(targets, torch.Tensor):
        return targets.tolist()
    return [int(label) for label in targets]
