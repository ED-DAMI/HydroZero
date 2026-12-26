"""API HTTP consommée par l'application mobile HydroZero."""

from __future__ import annotations

import hashlib
import logging
import threading
import time
from functools import cache
from pathlib import Path
from typing import Annotated, Any

import cv2
import numpy as np
import yaml
from fastapi import FastAPI, File, Form, HTTPException, UploadFile

from src.inference.pipeline import MeterReadingPipeline

ROOT = Path(__file__).resolve().parent.parent
MAX_IMAGE_BYTES = 10 * 1024 * 1024
MAX_IMAGE_PIXELS = 20_000_000
IMAGE_CONTENT_TYPES = {"image/jpeg", "image/png", "image/webp", "image/bmp"}
CHECKPOINT_MODELS = {
    "crnn_ctc_meilleur": ("crnn_ctc.yaml", "CRNN_CTC_meilleur.pt", "CRNN CTC (meilleur)"),
    "crnn_ctc_56": ("crnn_ctc.yaml", "CRNN_CTC_56.pt", "CRNN CTC 56"),
    "cnn_multihead_strong_aspect_40ep": (
        "cnn_multihead_strong_aspect_40ep.yaml",
        "cnn_multihead_strong_aspect_40ep.pt",
        "CNN Multi-head ResNet18 (V4)",
    ),
    "vit_multihead_5_6_s42": (
        "vit_multihead_walid.yaml",
        "vit_multihead_5_6_s42_meilleur.pt",
        "ViT Multi-head (5/6 digits)",
    ),
}
LEGACY_CTC_MODELS = {"crnn_ctc_meilleur", "crnn_ctc_56"}
SUPPORTED_READER_NAMES = {
    "baseline_hog_svm",
    "cnn_multihead",
    "crnn_ctc",
    "crnn_ctc_legacy",
    "wheel_cnn",
    "vit_multihead",
    "vit_multihead_walid",
    "vit_queries",
    "trocr_small",
}
EXPECTED_CHECKPOINT_SHA256 = {
    "cnn_multihead_strong_aspect_40ep": (
        "875d4b12b1d7a7b9086df373dfb8169d0d8d8ac6b56e15b3489c959446937222"
    ),
    "vit_multihead_5_6_s42": ("98740e8d7fd3961edcacc428012c83f005bc795e5908021ce044ff79ef2160e6"),
}
MODEL_FAMILIES = {
    "crnn_ctc_meilleur": "CRNN + CTC",
    "crnn_ctc_56": "CRNN + CTC",
    "cnn_multihead_strong_aspect_40ep": "CNN Multi-head ResNet18",
    "wheel_cnn": "Wheel CNN",
    "vit_multihead_5_6_s42": "Vision Transformer",
}
WALID_MODEL_ID = "vit_multihead_5_6_s42"
WALID_SCORE_SEMANTICS = (
    "Mean of six maximum softmax scores; uncalibrated model score, "
    "not a probability of correctness."
)
SCORE_SEMANTICS = "Uncalibrated model score; not a probability of correctness."
_pipeline_lock = threading.Lock()
_logger = logging.getLogger("hydrozero.api")

app = FastAPI(title="HydroZero API", version="1.0.0")


def _model_catalog() -> dict[str, tuple[Path, Path, str]]:
    """Liste les modèles configurés dont le checkpoint est disponible."""
    catalog: dict[str, tuple[Path, Path, str]] = {}
    configs_dir = ROOT / "configs"
    models_dir = ROOT / "models"

    for config_path in sorted(configs_dir.glob("*.yaml")):
        try:
            with config_path.open(encoding="utf-8") as config_file:
                config: dict[str, Any] = yaml.safe_load(config_file) or {}
        except (OSError, yaml.YAMLError) as error:
            _logger.warning("Skipping unreadable model config %s: %s", config_path.name, error)
            continue
        model_config = config.get("model", {})
        model_name = model_config.get("name") if isinstance(model_config, dict) else None
        if not isinstance(model_name, str) or model_name not in SUPPORTED_READER_NAMES:
            continue
        checkpoint_path = models_dir / f"{model_name}.pt"
        if checkpoint_path.is_file() and checkpoint_path.stat().st_size > 0:
            display_name = model_config.get("display_name", model_name)
            catalog[model_name] = (config_path, checkpoint_path, str(display_name))

    for model_id, (config_name, checkpoint_name, display_name) in CHECKPOINT_MODELS.items():
        config_path = configs_dir / config_name
        checkpoint_path = models_dir / checkpoint_name
        if not config_path.is_file() or not checkpoint_path.is_file():
            continue
        if checkpoint_path.stat().st_size <= 0:
            continue
        expected_digest = EXPECTED_CHECKPOINT_SHA256.get(model_id)
        if expected_digest and _sha256_file(checkpoint_path) != expected_digest:
            _logger.error("Checkpoint identity mismatch; withholding model %s", model_id)
            continue
        catalog[model_id] = (config_path, checkpoint_path, display_name)
    return catalog


