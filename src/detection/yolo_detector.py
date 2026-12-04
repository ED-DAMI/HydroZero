"""Détecteur YOLO optionnel, avec import paresseux d'Ultralytics."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np


class YOLODisplayDetector:
    """Wrapper minimal qui renvoie la boîte la plus probable."""

    def __init__(self, weights: str | Path, confidence: float = 0.25) -> None:
        try:
            from ultralytics import YOLO
        except ImportError as error:
            raise ImportError(
                "La détection YOLO est optionnelle : installez-la avec `uv sync --group detection`."
            ) from error
        self.model = YOLO(str(weights))
        self.confidence = confidence

    def predict(self, image: np.ndarray) -> tuple[int, int, int, int] | None:
        """Retourne la boîte x1,y1,x2,y2 de confiance maximale."""
        results: list[Any] = self.model.predict(image, conf=self.confidence, verbose=False)
        if not results or results[0].boxes is None or len(results[0].boxes) == 0:
            return None
        boxes = results[0].boxes
        index = int(boxes.conf.argmax().item())
        return tuple(int(value) for value in boxes.xyxy[index].tolist())
