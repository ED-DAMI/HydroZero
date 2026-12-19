"""Educational wheel mechanics plus genuinely annotated validation examples."""
# ruff: noqa: E501 -- Bilingual copy and self-contained wheel markup are intentionally complete.

from __future__ import annotations

from html import escape
from pathlib import Path

import streamlit as st

from app.ui.lab_common import render_lab_footer, render_lab_header, show_source_metadata, t
from app.ui.lab_data import validation_examples
from app.ui.lab_models import discover_models, infer_model
from app.ui.lab_styles import apply_lab_styles
from app.ui.scan_data import decode_rgb_image, validate_five_digit_reading

COPY = {
    "en": {
        "subtitle": "Explore a simplified mechanical wheel transition, then inspect real validation images explicitly tagged as half_digit.",
        "simulator": "Mechanical wheel simulator · educational simulation",
        "reading": "Starting reading (five characters)",
        "wheel": "Wheel to advance",
        "phase": "Wheel rotation phase",
        "phase_note": "At 0.50, the selected wheel is shown halfway between its two adjacent digits.",
        "before": "Before",
        "after": "After one wheel step",
        "carry": "Mechanical carry in this simplified model",
        "no_carry": "No carry to a preceding wheel for this step.",
        "wrap": "The five-wheel odometer wraps after 99999 in this educational example.",
        "sim_note": "Illustrative mechanics only: this is not a dataset photo, sensor reading, or model prediction. Real meters can have different wheel geometry and carry timing.",
        "real_examples": "Real validation examples with confirmed half_digit=True",
        "count_true": "Confirmed half-digit tags",
        "count_false": "Confirmed negative tags",
        "count_unknown": "Unknown half-digit tags",
        "no_examples": "No locally readable validation images with a confirmed half_digit=True annotation were found.",
        "inspect": "Run the actual reader on this annotated image",
        "prediction": "Actual model output",
        "rollover": "The shared pipeline's rollover rule",
        "rule": "The shared code considers a 9→0 transition when that 9 score is below 0.40 and the following 0 score is at least 0.80. It then propagates carry left. Both measured conditions must be met.",
        "scope": "This page reports the rule from src/postprocessing/consistency.py. It does not claim all possible meter mechanisms follow the same pattern.",
    },
    "fr": {
        "subtitle": "Explorez une transition mécanique simplifiée, puis examinez de vraies images de validation annotées half_digit.",
        "simulator": "Simulateur de roue · simulation pédagogique",
        "reading": "Lecture de départ (cinq caractères)",
        "wheel": "Roue à avancer",
        "phase": "Phase de rotation",
        "phase_note": "À 0,50, la roue choisie est montrée à mi-chemin entre deux chiffres adjacents.",
        "before": "Avant",
        "after": "Après un pas de roue",
        "carry": "Report mécanique dans ce modèle simplifié",
        "no_carry": "Aucun report vers la roue précédente pour ce pas.",
        "wrap": "Le compteur pédagogique à cinq roues revient à zéro après 99999.",
        "sim_note": "Mécanique illustrative uniquement : ce n'est ni une photo du jeu, ni une mesure, ni une prédiction. Les compteurs réels peuvent avoir une géométrie et un report différents.",
        "real_examples": "Vrais exemples validation avec half_digit=True confirmé",
        "count_true": "Tags chiffre à moitié confirmé",
        "count_false": "Tags négatifs confirmés",
        "count_unknown": "Tags chiffre à moitié inconnus",
        "no_examples": "Aucune image locale lisible de validation avec half_digit=True confirmé.",
        "inspect": "Lancer le vrai lecteur sur cette image annotée",
        "prediction": "Sortie réelle du modèle",
        "rollover": "Règle de transition du pipeline partagé",
        "rule": "Le code partagé considère une transition 9→0 si le score de ce 9 est inférieur à 0,40 et celui du 0 suivant atteint au moins 0,80. Il propage ensuite le report à gauche. Les deux conditions sont requises.",
        "scope": "Cette page décrit src/postprocessing/consistency.py. Elle ne prétend pas que tous les compteurs ont le même mécanisme.",
    },
}


def _w(lang: str, key: str) -> str:
    return COPY.get(lang, COPY["en"]).get(key, COPY["en"].get(key, key))


def _increment(reading: str, position: int) -> str:
    place = 10 ** (5 - position)
    return f"{(int(reading) + place) % 100000:05d}"


def _wheel_html(before: str, after: str, position: int, phase: float) -> str:
    pieces = []
    for index, (first, second) in enumerate(zip(before, after, strict=True), start=1):
        active = index == position
        if active:
            offset = -round(56 * phase)
            content = (
                f'<div class="hz-wheel-strip" style="transform:translateY({offset}px)">'
                f"<span>{escape(first)}</span><span>{escape(second)}</span></div>"
            )
        else:
            shown = second if phase >= 1 else first
            content = f'<div class="hz-wheel-static">{escape(shown)}</div>'
        pieces.append(
            f'<div class="hz-wheel-window{" is-moving" if active and 0 < phase < 1 else ""}" '
            f'aria-label="Wheel {index}: {escape(first)} to {escape(second)}">{content}</div>'
        )
    return (
        '<div class="hz-wheel-stage" role="img" aria-label="Educational mechanical wheel simulation">'
        + "".join(pieces)
        + "</div>"
    )


