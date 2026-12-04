"""Fonctions de coût pour les sorties multi-têtes, CTC et TrOCR."""

from __future__ import annotations

import torch
from torch import nn


def multihead_cross_entropy(logits: torch.Tensor, targets: torch.Tensor) -> torch.Tensor:
    """Somme des cinq pertes CrossEntropy, une par position."""
    if logits.ndim != 3 or logits.shape[1:] != (5, 10):
        raise ValueError("Les logits doivent avoir la forme (B, 5, 10).")
    if targets.shape != logits.shape[:2]:
        raise ValueError("Les cibles doivent avoir la forme (B, 5).")
    return sum(nn.functional.cross_entropy(logits[:, index], targets[:, index]) for index in range(5))


def ctc_loss(
    log_probabilities: torch.Tensor,
    targets: torch.Tensor,
    input_lengths: torch.Tensor,
    target_lengths: torch.Tensor,
) -> torch.Tensor:
    """Calcule CTC avec l'indice zéro réservé au blanc."""
    return nn.CTCLoss(blank=0, zero_infinity=True)(
        log_probabilities, targets, input_lengths, target_lengths
    )


def sequence_cross_entropy(logits: torch.Tensor, labels: torch.Tensor) -> torch.Tensor:
    """Calcule la perte TrOCR en ignorant les tokens de remplissage (-100)."""
    return nn.functional.cross_entropy(
        logits.reshape(-1, logits.shape[-1]), labels.reshape(-1), ignore_index=-100
    )
