"""Shared Clear Water visual treatment for the scientific laboratory pages."""
# ruff: noqa: E501 -- Embedded CSS is scoped and kept together for injection.

from __future__ import annotations

import streamlit as st

LAB_COLORS = {
    "vision-lab": "#D6ECF7",
    "model-arena": "#D3EFE3",
    "stress-lab": "#FBE7C2",
    "wheel-lab": "#F9D8CF",
}


def apply_lab_styles(page_key: str) -> None:
    accent = LAB_COLORS.get(page_key, "#D6ECF7")
    st.html(
        f"""
        <style>
        .stApp {{ --hz-active-lab:{accent}; }}
        .hz-lab-page {{ max-width:1480px; margin:0 auto 18px; padding:8px 0 0; }}
        .hz-lab-eyebrow {{ display:inline-flex; align-items:center; padding:7px 13px; border-radius:999px;
          color:#0D7C8F; background:{accent}; font-size:.68rem; font-weight:800; letter-spacing:.15em; }}
        .hz-lab-page h1 {{ margin:15px 0 5px; color:#0A2E3A; font-size:clamp(2.3rem,5.2vw,4rem);
          line-height:1.04; letter-spacing:-.045em; font-weight:740; }}
        .hz-lab-subtitle {{ max-width:900px; margin:0; color:#315765; font-size:1.05rem; }}
        .hz-lab-data-note {{ max-width:1080px; margin:12px 0 8px; color:#5D7B88; font-size:.82rem; }}
        .hz-lab-footer {{ height:24px; }}
        .stApp .st-key-hz-lab-card, .stApp .st-key-hz-lab-soft-card {{ min-width:0;
          border:1px solid rgba(255,255,255,.93) !important; border-radius:25px !important;
          padding:clamp(15px,2vw,24px) !important; background:rgba(255,255,255,.9) !important;
          box-shadow:0 15px 42px rgba(10,46,58,.065) !important;
          transition:transform .18s ease, box-shadow .18s ease; }}
        .stApp .st-key-hz-lab-card:hover, .stApp .st-key-hz-lab-soft-card:hover {{
          transform:translateY(-2px); box-shadow:0 19px 46px rgba(10,46,58,.09) !important; }}
        .stApp .st-key-hz-lab-soft-card {{ background:linear-gradient(145deg,{accent}cc,rgba(255,255,255,.88)) !important; }}
        .stApp .st-key-hz-lab-card h2, .stApp .st-key-hz-lab-soft-card h2 {{ color:#0A2E3A; letter-spacing:-.025em; }}
        .stApp [data-testid="stDataFrame"] {{ border:1px solid #DAE9EC; border-radius:16px; overflow:hidden; }}
        .stApp [data-testid="stAlert"] {{ border-radius:15px; }}
        .hz-lab-architecture {{ display:flex; align-items:center; justify-content:center; flex-wrap:wrap;
          gap:8px; margin:12px 0; }}
        .hz-lab-architecture span {{ display:inline-flex; align-items:center; min-height:42px; padding:9px 12px;
          border:1px solid #C6DFE7; border-radius:13px; background:#F7FCFD; color:#234B58; font-size:.8rem; }}
        .hz-lab-architecture b {{ color:#0D7C8F; }}
        .hz-wheel-stage {{ display:flex; justify-content:center; gap:8px; overflow:hidden; padding:17px;
          border-radius:22px; background:#0A2E3A; }}
        .hz-wheel-window {{ display:flex; min-width:54px; height:58px; overflow:hidden; align-items:center;
          justify-content:center; padding:0 7px; border:1px solid #8DBCC5; border-radius:13px;
          background:#15505C; color:white; text-align:center; font:750 1.8rem/1.2 ui-monospace,Consolas,monospace; }}
        .hz-wheel-strip {{ display:flex; flex-direction:column; width:100%; transition:transform .15s linear; }}
        .hz-wheel-strip span, .hz-wheel-static {{ display:flex; height:56px; align-items:center; justify-content:center; }}
        .hz-wheel-window.is-moving {{ border-color:#F07962; box-shadow:0 0 0 2px #F0796244; }}
        .hz-lab-cam-overlay {{ display:block; width:100%; border-radius:16px; }}
        .stApp .stButton > button, .stApp [data-testid="stDownloadButton"] button {{ min-height:44px;
          border-radius:999px; font-weight:730; }}
        .stApp button:focus-visible, .stApp a:focus-visible, .stApp input:focus-visible {{ outline:3px solid #0D7C8F !important;
          outline-offset:2px !important; }}
        @media(max-width:780px) {{ .hz-lab-page {{ padding-top:3px; }} .hz-lab-page h1 {{ font-size:2.55rem; }}
          .stApp .st-key-hz-lab-card, .stApp .st-key-hz-lab-soft-card {{ padding:15px !important; border-radius:21px !important; }}
          .hz-wheel-stage {{ gap:5px; padding:10px; }} .hz-wheel-window {{ min-width:0; flex:1; padding:0 3px; font-size:1.35rem; }} }}
        @media(prefers-reduced-motion:reduce) {{ *, *::before, *::after {{ scroll-behavior:auto !important;
          animation-duration:.01ms !important; animation-iteration-count:1 !important; transition-duration:.01ms !important; }} }}
        </style>
        """
    )
