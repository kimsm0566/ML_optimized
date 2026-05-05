from __future__ import annotations

import torch
from torch import nn


class LinearSVM(nn.Module):
    """Minimal linear classifier for the paper's SVM path."""

    def __init__(self, input_dim: int = 28 * 28, num_classes: int = 10) -> None:
        super().__init__()
        self.classifier = nn.Linear(input_dim, num_classes)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = x.view(x.size(0), -1)
        return self.classifier(x)


class McMahanCNNMnist(nn.Module):
    """
    Reference [2] CNN from "Communication-Efficient Learning of Deep Networks from Decentralized Data"
    
    Architecture from SOURCE_EXTRACTION.md:
    - Two 5x5 convolution layers (32, 64 channels)  
    - Each conv followed by 2x2 max pooling
    - Fully connected layer with 512 units
    - ReLU activation
    - Final softmax output layer
    """

    def __init__(self, num_classes: int = 10) -> None:
        super().__init__()
        self.conv1 = nn.Conv2d(1, 32, kernel_size=5, padding=0)
        self.pool1 = nn.MaxPool2d(kernel_size=2, stride=2)
        self.conv2 = nn.Conv2d(32, 64, kernel_size=5, padding=0)
        self.pool2 = nn.MaxPool2d(kernel_size=2, stride=2)
        
        # Calculate the size after convolutions and pooling
        # MNIST: 28x28 -> conv5 -> 24x24 -> pool2 -> 12x12 -> conv5 -> 8x8 -> pool2 -> 4x4
        self.fc1 = nn.Linear(64 * 4 * 4, 512)
        self.fc2 = nn.Linear(512, num_classes)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = self.pool1(torch.relu(self.conv1(x)))
        x = self.pool2(torch.relu(self.conv2(x)))
        x = x.view(x.size(0), -1)  # Flatten
        x = torch.relu(self.fc1(x))
        x = self.fc2(x)  # No softmax here - handled by loss function
        return x


class SuClientSelectionMnist(nn.Module):
    """
    Reference [38] MNIST model from "Client Selection for Mobile Edge Computing-Assisted Hierarchical Federated Learning"
    
    Architecture from SOURCE_EXTRACTION.md:
    - Fully connected (784 x 256)
    - Dropout p = 0.5  
    - Fully connected (256 x 10)
    - Softmax
    - ReLU activation used after all fully connected layers
    """

    def __init__(self, num_classes: int = 10, dropout_p: float = 0.5) -> None:
        super().__init__()
        self.fc1 = nn.Linear(28 * 28, 256)  # 784 x 256
        self.dropout = nn.Dropout(p=dropout_p)
        self.fc2 = nn.Linear(256, num_classes)  # 256 x 10

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = x.view(x.size(0), -1)  # Flatten to 784
        x = torch.relu(self.fc1(x))  # ReLU after FC layer
        x = self.dropout(x)
        x = self.fc2(x)  # No softmax - handled by loss function
        return x


class SuClientSelectionCifar(nn.Module):
    """
    Reference [38] CIFAR-10 model from "Client Selection for Mobile Edge Computing-Assisted Hierarchical Federated Learning"
    
    Architecture from SOURCE_EXTRACTION.md:
    - Convolution filters 32, kernel (3, 3)
    - Max-pool (2, 2)
    - Convolution filters 64, kernel (3, 3) 
    - Max-pool (2, 2)
    - Convolution filters 128, kernel (3, 3)
    - Max-pool (2, 2)
    - Fully connected (512 x 128)
    - Dropout p = 0.5
    - Fully connected (128 x 10)
    - Softmax
    - ReLU activation used after all fully connected layers
    """

    def __init__(self, num_classes: int = 10, dropout_p: float = 0.5) -> None:
        super().__init__()
        self.conv1 = nn.Conv2d(3, 32, kernel_size=3, padding=0)
        self.pool1 = nn.MaxPool2d(kernel_size=2, stride=2)
        self.conv2 = nn.Conv2d(32, 64, kernel_size=3, padding=0)
        self.pool2 = nn.MaxPool2d(kernel_size=2, stride=2)
        self.conv3 = nn.Conv2d(64, 128, kernel_size=3, padding=0)
        self.pool3 = nn.MaxPool2d(kernel_size=2, stride=2)
        
        # Calculate size after convolutions and pooling
        # CIFAR: 32x32 -> conv3 -> 30x30 -> pool2 -> 15x15 -> conv3 -> 13x13 -> pool2 -> 6x6 -> conv3 -> 4x4 -> pool2 -> 2x2
        self.fc1 = nn.Linear(128 * 2 * 2, 128)  # (512 x 128) as per paper
        self.dropout = nn.Dropout(p=dropout_p)
        self.fc2 = nn.Linear(128, num_classes)  # (128 x 10)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = self.pool1(torch.relu(self.conv1(x)))
        x = self.pool2(torch.relu(self.conv2(x))) 
        x = self.pool3(torch.relu(self.conv3(x)))
        x = x.view(x.size(0), -1)  # Flatten
        x = torch.relu(self.fc1(x))  # ReLU after FC layer
        x = self.dropout(x)
        x = self.fc2(x)  # No softmax - handled by loss function
        return x


MODEL_REGISTRY = {
    "LinearSVM": LinearSVM,
    "McMahanCNNMnist": McMahanCNNMnist,
    "SuClientSelectionMnist": SuClientSelectionMnist,
    "SuClientSelectionCifar": SuClientSelectionCifar,
}
