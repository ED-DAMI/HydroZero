from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import torch
from PIL import Image
from torch import nn
from torchvision import transforms as T

CHAR_MAPPING = "0123456789_"
IMAGE_SIZE = (64, 224)


@dataclass(frozen=True)
class WalidViTPrediction:
    text: str
    raw_characters: str
    class_indices: list[int]
    position_scores: list[float]
    class_probabilities: list[list[float]]
    logits: list[list[float]]
    confidence: float

    def as_metadata(self) -> dict[str, Any]:
        return {
            "reading_length": len(self.text),
            "raw_characters": self.raw_characters,
            "class_indices": self.class_indices,
            "class_mapping": CHAR_MAPPING,
            "position_scores": self.position_scores,
            "class_probabilities": self.class_probabilities,
            "logits": self.logits,
            "confidence_semantics": (
                "Mean of six maximum softmax scores; uncalibrated model score, "
                "not a probability of correctness."
            ),
        }


class ViTMultiTetes(nn.Module):
    """Exact six-head architecture from Walid's executed notebook."""

    def __init__(self) -> None:
        super().__init__()
        import timm

        self.vit = timm.create_model(
            "vit_small_patch16_224", pretrained=False, num_classes=0, img_size=IMAGE_SIZE
        )
        self.tetes = nn.ModuleList([nn.Linear(self.vit.num_features, 11) for _ in range(6)])

    def forward(self, image: torch.Tensor) -> torch.Tensor:
        tokens = self.vit.forward_features((image - 0.5) / 0.5)
        pooled = tokens[:, self.vit.num_prefix_tokens :].mean(dim=1)
        return torch.stack([head(pooled) for head in self.tetes], dim=1)


def decode_walid_logits(logits: torch.Tensor) -> WalidViTPrediction:
    if logits.ndim != 3 or tuple(logits.shape[1:]) != (6, 11):
        raise ValueError(f"Expected logits shaped (B, 6, 11), got {tuple(logits.shape)}.")
    probabilities = logits.softmax(dim=-1)
    scores, classes = probabilities.max(dim=-1)
    indices = [int(value) for value in classes[0].tolist()]
    raw = "".join(CHAR_MAPPING[index] for index in indices)
    text = raw.rstrip("_")
    if not text.isdigit() or len(text) not in (5, 6):
        raise ValueError(f"Unsupported decoded meter reading: {raw!r}")
    position_scores = [float(value) for value in scores[0].tolist()]
    return WalidViTPrediction(
        text=text,
        raw_characters=raw,
        class_indices=indices,
        position_scores=position_scores,
        class_probabilities=[[float(value) for value in row] for row in probabilities[0].tolist()],
        logits=[[float(value) for value in row] for row in logits[0].tolist()],
        confidence=sum(position_scores) / 6,
    )


class WalidViTReader:
    """Strict checkpoint load with the notebook's PIL Resize + ToTensor evaluation path."""

    def __init__(self, checkpoint: str | Path) -> None:
        self.model = ViTMultiTetes()
        state = torch.load(checkpoint, map_location="cpu", weights_only=True)
        if not isinstance(state, dict) or not isinstance(state.get("model"), dict):
            raise ValueError("Walid checkpoint must contain a model state dictionary.")
        self.model.load_state_dict(state["model"], strict=True)
        self.model.eval()
        self.transform = T.Compose([T.Resize(IMAGE_SIZE), T.ToTensor()])

    @torch.inference_mode()
    def predict_details(self, image_rgb: Any) -> WalidViTPrediction:
        image = np.asarray(image_rgb)
        if image.ndim != 3 or image.shape[2] != 3:
            raise ValueError("Expected an RGB image with shape H x W x 3.")
        tensor = self.transform(Image.fromarray(np.ascontiguousarray(image), mode="RGB"))
        return decode_walid_logits(self.model(tensor.unsqueeze(0)))
