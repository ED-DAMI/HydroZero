"""CNN multi-têtes, avec backbone timm et solution compacte hors-ligne."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import torch
from torch import nn

from src.models.base import BaseReader, Reading, image_to_tensor, reading_from_logits


class _CompactBackbone(nn.Module):
    """Extracteur léger utilisé quand timm n'est pas disponible."""

    def __init__(self) -> None:
        super().__init__()
        self.features = nn.Sequential(
            nn.Conv2d(3, 32, 3, stride=2, padding=1),
            nn.BatchNorm2d(32),
            nn.ReLU(inplace=True),
            nn.Conv2d(32, 64, 3, stride=2, padding=1),
            nn.BatchNorm2d(64),
            nn.ReLU(inplace=True),
            nn.Conv2d(64, 128, 3, stride=2, padding=1),
            nn.BatchNorm2d(128),
            nn.ReLU(inplace=True),
            nn.AdaptiveAvgPool2d(1),
        )
        self.num_features = 128

    def forward(self, image: torch.Tensor) -> torch.Tensor:
        return self.features(image).flatten(1)


class CNNMultiHeadReader(nn.Module, BaseReader):
    """Lecteur ResNet/EfficientNet/MobileNet avec une tête par chiffre."""

    _BACKBONES = {
        "resnet18": "resnet18",
        "efficientnet_b0": "efficientnet_b0",
        "mobilenetv3": "mobilenetv3_small_100",
    }

    def __init__(
        self,
        backbone: str = "resnet18",
        pretrained: bool = False,
        num_classes: int = 10,
        image_size: tuple[int, int] = (64, 224),
    ) -> None:
        super().__init__()
        if backbone not in self._BACKBONES:
            raise ValueError(f"Backbone non pris en charge : {backbone}")
        self.image_size = image_size
        try:
            import timm
        except ImportError:
            self.backbone = _CompactBackbone()
            features = self.backbone.num_features
        else:
            self.backbone = timm.create_model(
                self._BACKBONES[backbone], pretrained=pretrained, num_classes=0
            )
            features = self.backbone.num_features
        self.heads = nn.ModuleList([nn.Linear(features, num_classes) for _ in range(5)])

    def forward(self, image: torch.Tensor) -> torch.Tensor:
        """Retourne des logits de forme (B, 5, 10)."""
        features = self.backbone(image)
        if features.ndim > 2:
            features = torch.nn.functional.adaptive_avg_pool2d(features, 1).flatten(1)
        return torch.stack([head(features) for head in self.heads], dim=1)

    @torch.inference_mode()
    def predict(self, image: Any) -> Reading:
        """Prédit l'index depuis une image."""
        self.eval()
        tensor = image_to_tensor(image, self.image_size).to(next(self.parameters()).device)
        return reading_from_logits(self(tensor))

    def load(self, path: str | Path) -> None:
        """Charge les paramètres d'un checkpoint."""
        state = torch.load(path, map_location="cpu", weights_only=True)
        self.load_state_dict(state.get("model", state))
