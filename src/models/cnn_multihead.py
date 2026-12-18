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
        normalize_input: bool | None = None,
    ) -> None:
        super().__init__()
        if backbone not in self._BACKBONES:
            raise ValueError(f"Backbone non pris en charge : {backbone}")
        self.image_size = image_size
        input_mean = (0.0, 0.0, 0.0)
        input_std = (1.0, 1.0, 1.0)
        self.normalize_input = False
        should_normalize = pretrained if normalize_input is None else normalize_input
        try:
            import timm
        except ImportError:
            self.backbone = _CompactBackbone()
            features = self.backbone.num_features
            # Keep the historical fallback behavior unless normalization is
            # explicitly requested by an inference configuration.
            self.normalize_input = bool(normalize_input) if normalize_input is not None else False
        else:
            self.backbone = timm.create_model(
                self._BACKBONES[backbone], pretrained=pretrained, num_classes=0, global_pool=""
            )
            features = self.backbone.num_features
            pretrained_cfg = getattr(self.backbone, "pretrained_cfg", {})
            self.normalize_input = bool(should_normalize)
            if self.normalize_input and isinstance(pretrained_cfg, dict):
                input_mean = tuple(pretrained_cfg.get("mean", (0.485, 0.456, 0.406)))
                input_std = tuple(pretrained_cfg.get("std", (0.229, 0.224, 0.225)))
        self.register_buffer(
            "_input_mean", torch.tensor(input_mean).view(1, 3, 1, 1), persistent=False
        )
        self.register_buffer(
            "_input_std", torch.tensor(input_std).view(1, 3, 1, 1), persistent=False
        )
        self.heads = nn.ModuleList([nn.Linear(features, num_classes) for _ in range(5)])

    def forward(self, image: torch.Tensor) -> torch.Tensor:
        """Retourne des logits de forme (B, 5, 10)."""
        if self.normalize_input:
            image = (image - self._input_mean) / self._input_std
        features = self.backbone(image)
        if features.ndim != 4:
            raise RuntimeError(
                "Le backbone doit conserver une carte de caractéristiques 4D ; "
                f"forme reçue : {tuple(features.shape)}"
            )
        position_features = (
            torch.nn.functional.adaptive_avg_pool2d(features, output_size=(1, len(self.heads)))
            .squeeze(2)
            .transpose(1, 2)
        )
        return torch.stack(
            [head(position_features[:, position]) for position, head in enumerate(self.heads)],
            dim=1,
        )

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
