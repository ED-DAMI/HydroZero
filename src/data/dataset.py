"""Dataset PyTorch des afficheurs avec index à cinq chiffres."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import cv2
import numpy as np
import pandas as pd
import torch
from torch.utils.data import Dataset


class MeterDataset(Dataset[tuple[torch.Tensor, str, torch.Tensor]]):
    """Charge des images et conserve leurs labels comme chaînes de cinq chiffres."""

    def __init__(
        self,
        csv_path: str | Path,
        image_size: tuple[int, int] = (64, 224),
        transform: Any | None = None,
    ) -> None:
        self.frame = pd.read_csv(csv_path, dtype={"label": str}, keep_default_na=False)
        if not {"image_path", "label"}.issubset(self.frame.columns):
            raise ValueError("Le CSV doit contenir les colonnes image_path et label.")
        if not self.frame["label"].map(lambda value: value.isdigit() and len(value) == 5).all():
            raise ValueError("Chaque label doit être une chaîne de cinq chiffres.")
        self.image_size = image_size
        self.transform = transform

    def __len__(self) -> int:
        """Retourne le nombre d'images."""
        return len(self.frame)

    def __getitem__(self, index: int) -> tuple[torch.Tensor, str, torch.Tensor]:
        """Retourne image CHW flottante, label textuel et chiffres cibles."""
        row = self.frame.iloc[index]
        image_path = Path(row["image_path"])
        image = cv2.imread(str(image_path), cv2.IMREAD_COLOR)
        if image is None:
            raise FileNotFoundError(f"Image illisible : {image_path}")
        image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        if self.transform is not None:
            image = self.transform(image=image)["image"]
        image = cv2.resize(image, (self.image_size[1], self.image_size[0]))
        tensor = torch.from_numpy(np.ascontiguousarray(image.transpose(2, 0, 1))).float() / 255.0
        label = str(row["label"])
        digits = torch.tensor([int(char) for char in label], dtype=torch.long)
        return tensor, label, digits
