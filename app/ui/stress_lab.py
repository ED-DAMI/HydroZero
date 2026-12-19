"""Real pixel-degradation experiments with actual local inference."""
# ruff: noqa: E501 -- Bilingual copy and compact UI labels are intentionally complete.

from __future__ import annotations

import csv
import io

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
from app.ui.lab_models import discover_models, infer_model
from app.ui.lab_styles import apply_lab_styles
from app.ui.lab_transforms import (
    DEFAULT_STRESS,
    TRANSFORM_NAMES,
    apply_stress_transforms,
    parameters_for_sweep,
)

COPY = {
    "en": {
        "subtitle": "Change real image pixels, then run the same available trained model on the original and transformed crop.",
        "controls": "Image transformations · synthetic perturbations",
        "blur": "Gaussian blur sigma",
        "motion": "Motion blur kernel",
        "brightness": "Brightness offset",
        "contrast": "Contrast (%)",
        "glare": "Glare strength (%)",
        "rotation": "Rotation (degrees)",
        "jpeg": "JPEG quality (lower is harsher)",
        "noise": "Noise standard deviation",
        "occlusion": "Occlusion width (%)",
        "run": "Run both real inferences",
        "original": "Original crop",
        "modified": "Transformed image · synthetic perturbation",
        "prediction": "Actual model prediction",
        "changed": "Changed positions",
        "scores": "Uncalibrated per-digit scores",
        "truth": "Ground-truth comparison",
        "synthetic_note": "These transformations are generated from the selected image. They are not Dryad difficulty tags or real capture conditions.",
        "sweep": "Bounded one-image robustness sweep",
        "sweep_transform": "Sweep one transformation",
        "max_intensity": "Maximum sweep intensity",
        "run_sweep": "Run 5 real inference levels",
        "sweep_note": "This is a measured trace for one selected image, not a dataset-level robustness benchmark.",
        "export": "Export actual experiment rows (CSV)",
        "failed": "The model or image transformation failed; no estimated result was substituted.",
    },
    "fr": {
        "subtitle": "Modifiez réellement les pixels, puis exécutez le même modèle entraîné sur les deux recadrages.",
        "controls": "Transformations de l'image · perturbations synthétiques",
        "blur": "Flou gaussien sigma",
        "motion": "Noyau de flou de mouvement",
        "brightness": "Décalage de luminosité",
        "contrast": "Contraste (%)",
        "glare": "Intensité de reflet (%)",
        "rotation": "Rotation (degrés)",
        "jpeg": "Qualité JPEG (plus bas = plus fort)",
        "noise": "Écart-type du bruit",
        "occlusion": "Largeur occultée (%)",
        "run": "Lancer les deux inférences réelles",
        "original": "Recadrage original",
        "modified": "Image transformée · perturbation synthétique",
        "prediction": "Prédiction réelle du modèle",
        "changed": "Positions modifiées",
        "scores": "Scores bruts non calibrés par chiffre",
        "truth": "Comparaison à la vérité terrain",
        "synthetic_note": "Ces transformations sont générées depuis l'image choisie. Ce ne sont ni des tags Dryad ni des conditions de capture réelles.",
        "sweep": "Balayage borné sur une image",
        "sweep_transform": "Transformation à balayer",
        "max_intensity": "Intensité maximale",
        "run_sweep": "Lancer 5 niveaux réels d'inférence",
        "sweep_note": "Cette trace mesurée concerne une image choisie ; ce n'est pas un benchmark de robustesse du jeu de données.",
        "export": "Exporter les lignes réelles (CSV)",
        "failed": "Le modèle ou la transformation a échoué ; aucun résultat estimé ne l'a remplacé.",
    },
}


def _s(lang: str, key: str) -> str:
    return COPY.get(lang, COPY["en"]).get(key, COPY["en"].get(key, key))


def _parameters_ui(lang: str, namespace: str) -> dict[str, float | int]:
    p = dict(DEFAULT_STRESS)
    first, second, third = st.columns(3)
    with first:
        p["gaussian_blur"] = st.slider(
            _s(lang, "blur"), 0.0, 8.0, 0.0, 0.5, key=f"{namespace}-blur"
        )
        p["motion_blur"] = st.slider(_s(lang, "motion"), 0, 21, 0, 2, key=f"{namespace}-motion")
        p["brightness"] = st.slider(
            _s(lang, "brightness"), -65, 65, 0, 1, key=f"{namespace}-brightness"
        )
    with second:
        p["contrast"] = st.slider(
            _s(lang, "contrast"), 25, 175, 100, 1, key=f"{namespace}-contrast"
        )
        p["glare"] = st.slider(_s(lang, "glare"), 0, 90, 0, 1, key=f"{namespace}-glare")
        p["rotation"] = st.slider(_s(lang, "rotation"), -18, 18, 0, 1, key=f"{namespace}-rotation")
    with third:
        p["jpeg_quality"] = st.slider(_s(lang, "jpeg"), 15, 100, 100, 1, key=f"{namespace}-jpeg")
        p["noise_std"] = st.slider(_s(lang, "noise"), 0.0, 36.0, 0.0, 1.0, key=f"{namespace}-noise")
        p["occlusion_percent"] = st.slider(
            _s(lang, "occlusion"), 0.0, 42.0, 0.0, 1.0, key=f"{namespace}-occlusion"
        )
    return p


