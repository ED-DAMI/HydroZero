"""ViT avec cinq requêtes apprenables et cartes d'attention interprétables."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import torch
from torch import nn

from src.models.base import BaseReader, Reading, image_to_tensor, reading_from_logits
from src.models.vit_multihead import _create_encoder, _TimmVisionTransformer


class ViTQueriesReader(nn.Module, BaseReader):
    """Lecteur DETR-like : une requête apprend à lire chaque roue."""

    def __init__(
        self,
        backbone: str = "vit_tiny_patch16_224",
        pretrained: bool = False,
        num_classes: int = 10,
        image_size: tuple[int, int] = (64, 224),
        num_heads: int = 4,
    ) -> None:
        super().__init__()
        self.image_size = image_size
        self.encoder = _create_encoder(backbone, pretrained)
        dimension = getattr(self.encoder, "dimension", 128)
        if dimension % num_heads:
            num_heads = 4 if dimension % 4 == 0 else 1
        self.queries = nn.Parameter(torch.randn(1, 5, dimension) * 0.02)
        self.cross_attention = nn.MultiheadAttention(
            dimension, num_heads, batch_first=True
        )
        self.heads = nn.ModuleList([nn.Linear(dimension, num_classes) for _ in range(5)])
        self.attention_maps: torch.Tensor | None = None

    def forward(self, image: torch.Tensor) -> torch.Tensor:
        """Retourne des logits (B, 5, 10) et mémorise l'attention des requêtes."""
        tokens = self.encoder(image)
        if isinstance(self.encoder, _TimmVisionTransformer) and self.encoder.num_prefix_tokens:
            tokens = tokens[:, self.encoder.num_prefix_tokens :]
        queries = self.queries.expand(image.shape[0], -1, -1)
        attended, weights = self.cross_attention(
            queries, tokens, tokens, need_weights=True, average_attn_weights=False
        )
        self.attention_maps = weights.detach()
        return torch.stack(
            [head(attended[:, position]) for position, head in enumerate(self.heads)], dim=1
        )

    @torch.inference_mode()
    def predict(self, image: Any) -> Reading:
        """Prédit l'index et conserve les cartes d'attention sur l'instance."""
        self.eval()
        tensor = image_to_tensor(image, self.image_size).to(next(self.parameters()).device)
        return reading_from_logits(self(tensor))

    def load(self, path: str | Path) -> None:
        """Charge les paramètres d'un checkpoint."""
        state = torch.load(path, map_location="cpu", weights_only=True)
        self.load_state_dict(state.get("model", state))