def render_wheel_lab(lang: str) -> None:
    apply_lab_styles("wheel-lab")
    render_lab_header(
        lang,
        "wheel_lab",
        "La mécanique derrière chaque chiffre."
        if lang == "fr"
        else "The mechanics behind every digit.",
        _w(lang, "subtitle"),
        "#F9D8CF",
    )
    with st.container(border=True, key="hz-lab-soft-card"):
        st.markdown(f"### {_w(lang, 'simulator')}")
        input_col, position_col = st.columns([1.6, 1])
        with input_col:
            raw_start = st.text_input(
                _w(lang, "reading"), value="00009", max_chars=5, key="hz-wheel-start"
            )
        with position_col:
            position = st.selectbox(
                _w(lang, "wheel"),
                range(1, 6),
                index=4,
                format_func=lambda n: f"D{n}",
                key="hz-wheel-position",
            )
        try:
            before = validate_five_digit_reading(raw_start)
        except ValueError:
            before = None
            st.error(
                "Enter exactly five digits; leading zeros are preserved."
                if lang == "en"
                else "Saisissez exactement cinq chiffres ; les zéros initiaux sont conservés."
            )
        if before:
            after = _increment(before, position)
            phase = st.slider(_w(lang, "phase"), 0.0, 1.0, 0.0, 0.01, key="hz-wheel-phase")
            st.caption(_w(lang, "phase_note"))
            st.html(_wheel_html(before, after, position, phase))
            caption_cols = st.columns([1, 1, 1])
            caption_cols[0].metric(_w(lang, "before"), before)
            caption_cols[1].metric(_w(lang, "after"), after)
            changed_positions = [
                i for i, (a, b) in enumerate(zip(before, after, strict=True)) if a != b
            ]
            carry_positions = [i + 1 for i in changed_positions if i < position - 1]
            if carry_positions:
                caption_cols[2].metric(
                    _w(lang, "carry"), ", ".join(f"D{i}" for i in carry_positions)
                )
            else:
                caption_cols[2].metric(_w(lang, "carry"), "—")
                st.caption(_w(lang, "no_carry"))
            if before == "99999" and position == 5:
                st.caption(_w(lang, "wrap"))
            st.caption(_w(lang, "sim_note"))

    try:
        validation = validation_examples(limit=5000)
    except (OSError, ValueError) as error:
        st.error(f"Validation data integrity check failed: {error}")
        validation = []
    annotated = [item for item in validation if item.get("tags") is not None]
    confirmed = [item for item in annotated if item["tags"].get("half_digit") is True]
    negative_count = sum(item["tags"].get("half_digit") is False for item in annotated)
    unknown_count = sum(item["tags"].get("half_digit") is None for item in annotated)
    st.markdown(f"### {_w(lang, 'real_examples')}")
    count_cols = st.columns(3)
    count_cols[0].metric(_w(lang, "count_true"), len(confirmed))
    count_cols[1].metric(_w(lang, "count_false"), negative_count)
    count_cols[2].metric(_w(lang, "count_unknown"), unknown_count)
    missing_tags = len(validation) - len(annotated)
    if missing_tags:
        st.caption(f"Unmatched validation tag rows: {missing_tags}")
    if not confirmed:
        st.info(_w(lang, "no_examples"))
    else:
        names = [item["name"] for item in confirmed]
        selected_name = st.selectbox(
            "Annotated image" if lang == "en" else "Image annotée",
            names,
            format_func=lambda name: f"{name} · validation · half_digit=True",
            key="hz-wheel-example",
        )
        item = next(item for item in confirmed if item["name"] == selected_name)
        try:
            image = decode_rgb_image(Path(item["path"]).read_bytes())
        except (OSError, ValueError) as error:
            st.warning(f"{_w(lang, 'no_examples')} {error}")
            image = None
        if image is not None:
            st.image(
                image,
                caption=f"{item['name']} · {item['label']} · half_digit=True",
                width="stretch",
            )
            show_source_metadata(lang, item)
            artifacts, unavailable = discover_models()
            if artifacts:
                model_map = {artifact.model_id: artifact for artifact in artifacts}
                model_id = st.selectbox(
                    _w(lang, "model"),
                    list(model_map),
                    format_func=lambda value: model_map[value].label,
                    key="hz-wheel-model",
                )
                if st.button(_w(lang, "inspect"), type="primary", key="hz-wheel-infer"):
                    try:
                        with st.spinner(_w(lang, "inspect")):
                            output = infer_model(model_id, image)
                        st.session_state["hz-wheel-result"] = {
                            "name": item["name"],
                            "model_id": model_id,
                            "output": output,
                        }
                    except Exception as error:
                        st.error(f"{_w(lang, 'prediction')}: {type(error).__name__}: {error}")
                result = st.session_state.get("hz-wheel-result")
                if result and result["name"] == item["name"] and result["model_id"] == model_id:
                    output = result["output"]
                    st.metric(_w(lang, "prediction"), output["reading"])
                    st.caption(
                        f"{output['model_label']} · {output['elapsed_ms']:.1f} ms · actual local model output"
                    )
                    st.caption(
                        "Uncalibrated per-wheel scores: "
                        + " · ".join(
                            f"D{i}: {score:.3f}"
                            for i, score in enumerate(output["digit_scores"], start=1)
                        )
                    )
                    if output["raw_reading"] != output["reading"]:
                        st.warning(
                            f"Raw: `{output['raw_reading']}` → pipeline: `{output['reading']}`"
                        )
                    st.caption(_w(lang, "scope"))
            else:
                st.info(t(lang, "no_model"))
            with st.expander(
                "Checkpoint availability" if lang == "en" else "Disponibilité des checkpoints"
            ):
                for line in unavailable:
                    st.caption(line)

    st.markdown(f"### {_w(lang, 'rollover')}")
    st.info(_w(lang, "rule"))
    st.caption(_w(lang, "scope"))
    render_lab_footer()
