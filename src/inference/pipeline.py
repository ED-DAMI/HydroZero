"""Pipeline de lecture, de la photo au résultat normalisé."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import torch
import yaml

from src.detection.cropper import crop_display
from src.detection.yolo_detector import YOLODisplayDetector
from src.models.base import BaseReader, Reading
from src.models.factory import build_reader
from src.postprocessing.confidence import global_confidence
from src.postprocessing.consistency import apply_rollover_consistency
from src.postprocessing.format import format_reading
from src.preprocessing.classical import apply_clahe


class MeterReadingPipeline:
    """Orchestre détection facultative, recadrage, lecteur et validation."""

    def __init__(
        self,
        reader: BaseReader,
        detector: YOLODisplayDetector | None = None,
        config: dict[str, Any] | None = None,
    ) -> None:
        self.reader = reader
        self.detector = detector
        self.config = config or {}

    @classmethod
    def from_config(
        cls, config: str | Path | dict[str, Any], weights: str | Path | None = None
    ) -> MeterReadingPipeline:
        """Construit un pipeline depuis un YAML ou un dictionnaire déjà chargé."""
        if isinstance(config, (str, Path)):
            with Path(config).open(encoding="utf-8") as file:
                options = yaml.safe_load(file)
            if not isinstance(options, dict):
                raise ValueError(f"Configuration YAML invalide : {config}")
        else:
            options = config
        default_weights = Path("models") / f"{options['model']['name']}.pt"
        weight_path = Path(weights) if weights is not None else default_weights
        if weights is not None and not weight_path.is_file() and not weight_path.is_dir():
            raise FileNotFoundError(f"Fichier de poids introuvable : {weight_path}")
        checkpoint_loaded = weight_path.is_file() or weight_path.is_dir()
        reader = build_reader(options, checkpoint_loaded=checkpoint_loaded)
        if checkpoint_loaded:
            reader.load(weight_path)
        detection = options.get("detection")
        detector = None
        if detection:
            detector_path = Path(detection["weights"])
            if not detector_path.is_file():
                raise FileNotFoundError(f"Poids du détecteur introuvables : {detector_path}")
            detector = YOLODisplayDetector(
                detector_path, confidence=float(detection.get("confidence", 0.25))
            )
        return cls(reader, detector, options)

    @staticmethod
    def _to_rgb(image: Any) -> np.ndarray:
        if isinstance(image, (str, Path)):
            loaded = cv2.imread(str(image), cv2.IMREAD_COLOR)
            if loaded is None:
                raise FileNotFoundError(f"Image illisible : {image}")
            return cv2.cvtColor(loaded, cv2.COLOR_BGR2RGB)
        if isinstance(image, bytes):
            decoded = cv2.imdecode(np.frombuffer(image, dtype=np.uint8), cv2.IMREAD_COLOR)
            if decoded is None:
                raise ValueError("Le contenu fourni n'est pas une image décodable.")
            return cv2.cvtColor(decoded, cv2.COLOR_BGR2RGB)
        if hasattr(image, "convert"):
            return np.asarray(image.convert("RGB"))
        array = np.asarray(image)
        if array.ndim == 2:
            array = np.repeat(array[:, :, None], 3, axis=2)
        if array.shape[-1] == 4:
            array = array[:, :, :3]
        if array.ndim != 3 or array.shape[-1] != 3:
            raise ValueError("L'image doit être un tableau HWC RGB.")
        return array

    def read(self, image: Any, *, optimize_v4: bool = False) -> Reading:
        """Retourne une lecture de cinq chiffres avec score global recalculé."""
        rgb = self._to_rgb(image)
        if self.detector is not None:
            box = self.detector.predict(rgb)
            if box is None:
                raise RuntimeError("Aucun afficheur n'a été détecté dans l'image.")
            rgb = crop_display(rgb, box)
        preprocess = self.config.get("preprocessing", {})
        if preprocess.get("clahe", False):
            bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
            rgb = cv2.cvtColor(apply_clahe(bgr), cv2.COLOR_BGR2RGB)
        if optimize_v4:
            optimized_predict = getattr(self.reader, "predict_optimized_horizontal_tta", None)
            if optimized_predict is None:
                raise ValueError("Optimized V4 inference is unavailable for this reader.")
            prediction = optimized_predict(rgb)
        else:
            prediction = self.reader.predict(rgb)
        text = format_reading(prediction.text)
        text = apply_rollover_consistency(text, prediction.digit_confidences)
        confidence = global_confidence(prediction.digit_confidences)
        return Reading(text, prediction.digit_confidences, confidence)

    def export_onnx(self, output_path: str | Path) -> Path:
        """Exporte un lecteur PyTorch en ONNX, avec axe batch dynamique."""
        if not isinstance(self.reader, torch.nn.Module):
            raise TypeError("L'export ONNX requiert un lecteur PyTorch.")
        if self.reader.__class__.__name__ == "TrOCRReader":
            raise NotImplementedError(
                "L'export TrOCR doit être réalisé avec le tokenizer associé au checkpoint."
            )
        image_size = tuple(self.config.get("data", {}).get("image_size", (64, 224)))
        dummy = torch.zeros(1, 3, image_size[0], image_size[1])
        target = Path(output_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        torch.onnx.export(
            self.reader.eval(),
            dummy,
            target,
            input_names=["image"],
            output_names=["logits"],
            dynamic_axes={"image": {0: "batch"}, "logits": {0: "batch"}},
            opset_version=17,
        )
        return target


def main() -> None:
    """Interface CLI pour inférence et export ONNX."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--weights", type=Path)
    parser.add_argument("--image", type=Path)
    parser.add_argument("--export-onnx", action="store_true")
    parser.add_argument("--out", type=Path, default=Path("models/export.onnx"))
    args = parser.parse_args()
    pipeline = MeterReadingPipeline.from_config(args.config, args.weights)
    if args.export_onnx:
        print(f"Modèle ONNX exporté : {pipeline.export_onnx(args.out)}")
    elif args.image:
        reading = pipeline.read(args.image)
        print(f"{reading.text} (confiance {reading.confidence:.3f})")
    else:
        parser.error("--image est requis sauf si --export-onnx est utilisé.")


if __name__ == "__main__":
    main()
