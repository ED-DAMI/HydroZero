"""CRNN avec sortie séquentielle et décodage greedy CTC."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import torch
from torch import nn

from src.models.base import BaseReader, Reading, image_to_tensor


class CRNNCTCReader(nn.Module, BaseReader):
    """Réseau convolutionnel et BiLSTM pour reconnaître cinq chiffres."""

    def __init__(
        self,
        hidden_size: int = 128,
        num_classes: int = 11,
        image_size: tuple[int, int] = (64, 224),
    ) -> None:
        super().__init__()
        self.image_size = image_size
        self.cnn = nn.Sequential(
            nn.Conv2d(3, 32, 3, padding=1),
            nn.BatchNorm2d(32),
            nn.ReLU(inplace=True),
            nn.MaxPool2d((2, 2)),
            nn.Conv2d(32, 64, 3, padding=1),
            nn.BatchNorm2d(64),
            nn.ReLU(inplace=True),
            nn.MaxPool2d((2, 2)),
            nn.Conv2d(64, 128, 3, padding=1),
            nn.BatchNorm2d(128),
            nn.ReLU(inplace=True),
            nn.AdaptiveAvgPool2d((1, None)),
        )
        self.rnn = nn.LSTM(128, hidden_size, bidirectional=True)
        self.classifier = nn.Linear(hidden_size * 2, num_classes)

    def forward(self, image: torch.Tensor) -> torch.Tensor:
        """Retourne les log-probabilités en forme CTC (T, B, classes)."""
        features = self.cnn(image).squeeze(2).permute(2, 0, 1)
        return self.classifier(self.rnn(features)[0]).log_softmax(dim=-1)

    @torch.inference_mode()
    def predict(self, image: Any) -> Reading:
        """Décode gloutonnement une séquence CTC."""
        self.eval()
        tensor = image_to_tensor(image, self.image_size).to(next(self.parameters()).device)
        probabilities = self(tensor).exp()[:, 0]
        scores, classes = probabilities.max(dim=-1)
        decoded: list[tuple[int, float]] = []
        previous = -1
        for class_id, score in zip(classes.tolist(), scores.tolist(), strict=True):
            if class_id != previous and class_id != 0:
                decoded.append((class_id - 1, score))
            previous = class_id
        decoded = decoded[:5]
        text = "".join(str(digit) for digit, _ in decoded).zfill(5)
        confidences = [0.0] * (5 - len(decoded)) + [score for _, score in decoded]
        return Reading(text, confidences, float(np.mean(confidences)))

    def load(self, path: str | Path) -> None:
        """Charge les paramètres d'un checkpoint."""
        state = torch.load(path, map_location="cpu", weights_only=True)
        self.load_state_dict(state.get("model", state))
