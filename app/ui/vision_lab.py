"""Explainable inspection of actual outputs from the integrated ResNet18 reader."""
# ruff: noqa: E501 -- Bilingual copy and small HTML fragments are intentionally complete.

from __future__ import annotations

from html import escape

import numpy as np
import pandas as pd
import streamlit as st

from app.ui.lab_common import (
    image_fingerprint,
    image_source,
    render_lab_footer,
    render_lab_header,
    show_source_metadata,
    t,
)
from app.ui.lab_models import (
    discover_models,
    gradcam_for_digit,
    inspect_cnn,
    load_model,
)
from app.ui.lab_styles import apply_lab_styles

COPY = {
    "en": {
        "subtitle": "Follow a real crop through the frozen CNN: resized input, digit heads, feature maps, and a selected-head Grad-CAM.",
        "select_model": "Checkpoint-backed model",
        "architecture": "Loaded model architecture",
        "architecture_note": "This diagram is derived from the loaded module and config. It explains the architecture; it is not a prediction explanation.",
        "input_stages": "Real inference stages",
        "stage_1": "RGB crop",
        "stage_2": "Reader resize",
        "stage_3": "ResNet18 feature map",
        "stage_4": "Five digit heads",
        "stage_5": "Formatting and rollover post-processing",
        "inspect": "Run model inspection",
        "unsupported": "This local inspection currently supports the integrated CNN multi-head ResNet18 checkpoint. Other architectures need a compatible trained checkpoint and an architecture-specific inspector.",
        "not_run": "Choose a real validation example or upload a crop, select a loadable checkpoint, then inspect it.",
        "raw": "Raw reader output",
        "final": "Shared pipeline output",
        "changed": "Rollover post-processing changed positions",
        "unchanged": "No rollover correction was applied to this reading.",
        "duration": "Measured model forward with activation capture",
        "resized": "Actual resized reader input (before the model's built-in channel normalization)",
        "heads": "Actual class distribution for one digit head",
        "score_note": "These are raw softmax scores from the selected head; they are not calibrated probabilities of correctness.",
        "position": "Digit position",
        "feature_layer": "Captured ResNet block output",
        "feature_channel": "Feature channel",
        "feature_map": "Actual intermediate activation · display-scaled per channel",
        "cam": "Digit-specific Grad-CAM",
        "cam_explain": "The heatmap highlights locations that influenced the selected class logit. It is not proof of causal reasoning or a guarantee of correctness.",
        "cam_position": "Target digit position",
        "cam_class": "Target class (0–9)",
        "cam_run": "Compute actual Grad-CAM",
        "opacity": "Heatmap overlay opacity",
        "cam_unavailable": "Grad-CAM could not be produced for this checkpoint/input.",
        "prob_csv": "Download actual head distributions (CSV)",
        "checkpoint": "Loaded checkpoint",
        "ground_truth": "Ground truth is shown only for a selected validation image.",
        "stages_note": "The reader accepts a cropped display; full-meter detection is not part of this checkpoint.",
    },
    "fr": {
        "subtitle": "Suivez un vrai recadrage dans le CNN figé : redimensionnement, têtes de chiffres, cartes de caractéristiques et Grad-CAM ciblé.",
        "select_model": "Modèle associé au checkpoint",
        "architecture": "Architecture du modèle chargé",
        "architecture_note": "Le schéma vient du module et de la configuration chargés. Il décrit l'architecture, pas une explication de prédiction.",
        "input_stages": "Étapes réelles d'inférence",
        "stage_1": "Recadrage RGB",
        "stage_2": "Redimensionnement du lecteur",
        "stage_3": "Carte de caractéristiques ResNet18",
        "stage_4": "Cinq têtes de chiffres",
        "stage_5": "Formatage et post-traitement de transition",
        "inspect": "Inspecter le modèle",
        "unsupported": "Cette inspection locale prend actuellement en charge le checkpoint CNN multi-têtes ResNet18 intégré. Les autres architectures exigent un checkpoint compatible et un inspecteur adapté.",
        "not_run": "Choisissez un exemple réel de validation ou importez un recadrage, puis inspectez un checkpoint disponible.",
        "raw": "Sortie brute du lecteur",
        "final": "Sortie du pipeline partagé",
        "changed": "Positions modifiées par le post-traitement de transition",
        "unchanged": "Aucune correction de transition n'a été appliquée.",
        "duration": "Passe réelle avec capture des activations",
        "resized": "Entrée réelle redimensionnée (avant normalisation interne des canaux)",
        "heads": "Distribution réelle d'une tête de chiffres",
        "score_note": "Ce sont les scores softmax bruts de la tête choisie ; ils ne sont pas calibrés comme probabilités d'exactitude.",
        "position": "Position du chiffre",
        "feature_layer": "Sortie capturée du bloc ResNet",
        "feature_channel": "Canal de caractéristique",
        "feature_map": "Activation intermédiaire réelle · mise à l'échelle d'affichage par canal",
        "cam": "Grad-CAM ciblé sur un chiffre",
        "cam_explain": "La carte met en évidence les zones qui ont influencé le logit de la classe choisie. Elle ne prouve pas une causalité ni l'exactitude.",
        "cam_position": "Position ciblée",
        "cam_class": "Classe ciblée (0–9)",
        "cam_run": "Calculer le vrai Grad-CAM",
        "opacity": "Opacité du calque",
        "cam_unavailable": "Le Grad-CAM n'a pas pu être produit pour ce checkpoint/cette image.",
        "prob_csv": "Télécharger les distributions réelles (CSV)",
        "checkpoint": "Checkpoint chargé",
        "ground_truth": "La vérité terrain n'est affichée que pour une image de validation.",
        "stages_note": "Le lecteur attend un recadrage de l'afficheur ; ce checkpoint ne détecte pas le compteur entier.",
    },
}


