"""Small, explicit English/French copy catalog for the application UI."""

from __future__ import annotations

COPY = {
    "en": {
        "overview": "Overview",
        "smart_scan": "Smart Scan",
        "history": "Reading History",
        "ai_lab": "AI Laboratory",
        "discovery": "Discovery",
        "cta": "Smart Scan",
        "eyebrow": "HydroZero / Computer Vision",
        "headline_a": "Every drop.",
        "headline_b": "Every ",
        "headline_digit": "digit.",
        "description": (
            "Crop the five-wheel display and HydroZero proposes a reading for your review, "
            "powered by a multi-head ResNet18."
        ),
        "explore": "Explore Smart Scan",
        "history_button": "Reading history",
        "illustration": (
            "Recorded validation example: {reading} · {image} · {model}, epoch {epoch}. "
            "Decorative scanning animation; no inference is running."
        ),
        "meter_aria": (
            "Recorded validation sample {image}: model {model}, epoch {epoch}, "
            "reading {reading}. Decorative meter illustration."
        ),
        "digit_accuracy": "Digit accuracy · official test",
        "exact_match": "Exact match · official test",
        "dataset_images": "Dataset images · 5-digit",
        "recorded": "Recorded result · Colab evaluation; not rerun locally",
        "recorded_short": "Recorded · Colab",
        "dataset_source": "Dryad Word-Wheel Water Meter Dataset",
        "model_evolution": "Model evolution",
        "model_subtitle": "CNN multi-head ResNet18 · validation exact match",
        "improvement": "+45.48 pts",
        "version": "V",
        "latest": "latest",
        "validation_only": (
            "Validation results only · official test scores are shown separately above."
        ),
        "configuration": "Configuration",
        "input": "Input",
        "training": "Training",
        "duration": "Training duration",
        "not_recorded": "Not recorded in the experiment artifacts",
        "source": "Evidence",
        "data_integrity": "Data integrity",
        "audit_subtitle": "Four recorded dataset checks",
        "all_clear": "Recorded audit",
        "checks_clean": "documented checks",
        "audit_ring_label": "Four checks in the previously reported dataset audit",
        "missing_images": "Missing images",
        "shared_paths": "Shared image paths",
        "cross_duplicates": "Exact cross-split image duplicates",
        "label_overlap": "Train / validation label overlap",
        "integrity_caveat": (
            "These four checks do not rule out every possible form of data leakage."
        ),
        "revised_dataset": "Dryad · revised labels · 04 Dec 2026",
        "research_link": "Research Center",
        "dataset_link": "Dataset Explorer",
        "water_link": "Water Intelligence",
        "challenge_link": "Challenge Mode",
        "ai_title": "AI Laboratory",
        "checkpoint": "Frozen CNN checkpoint · epoch 37",
        "vision_lab": "Vision Lab",
        "model_arena": "Model Arena",
        "stress_lab": "Stress Lab",
        "wheel_lab": "Wheel Lab",
        "platform_status": "Clear Water · recorded results are labeled",
        "simulation_note": "Decorative meter illustration · no model is running here.",
        "future_title": "This module is not available yet",
        "future_copy": (
            "No results or controls are shown until the required project data and functionality "
            "are available."
        ),
        "back_home": "Back to Overview",
        "scan_note": "The Smart Scan page accepts a cropped five-wheel display.",
    },
    "fr": {
        "overview": "Vue d’ensemble",
        "smart_scan": "Lecture IA",
        "history": "Historique",
        "ai_lab": "Laboratoire IA",
        "discovery": "Découvrir",
        "cta": "Lecture IA",
        "eyebrow": "HydroZero / Vision par ordinateur",
        "headline_a": "Chaque goutte.",
        "headline_b": "Chaque ",
        "headline_digit": "chiffre.",
        "description": (
            "Recadrez l’afficheur à cinq roues : HydroZero propose une lecture à vérifier, "
            "grâce à un ResNet18 multi-têtes."
        ),
        "explore": "Essayer la lecture IA",
        "history_button": "Historique des lectures",
        "illustration": (
            "Exemple de validation enregistré : {reading} · {image} · {model}, époque {epoch}. "
            "Balayage décoratif ; aucune inférence n’est en cours."
        ),
        "meter_aria": (
            "Échantillon de validation enregistré {image} : modèle {model}, époque {epoch}, "
            "lecture {reading}. Illustration décorative du compteur."
        ),
        "digit_accuracy": "Exactitude par chiffre · test officiel",
        "exact_match": "Index exact · test officiel",
        "dataset_images": "Images du jeu · 5 chiffres",
        "recorded": "Résultat enregistré · évaluation Colab, non relancée en local",
        "recorded_short": "Enregistré · Colab",
        "dataset_source": "Jeu Word-Wheel Water Meter de Dryad",
        "model_evolution": "Évolution du modèle",
        "model_subtitle": "CNN ResNet18 multi-têtes · exactitude validation",
        "improvement": "+45,48 pts",
        "version": "V",
        "latest": "actuelle",
        "validation_only": (
            "Résultats validation uniquement · les scores test sont affichés à part."
        ),
        "configuration": "Configuration",
        "input": "Entrée",
        "training": "Entraînement",
        "duration": "Durée d’entraînement",
        "not_recorded": "Non enregistrée dans les artefacts d’expérience",
        "source": "Source",
        "data_integrity": "Intégrité des données",
        "audit_subtitle": "Quatre contrôles documentés du jeu de données",
        "all_clear": "Audit documenté",
        "checks_clean": "contrôles documentés",
        "audit_ring_label": "Quatre contrôles de l’audit du jeu de données déjà rapporté",
        "missing_images": "Images manquantes",
        "shared_paths": "Chemins d’images partagés",
        "cross_duplicates": "Doublons exacts entre splits",
        "label_overlap": "Chevauchement des index train / validation",
        "integrity_caveat": (
            "Ces quatre contrôles n’excluent pas toutes les formes possibles de fuite de données."
        ),
        "revised_dataset": "Dryad · labels révisés · 04 déc. 2026",
        "research_link": "Centre de recherche",
        "dataset_link": "Explorer les données",
        "water_link": "Intelligence de l’eau",
        "challenge_link": "Défi humain / IA",
        "ai_title": "Laboratoire IA",
        "checkpoint": "Checkpoint CNN figé · époque 37",
        "vision_lab": "Labo Vision",
        "model_arena": "Arène des modèles",
        "stress_lab": "Labo Stress",
        "wheel_lab": "Labo Roues",
        "platform_status": "Clear Water · les résultats enregistrés sont indiqués",
        "simulation_note": "Compteur décoratif · aucun modèle n’est en cours d’exécution.",
        "future_title": "Ce module n’est pas encore disponible",
        "future_copy": (
            "Aucun résultat ni contrôle n’est affiché tant que les données et fonctionnalités "
            "nécessaires ne sont pas disponibles."
        ),
        "back_home": "Retour à la vue d’ensemble",
        "scan_note": "La lecture IA attend une image recadrée sur les cinq roues.",
    },
}


def text(lang: str, key: str) -> str:
    """Return translated UI copy, falling back safely to English."""
    return COPY.get(lang, COPY["en"]).get(key, COPY["en"].get(key, key))
