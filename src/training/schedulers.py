"""Planificateurs de taux d'apprentissage et gel progressif du backbone."""

from __future__ import annotations

import math
from typing import Any

import torch


def build_scheduler(
    optimizer: torch.optim.Optimizer,
    name: str,
    total_steps: int,
    warmup_steps: int = 0,
) -> Any:
    """Construit un scheduler cosine ou warmup-cosine."""
    if total_steps < 1:
        raise ValueError("total_steps doit être supérieur à zéro.")
    if name not in {"cosine", "warmup"}:
        raise ValueError(f"Scheduler non pris en charge : {name}")

    def scale(step: int) -> float:
        if name == "warmup" and warmup_steps and step < warmup_steps:
            return (step + 1) / warmup_steps
        progress = min(1.0, max(0.0, (step - warmup_steps) / max(1, total_steps - warmup_steps)))
        return 0.5 * (1.0 + math.cos(math.pi * progress))

    return torch.optim.lr_scheduler.LambdaLR(optimizer, scale)


def set_backbone_trainable(model: Any, epoch: int, freeze_epochs: int) -> None:
    """Gèle puis dégèle un backbone lorsque le lecteur en expose un."""
    backbone = getattr(model, "backbone", None)
    if backbone is None and hasattr(model, "encoder"):
        backbone = model.encoder
    if backbone is None:
        return
    trainable = epoch >= freeze_epochs
    for parameter in backbone.parameters():
        parameter.requires_grad = trainable
