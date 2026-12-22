"""Same-image comparison for actually loadable local HydroZero checkpoints."""
# ruff: noqa: E501 -- Bilingual copy and compact dataframe definitions are intentionally complete.

from __future__ import annotations

import csv
import io
from collections import Counter

import pandas as pd
import streamlit as st

from app.ui.lab_common import (
    image_fingerprint,
    image_source,
    render_lab_footer,
    render_lab_header,
    show_source_metadata,
)
from app.ui.lab_models import discover_models, infer_model
from app.ui.lab_styles import apply_lab_styles

COPY = {
    "en": {
        "subtitle": "Give available trained readers the same cropped image and compare their real outputs under the same local runtime.",
        "select_models": "Loadable checkpoints for this experiment",
        "select_help": "Only same-stem configs and trained checkpoints are selectable.",
        "no_models": "No same-stem local checkpoint/config pairs are currently available.",
        "need_two": "Select at least two available checkpoints to compare models.",
        "run": "Run the selected models on this same crop",
        "empty": "Choose a real image and at least two local models, then run the comparison.",
        "prediction": "Prediction",
        "duration": "Measured inference",
        "disagreements": "Per-digit disagreement",
        "consensus": "Model consensus by wheel",
        "ground_truth": "Validation correctness",
        "ground_truth_unavailable": "Ground truth is available only for a matching validation example.",
        "no_ranking": "No leaderboard is shown: these checkpoints do not share a documented, equivalent benchmark artifact in this view.",
        "latency_note": "All calls use the same selected image, current machine, device and process. One measured pass per model; ordering and warm-up can affect latency.",
        "export": "Download actual comparison (CSV)",
        "errors": "A model load or inference failed. Its result is omitted rather than filled with an estimate.",
    },
    "fr": {
        "subtitle": "Soumettez la même image recadrée aux lecteurs entraînés disponibles et comparez leurs vraies sorties dans le même environnement local.",
        "select_models": "Checkpoints utilisables pour cette expérience",
        "select_help": "Seuls les couples configuration/checkpoint de même nom sont proposés.",
        "no_models": "Aucun couple local configuration/checkpoint de même nom n'est disponible.",
        "need_two": "Sélectionnez au moins deux checkpoints disponibles pour comparer les modèles.",
        "run": "Exécuter les modèles sur ce même recadrage",
        "empty": "Choisissez une vraie image et au moins deux modèles locaux, puis lancez la comparaison.",
        "prediction": "Prédiction",
        "duration": "Inférence mesurée",
        "disagreements": "Désaccord par chiffre",
        "consensus": "Consensus par roue",
        "ground_truth": "Exactitude validation",
        "ground_truth_unavailable": "La vérité terrain existe uniquement pour un exemple de validation correspondant.",
        "no_ranking": "Aucun classement : cette vue ne possède pas d'artefact de benchmark équivalent documenté pour ces checkpoints.",
        "latency_note": "Tous les appels utilisent la même image, machine, périphérique et processus. Une passe mesurée par modèle ; l'ordre et l'échauffement influencent la latence.",
        "export": "Télécharger la comparaison réelle (CSV)",
        "errors": "Le chargement ou l'inférence a échoué pour un modèle. Aucun résultat estimé ne le remplace.",
    },
}


def _a(lang: str, key: str) -> str:
    return COPY.get(lang, COPY["en"]).get(key, COPY["en"].get(key, key))


