"""Démonstrateur local de relevé automatique d'index."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import streamlit as st

from app.components import display_reading
from src.inference.pipeline import MeterReadingPipeline
from src.models.base import BaseReader, Reading
from src.models.factory import build_reader

MODEL_NAMES = {
    "CNN multi-têtes": "cnn_multihead",
    "CRNN + CTC": "crnn_ctc",
    "ViT multi-têtes": "vit_multihead",
    "ViT + requêtes": "vit_queries",
    "TrOCR-small": "trocr_small",
}


class DemoReader(BaseReader):
    """Lecteur factice explicite quand aucun checkpoint entraîné n'est disponible."""

    def predict(self, image: Any) -> Reading:
        """Retourne une lecture de démonstration à confiance nulle."""
        _ = image
        return Reading("00000", [0.0] * 5, 0.0)

    def load(self, path: str | Path) -> None:
        """Refuse le chargement, car le lecteur factice n'a pas de paramètres."""
        raise RuntimeError(f"Le lecteur factice ne peut pas charger de poids : {path}")


def _example_paths() -> list[str]:
    csv_path = Path("data/splits/test.csv")
    if not csv_path.is_file():
        return []
    return pd.read_csv(csv_path, dtype={"label": str}, keep_default_na=False)[
        "image_path"
    ].tolist()


def _reader_for(name: str) -> tuple[BaseReader, str]:
    model_name = MODEL_NAMES[name]
    weights = Path("models") / f"{model_name}.pt"
    if not weights.is_file():
        return DemoReader(), f"Aucun poids pour {model_name}; affichage du lecteur factice."
    config_path = Path("configs") / f"{model_name}.yaml"
    import yaml

    config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    reader = build_reader(config)
    reader.load(weights)
    return reader, ""


def main() -> None:
    """Construit l'interface web de démonstration."""
    st.set_page_config(page_title="Lecture de compteur d'eau", layout="wide")
    st.title("Relevé automatique de compteurs d'eau")
    st.caption("Lecture expérimentale d'un index sur cinq chiffres.")

    model_name = st.sidebar.selectbox("Modèle", list(MODEL_NAMES))
    threshold = st.sidebar.slider("Seuil de confiance", 0.0, 1.0, 0.6, 0.05)
    show_attention = st.sidebar.checkbox("Afficher les cartes d'attention ViT")
    uploaded = st.file_uploader("Téléverser une photo", type=["jpg", "jpeg", "png", "bmp"])
    examples = _example_paths()
    selected_example = st.selectbox("Ou choisir une image du test", ["—", *examples])

    image: Any | None = None
    if uploaded is not None:
        image = np.asarray(__import__("PIL").Image.open(uploaded).convert("RGB"))
    elif selected_example != "—":
        image = selected_example

    if image is None:
        st.info("Ajoutez une image ou choisissez un exemple du split de test.")
        return
    reader, notice = _reader_for(model_name)
    if notice:
        st.warning(notice)
    if isinstance(reader, DemoReader):
        reading = reader.predict(image)
    else:
        pipeline = MeterReadingPipeline(reader=reader)
        reading = pipeline.read(image)
    display_reading(image, reading, threshold)
    if show_attention and hasattr(reader, "attention_maps"):
        attention = getattr(reader, "attention_maps")
        if attention is not None:
            st.subheader("Cartes d'attention")
            st.image(attention[0].mean(dim=0).cpu().numpy(), caption="Attention moyenne")


if __name__ == "__main__":
    main()
