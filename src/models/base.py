"""Interface commune des lecteurs et type des résultats de lecture."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import torch


@dataclass(frozen=True)
class Reading:
    """Lecture à cinq chiffres, avec confiance par roue et confiance globale."""

    text: str
    digit_confidences: list[float]
    confidence: float

    def __post_init__(self) -> None:
        if len(self.text) != 5 or not self.text.isdigit():
            raise ValueError("Reading.text doit contenir exactement cinq chiffres.")
        if len(self.digit_confidences) != 5:
            raise ValueError("Il faut exactement cinq confiances par chiffre.")
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError("La confiance globale doit être comprise entre 0 et 1.")


class BaseReader(ABC):
    """Contrat partagé des modèles de lecture."""

    @abstractmethod
    def predict(self, image: Any) -> Reading:
        """Prédit une chaîne de cinq chiffres à partir d'une image."""

    @abstractmethod
    def load(self, path: str | Path) -> None:
        """Charge les poids entraînés depuis un chemin."""


def image_to_tensor(image: Any, image_size: tuple[int, int] = (64, 224)) -> torch.Tensor:
    """Convertit un chemin, tableau ou tenseur en batch RGB normalisé."""
    if isinstance(image, (str, Path)):
        loaded = cv2.imread(str(image), cv2.IMREAD_COLOR)
        if loaded is None:
            raise FileNotFoundError(f"Image illisible : {image}")
        array = cv2.cvtColor(loaded, cv2.COLOR_BGR2RGB)
        tensor = torch.from_numpy(array.copy()).permute(2, 0, 1).float() / 255.0
    elif isinstance(image, torch.Tensor):
        tensor = image.detach().float()
        if tensor.ndim == 3 and tensor.shape[-1] in (1, 3, 4):
            tensor = tensor[..., :3].permute(2, 0, 1)
        if tensor.max().item() > 1.0:
            tensor = tensor / 255.0
    else:
        array = np.asarray(image)
        if array.ndim == 2:
            array = np.repeat(array[:, :, None], 3, axis=2)
        if array.shape[-1] == 4:
            array = array[:, :, :3]
        tensor = torch.from_numpy(np.ascontiguousarray(array)).permute(2, 0, 1).float() / 255.0
    if tensor.ndim == 3:
        tensor = tensor.unsqueeze(0)
    if tensor.ndim != 4:
        raise ValueError("L'image doit avoir une forme CHW ou BCHW.")
    if tensor.shape[1] == 1:
        tensor = tensor.repeat(1, 3, 1, 1)
    tensor = torch.nn.functional.interpolate(
        tensor, size=image_size, mode="bilinear", align_corners=False
    )
    return tensor


def reading_from_logits(logits: torch.Tensor) -> Reading:
    """Convertit des logits (1, 5, 10) en lecture typée."""
    if logits.ndim != 3 or logits.shape[1:] != (5, 10):
        raise ValueError(f"Logits attendus en (B, 5, 10), reçus {tuple(logits.shape)}.")
    probabilities = logits[0].softmax(dim=-1)
    scores, digits = probabilities.max(dim=-1)
    text = "".join(str(int(digit)) for digit in digits)
    confidences = [float(score) for score in scores]
    return Reading(text, confidences, float(np.mean(confidences)))
