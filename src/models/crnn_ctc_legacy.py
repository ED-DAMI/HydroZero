"""Lecteur CRNN compatible avec les checkpoints issus des notebooks."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import cv2
import numpy as np
import torch
from torch import nn

from src.models.base import BaseReader, Reading


def _block(
    input_channels: int,
    output_channels: int,
    kernel_size: int | tuple[int, int] = 3,
    padding: int | tuple[int, int] = 1,
) -> nn.Sequential:
    return nn.Sequential(
        nn.Conv2d(input_channels, output_channels, kernel_size, padding=padding),
        nn.BatchNorm2d(output_channels),
        nn.ReLU(inplace=True),
    )


class LegacyCRNNCTCReader(nn.Module, BaseReader):
    """Architecture grayscale utilisée pour entraîner les anciens checkpoints CRNN."""

    def __init__(
        self,
        hidden_size: int = 256,
        num_classes: int = 11,
        image_size: tuple[int, int] = (32, 128),
    ) -> None:
        super().__init__()
        self.image_size = image_size
        self.cnn = nn.Sequential(
            _block(1, 64),
            nn.MaxPool2d(2, 2),
            _block(64, 128),
            nn.MaxPool2d(2, 2),
            _block(128, 256),
            _block(256, 256),
            nn.MaxPool2d((2, 1)),
            _block(256, 512),
            _block(512, 512),
            nn.MaxPool2d((2, 1)),
            _block(512, 512, kernel_size=(2, 1), padding=0),
        )
        self.rnn = nn.LSTM(
            512,
            hidden_size,
            num_layers=2,
            bidirectional=True,
            dropout=0.2,
        )
        self.sortie = nn.Linear(hidden_size * 2, num_classes)

    def forward(self, image: torch.Tensor) -> torch.Tensor:
        features = self.cnn(image).squeeze(2).permute(2, 0, 1)
        return self.sortie(self.rnn(features)[0]).log_softmax(dim=-1)

    @torch.inference_mode()
    def predict(self, image: Any) -> Reading:
        self.eval()
        array = np.asarray(image)
        if array.ndim == 3 and array.shape[-1] == 4:
            array = array[:, :, :3]
        if array.ndim == 3 and array.shape[-1] == 3:
            array = cv2.cvtColor(array, cv2.COLOR_RGB2GRAY)
        if array.ndim != 2 or array.size == 0:
            raise ValueError("The legacy CRNN expects a non-empty grayscale or RGB image.")

        height, width = self.image_size
        resized = cv2.resize(array, (width, height), interpolation=cv2.INTER_LINEAR)
        tensor = torch.from_numpy(np.ascontiguousarray(resized)).float()
        tensor = (tensor.unsqueeze(0).unsqueeze(0) / 127.5) - 1.0
        tensor = tensor.to(next(self.parameters()).device)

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
        state = torch.load(path, map_location="cpu", weights_only=True)
        self.load_state_dict(state.get("model", state))
