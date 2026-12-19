"""API HTTP consommée par l'application mobile HydroZero."""

from __future__ import annotations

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
IMAGE_CONTENT_TYPES = {"image/jpeg", "image/png", "image/webp", "image/bmp"}
CHECKPOINT_MODELS = {
    "crnn_ctc_meilleur": ("crnn_ctc.yaml", "CRNN_CTC_meilleur.pt", "CRNN CTC (meilleur)"),
    "crnn_ctc_56": ("crnn_ctc.yaml", "CRNN_CTC_56.pt", "CRNN CTC 56"),
}
_pipeline_lock = threading.Lock()

app = FastAPI(title="HydroZero API", version="1.0.0")


def _model_catalog() -> dict[str, tuple[Path, Path, str]]:
    """Liste les modèles configurés dont le checkpoint est disponible."""
    catalog: dict[str, tuple[Path, Path, str]] = {}
    configs_dir = ROOT / "configs"
    models_dir = ROOT / "models"

    for config_path in sorted(configs_dir.glob("*.yaml")):
        with config_path.open(encoding="utf-8") as config_file:
            config: dict[str, Any] = yaml.safe_load(config_file) or {}
        model_name = config.get("model", {}).get("name")
        if not isinstance(model_name, str) or model_name == "detector_yolo":
            continue
        checkpoint_path = models_dir / f"{model_name}.pt"
        if checkpoint_path.is_file():
            catalog[model_name] = (config_path, checkpoint_path, model_name)

    for model_id, (config_name, checkpoint_name, display_name) in CHECKPOINT_MODELS.items():
        config_path = configs_dir / config_name
        checkpoint_path = models_dir / checkpoint_name
        if config_path.is_file() and checkpoint_path.is_file():
            catalog[model_id] = (config_path, checkpoint_path, display_name)
    return catalog


@cache
def _pipeline_for(model_id: str) -> MeterReadingPipeline:
    """Charge une fois le pipeline associé à un identifiant exposé par l'API."""
    try:
        config_path, checkpoint_path, _ = _model_catalog()[model_id]
    except KeyError as error:
        raise HTTPException(status_code=404, detail="Modèle inconnu ou indisponible.") from error
    with _pipeline_lock:
        if model_id in CHECKPOINT_MODELS:
            with config_path.open(encoding="utf-8") as config_file:
                config = yaml.safe_load(config_file)
            config["model"]["name"] = "crnn_ctc_legacy"
            return MeterReadingPipeline.from_config(config, checkpoint_path)
        return MeterReadingPipeline.from_config(config_path, checkpoint_path)


@app.get("/health")
def health() -> dict[str, str]:
    """Indique que le serveur HTTP est opérationnel."""
    return {"status": "ok"}


@app.get("/models")
def models() -> dict[str, list[dict[str, str]]]:
    """Retourne les modèles utilisables par le client mobile."""
    catalog = _model_catalog()
    return {
        "models": [
            {"id": model_id, "name": display_name}
            for model_id, (_, _, display_name) in sorted(catalog.items())
        ]
    }


@app.post("/predict")
async def predict(
    file: Annotated[UploadFile, File()],
    model: Annotated[str, Form()] = "crnn_ctc_meilleur",
) -> dict[str, str | float]:
    """Lit l'index d'une image envoyée au format multipart."""
    if file.content_type not in IMAGE_CONTENT_TYPES:
        raise HTTPException(status_code=415, detail="Format d'image non pris en charge.")

    image_bytes = await file.read(MAX_IMAGE_BYTES + 1)
    if not image_bytes:
        raise HTTPException(status_code=400, detail="Le fichier image est vide.")
    if len(image_bytes) > MAX_IMAGE_BYTES:
        raise HTTPException(status_code=413, detail="L'image dépasse la taille maximale de 10 Mo.")

    encoded = np.frombuffer(image_bytes, dtype=np.uint8)
    image = cv2.imdecode(encoded, cv2.IMREAD_COLOR)
    if image is None:
        raise HTTPException(status_code=415, detail="Le fichier fourni n'est pas une image valide.")

    pipeline = _pipeline_for(model)
    rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    started_at = time.perf_counter()
    reading = pipeline.read(rgb_image)
    duration_ms = (time.perf_counter() - started_at) * 1000
    return {
        "text": reading.text,
        "confidence": reading.confidence,
        "duration_ms": duration_ms,
    }
