"""Read-only local checkpoint inventory and model inspection helpers."""

from __future__ import annotations

import hashlib
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import streamlit as st
import torch
import torch.nn.functional as F
import yaml

from src.models.base import Reading, image_to_tensor
from src.postprocessing.consistency import apply_rollover_consistency
from src.postprocessing.format import format_reading

SUPPORTED_LOCAL_MODELS = (
    "cnn_multihead_strong_aspect_40ep",
    "cnn_multihead_strong",
    "cnn_multihead",
)
EXPECTED_READER_TYPES = {"cnn_multihead"}


@dataclass(frozen=True)
class ModelArtifact:
    model_id: str
    label: str
    architecture: str
    image_size: tuple[int, int]
    config_path: Path
    checkpoint_path: Path
    checkpoint_size: int
    checkpoint_sha256: str


def _file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


@st.cache_data(ttl=60, max_entries=4, show_spinner=False)
def discover_models(
    *, config_dir: Path | str = "configs", model_dir: Path | str = "models"
) -> tuple[list[ModelArtifact], list[str]]:
    """List only checkpoints with a same-stem config for a supported reader."""
    configs, models = Path(config_dir), Path(model_dir)
    available: list[ModelArtifact] = []
    unavailable: list[str] = []
    for model_id in SUPPORTED_LOCAL_MODELS:
        config_path = configs / f"{model_id}.yaml"
        checkpoint_path = models / f"{model_id}.pt"
        if not config_path.is_file():
            unavailable.append(f"{model_id}: matching config is missing ({config_path}).")
            continue
        if not checkpoint_path.is_file():
            unavailable.append(f"{model_id}: trained checkpoint is missing ({checkpoint_path}).")
            continue
        try:
            config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
            model_config = config["model"]
            if model_config.get("name") not in EXPECTED_READER_TYPES:
                unavailable.append(f"{model_id}: unsupported reader config.")
                continue
            image_size = tuple(int(value) for value in config["data"]["image_size"])
            if len(image_size) != 2 or min(image_size) < 1:
                raise ValueError("invalid image_size")
        except (OSError, KeyError, TypeError, ValueError, yaml.YAMLError) as error:
            unavailable.append(f"{model_id}: invalid matching config ({error}).")
            continue
        backbone = str(model_config.get("backbone", "unknown"))
        if model_id == "cnn_multihead_strong_aspect_40ep":
            label = "Frozen CNN multi-head · ResNet18 · 48×160"
        else:
            label = f"CNN multi-head · {backbone} · {image_size[0]}×{image_size[1]}"
        available.append(
            ModelArtifact(
                model_id=model_id,
                label=label,
                architecture=f"{model_config.get('name')} / {backbone}",
                image_size=image_size,
                config_path=config_path,
                checkpoint_path=checkpoint_path,
                checkpoint_size=checkpoint_path.stat().st_size,
                checkpoint_sha256=_file_sha256(checkpoint_path),
            )
        )

    for model_id in ("vit_multihead", "vit_queries", "trocr_small", "crnn_ctc"):
        config_path = configs / f"{model_id}.yaml"
        checkpoint_path = models / f"{model_id}.pt"
        if config_path.is_file() and not checkpoint_path.is_file():
            unavailable.append(f"{model_id}: config exists, but matching checkpoint is absent.")
    alternate_crnn = sorted(models.glob("CRNN_CTC*.pt"))
    if alternate_crnn and not (models / "crnn_ctc.pt").is_file():
        names = ", ".join(path.name for path in alternate_crnn)
        unavailable.append(
            "CRNN checkpoints exist under different names ("
            f"{names}); no verified same-stem reader/config pairing is available."
        )
    return available, unavailable


def load_model(model_id: str) -> Any:
    """Load a verified local model through the same checkpoint-aware factory as Smart Scan."""
    from app.ui.smart_scan import _load_local_reader

    return _load_local_reader(model_id)


def _pipeline_input(image: np.ndarray, config_path: Path) -> np.ndarray:
    config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    if config.get("detection"):
        raise RuntimeError("This laboratory expects a manually cropped display image.")
    if config.get("preprocessing", {}).get("clahe", False):
        from src.preprocessing.classical import apply_clahe

        return cv2.cvtColor(apply_clahe(cv2.cvtColor(image, cv2.COLOR_RGB2BGR)), cv2.COLOR_BGR2RGB)
    return image


def infer_model(model_id: str, image: np.ndarray) -> dict[str, Any]:
    """Run one real reader pass and the repository's shared formatting/rollover logic."""
    artifacts, _ = discover_models()
    artifact = next((item for item in artifacts if item.model_id == model_id), None)
    if artifact is None:
        raise FileNotFoundError(f"No verified local checkpoint/config pair for {model_id}.")
    reader = load_model(model_id)
    processed = _pipeline_input(image, artifact.config_path)
    started = time.perf_counter()
    raw: Reading = reader.predict(processed)
    elapsed_ms = (time.perf_counter() - started) * 1000
    raw_text = format_reading(raw.text)
    final_text = apply_rollover_consistency(raw_text, raw.digit_confidences)
    return {
        "model_id": model_id,
        "model_label": artifact.label,
        "architecture": artifact.architecture,
        "checkpoint": str(artifact.checkpoint_path),
        "checkpoint_size": artifact.checkpoint_size,
        "checkpoint_sha256": artifact.checkpoint_sha256,
        "image_size": artifact.image_size,
        "device": str(next(reader.parameters()).device),
        "raw_reading": raw_text,
        "reading": final_text,
        "digit_scores": [float(score) for score in raw.digit_confidences],
        "elapsed_ms": elapsed_ms,
        "parameters": sum(parameter.numel() for parameter in reader.parameters()),
    }


