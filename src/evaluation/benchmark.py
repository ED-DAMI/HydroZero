"""Mesure du coût paramétrique, de taille et de latence d'un lecteur."""

from __future__ import annotations

import argparse
import time
from pathlib import Path

import torch
import yaml

from src.models.factory import build_reader


def benchmark(config: Path, weights: Path | None = None, repeats: int = 20) -> dict[str, float]:
    """Mesure une inférence factice sur CPU et, si disponible, GPU."""
    options = yaml.safe_load(config.read_text(encoding="utf-8"))
    model = build_reader(options)
    if weights is not None:
        model.load(weights)
    if not isinstance(model, torch.nn.Module):
        raise TypeError("Le benchmark des classifieurs classiques nécessite un jeu d'images.")
    parameters = sum(parameter.numel() for parameter in model.parameters())
    image_size = options.get("data", {}).get("image_size", (64, 224))
    sample = torch.rand(1, 3, *image_size)
    model.eval()
    with torch.inference_mode():
        model(sample)
        start = time.perf_counter()
        for _ in range(repeats):
            model(sample)
        cpu_ms = (time.perf_counter() - start) * 1000 / repeats
    size_bytes = sum(parameter.numel() * parameter.element_size() for parameter in model.parameters())
    result = {
        "parameters": float(parameters),
        "cpu_latency_ms": cpu_ms,
        "parameter_size_mb": size_bytes / (1024**2),
    }
    if torch.cuda.is_available():
        model = model.cuda()
        sample = sample.cuda()
        with torch.inference_mode():
            for _ in range(3):
                model(sample)
            torch.cuda.synchronize()
            start = time.perf_counter()
            for _ in range(repeats):
                model(sample)
            torch.cuda.synchronize()
        result["gpu_latency_ms"] = (time.perf_counter() - start) * 1000 / repeats
    print(result)
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--weights", type=Path)
    parser.add_argument("--repeats", type=int, default=20)
    args = parser.parse_args()
    benchmark(args.config, args.weights, args.repeats)


if __name__ == "__main__":
    main()
