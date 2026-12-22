"""Construction centralisée des lecteurs à partir d'une configuration."""

from __future__ import annotations

from typing import Any

from src.models.base import BaseReader


def build_reader(config: dict[str, Any], *, checkpoint_loaded: bool = False) -> BaseReader:
    """Build a reader, avoiding backbone downloads when a trained checkpoint will be loaded."""
    model_config = config.get("model", config)
    if checkpoint_loaded and model_config.get("name") == "cnn_multihead":
        model_config = dict(model_config)
        model_config["normalize_input"] = model_config.get(
            "normalize_input", bool(model_config.get("pretrained", False))
        )
        model_config["pretrained"] = False
    data_config = config.get("data", {})
    image_size = tuple(data_config.get("image_size", (64, 224)))
    name = model_config.get("name")
    if name == "baseline_hog_svm":
        from src.models.classical.reader import ClassicalReader

        return ClassicalReader(model_config.get("classifier", "svm"), image_size)
    if name == "cnn_multihead":
        from src.models.cnn_multihead import CNNMultiHeadReader

        return CNNMultiHeadReader(
            backbone=model_config.get("backbone", "resnet18"),
            pretrained=model_config.get("pretrained", False),
            normalize_input=model_config.get("normalize_input"),
            image_size=image_size,
        )
    if name == "crnn_ctc":
        from src.models.crnn_ctc import CRNNCTCReader

        return CRNNCTCReader(
            hidden_size=model_config.get("hidden_size", 128),
            num_classes=model_config.get("n_classes", 11),
            image_size=image_size,
        )
    if name == "crnn_ctc_legacy":
        from src.models.crnn_ctc_legacy import LegacyCRNNCTCReader

        return LegacyCRNNCTCReader(
            hidden_size=model_config.get("hidden_size", 256),
            num_classes=model_config.get("n_classes", 11),
            image_size=image_size,
        )
    if name == "wheel_cnn":
        from src.models.wheel_cnn import WheelCNNReader

        return WheelCNNReader(width=model_config.get("width", 16))
    if name == "vit_multihead":
        from src.models.vit_multihead import ViTMultiHeadReader

        return ViTMultiHeadReader(
            backbone=model_config.get("backbone", "vit_tiny_patch16_224"),
            pretrained=model_config.get("pretrained", False),
            image_size=image_size,
        )
    if name == "vit_queries":
        from src.models.vit_queries import ViTQueriesReader

        return ViTQueriesReader(
            backbone=model_config.get("backbone", "vit_tiny_patch16_224"),
            pretrained=model_config.get("pretrained", False),
            image_size=image_size,
        )
    if name == "trocr_small":
        from src.models.trocr_reader import TrOCRReader

        return TrOCRReader(
            checkpoint=model_config.get("checkpoint", "microsoft/trocr-small-printed"),
            pretrained=model_config.get("pretrained", False),
            image_size=tuple(model_config.get("image_size", (64, 64))),
        )
    if name == "detector_yolo":
        raise ValueError(
            "detector_yolo localise l'afficheur et n'est pas un lecteur; choisissez un modèle "
            "de lecture et configurez le détecteur séparément."
        )
    raise ValueError(f"Nom de lecteur inconnu : {name!r}")