def inspect_cnn(image: np.ndarray, model_id: str) -> dict[str, Any]:
    """Expose real resized input, head distributions and captured ResNet activations."""
    artifacts, _ = discover_models()
    artifact = next((item for item in artifacts if item.model_id == model_id), None)
    if artifact is None:
        raise FileNotFoundError(f"No verified local checkpoint/config pair for {model_id}.")
    reader = load_model(model_id)
    if not hasattr(reader, "backbone") or not all(
        hasattr(reader.backbone, layer) for layer in ("layer1", "layer2", "layer3", "layer4")
    ):
        raise NotImplementedError("Intermediate CNN maps require the integrated ResNet18 reader.")
    processed = _pipeline_input(image, artifact.config_path)
    tensor = image_to_tensor(processed, artifact.image_size).to(next(reader.parameters()).device)
    started = time.perf_counter()
    captured: dict[str, torch.Tensor] = {}
    hooks = []
    for name in ("layer1", "layer2", "layer3", "layer4"):
        layer = getattr(reader.backbone, name)
        hooks.append(
            layer.register_forward_hook(
                lambda _module, _inputs, output, key=name: captured.__setitem__(
                    key, output.detach()[0].float().cpu()
                )
            )
        )
    reader.eval()
    try:
        with torch.inference_mode():
            logits = reader(tensor).float()
            probabilities = logits.softmax(dim=-1)[0].cpu().numpy()
    finally:
        for hook in hooks:
            hook.remove()
    predicted = probabilities.argmax(axis=1)
    scores = probabilities.max(axis=1)
    raw_reading = "".join(str(int(digit)) for digit in predicted)
    corrected_reading = apply_rollover_consistency(raw_reading, [float(score) for score in scores])
    maps = {name: value.numpy() for name, value in captured.items()}
    resized_rgb = tensor[0].detach().cpu().permute(1, 2, 0).numpy()
    resized_rgb = np.rint(resized_rgb.clip(0, 1) * 255).astype(np.uint8)
    return {
        "resized_rgb": resized_rgb,
        "probabilities": probabilities,
        "predicted_digits": predicted,
        "digit_scores": scores,
        "raw_reading": raw_reading,
        "reading": corrected_reading,
        "elapsed_ms": (time.perf_counter() - started) * 1000,
        "feature_maps": maps,
        "model_label": artifact.label,
        "checkpoint": artifact.checkpoint_path.name,
        "image_size": artifact.image_size,
    }


def gradcam_for_digit(
    image: np.ndarray, model_id: str, position: int, class_id: int | None = None
) -> dict[str, Any]:
    """Compute Grad-CAM from the real ResNet18 layer4 activation for one digit head."""
    if position not in range(5):
        raise ValueError("Digit position must be between 0 and 4.")
    artifacts, _ = discover_models()
    artifact = next((item for item in artifacts if item.model_id == model_id), None)
    if artifact is None:
        raise FileNotFoundError(f"No verified local checkpoint/config pair for {model_id}.")
    reader = load_model(model_id)
    if not hasattr(reader, "backbone") or not hasattr(reader.backbone, "layer4"):
        raise NotImplementedError("Grad-CAM is available only for the integrated ResNet18 reader.")
    processed = _pipeline_input(image, artifact.config_path)
    tensor = image_to_tensor(processed, artifact.image_size).to(next(reader.parameters()).device)
    reader.eval()
    activations: list[torch.Tensor] = []
    handle = reader.backbone.layer4.register_forward_hook(
        lambda _module, _inputs, output: activations.append(output)
    )
    try:
        with torch.enable_grad():
            logits = reader(tensor)
            probabilities = logits[0, position].softmax(dim=-1)
            selected_class = int(probabilities.argmax().item()) if class_id is None else class_id
            if selected_class not in range(10):
                raise ValueError("Digit class must be between 0 and 9.")
            score = logits[0, position, selected_class]
            if not activations:
                raise RuntimeError("The selected ResNet18 activation was not captured.")
            gradients = torch.autograd.grad(score, activations[0], retain_graph=False)[0]
            weights = gradients.mean(dim=(2, 3), keepdim=True)
            cam = torch.relu((weights * activations[0]).sum(dim=1, keepdim=True))
            cam = F.interpolate(cam, size=artifact.image_size, mode="bilinear", align_corners=False)
            cam = cam[0, 0]
            cam = cam - cam.min()
            cam_max = float(cam.detach().max().item())
            if cam_max <= 1e-8:
                raise RuntimeError("The selected model activation produced an empty Grad-CAM map.")
            cam = (cam / cam_max).detach().cpu().numpy()
            score_value = float(probabilities[selected_class].detach().cpu())
    finally:
        handle.remove()
    base = cv2.resize(processed, (artifact.image_size[1], artifact.image_size[0]))
    heat = cv2.applyColorMap(np.uint8(cam * 255), cv2.COLORMAP_TURBO)
    heat = cv2.cvtColor(heat, cv2.COLOR_BGR2RGB)
    return {
        "base": base,
        "heatmap": heat,
        "cam": cam,
        "position": position,
        "class_id": selected_class,
        "score": score_value,
        "checkpoint": artifact.checkpoint_path.name,
    }