@cache
def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as checkpoint:
        for chunk in iter(lambda: checkpoint.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


@cache
def _pipeline_for(model_id: str) -> MeterReadingPipeline:
    """Charge une fois le pipeline associé à un identifiant exposé par l'API."""
    try:
        config_path, checkpoint_path, _ = _model_catalog()[model_id]
    except KeyError as error:
        raise HTTPException(status_code=404, detail="Modèle inconnu ou indisponible.") from error
    with _pipeline_lock:
        if model_id in LEGACY_CTC_MODELS:
            with config_path.open(encoding="utf-8") as config_file:
                config = yaml.safe_load(config_file)
            config["model"]["name"] = "crnn_ctc_legacy"
            return MeterReadingPipeline.from_config(config, checkpoint_path)
        return MeterReadingPipeline.from_config(config_path, checkpoint_path)


@cache
def _walid_reader_for(model_id: str):
    """Load Walid's notebook-matched ViT only when this model is requested."""
    if model_id != WALID_MODEL_ID:
        raise HTTPException(status_code=404, detail="Model unknown or unavailable.")
    try:
        _, checkpoint_path, _ = _model_catalog()[model_id]
    except KeyError as error:
        raise HTTPException(status_code=404, detail="Model unknown or unavailable.") from error
    from src.models.vit_multihead_walid import WalidViTReader

    return WalidViTReader(checkpoint_path)


@app.get("/health")
def health() -> dict[str, str]:
    """Indique que le serveur HTTP est opérationnel."""
    return {"status": "ok"}


@app.get("/models")
def models() -> dict[str, list[dict[str, Any]]]:
    """Retourne les modèles utilisables et leurs formats de sortie."""
    catalog = _model_catalog()
    entries = []
    for model_id, (_, _, display_name) in sorted(catalog.items()):
        is_walid = model_id == WALID_MODEL_ID
        entries.append(
            {
                "id": model_id,
                "name": display_name,
                "family": MODEL_FAMILIES.get(model_id, model_id),
                "architecture": MODEL_FAMILIES.get(model_id, model_id),
                "output_lengths": [5, 6] if is_walid else [5],
                "capabilities": ["five_digit", "six_digit", "raw_six_position_scores"]
                if is_walid
                else ["five_digit"],
                "score_semantics": WALID_SCORE_SEMANTICS if is_walid else SCORE_SEMANTICS,
            }
        )
    return {"models": entries}


@app.post("/predict")
async def predict(
    file: Annotated[UploadFile, File()],
    model: Annotated[str, Form()] = "crnn_ctc_meilleur",
) -> dict[str, Any]:
    """Lit l'index d'une image envoyée au format multipart."""
    if file.content_type not in IMAGE_CONTENT_TYPES:
        raise HTTPException(status_code=415, detail="Format d'image non pris en charge.")

    image_bytes = await file.read(MAX_IMAGE_BYTES + 1)
    if not image_bytes:
        raise HTTPException(status_code=400, detail="Le fichier image est vide.")
    if len(image_bytes) > MAX_IMAGE_BYTES:
        raise HTTPException(status_code=413, detail="L'image dépasse la taille maximale de 10 Mo.")

    encoded = np.frombuffer(image_bytes, dtype=np.uint8)
    try:
        image = cv2.imdecode(encoded, cv2.IMREAD_COLOR)
    except cv2.error as error:
        raise HTTPException(
            status_code=415, detail="Le fichier fourni n'est pas une image valide."
        ) from error
    if image is None:
        raise HTTPException(status_code=415, detail="Le fichier fourni n'est pas une image valide.")
    if image.shape[0] * image.shape[1] > MAX_IMAGE_PIXELS:
        raise HTTPException(
            status_code=413,
            detail="Les dimensions décodées dépassent la limite de 20 mégapixels.",
        )

    try:
        rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        if model == WALID_MODEL_ID:
            reader = _walid_reader_for(model)
            started_at = time.perf_counter()
            try:
                reading = reader.predict_details(rgb_image)
            except ValueError as error:
                raise HTTPException(
                    status_code=422,
                    detail="ViT did not produce a valid five- or six-digit reading.",
                ) from error
            duration_ms = (time.perf_counter() - started_at) * 1000
            _, _, display_name = _model_catalog()[model]
            return {
                "text": reading.text,
                "confidence": reading.confidence,
                "duration_ms": duration_ms,
                "model_id": model,
                "model_name": display_name,
                "digit_confidences": reading.position_scores,
                "score_semantics": WALID_SCORE_SEMANTICS,
                "model_output": reading.as_metadata(),
                "inference_mode": "model_native",
            }

        pipeline = _pipeline_for(model)
        started_at = time.perf_counter()
        reading = pipeline.read(
            rgb_image, optimize_v4=(model == "cnn_multihead_strong_aspect_40ep")
        )
        duration_ms = (time.perf_counter() - started_at) * 1000
    except HTTPException:
        raise
    except FileNotFoundError as error:
        _logger.exception("Model artifact became unavailable during request for %s", model)
        raise HTTPException(
            status_code=503, detail="Les artefacts du modèle ne sont pas disponibles."
        ) from error
    except Exception as error:
        _logger.exception("Inference failed for model %s", model)
        raise HTTPException(
            status_code=500, detail="L'inférence a échoué. Veuillez réessayer."
        ) from error
    _, _, display_name = _model_catalog()[model]
    return {
        "text": reading.text,
        "confidence": reading.confidence,
        "duration_ms": duration_ms,
        "model_id": model,
        "model_name": display_name,
        "digit_confidences": reading.digit_confidences,
        "score_semantics": SCORE_SEMANTICS,
        "inference_mode": (
            "v4_horizontal_translation_tta_pm1px_mean_logits"
            if model == "cnn_multihead_strong_aspect_40ep"
            else "model_native"
        ),
    }
