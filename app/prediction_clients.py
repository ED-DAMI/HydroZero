"""Prediction adapters used by the HydroZero front end.

The mock adapter deliberately returns an unmistakable sample reading. Keeping it
behind the same small interface as local inference lets the UI exercise its
review flow before the team's HTTP API contract is agreed.
"""

from __future__ import annotations

from typing import Any, Protocol

import numpy as np

from src.models.base import BaseReader, Reading


class PredictionClient(Protocol):
    """Common front-end interface for mock and local prediction providers."""

    def predict(self, image: Any) -> Reading:
        """Return the proposed five-digit meter reading for an RGB image."""


class MockPredictionClient:
    """Return a fixed, explicitly fictitious reading for UI demonstrations."""

    def predict(self, image: Any) -> Reading:
        array = np.asarray(image)
        if array.ndim != 3 or array.shape[-1] != 3 or array.size == 0:
            raise ValueError("The mock prediction client expects a non-empty RGB image.")
        return Reading("00427", [0.91, 0.88, 0.92, 0.86, 0.58], 0.58)


class LocalPredictionClient:
    """Adapt the existing model pipeline to the front-end prediction interface."""

    def __init__(self, reader: BaseReader) -> None:
        self.reader = reader

    def predict(self, image: Any) -> Reading:
        from src.inference.pipeline import MeterReadingPipeline

        return MeterReadingPipeline(reader=self.reader).read(image)
