"""CNN partagé par roue : un même petit réseau lit chacune des cinq cases d'un afficheur.

Principe :
* l'image est ramenée à 200x60 puis découpée en 5 cases de 40x60 (``segment_digits``) ;
* le même CNN classe chaque case (10 classes), les poids sont donc partagés entre positions ;
* beaucoup d'images sont retournées de 180° (ordre des cases inversé, chiffres à l'envers) :
  on lit l'image dans les deux orientations et on garde celle dont la confiance est la plus
  élevée. À l'entraînement, l'orientation est déduite du label connu (voir ``train_wheel``).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import cv2
import numpy as np
import torch
from torch import nn

from src.models.base import BaseReader, Reading
from src.preprocessing.classical import segment_digits

IMAGE_HEIGHT = 60
IMAGE_WIDTH = 200
CASE_HEIGHT = IMAGE_HEIGHT
CASE_WIDTH = IMAGE_WIDTH // 5


def to_gray(image: np.ndarray) -> np.ndarray:
    """Convertit une image RGB (ou déjà en niveaux de gris) en uint8 niveaux de gris."""
    array = np.asarray(image)
    if array.ndim == 3:
        array = cv2.cvtColor(array[:, :, :3], cv2.COLOR_RGB2GRAY)
    return array.astype(np.uint8)


def make_cases(image: np.ndarray, rotated: bool = False) -> np.ndarray:
    """Retourne les 5 cases (5, 60, 40) en uint8 ; ``rotated`` lit l'image retournée de 180°."""
    gray = cv2.resize(to_gray(image), (IMAGE_WIDTH, IMAGE_HEIGHT), interpolation=cv2.INTER_AREA)
    if rotated:
        gray = cv2.rotate(gray, cv2.ROTATE_180)
    return np.stack(segment_digits(gray))


class WheelNet(nn.Module):
    """Petit CNN : entrée (B, 1, 60, 40) valeurs dans [0, 1], sortie (B, 10) logits."""

    def __init__(self, width: int = 16, dropout: float = 0.3) -> None:
        super().__init__()

        def block(channels_in: int, channels_out: int, convs: int) -> list[nn.Module]:
            layers: list[nn.Module] = []
            for index in range(convs):
                first = channels_in if index == 0 else channels_out
                layers += [
                    nn.Conv2d(first, channels_out, 3, padding=1),
                    nn.BatchNorm2d(channels_out),
                    nn.ReLU(inplace=True),
                ]
            return layers + [nn.MaxPool2d(2)]

        self.features = nn.Sequential(
            *block(1, width, 1), *block(width, 2 * width, 2), *block(2 * width, 4 * width, 2)
        )
        flat = 4 * width * (CASE_HEIGHT // 8) * (CASE_WIDTH // 8)
        self.head = nn.Sequential(
            nn.Flatten(), nn.Dropout(dropout), nn.Linear(flat, 128), nn.ReLU(inplace=True),
            nn.Dropout(dropout), nn.Linear(128, 10),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """Normalise chaque case (contraste) puis retourne les logits."""
        mean = x.mean(dim=(1, 2, 3), keepdim=True)
        std = x.std(dim=(1, 2, 3), keepdim=True)
        return self.head(self.features((x - mean) / (std + 1e-3)))


@torch.no_grad()
def predict_probs(net: nn.Module, cases: np.ndarray, batch_size: int = 256) -> torch.Tensor:
    """Probabilités (N, 5, 10) pour des cases uint8 de forme (N, 5, 60, 40)."""
    net.eval()
    device = next(net.parameters()).device
    outputs = []
    for start in range(0, len(cases), batch_size):
        chunk = torch.from_numpy(np.ascontiguousarray(cases[start : start + batch_size]))
        x = chunk.float().div(255.0).reshape(-1, 1, CASE_HEIGHT, CASE_WIDTH).to(device)
        outputs.append(net(x).softmax(dim=-1).reshape(-1, 5, 10).cpu())
    return torch.cat(outputs)


def read_cases(
    net: nn.Module, upright: np.ndarray, rotated: np.ndarray
) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
    """Lit chaque image dans les deux orientations et garde la plus confiante.

    Retourne (chiffres (N, 5), confiances (N, 5), orientation retenue (N,) True = retournée).
    """
    p_up, p_rot = predict_probs(net, upright), predict_probs(net, rotated)
    use_rotated = p_rot.max(dim=-1).values.mean(dim=1) > p_up.max(dim=-1).values.mean(dim=1)
    probs = torch.where(use_rotated[:, None, None], p_rot, p_up)
    confidences, digits = probs.max(dim=-1)
    return digits, confidences, use_rotated


def label_logprobs(net: nn.Module, cases: np.ndarray, digits: np.ndarray) -> np.ndarray:
    """Log-probabilité du vrai chiffre pour chaque roue : tableau (N, 5)."""
    probs = predict_probs(net, cases).clamp_min(1e-6)
    target = torch.from_numpy(digits).long().unsqueeze(-1)
    return probs.gather(-1, target).squeeze(-1).log().numpy()


def choose_orientation(
    logprob_upright: np.ndarray, logprob_rotated: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Orientation la plus vraisemblable d'après le label : (retournée ?, écart de score)."""
    difference = logprob_rotated.sum(axis=1) - logprob_upright.sum(axis=1)
    return difference > 0, np.abs(difference)


def _as_array(image: Any) -> np.ndarray:
    """Accepte un chemin, un tableau RGB/gris ou un tenseur CHW/HWC."""
    if isinstance(image, (str, Path)):
        loaded = cv2.imread(str(image), cv2.IMREAD_COLOR)
        if loaded is None:
            raise FileNotFoundError(f"Image illisible : {image}")
        return cv2.cvtColor(loaded, cv2.COLOR_BGR2RGB)
    if isinstance(image, torch.Tensor):
        array = image.detach().cpu().float().numpy()
        if array.ndim == 3 and array.shape[0] in (1, 3, 4):
            array = array.transpose(1, 2, 0)
        if array.max() <= 1.0:
            array = array * 255.0
        return array.astype(np.uint8).squeeze()
    return np.asarray(image)


class WheelCNNReader(BaseReader):
    """Lecteur à cinq chiffres fondé sur un CNN partagé par roue."""

    def __init__(self, width: int = 16, device: str = "cpu") -> None:
        self.device = device
        self.net = WheelNet(width=width).to(device).eval()

    def load(self, path: str | Path) -> None:
        """Charge un checkpoint produit par ``src.training.train_wheel``."""
        state = torch.load(path, map_location=self.device, weights_only=True)
        self.net.load_state_dict(state["model"] if "model" in state else state)
        self.net.eval()

    def predict(self, image: Any) -> Reading:
        """Lit l'image dans les deux orientations et retourne la plus confiante."""
        array = _as_array(image)
        upright = make_cases(array, rotated=False)[None]
        rotated = make_cases(array, rotated=True)[None]
        digits, confidences, _ = read_cases(self.net, upright, rotated)
        scores = [min(1.0, max(0.0, float(value))) for value in confidences[0]]
        text = "".join(str(int(digit)) for digit in digits[0])
        return Reading(text, scores, min(1.0, float(np.mean(scores))))