def render_model_arena(lang: str) -> None:
    apply_lab_styles("model-arena")
    render_lab_header(
        lang,
        "model_arena",
        "Même image. Vrais lecteurs." if lang == "fr" else "Same image. Real readers.",
        _a(lang, "subtitle"),
        "#D3EFE3",
    )
    artifacts, unavailable = discover_models()
    image, source = image_source(lang, "model-arena")
    if source:
        show_source_metadata(lang, source)
    artifact_map = {artifact.model_id: artifact for artifact in artifacts}
    selected_ids: list[str] = []
    if artifacts:
        selected_ids = st.multiselect(
            _a(lang, "select_models"),
            list(artifact_map),
            default=[artifact.model_id for artifact in artifacts[:2]],
            format_func=lambda model_id: artifact_map[model_id].label,
            help=_a(lang, "select_help"),
            key="hz-arena-models",
        )
    else:
        st.info(_a(lang, "no_models"))

    run = st.button(
        _a(lang, "run"),
        type="primary",
        disabled=image is None or len(selected_ids) < 2,
        key="hz-arena-run",
    )
    if len(selected_ids) < 2 and artifacts:
        st.info(_a(lang, "need_two"))
    if run and image is not None:
        rows = []
        for model_id in selected_ids:
            try:
                with st.spinner(f"{artifact_map[model_id].label}…"):
                    output = infer_model(model_id, image)
                output["ground_truth"] = (
                    source.get("label") if source and source.get("split") == "val" else None
                )
                if output["ground_truth"]:
                    output["correct_positions"] = [
                        actual == predicted
                        for actual, predicted in zip(
                            output["ground_truth"], output["reading"], strict=True
                        )
                    ]
                else:
                    output["correct_positions"] = None
                rows.append(output)
            except Exception as error:
                rows.append({"model_id": model_id, "error": f"{type(error).__name__}: {error}"})
        st.session_state["hz-arena-result"] = {
            "image_hash": image_fingerprint(image),
            "model_ids": selected_ids,
            "rows": rows,
        }

    stored = st.session_state.get("hz-arena-result")
    if (
        not stored
        or image is None
        or source is None
        or stored["image_hash"] != image_fingerprint(image)
        or stored["model_ids"] != selected_ids
    ):
        st.info(_a(lang, "empty"))
    else:
        rows = stored["rows"]
        good_rows = [row for row in rows if "reading" in row]
        failed = [row for row in rows if "error" in row]
        if failed:
            st.warning(_a(lang, "errors"))
            for row in failed:
                st.caption(f"{row['model_id']}: {row['error']}")
        if good_rows:
            st.markdown(f"### {_a(lang, 'prediction')}")
            cards = st.columns(len(good_rows))
            for card, row in zip(cards, good_rows, strict=True):
                with card:
                    with st.container(border=True, key=f"hz-arena-card-{row['model_id']}"):
                        st.markdown(f"#### {row['model_label']}")
                        st.metric(_a(lang, "prediction"), row["reading"])
                        if row["raw_reading"] != row["reading"]:
                            st.caption(f"Raw: {row['raw_reading']} · pipeline: {row['reading']}")
                        st.metric(_a(lang, "duration"), f"{row['elapsed_ms']:.1f} ms")
                        st.caption(
                            f"{row['architecture']} · {row['parameters']:,} parameters · {row['checkpoint_size'] / (1024 * 1024):.2f} MiB"
                        )
                        st.caption(
                            f"{row['checkpoint']} · SHA-256 `{row['checkpoint_sha256'][:16]}…` · {row['device']}"
                        )
                        scores = pd.DataFrame(
                            {
                                "Wheel": [f"D{i}" for i in range(1, 6)],
                                "Raw softmax score": row["digit_scores"],
                            }
                        )
                        st.dataframe(scores, hide_index=True, width="stretch")
                        if row["ground_truth"]:
                            incorrect = [
                                f"D{i + 1}"
                                for i, correct in enumerate(row["correct_positions"])
                                if not correct
                            ]
                            st.caption(
                                f"{_a(lang, 'ground_truth')}: `{row['ground_truth']}` · correct wheels {sum(row['correct_positions'])}/5 · incorrect: {', '.join(incorrect) if incorrect else 'none' if lang == 'en' else 'aucune'}"
                            )
            st.caption(_a(lang, "latency_note"))
            st.warning(_a(lang, "no_ranking"))

            if len(good_rows) >= 2:
                reading_rows = [row["reading"] for row in good_rows]
                consensus = []
                for position in range(5):
                    counts = Counter(row[position] for row in reading_rows)
                    max_count = max(counts.values())
                    winners = sorted(digit for digit, count in counts.items() if count == max_count)
                    consensus.append(winners[0] if len(winners) == 1 else "tie")
                st.markdown(f"### {_a(lang, 'consensus')}")
                st.dataframe(
                    pd.DataFrame(
                        {
                            "Wheel": [f"D{i}" for i in range(1, 6)],
                            "Observed predictions": [
                                " · ".join(row[position] for row in reading_rows)
                                for position in range(5)
                            ],
                            "Consensus": consensus,
                        }
                    ),
                    hide_index=True,
                    width="stretch",
                )
                st.markdown(f"### {_a(lang, 'disagreements')}")
                st.bar_chart(
                    pd.DataFrame(
                        {
                            "Wheel": [f"D{i}" for i in range(1, 6)],
                            "Distinct predictions": [
                                len({row[position] for row in reading_rows})
                                for position in range(5)
                            ],
                        }
                    ).set_index("Wheel"),
                    height=210,
                )

            export_rows = []
            for row in good_rows:
                export_rows.append(
                    {
                        "model_id": row["model_id"],
                        "architecture": row["architecture"],
                        "checkpoint": row["checkpoint"],
                        "prediction": row["reading"],
                        "raw_prediction": row["raw_reading"],
                        "digit_scores_uncalibrated": ";".join(
                            f"{score:.6f}" for score in row["digit_scores"]
                        ),
                        "elapsed_ms": f"{row['elapsed_ms']:.3f}",
                        "parameters": row["parameters"],
                        "checkpoint_bytes": row["checkpoint_size"],
                        "ground_truth": row.get("ground_truth") or "",
                    }
                )
            buffer = io.StringIO()
            writer = csv.DictWriter(buffer, fieldnames=list(export_rows[0]))
            writer.writeheader()
            writer.writerows(export_rows)
            st.download_button(
                _a(lang, "export"),
                buffer.getvalue().encode("utf-8"),
                "hydrozero_model_arena.csv",
                "text/csv",
            )
        else:
            st.info(_a(lang, "empty"))

    if unavailable:
        with st.expander(
            "Unavailable models and checkpoints"
            if lang == "en"
            else "Modèles et checkpoints indisponibles"
        ):
            for item in unavailable:
                st.caption(item)
    render_lab_footer()
