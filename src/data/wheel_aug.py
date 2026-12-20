"""Augmentations par lot (GPU) pour le CNN par roue, pilotées par ``AugConfig``.

Les entrées sont des tenseurs ``(N, 1, hauteur, largeur)`` flottants dans [0, 1]. Toutes les
transformations sont tirées au hasard avec le générateur global de torch : fixer
``torch.manual_seed`` rend l'entraînement reproductible.
"""

from __future__ import annotations

import math
from collections.abc import Callable

import torch
from torch.nn import functional

from src.data.wheel_config import AugConfig


def _uniform(count: int, device: torch.device, amplitude: float) -> torch.Tensor:
    """Tirage uniforme dans [-amplitude, +amplitude], un par image."""
    return (torch.rand(count, device=device) * 2 - 1) * amplitude


def _affine(x: torch.Tensor, cfg: AugConfig) -> torch.Tensor:
    """Rotation, échelle et décalage aléatoires (bords répliqués)."""
    count, device = x.shape[0], x.device
    angle = _uniform(count, device, math.radians(cfg.rotation_deg))
    scale = 1 + _uniform(count, device, cfg.scale)
    shift_x = _uniform(count, device, cfg.shift_x)
    shift_y = _uniform(count, device, cfg.shift_y)
    cos, sin = torch.cos(angle) / scale, torch.sin(angle) / scale
    theta = torch.stack(
        [torch.stack([cos, -sin, shift_x], dim=1), torch.stack([sin, cos, shift_y], dim=1)], dim=1
    )
    grid = functional.affine_grid(theta, list(x.shape), align_corners=False)
    return functional.grid_sample(x, grid, padding_mode="border", align_corners=False)


def _blur(x: torch.Tensor, cfg: AugConfig) -> torch.Tensor:
    """Flou gaussien séparable, avec un sigma propre à chaque image touchée."""
    count, channels, height, width = x.shape
    if channels != 1:
        raise ValueError("Le flou attend des images à un seul canal.")
    radius = max(1, math.ceil(3 * cfg.blur_sigma))
    sigma = 0.3 + torch.rand(count, device=x.device) * max(cfg.blur_sigma - 0.3, 1e-6)
    coords = torch.arange(-radius, radius + 1, device=x.device, dtype=x.dtype)
    kernel = torch.exp(-(coords[None, :] ** 2) / (2 * sigma[:, None] ** 2))
    kernel = kernel / kernel.sum(dim=1, keepdim=True)
    identity = torch.zeros_like(kernel)
    identity[:, radius] = 1.0
    touched = torch.rand(count, device=x.device) < cfg.blur_p
    kernel = torch.where(touched[:, None], kernel, identity)
    out = x.reshape(1, count, height, width)
    out = functional.pad(out, (radius, radius, 0, 0), mode="reflect")
    out = functional.conv2d(out, kernel.reshape(count, 1, 1, -1), groups=count)
    out = functional.pad(out, (0, 0, radius, radius), mode="reflect")
    out = functional.conv2d(out, kernel.reshape(count, 1, -1, 1), groups=count)
    return out.reshape(count, 1, height, width)


def _glare(x: torch.Tensor, cfg: AugConfig) -> torch.Tensor:
    """Ajoute un reflet lumineux doux (tache gaussienne) à une partie des images."""
    count, _, height, width = x.shape
    device = x.device
    ys = torch.linspace(-1, 1, height, device=device, dtype=x.dtype).reshape(1, 1, height, 1)
    xs = torch.linspace(-1, 1, width, device=device, dtype=x.dtype).reshape(1, 1, 1, width)
    center_x = _uniform(count, device, 0.8).reshape(count, 1, 1, 1)
    center_y = _uniform(count, device, 0.8).reshape(count, 1, 1, 1)
    spread_x = (0.25 + torch.rand(count, device=device) * 0.35).reshape(count, 1, 1, 1)
    spread_y = (0.25 + torch.rand(count, device=device) * 0.35).reshape(count, 1, 1, 1)
    blob = torch.exp(
        -((xs - center_x) ** 2) / (2 * spread_x**2) - ((ys - center_y) ** 2) / (2 * spread_y**2)
    )
    strength = torch.rand(count, 1, 1, 1, device=device) * cfg.glare_strength
    touched = (torch.rand(count, 1, 1, 1, device=device) < cfg.glare_p).to(x.dtype)
    return x + blob * strength * touched


def build_augment(cfg: AugConfig) -> Callable[[torch.Tensor], torch.Tensor]:
    """Construit la fonction d'augmentation d'un lot ; sans option active, c'est l'identité."""

    def augment(x: torch.Tensor) -> torch.Tensor:
        active = False
        if cfg.has_affine:
            x, active = _affine(x, cfg), True
        if cfg.glare_p > 0:
            x, active = _glare(x, cfg), True
        if cfg.blur_p > 0:
            x, active = _blur(x, cfg), True
        if cfg.contrast or cfg.brightness:
            count, device = x.shape[0], x.device
            contrast = 1 + _uniform(count, device, cfg.contrast).reshape(count, 1, 1, 1)
            brightness = _uniform(count, device, cfg.brightness).reshape(count, 1, 1, 1)
            x, active = x * contrast + brightness, True
        if cfg.noise_std > 0:
            x, active = x + torch.randn_like(x) * cfg.noise_std, True
        return x.clamp(0, 1) if active else x

    return augment
