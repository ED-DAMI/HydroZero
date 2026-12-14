"""Theme HydroZero et composants visuels Streamlit."""

from __future__ import annotations

from html import escape

import streamlit as st

from src.models.base import Reading

STATUS = {
    "proposed": ("Proposé", "ok", "Lecture proposée · confirmation par l'agent"),
    "review_required": ("À vérifier", "warn", "Vérification approfondie requise"),
    "invalid": ("Invalide", "bad", "Nouvelle photo ou saisie manuelle requise"),
}


def apply_styles() -> None:
    """Applique le thème navy/aqua fourni pour HydroZero."""
    st.markdown(
        """
        <style>
        :root { color-scheme: light; }
        html, body, [class*="css"], .stApp {
          font-family: Manrope, "Segoe UI", system-ui, sans-serif;
        }
        .stApp {
          color: #0B2447;
          background:
            radial-gradient(900px 420px at 85% -10%, rgba(34,211,238,.16), transparent 60%),
            radial-gradient(700px 380px at -5% 0%, rgba(8,145,178,.08), transparent 60%),
            #F2F8FA;
        }
        [data-testid="stHeader"] { background: transparent; }
        [data-testid="stToolbar"], #MainMenu, footer { visibility: hidden; }
        .block-container { max-width: 1080px; padding-top: 3rem; padding-bottom: 4rem; }
        h1, h2, h3 { color: #0B2447; letter-spacing: -.02em; }
        section[data-testid="stSidebar"] {
          background: linear-gradient(180deg, #0B2447 0%, #0F3460 60%, #0C4A6E 100%);
          border-right: 0;
        }
        section[data-testid="stSidebar"] label,
        section[data-testid="stSidebar"] p,
        section[data-testid="stSidebar"] span,
        section[data-testid="stSidebar"] small,
        section[data-testid="stSidebar"] h1,
        section[data-testid="stSidebar"] h2,
        section[data-testid="stSidebar"] h3,
        section[data-testid="stSidebar"] [data-testid="stWidgetLabel"] {
          color: #E6F1F7 !important;
        }
        section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] * {
          color: #9DB7C9 !important;
        }
        section[data-testid="stSidebar"] [data-baseweb="select"] > div {
          background: rgba(255,255,255,.08); border: 1px solid rgba(255,255,255,.2);
          border-radius: 12px; color: #fff;
        }
        section[data-testid="stSidebar"] [data-baseweb="select"] svg { fill: #fff; }
        section[data-testid="stSidebar"] hr { border-color: rgba(255,255,255,.12); }
        [data-testid="stVerticalBlockBorderWrapper"] { border-radius: 18px; border-color: #DCE8EE; }
        [data-testid="stFileUploaderDropzone"] {
          background: linear-gradient(180deg, #F7FCFD, #EEF7FA); border: 2px dashed #9ED8E6;
          border-radius: 18px; padding: 1rem; transition: all .2s ease;
        }
        [data-testid="stFileUploaderDropzone"]:hover { border-color: #0891B2; background: #EAF7FB; }
        [data-testid="stFileUploaderDropzone"] * { color: #0B2447 !important; }
        [data-testid="stFileUploaderDropzone"] small { color: #5B7083 !important; }
        [data-testid="stFileUploaderDropzone"] button {
          border-radius: 10px; border: 1px solid #0891B2; background: #fff; font-weight: 700;
        }
        .main [data-baseweb="select"] > div {
          background: #fff; border: 1px solid #DCE8EE; border-radius: 12px; min-height: 44px;
        }
        .main [data-baseweb="select"] > div:hover { border-color: #0891B2; }
        .stButton > button {
          border-radius: 12px; font-weight: 700; padding: .55rem 1.1rem; min-height: 2.8rem;
          border: 1px solid #DCE8EE; background: #fff; color: #0B2447;
          transition: transform .15s ease, box-shadow .15s ease;
        }
        .stButton > button:hover {
          transform: translateY(-1px);
          box-shadow: 0 6px 18px rgba(11,36,71,.12);
          border-color: #0891B2;
        }
        .stButton > button[kind="primary"], button[data-testid="stBaseButton-primary"] {
          background: linear-gradient(135deg, #0891B2, #0E7490); color: #fff; border: 0;
          box-shadow: 0 8px 20px rgba(8,145,178,.28);
        }
        [data-testid="stAlert"] { border-radius: 14px; border: 1px solid #DCE8EE; }
        [data-testid="stDataFrame"] {
          border: 1px solid #DCE8EE; border-radius: 14px; overflow: hidden;
        }
        [data-testid="stExpander"] {
          border: 1px solid #DCE8EE; border-radius: 14px; background: #fff;
        }
        .hz-brand { display: flex; align-items: center; gap: .7rem; padding: .2rem 0 1.2rem; }
        .hz-drop {
          width: 38px; height: 38px; border-radius: 12px; display: grid; place-items: center;
          background: linear-gradient(135deg, #22D3EE, #0891B2); font-size: 20px;
          box-shadow: 0 6px 16px rgba(34,211,238,.4); }
        .hz-brand b { font-size: 1.15rem; color: #fff; letter-spacing: -.01em; }
        .hz-brand small {
          display: block; color: #9DB7C9; font-size: .72rem; letter-spacing: .08em;
          text-transform: uppercase;
        }
        .hz-eyebrow { display: inline-flex; align-items: center; gap: .5rem; font-size: .74rem;
          font-weight: 800; letter-spacing: .14em; text-transform: uppercase; color: #0891B2;
          background: rgba(8,145,178,.1); padding: .38rem .8rem; border-radius: 999px; }
        .hz-eyebrow i { width: 7px; height: 7px; border-radius: 50%; background: #0891B2;
          box-shadow: 0 0 0 4px rgba(8,145,178,.2); }
        .hz-title { font-size: 2.55rem; font-weight: 800; line-height: 1.1; margin: .9rem 0 .5rem;
          color: #0B2447; letter-spacing: -.03em; }
        .hz-title span { background: linear-gradient(90deg, #0891B2, #22D3EE);
          -webkit-background-clip: text; background-clip: text; color: transparent; }
        .hz-sub { font-size: 1rem; color: #5B7083; max-width: 650px; margin-bottom: 1.4rem; }
        .hz-section { display: flex; align-items: center; gap: .75rem; margin: 2rem 0 .9rem; }
        .hz-num {
          width: 30px; height: 30px; border-radius: 10px; display: grid; place-items: center;
          font-weight: 800; font-size: .9rem; color: #fff; background: #0B2447; }
        .hz-section h3 { margin: 0; font-size: 1.22rem; font-weight: 800; }
        .hz-hint { font-size: .82rem; color: #5B7083; margin-top: .45rem; }
        .hz-result {
          background: #fff; border: 1px solid #DCE8EE; border-radius: 22px;
          padding: 1.35rem 1.4rem;
          box-shadow: 0 14px 40px rgba(11,36,71,.08); }
        .hz-result-head {
          display: flex; justify-content: space-between; align-items: center; gap: .6rem;
          margin-bottom: 1rem;
        }
        .hz-label {
          font-size: .68rem; font-weight: 800; letter-spacing: .12em;
          text-transform: uppercase; color: #5B7083;
        }
        .hz-wheels { display: flex; gap: .48rem; justify-content: center; padding: 1rem .8rem;
          border-radius: 18px; background: linear-gradient(180deg, #0B2447, #13315C);
          box-shadow: inset 0 2px 10px rgba(0,0,0,.45); }
        .hz-wheel {
          position: relative; width: 60px; height: 82px; border-radius: 12px;
          display: grid; place-items: center;
          font-family: "JetBrains Mono", ui-monospace, Consolas, monospace;
          font-weight: 700; font-size: 2.7rem;
          color: #fff; background: linear-gradient(180deg, #1B2F4F 0%, #0A1A33 50%, #1B2F4F 100%);
          border: 1px solid rgba(255,255,255,.12);
          box-shadow: 0 4px 10px rgba(0,0,0,.35), inset 0 1px 0 rgba(255,255,255,.1);
        }
        .hz-wheel::after {
          content: ""; position: absolute; left: 0; right: 0; top: 50%; height: 1px;
          background: rgba(255,255,255,.07);
        }
        .hz-wheel.doubt {
          border-color: #F59E0B; color: #FCD34D;
          box-shadow: 0 0 0 3px rgba(245,158,11,.35), 0 4px 10px rgba(0,0,0,.35);
        }
        .hz-badge {
          display: inline-flex; align-items: center; gap: .4rem; font-size: .72rem;
          font-weight: 800;
          padding: .36rem .7rem; border-radius: 999px; white-space: nowrap; }
        .hz-badge::before {
          content: ""; width: 7px; height: 7px; border-radius: 50%; background: currentColor;
        }
        .hz-badge.ok { color: #059669; background: rgba(5,150,105,.12); }
        .hz-badge.warn { color: #D97706; background: rgba(217,119,6,.13); }
        .hz-badge.bad { color: #DC2626; background: rgba(220,38,38,.1); }
        .hz-conf { margin-top: 1.1rem; }
        .hz-conf-row {
          display: flex; justify-content: space-between; gap: .5rem; font-size: .8rem;
          color: #5B7083; margin-bottom: .4rem;
        }
        .hz-conf-row b {
          color: #0B2447; font-family: "JetBrains Mono", ui-monospace, Consolas, monospace;
          white-space: nowrap;
        }
        .hz-bar { height: 8px; border-radius: 99px; background: #E6EFF3; overflow: hidden; }
        .hz-bar > div {
          height: 100%; border-radius: 99px;
          background: linear-gradient(90deg, #0891B2, #22D3EE);
        }
        .hz-empty { text-align: center; padding: 2.6rem 1rem; border: 2px dashed #DCE8EE;
          border-radius: 20px; background: rgba(255,255,255,.6); min-height: 205px; display: flex;
          flex-direction: column; align-items: center; justify-content: center; }
        .hz-empty .ico { font-size: 2.2rem; }
        .hz-empty b { display: block; color: #0B2447; font-size: 1rem; margin: .5rem 0 .2rem; }
        .hz-empty span { color: #5B7083; font-size: .86rem; }
        .hz-preview-note { background: #FFF3D6; border: 1px solid #F2CC82; border-radius: 12px;
          color: #684800; padding: .7rem .85rem; margin: .7rem 0; font-size: .8rem; }
        @media (max-width: 700px) {
          .block-container { padding-left: 1rem; padding-right: 1rem; }
          .hz-title { font-size: 1.9rem; }
          .hz-wheel { width: 50px; height: 70px; font-size: 2.2rem; }
          .hz-wheels { gap: .3rem; padding: .75rem .45rem; }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def sidebar_brand() -> None:
    """Affiche la marque dans la barre latérale."""
    st.sidebar.markdown(
        '<div class="hz-brand"><div class="hz-drop">💧</div>'
        "<div><b>HydroZero</b><small>Every digit counts</small></div></div>",
        unsafe_allow_html=True,
    )


def hero() -> None:
    """Affiche le titre et la promesse de lecture vérifiable."""
    st.markdown(
        '<span class="hz-eyebrow"><i></i>HydroZero · Lecture vérifiable</span>'
        '<div class="hz-title">Lecture du <span>compteur d\'eau</span></div>'
        '<div class="hz-sub">Reconnaissance assistée par IA : cinq chiffres, zéros initiaux '
        "préservés, et chaque lecture reste vérifiable par l'agent.</div>",
        unsafe_allow_html=True,
    )


def section(num: int, title: str) -> None:
    """Affiche un titre d'étape numéroté."""
    st.markdown(
        f'<div class="hz-section"><div class="hz-num">{num}</div><h3>{escape(title)}</h3></div>',
        unsafe_allow_html=True,
    )


def hint(text: str) -> None:
    """Affiche un texte secondaire sous les contrôles."""
    st.markdown(f'<div class="hz-hint">{escape(text)}</div>', unsafe_allow_html=True)


def empty_state(title: str, text: str) -> None:
    """Affiche une zone vide accueillante pour l'image ou l'historique."""
    st.markdown(
        f'<div class="hz-empty"><div class="ico">📷</div><b>{escape(title)}</b>'
        f"<span>{escape(text)}</span></div>",
        unsafe_allow_html=True,
    )


def display_reading(
    reading: Reading,
    threshold: float = 0.6,
    *,
    preview: bool = False,
    model: str = "",
) -> None:
    """Affiche les cinq roues, un état de revue, et un score présenté sans surpromesse."""
    doubtful = (
        {4}
        if preview
        else {
            position
            for position, score in enumerate(reading.digit_confidences)
            if score < threshold
        }
    )
    state = "review_required" if doubtful else "proposed"
    label, tone, guidance = STATUS[state]
    wheels = "".join(
        f'<div class="hz-wheel{" doubt" if index in doubtful else ""}" '
        f'aria-label="Chiffre {index + 1}: {escape(digit)}'
        f'{", à vérifier" if index in doubtful else ""}">{escape(digit)}</div>'
        for index, digit in enumerate(reading.text)
    )
    percentage = min(1.0, max(0.0, reading.confidence)) * 100
    model_label = escape(model)
    score_label = "Score fictif de l'aperçu" if preview else "Score du modèle · non calibré"
    display_score = "58 % · exemple" if preview else f"{percentage:.0f} %"
    note = (
        '<div class="hz-preview-note"><strong>Aperçu fictif.</strong> '
        "La valeur et le chiffre signalé sont des exemples d'interface, pas une prédiction.</div>"
        if preview
        else ""
    )
    st.markdown(
        f'{note}<div class="hz-result" role="group" aria-label="Index proposé, état {label}">'
        '<div class="hz-result-head">'
        f'<span class="hz-label">Index proposé · {model_label}</span>'
        f'<span class="hz-badge {tone}">{label}</span></div>'
        f'<div class="hz-wheels" aria-label="Lecture {escape(reading.text)}">{wheels}</div>'
        '<div class="hz-conf"><div class="hz-conf-row">'
        f"<span>{score_label}</span><b>{display_score}</b></div>"
        f'<div class="hz-bar" role="img" aria-label="{display_score}">'
        f'<div style="width:{percentage:.0f}%"></div></div></div>'
        f'<div class="hz-hint">{guidance}</div></div>',
        unsafe_allow_html=True,
    )
    if preview:
        st.caption("Mode aperçu uniquement · désactivez-le pour exiger une vraie inférence.")
    elif doubtful:
        positions = ", ".join(str(position + 1) for position in sorted(doubtful))
        st.caption(f"Scores bruts sous le seuil expérimental aux positions : {positions}.")
    else:
        st.caption("Les scores sont bruts et ne représentent pas une probabilité calibrée.")