def _v(lang: str, key: str) -> str:
    return COPY.get(lang, COPY["en"]).get(key, COPY["en"].get(key, key))


def _feature_image(values: np.ndarray) -> np.ndarray:
    feature = np.asarray(values, dtype=np.float32)
    if feature.ndim != 2:
        raise ValueError("Expected a single 2D activation map.")
    low, high = float(feature.min()), float(feature.max())
    if high - low < 1e-8:
        return np.zeros(feature.shape, dtype=np.uint8)
    return np.rint((feature - low) / (high - low) * 255).astype(np.uint8)


def render_vision_lab(lang: str) -> None:
    apply_lab_styles("vision-lab")
    render_lab_header(
        lang,
        "vision_lab",
        "Dans la vraie prédiction." if lang == "fr" else "Inside the real prediction.",
        _v(lang, "subtitle"),
        "#D6ECF7",
    )
    artifacts, unavailable = discover_models()
    if not artifacts:
        st.info(t(lang, "no_model"))
    else:
        available = {artifact.model_id: artifact for artifact in artifacts}
        selected_model = st.selectbox(
            _v(lang, "select_model"),
            list(available),
            format_func=lambda model_id: available[model_id].label,
            key="hz-vision-model",
        )
        selected = available[selected_model]
        st.caption(
            f"{_v(lang, 'checkpoint')}: `{selected.checkpoint_path}` · "
            f"SHA-256 `{selected.checkpoint_sha256[:16]}…` · {selected.architecture}"
        )
        col_a, col_b = st.columns([1, 1], gap="large")
        with col_a:
            with st.container(border=True, key="hz-lab-card"):
                image, source = image_source(lang, "vision-lab")
                if source:
                    show_source_metadata(lang, source)
        with col_b:
            with st.container(border=True, key="hz-lab-soft-card"):
                st.markdown(f"### {_v(lang, 'architecture')}")
                reader = load_model(selected_model)
                block_names = [name for name, _module in reader.backbone.named_children()]
                diagram = [
                    _v(lang, "stage_1"),
                    _v(lang, "stage_2") + f" {selected.image_size[1]}×{selected.image_size[0]}",
                    "ResNet18 " + " → ".join(block_names),
                    "Adaptive pooling → 5 independent heads × 10 classes",
                    _v(lang, "stage_5"),
                ]
                markup = "".join(
                    f"<span>{index:02d} · {escape(label)}</span><b aria-hidden='true'>→</b>"
                    for index, label in enumerate(diagram, start=1)
                )
                st.html(
                    f'<div class="hz-lab-architecture" aria-label="Model stages">{markup}</div>'
                )
                st.caption(_v(lang, "architecture_note"))
                st.caption(_v(lang, "stages_note"))
                st.markdown(f"**{_v(lang, 'checkpoint')}:** `{selected.checkpoint_path.name}`")

        if image is not None:
            if st.button(_v(lang, "inspect"), type="primary", key="hz-vision-run"):
                try:
                    with st.spinner(_v(lang, "inspect")):
                        result = inspect_cnn(image, selected_model)
                    st.session_state["hz-vision-result"] = {
                        "model_id": selected_model,
                        "image_hash": image_fingerprint(image),
                        "result": result,
                    }
                    st.session_state.pop("hz-vision-cam", None)
                except Exception as error:
                    st.error(f"{_v(lang, 'inspection_error')} {type(error).__name__}: {error}")
            stored = st.session_state.get("hz-vision-result")
            if (
                stored
                and stored["model_id"] == selected_model
                and stored["image_hash"] == image_fingerprint(image)
            ):
                result = stored["result"]
                st.divider()
                st.markdown(f"### {_v(lang, 'input_stages')}")
                out_a, out_b = st.columns([1, 1], gap="large")
                out_a.image(result["resized_rgb"], caption=_v(lang, "resized"), width="stretch")
                with out_b:
                    m1, m2 = st.columns(2)
                    m1.metric(_v(lang, "raw"), result["raw_reading"])
                    m2.metric(_v(lang, "final"), result["reading"])
                    st.metric(_v(lang, "duration"), f"{result['elapsed_ms']:.1f} ms")
                    changed = [
                        str(index + 1)
                        for index, (raw, final) in enumerate(
                            zip(result["raw_reading"], result["reading"], strict=True)
                        )
                        if raw != final
                    ]
                    if changed:
                        st.warning(f"{_v(lang, 'changed')}: {', '.join(changed)}")
                    else:
                        st.caption(_v(lang, "unchanged"))
                show_source_metadata(lang, source)

                position = st.selectbox(
                    _v(lang, "position"),
                    range(1, 6),
                    format_func=lambda value: f"D{value}",
                    key="hz-vision-position",
                )
                pos = position - 1
                probs = result["probabilities"][pos]
                dist = pd.DataFrame({"Digit": list(range(10)), "Actual softmax score": probs})
                st.markdown(f"### {_v(lang, 'heads')} · D{position}")
                st.caption(_v(lang, "score_note"))
                st.bar_chart(dist.set_index("Digit"), y="Actual softmax score", height=230)
                st.dataframe(dist, hide_index=True, width="stretch")
                csv = dist.to_csv(index=False).encode("utf-8")
                st.download_button(
                    _v(lang, "prob_csv"), csv, "vision_digit_distribution.csv", "text/csv"
                )

                st.markdown(f"### {_v(lang, 'feature_map')}")
                layer_name = st.selectbox(
                    _v(lang, "feature_layer"),
                    list(result["feature_maps"]),
                    key="hz-vision-feature-layer",
                )
                features = result["feature_maps"][layer_name]
                channel = st.slider(
                    _v(lang, "feature_channel"),
                    0,
                    features.shape[0] - 1,
                    0,
                    key="hz-vision-feature-channel",
                )
                st.image(
                    _feature_image(features[channel]),
                    caption=f"{layer_name} · channel {channel}",
                    width="stretch",
                )

                st.markdown(f"### {_v(lang, 'cam')}")
                st.caption(_v(lang, "cam_explain"))
                cam_a, cam_b = st.columns(2)
                with cam_a:
                    cam_position = st.selectbox(
                        _v(lang, "cam_position"),
                        range(1, 6),
                        format_func=lambda value: f"D{value}",
                        key="hz-vision-cam-position",
                    )
                with cam_b:
                    cam_class = st.selectbox(
                        _v(lang, "cam_class"),
                        range(10),
                        index=int(result["predicted_digits"][cam_position - 1]),
                        key="hz-vision-cam-class",
                    )
                cam_key = f"{selected_model}:{stored['image_hash']}:{cam_position}:{cam_class}"
                if st.button(_v(lang, "cam_run"), key="hz-vision-cam-run"):
                    try:
                        with st.spinner(_v(lang, "cam_run")):
                            cam = gradcam_for_digit(
                                image, selected_model, cam_position - 1, cam_class
                            )
                        st.session_state["hz-vision-cam"] = {"key": cam_key, "cam": cam}
                    except Exception as error:
                        st.warning(f"{_v(lang, 'cam_unavailable')} {type(error).__name__}: {error}")
                stored_cam = st.session_state.get("hz-vision-cam")
                if stored_cam and stored_cam["key"] == cam_key:
                    opacity = st.slider(
                        _v(lang, "opacity"), 0.0, 1.0, 0.48, 0.02, key="hz-vision-cam-opacity"
                    )
                    cam = stored_cam["cam"]
                    heat = cam["heatmap"].astype(np.float32)
                    base = cam["base"].astype(np.float32)
                    overlay = np.clip(base * (1 - opacity) + heat * opacity, 0, 255).astype(
                        np.uint8
                    )
                    st.image(
                        overlay,
                        caption=f"Grad-CAM · D{cam_position} class {cam_class} · score {cam['score']:.3f}",
                        width="stretch",
                    )
        else:
            st.info(_v(lang, "not_run"))

    if unavailable:
        with st.expander(t(lang, "unavailable")):
            for item in unavailable:
                st.caption(item)
    st.caption(_v(lang, "unsupported"))
    render_lab_footer()