def _changes(first: str, second: str) -> list[str]:
    return [
        f"D{index + 1}: {before} → {after}"
        for index, (before, after) in enumerate(zip(first, second, strict=True))
        if before != after
    ]


def render_stress_lab(lang: str) -> None:
    apply_lab_styles("stress-lab")
    render_lab_header(
        lang,
        "stress_lab",
        "Quelle est la robustesse de cette lecture ?"
        if lang == "fr"
        else "How robust is this reading?",
        _s(lang, "subtitle"),
        "#FBE7C2",
    )
    artifacts, unavailable = discover_models()
    image, source = image_source(lang, "stress-lab")
    if source:
        show_source_metadata(lang, source)
    if not artifacts:
        st.info(t(lang, "no_model"))
    else:
        artifact_map = {artifact.model_id: artifact for artifact in artifacts}
        model_id = st.selectbox(
            t(lang, "model"),
            list(artifact_map),
            format_func=lambda value: artifact_map[value].label,
            key="hz-stress-model",
        )
        if image is not None:
            with st.container(border=True, key="hz-lab-soft-card"):
                st.markdown(f"### {_s(lang, 'controls')}")
                parameters = _parameters_ui(lang, "hz-stress")
                st.caption(_s(lang, "synthetic_note"))
            try:
                modified = apply_stress_transforms(image, parameters, seed=42)
            except (ValueError, RuntimeError) as error:
                modified = None
                st.error(f"{_s(lang, 'failed')} {error}")
            if modified is not None:
                image_cols = st.columns(2, gap="large")
                image_cols[0].image(image, caption=_s(lang, "original"), width="stretch")
                image_cols[1].image(modified, caption=_s(lang, "modified"), width="stretch")
                run = st.button(_s(lang, "run"), type="primary", key="hz-stress-run")
                fingerprint = image_fingerprint(image) + image_fingerprint(modified)
                if run:
                    try:
                        with st.spinner(_s(lang, "run")):
                            original_output = infer_model(model_id, image)
                            transformed_output = infer_model(model_id, modified)
                        truth = source.get("label") if source.get("split") == "val" else None
                        result = {
                            "fingerprint": fingerprint,
                            "model_id": model_id,
                            "original": original_output,
                            "transformed": transformed_output,
                            "ground_truth": truth,
                            "parameters": parameters,
                        }
                        st.session_state["hz-stress-result"] = result
                    except Exception as error:
                        st.error(f"{_s(lang, 'failed')} {type(error).__name__}: {error}")

                stored = st.session_state.get("hz-stress-result")
                if (
                    stored
                    and stored["fingerprint"] == fingerprint
                    and stored["model_id"] == model_id
                ):
                    original_result, transformed_result = stored["original"], stored["transformed"]
                    pred_cols = st.columns(2)
                    for col, label, result in (
                        (pred_cols[0], _s(lang, "original"), original_result),
                        (pred_cols[1], _s(lang, "modified"), transformed_result),
                    ):
                        col.markdown(f"### {label}")
                        col.metric(_s(lang, "prediction"), result["reading"])
                        col.metric(t(lang, "measured_time"), f"{result['elapsed_ms']:.1f} ms")
                        col.caption(
                            f"{result['model_label']} · {result['architecture']} · {result['device']}"
                        )
                        col.dataframe(
                            pd.DataFrame(
                                {
                                    "Wheel": [f"D{i}" for i in range(1, 6)],
                                    _s(lang, "scores"): result["digit_scores"],
                                }
                            ),
                            hide_index=True,
                            width="stretch",
                        )
                    changes = _changes(original_result["reading"], transformed_result["reading"])
                    st.markdown(
                        f"**{_s(lang, 'changed')}:** "
                        + (" · ".join(changes) if changes else "None" if lang == "en" else "Aucune")
                    )
                    if stored["ground_truth"]:
                        truth = stored["ground_truth"]
                        before_ok = [
                            a == b for a, b in zip(truth, original_result["reading"], strict=True)
                        ]
                        after_ok = [
                            a == b
                            for a, b in zip(truth, transformed_result["reading"], strict=True)
                        ]
                        st.markdown(
                            f"**{_s(lang, 'truth')}:** `{truth}` · original {sum(before_ok)}/5 digits, transformed {sum(after_ok)}/5 digits"
                        )
                    st.caption(_s(lang, "synthetic_note"))

                    with st.container(border=True, key="hz-lab-card"):
                        st.markdown(f"### {_s(lang, 'sweep')}")
                        sweep_col_a, sweep_col_b = st.columns(2)
                        transform_name = sweep_col_a.selectbox(
                            _s(lang, "sweep_transform"), TRANSFORM_NAMES, key="hz-stress-sweep-name"
                        )
                        max_intensity = sweep_col_b.slider(
                            _s(lang, "max_intensity"), 0.2, 1.0, 0.8, 0.1, key="hz-stress-sweep-max"
                        )
                        st.caption(_s(lang, "sweep_note"))
                        if st.button(_s(lang, "run_sweep"), key="hz-stress-sweep-run"):
                            sweep_rows = []
                            try:
                                progress = st.progress(0.0)
                                for index, intensity in enumerate(
                                    [0.0, 0.25, 0.5, 0.75, 1.0], start=1
                                ):
                                    level = max_intensity * intensity
                                    options = parameters_for_sweep(transform_name, level)
                                    altered = apply_stress_transforms(image, options, seed=42)
                                    prediction = infer_model(model_id, altered)
                                    truth = (
                                        source.get("label")
                                        if source.get("split") == "val"
                                        else None
                                    )
                                    sweep_rows.append(
                                        {
                                            "transform": transform_name,
                                            "intensity_fraction_of_selected_max": level,
                                            "prediction": prediction["reading"],
                                            "raw_prediction": prediction["raw_reading"],
                                            "elapsed_ms": prediction["elapsed_ms"],
                                            "exact_match": prediction["reading"] == truth
                                            if truth
                                            else None,
                                            "changed_digits_from_original": sum(
                                                a != b
                                                for a, b in zip(
                                                    original_result["reading"],
                                                    prediction["reading"],
                                                    strict=True,
                                                )
                                            )
                                            if index > 1
                                            else 0,
                                            "ground_truth": truth or "",
                                        }
                                    )
                                    progress.progress(index / 5)
                                st.session_state["hz-stress-sweep"] = {
                                    "fingerprint": fingerprint,
                                    "model_id": model_id,
                                    "transform": transform_name,
                                    "max_intensity": max_intensity,
                                    "rows": sweep_rows,
                                }
                            except Exception as error:
                                st.error(f"{_s(lang, 'failed')} {type(error).__name__}: {error}")
                        sweep = st.session_state.get("hz-stress-sweep")
                        if (
                            sweep
                            and sweep["fingerprint"] == fingerprint
                            and sweep["model_id"] == model_id
                            and sweep.get("transform") == transform_name
                            and sweep.get("max_intensity") == max_intensity
                        ):
                            sweep_frame = pd.DataFrame(sweep["rows"])
                            st.dataframe(sweep_frame, hide_index=True, width="stretch")
                            chart_columns = (
                                ["exact_match"]
                                if source.get("split") == "val"
                                else ["changed_digits_from_original"]
                            )
                            chart_frame = sweep_frame.set_index(
                                "intensity_fraction_of_selected_max"
                            )[chart_columns].astype(float)
                            st.line_chart(chart_frame, height=220)

                    export_rows = [
                        {
                            "record_type": "original_vs_transformed",
                            "model_id": model_id,
                            "source_image": source["name"],
                            "ground_truth": stored["ground_truth"] or "",
                            "parameters": repr(stored["parameters"]),
                            "original_prediction": original_result["reading"],
                            "transformed_prediction": transformed_result["reading"],
                            "original_elapsed_ms": original_result["elapsed_ms"],
                            "transformed_elapsed_ms": transformed_result["elapsed_ms"],
                            "original_scores_uncalibrated": ";".join(
                                map(str, original_result["digit_scores"])
                            ),
                            "transformed_scores_uncalibrated": ";".join(
                                map(str, transformed_result["digit_scores"])
                            ),
                        }
                    ]
                    sweep = st.session_state.get("hz-stress-sweep")
                    if (
                        sweep
                        and sweep.get("fingerprint") == fingerprint
                        and sweep.get("model_id") == model_id
                        and sweep.get("transform") == transform_name
                        and sweep.get("max_intensity") == max_intensity
                    ):
                        export_rows.extend(
                            {"record_type": "sweep", "model_id": model_id, **row}
                            for row in sweep["rows"]
                        )
                    fieldnames = list(dict.fromkeys(key for row in export_rows for key in row))
                    buffer = io.StringIO()
                    writer = csv.DictWriter(buffer, fieldnames=fieldnames)
                    writer.writeheader()
                    writer.writerows(export_rows)
                    st.download_button(
                        _s(lang, "export"),
                        buffer.getvalue().encode("utf-8"),
                        "hydrozero_stress_experiment.csv",
                        "text/csv",
                    )

    if unavailable:
        with st.expander(t(lang, "unavailable")):
            for item in unavailable:
                st.caption(item)
    render_lab_footer()
