"""ViT multi-têtes avec interpolation explicite des embeddings de position."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import torch
from torch import nn
from torch.nn import functional as F

from src.models.base import BaseReader, Reading, image_to_tensor, reading_from_logits


class _TinyVisionTransformer(nn.Module):
    """Encodeur de secours compact pour les tests hors-ligne."""

    def __init__(self, dimension: int = 128, patch_size: int = 16) -> None:
        super().__init__()
        self.patch_size = patch_size
        self.projection = nn.Conv2d(3, dimension, patch_size, stride=patch_size)
        self.class_token = nn.Parameter(torch.zeros(1, 1, dimension))
        self.position = nn.Parameter(torch.zeros(1, 197, dimension))
        layer = nn.TransformerEncoderLayer(
            dimension, 4, dimension * 2, batch_first=True, norm_first=True
        )
        self.blocks = nn.TransformerEncoder(layer, num_layers=2)
        self.norm = nn.LayerNorm(dimension)
        self.dimension = dimension
        nn.init.trunc_normal_(self.position, std=0.02)

    def forward(self, image: torch.Tensor) -> torch.Tensor:
        patches = self.projection(image).flatten(2).transpose(1, 2)
        height = image.shape[-2] // self.patch_size
        width = image.shape[-1] // self.patch_size
        base = self.position[:, 1:].transpose(1, 2).reshape(1, self.dimension, 14, 14)
        positions = F.interpolate(base, (height, width), mode="bicubic", align_corners=False)
        positions = positions.flatten(2).transpose(1, 2)
        tokens = torch.cat(
            (self.class_token.expand(image.shape[0], -1, -1), patches), dim=1
        )
        tokens = torch.cat((tokens[:, :1] + self.position[:, :1], tokens[:, 1:] + positions), dim=1)
        return self.norm(self.blocks(tokens))


class _TimmVisionTransformer(nn.Module):
    """Adaptateur timm qui interpole la grille positionnelle aux dimensions d'entrée."""

    def __init__(self, name: str, pretrained: bool) -> None:
        super().__init__()
        import timm

        self.model = timm.create_model(name, pretrained=pretrained, num_classes=0)
        self.dimension = self.model.num_features
        self.num_prefix_tokens = self.model.num_prefix_tokens
        self.model.patch_embed.strict_img_size = False

    def forward(self, image: torch.Tensor) -> torch.Tensor:
        model = self.model
        patches = model.patch_embed(image)
        if patches.ndim == 4:
            patches = patches.flatten(1, 2)
        position = model.pos_embed
        prefix = position[:, : self.num_prefix_tokens]
        grid_position = position[:, self.num_prefix_tokens :]
        base_height, base_width = model.patch_embed.grid_size
        height, width = image.shape[-2] // model.patch_embed.patch_size[0], (
            image.shape[-1] // model.patch_embed.patch_size[1]
        )
        grid_position = grid_position.transpose(1, 2).reshape(
            1, self.dimension, base_height, base_width
        )
        grid_position = F.interpolate(
            grid_position, size=(height, width), mode="bicubic", align_corners=False
        )
        grid_position = grid_position.flatten(2).transpose(1, 2)
        if self.num_prefix_tokens:
            prefix_tokens = model.cls_token.expand(image.shape[0], -1, -1)
            tokens = torch.cat((prefix_tokens, patches), dim=1)
            tokens = torch.cat((tokens[:, : self.num_prefix_tokens] + prefix, tokens[:, self.num_prefix_tokens :] + grid_position), dim=1)
        else:
            tokens = patches + grid_position
        tokens = model.pos_drop(tokens)
        tokens = model.blocks(tokens)
        return model.norm(tokens)


def _create_encoder(name: str, pretrained: bool) -> nn.Module:
    try:
        return _TimmVisionTransformer(name, pretrained)
    except ImportError:
        if pretrained:
            raise RuntimeError("Le pré-entraînement ViT requiert timm et un accès aux poids.")
        return _TinyVisionTransformer()


class ViTMultiHeadReader(nn.Module, BaseReader):
    """Lecteur ViT avec cinq têtes de classification indépendantes."""

    def __init__(
        self,
        backbone: str = "vit_tiny_patch16_224",
        pretrained: bool = False,
        num_classes: int = 10,
        image_size: tuple[int, int] = (64, 224),
    ) -> None:
        super().__init__()
        self.image_size = image_size
        self.encoder = _create_encoder(backbone, pretrained)
        dimension = getattr(self.encoder, "dimension", 128)
        self.heads = nn.ModuleList([nn.Linear(dimension, num_classes) for _ in range(5)])

    def forward(self, image: torch.Tensor) -> torch.Tensor:
        """Retourne des logits de forme (B, 5, 10)."""
        tokens = self.encoder(image)
        if isinstance(self.encoder, _TimmVisionTransformer) and self.encoder.num_prefix_tokens:
            tokens = tokens[:, self.encoder.num_prefix_tokens :]
        pooled = tokens.mean(dim=1)
        return torch.stack([head(pooled) for head in self.heads], dim=1)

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
