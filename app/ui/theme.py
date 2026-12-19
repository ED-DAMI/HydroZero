"""Clear Water design tokens and responsive Streamlit host styling."""
# ruff: noqa: E501 -- embedded CSS uses compact declaration lines by design.

from __future__ import annotations

import streamlit as st


def apply_clear_water_styles(*, hide_sidebar: bool = False) -> None:
    """Apply the official light-first design system without changing app dependencies."""
    shell_css = ""
    if hide_sidebar:
        shell_css = """
        section[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"] {
          display:none !important;
        }
        header[data-testid="stHeader"] { display:none !important; height:0 !important; }
        .stApp [data-testid="stMainBlockContainer"] { margin-top:-31px !important; }
        """
    st.markdown(
        """
        <style>
        :root {
          color-scheme: light;
          --cw-ice: #EEF6F8;
          --cw-aqua: #E2F1F6;
          --cw-ocean: #0D7C8F;
          --cw-deep: #0A2E3A;
          --cw-blue: #D6ECF7;
          --cw-mint: #D3EFE3;
          --cw-sand: #FBE7C2;
          --cw-coral: #F9D8CF;
          --cw-white: #FFFFFF;
          --cw-muted: #5D7B88;
          --cw-line: rgba(13, 90, 106, .12);
          --cw-shadow: 0 22px 60px rgba(15, 77, 91, .09);
          --cw-radius-xl: 34px;
          --cw-radius-lg: 24px;
          --cw-radius-md: 16px;
          --cw-motion: 180ms ease;
        }
        html, body, [class*="css"], .stApp {
          font-family: Inter, "Segoe UI", Arial, sans-serif;
          color: var(--cw-deep);
        }
        .stApp {
          background:
            radial-gradient(ellipse at 4% 42%, rgba(185, 238, 221, .52), transparent 31%),
            radial-gradient(ellipse at 94% 39%, rgba(171, 216, 240, .56), transparent 33%),
            linear-gradient(125deg, #E6F4F6 0%, var(--cw-ice) 47%, #EAF5F6 100%);
        }
        header[data-testid="stHeader"] { background: transparent; }
        [data-testid="stToolbar"], #MainMenu, footer { visibility: hidden; }
        .block-container {
          width: 100%; max-width: none; padding: 20px clamp(16px, 2.8vw, 48px) 44px;
        }
        .stApp .block-container, .stApp [data-testid="stMainBlockContainer"] {
          padding-top:20px !important; padding-block-start:20px !important;
        }
        .stApp h1, .stApp h2, .stApp h3, .stApp p { color: var(--cw-deep); }
        .stApp a:focus-visible, .stApp button:focus-visible, .stApp summary:focus-visible {
          outline: 3px solid #F1785E; outline-offset: 3px;
        }
        .hz-overview { width: 100%; max-width: 1600px; margin: 0 auto; }
        .hz-overview * { box-sizing: border-box; }
        .hz-page-grid {
          display: grid; grid-template-columns: 1.42fr 1fr; gap: 18px;
          margin-top: 20px;
        }
        .hz-card {
          border: 1px solid rgba(255,255,255,.83); border-radius: var(--cw-radius-xl);
          background: rgba(255,255,255,.72); box-shadow: var(--cw-shadow);
          backdrop-filter: blur(16px); -webkit-backdrop-filter: blur(16px);
        }
        .hz-card-heading { display:flex; align-items:flex-start; justify-content:space-between; gap:16px; }
        .hz-card-heading h2 { margin:0; font-size:clamp(1.25rem, 1.65vw, 1.55rem); letter-spacing:-.045em; }
        .hz-card-heading p { margin:6px 0 0; font-size:.86rem; color:var(--cw-muted); }
        .hz-pill {
          display:inline-flex; align-items:center; justify-content:center; min-height:30px;
          padding:6px 13px; border-radius:999px; background:#D4F1E4; color:#267753;
          white-space:nowrap; font-size:.78rem; font-weight:700;
        }
        .hz-skip-link {
          position:absolute; left:-10000px; top:0; background:#fff; padding:10px 14px;
          border-radius:10px; z-index:1000;
        }
        .hz-skip-link:focus { left:10px; }
        .hz-nav-wrap { position:relative; z-index:40; margin:0 auto 4px; max-width:1600px; }
        .hz-nav {
          height:64px; min-height:64px; box-sizing:border-box; display:grid;
          grid-template-columns:minmax(180px,1fr) auto auto auto;
          position:relative;
          align-items:center; gap:clamp(12px,2vw,30px); padding:6px 12px 6px 24px;
          border:1px solid rgba(255,255,255,.92); border-radius:999px;
          background:rgba(255,255,255,.76); box-shadow:0 12px 35px rgba(28,89,103,.10);
          backdrop-filter:blur(18px); -webkit-backdrop-filter:blur(18px);
        }
        .hz-brand { display:inline-flex; align-items:center; gap:11px; min-width:0;
          color:var(--cw-deep); text-decoration:none; }
        .hz-brand-mark { display:grid; place-items:center; width:34px; height:38px; color:var(--cw-ocean); }
        .hz-brand-mark .hz-drop-mark { position:relative; display:block; width:22px; height:29px;
          background:var(--cw-ocean); clip-path:polygon(50% 0,67% 27%,86% 53%,94% 69%,90% 84%,77% 95%,61% 100%,39% 100%,23% 95%,10% 84%,6% 69%,14% 53%,33% 27%); }
        .hz-brand-mark .hz-drop-mark span { position:absolute; left:6px; top:12px; width:9px; height:3px;
          border-radius:99px; background:rgba(255,255,255,.82); transform:rotate(-45deg); }
        .hz-wordmark { font-size:1.3rem; font-weight:720; letter-spacing:-.045em; white-space:nowrap; }
        .hz-wordmark span { color:#F1785E; }
        .hz-nav-links { position:absolute; left:50%; display:flex; align-items:center;
          justify-content:center; gap:4px; transform:translateX(-50%); }
        .hz-nav-link, .hz-nav-menu summary {
          display:inline-flex; align-items:center; gap:7px; min-height:38px; padding:0 16px;
          border-radius:999px; color:#547381; text-decoration:none; font-size:.83rem;
          font-weight:600; white-space:nowrap; transition:background var(--cw-motion), color var(--cw-motion);
        }
        .hz-nav-link:hover, .hz-nav-menu summary:hover { color:var(--cw-deep); background:#E5F1F4; }
        .hz-nav-link.is-active { color:white; background:var(--cw-deep); }
        .hz-nav-menu.is-active summary { color:var(--cw-deep); font-weight:800; background:#E5F1F4; }
        .stApp .hz-nav a, .stApp .hz-overview a { text-decoration:none; }
        .stApp .hz-nav .hz-nav-link { color:#547381; }
        .stApp .hz-nav .hz-nav-link.is-active { color:#fff; }
        .stApp .hz-nav .hz-nav-link:hover { color:var(--cw-deep); }
        .stApp .hz-nav .hz-nav-link.is-active:hover { color:#fff; }
        .stApp .hz-nav .hz-nav-cta, .stApp .hz-overview .hz-button-primary { color:#fff; }
        .stApp .hz-nav .hz-nav-cta:hover, .stApp .hz-overview .hz-button-primary:hover { color:#fff; }
        .stApp .hz-nav .hz-brand { color:var(--cw-deep); }
        .stApp .hz-overview .hz-button-secondary { color:#234B58; }
        .hz-nav-menu { position:relative; }
        .hz-nav-menu summary { list-style:none; cursor:pointer; }
        .hz-nav-menu summary::-webkit-details-marker { display:none; }
        .hz-chevron { font-size:1.08rem; line-height:1; }
        .hz-dropdown, .hz-mobile-dropdown {
          position:absolute; top:calc(100% + 9px); left:0; z-index:60; min-width:220px;
          display:grid; gap:3px; padding:8px; border:1px solid #E4EFF2; border-radius:18px;
          background:rgba(255,255,255,.98); box-shadow:0 18px 42px rgba(10,46,58,.16);
        }
        .hz-dropdown a, .hz-mobile-dropdown a {
          display:flex; align-items:center; justify-content:space-between; gap:14px;
          padding:11px 12px; border-radius:12px; color:var(--cw-deep); text-decoration:none;
          font-size:.85rem; transition:background var(--cw-motion);
        }
        .hz-dropdown a:hover, .hz-mobile-dropdown a:hover { background:#EEF6F8; }
        .hz-dropdown a span { color:var(--cw-ocean); }
        .hz-language { display:flex; align-items:center; gap:7px; white-space:nowrap; color:#8AA2AC; }
        .hz-language a { color:#5D7B88; font-size:.8rem; text-decoration:none; }
        .hz-language a.is-current { color:#1C5968; font-weight:800; }
        .hz-nav-cta, .hz-button-primary {
          display:inline-flex; align-items:center; justify-content:center; gap:12px; min-height:44px;
          padding:0 22px; border:0; border-radius:999px; background:var(--cw-ocean);
          box-shadow:0 9px 22px rgba(13,124,143,.23); color:white; font-size:.85rem;
          font-weight:700; text-decoration:none; white-space:nowrap;
          transition:transform var(--cw-motion), box-shadow var(--cw-motion), background var(--cw-motion);
        }
        .hz-nav-cta:hover, .hz-button-primary:hover { color:white; background:#096B7A;
          box-shadow:0 13px 27px rgba(13,124,143,.3); transform:translateY(-2px); }
        .hz-mobile-menu { display:none; position:relative; }
        .hz-mobile-menu summary { list-style:none; cursor:pointer; width:44px; height:44px;
          display:grid; place-items:center; border-radius:50%; color:var(--cw-deep); font-size:1.15rem; }
        .hz-mobile-menu summary::-webkit-details-marker { display:none; }
        .hz-mobile-dropdown { left:auto; right:0; min-width:245px; max-height:calc(100vh - 88px); overflow:auto; }
        .hz-mobile-section-label { display:block; margin:9px 12px 2px; color:#839AA2;
          font-size:.65rem; font-weight:800; letter-spacing:.08em; text-transform:uppercase; }
        .hz-hero {
          position:relative; isolation:isolate; overflow:hidden; height:clamp(650px,52.5vw,740px);
          border:1px solid rgba(255,255,255,.92); border-radius:42px;
          background:
            radial-gradient(ellipse at 83% 34%, rgba(128,213,203,.53), transparent 26%),
            radial-gradient(ellipse at 95% 70%, rgba(143,194,234,.57), transparent 34%),
            radial-gradient(ellipse at 47% 76%, rgba(239,183,163,.32), transparent 20%),
            linear-gradient(118deg,#E4F2F5 0%,#DDF0F3 49%,#E4F1F6 100%);
          box-shadow:0 24px 70px rgba(36,103,114,.12);
        }
        .hz-hero::before { content:""; position:absolute; inset:0; z-index:-1; pointer-events:none;
          background:radial-gradient(ellipse at 4% 92%,rgba(179,237,218,.34),transparent 27%); }
        .hz-hero-copy { position:absolute; z-index:5; top:15.2%; left:4.7%; width:42%; max-width:610px; }
        .hz-eyebrow { display:inline-flex; align-items:center; gap:9px; padding:8px 15px;
          border:1px solid rgba(255,255,255,.92); border-radius:999px; background:rgba(255,255,255,.92);
          color:#547381; font-size:.78rem; font-weight:600; }
        .hz-eyebrow i { width:8px; height:8px; border-radius:50%; background:#59AE8C; }
        .hz-hero h1 { margin:28px 0 0; color:#0A2E3A !important; font-size:clamp(3.8rem,6vw,6.05rem);
          line-height:.97; font-weight:740; letter-spacing:-.052em; }
        .hz-hero h1 span { color:var(--cw-ocean) !important; }
        .hz-coral-underline { display:block; width:198px; height:16px; margin:12px 0 14px 245px;
          background:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='200' height='16' viewBox='0 0 200 16'%3E%3Cpath d='M2 8 Q18 -2 36 8 T70 8 T104 8 T138 8 T172 8 T198 8' fill='none' stroke='%23F1785E' stroke-width='5' stroke-linecap='round'/%3E%3C/svg%3E") center/contain no-repeat; }
        .hz-hero-description { max-width:470px; margin:0; color:#4F7482 !important; font-size:1.05rem;
          line-height:1.65; letter-spacing:.002em; }
        .hz-hero-actions { display:flex; align-items:center; gap:13px; margin-top:28px; }
        .hz-hero-actions .hz-button-primary { min-height:50px; padding:0 24px; }
        .hz-button-secondary { display:inline-flex; align-items:center; justify-content:center; min-height:50px;
          padding:0 23px; border:1.5px solid #5A7B86; border-radius:999px; color:#234B58;
          font-size:.85rem; font-weight:700; text-decoration:none; transition:background var(--cw-motion); }
        .hz-button-secondary:hover { background:rgba(255,255,255,.55); }
        .hz-hero-visual { position:absolute; z-index:2; top:2.8%; right:3.4%; width:48%; height:83%;
          display:flex; align-items:center; justify-content:center; }
        .hz-meter-halo { position:absolute; width:79%; aspect-ratio:1; border-radius:50%;
          background:rgba(122,207,197,.2); filter:blur(32px); }
        .hz-meter-stage { position:relative; z-index:1; display:block; width:min(94%,470px);
          max-height:100%; aspect-ratio:1; border-radius:50%;
          background:radial-gradient(circle at 48% 44%,#FFFFFF 0 60%,#F0F8FA 61% 69%,#0D7C8F 70% 74%,transparent 75%);
          filter:drop-shadow(0 16px 14px rgba(13,83,96,.14)); }
        .hz-meter-ticks { position:absolute; inset:7.5%; border-radius:50%;
          background:repeating-conic-gradient(from -2deg,transparent 0 2.75deg,#B9DDE7 2.8deg 3.18deg,transparent 3.22deg 3.75deg);
          mask:radial-gradient(circle,transparent 0 91%,#000 91.5% 96%,transparent 96.5%); }
        .hz-meter-face { position:absolute; inset:15.2%; border:1px solid #D9EBF0; border-radius:50%;
          background:linear-gradient(145deg,#FFFFFF,#EFF8FA); }
        .hz-meter-drop { position:absolute; z-index:2; left:46%; top:14.5%; width:8%; height:12%;
          background:var(--cw-ocean); border-radius:55% 45% 60% 40% / 68% 70% 30% 32%; transform:rotate(45deg); }
        .hz-meter-unit { position:absolute; z-index:2; left:0; right:0; top:34.8%; text-align:center;
          color:#5A7B86; font-size:clamp(.58rem,1vw,.8rem); font-weight:700; }
        .hz-meter-display-overlay { position:absolute; z-index:3; left:20.8%; top:42.2%; width:58.4%; height:14.4%;
          display:flex; align-items:center; gap:2%; overflow:hidden; padding:2.2%;
          border:2px dashed #0D91A2; border-radius:15px; background:#0A2E3A; pointer-events:none; }
        .hz-meter-digit { position:relative; z-index:1; display:grid; flex:1; min-width:0; height:100%;
          place-items:center; border-radius:10px; background:#124957; color:#FFFFFF;
          font:800 clamp(1.25rem,3vw,2.3rem)/1 ui-monospace,Consolas,monospace; }
        .hz-meter-digit.is-coral { background:#E76F52; }
        .hz-meter-scan-line { position:absolute; z-index:2; top:0; left:2%; width:96%; height:2px;
          background:linear-gradient(90deg,transparent 0%,#72F4F0 11%,#B7FFFA 50%,#72F4F0 89%,transparent 100%);
          box-shadow:0 0 7px 2px rgba(89,245,239,.62); opacity:.78;
          animation:hz-meter-scan 3.2s cubic-bezier(.45,0,.55,1) infinite alternate; }
        @keyframes hz-meter-scan { from { top:2%; } to { top:calc(98% - 2px); } }
        .hz-meter-gauge { position:absolute; z-index:2; left:41.6%; top:67.2%; width:16.8%; aspect-ratio:1;
          border:3px solid #9CD2DF; border-radius:50%; background:#fff; }
        .hz-meter-gauge:before { content:""; position:absolute; left:45%; top:45%; width:10%; height:10%;
          border-radius:50%; background:#0A2E3A; }
        .hz-meter-gauge i { position:absolute; left:49%; top:47%; width:3px; height:37%; border-radius:9px;
          background:#F06E51; transform:rotate(-42deg); transform-origin:top center; }
        .hz-metric { position:absolute; z-index:4; display:flex; flex-direction:column; gap:3px;
          width:max-content; max-width:200px; padding:13px 17px; border:1px solid rgba(255,255,255,.9);
          border-radius:24px; background:rgba(255,255,255,.78); backdrop-filter:blur(14px);
          box-shadow:0 15px 32px rgba(32,94,106,.13); animation:hz-float 5.8s ease-in-out infinite; }
        .hz-metric strong { color:#2560A4; font-size:clamp(1.45rem,2.2vw,2rem); line-height:1; letter-spacing:-.04em; }
        .hz-metric span { color:#4D7280; font-size:.72rem; line-height:1.3; white-space:nowrap; }
        .hz-metric small { max-width:190px; color:#79939C; font-size:.57rem; line-height:1.25; }
        .hz-metric-blue { top:17.5%; left:3%; animation-delay:-1.2s; }
        .hz-metric-aqua { top:41.2%; right:-1%; animation-delay:-3.3s; }
        .hz-metric-aqua strong { color:var(--cw-ocean); }
        .hz-metric-coral { bottom:16%; left:3%; animation-delay:-2.2s; }
        .hz-metric-coral strong { color:#D45C43; }
        @keyframes hz-float { 0%,100%{transform:translateY(0)} 50%{transform:translateY(-7px)} }
        .hz-illustration-note { position:absolute; z-index:5; left:4.7%; bottom:21px; margin:0;
          padding:7px 11px; border:1px solid rgba(255,255,255,.7); border-radius:999px;
          background:rgba(255,255,255,.58); color:#315D69 !important; font-size:.68rem; }
        .hz-waves { position:absolute; z-index:0; left:0; bottom:0; display:block; width:100%; height:122px;
          overflow:hidden; pointer-events:none; }
        .hz-wave { position:absolute; left:-3%; width:106%; border-radius:50% 50% 0 0 / 36% 36% 0 0; }
        .hz-wave-back { bottom:28%; height:58%; background:#B9E0E9; transform:rotate(1deg); }
        .hz-wave-mid { bottom:13%; height:53%; background:#8FCBD8; transform:rotate(-1.2deg); }
        .hz-wave-front { bottom:-11%; height:45%; background:#208999; transform:rotate(.5deg); }
        @keyframes hz-wave-drift { from{transform:translateX(-5px)} to{transform:translateX(5px)} }
        .hz-evolution, .hz-integrity, .hz-labs { padding:28px 30px 24px; }
        .hz-evolution { min-height:410px; background:linear-gradient(137deg,rgba(255,255,255,.81),rgba(247,250,239,.79)); }
        .hz-chart { display:flex; align-items:stretch; gap:18px; height:242px; margin-top:26px; }
        .hz-version { position:relative; flex:1; min-width:0; height:100%; text-align:center; }
        .hz-version summary { position:relative; display:block; width:100%; height:100%;
          list-style:none; cursor:pointer; border-radius:28px; }
        .hz-version summary::-webkit-details-marker { display:none; }
        .hz-bar-bg { position:absolute; inset:0 0 42px; display:block; overflow:hidden; border:1px solid #D6E8ED;
          border-radius:28px; background:#EAF3F5; }
        .hz-version-caption { position:absolute; z-index:2; right:0; bottom:0; left:0; height:42px;
          display:flex; flex-direction:column; align-items:center; justify-content:flex-end; padding-bottom:2px; }
        .hz-bar-fill { position:absolute; left:0; bottom:0; display:flex; width:100%; height:var(--bar-value);
          align-items:flex-start; justify-content:center; padding-top:7px;
          border-top:5px solid rgba(255,255,255,.42);
          background:#A3D4E0; transition:height 500ms cubic-bezier(.2,.8,.2,1); }
        .hz-version:nth-child(2) .hz-bar-fill { background:#69B6C9; }
        .hz-version:nth-child(3) .hz-bar-fill { background:#2B8CAF; }
        .hz-version:nth-child(4) .hz-bar-fill { background:#0D7C8F; }
        .hz-version.is-latest .hz-bar-bg { border:2px solid #F1785E; }
        .hz-bar-value { color:#0A2E3A; font-size:1.45rem; font-weight:800; letter-spacing:-.04em; }
        .hz-version:nth-child(n+3) .hz-bar-value { color:#fff; }
        .hz-version-label { display:block; margin:0; color:#64818B; font-size:.76rem; line-height:1.15; }
        .hz-latest-label { display:block; margin:2px 0 0; color:#E65F48; font-size:.68rem;
          font-weight:800; line-height:1.1; pointer-events:none; }
        .hz-version-detail { position:absolute; z-index:15; bottom:31px; left:50%; display:grid; gap:5px;
          width:min(290px,70vw); padding:16px; transform:translateX(-50%); border:1px solid #D8E8EB;
          border-radius:17px; background:#fff; box-shadow:0 18px 46px rgba(10,46,58,.18); text-align:left; }
        .hz-version-detail b { margin-top:4px; color:#0D7C8F; font-size:.68rem; text-transform:uppercase; letter-spacing:.07em; }
        .hz-version-detail span { color:#365E6A; font-size:.78rem; line-height:1.4; }
        .hz-version-detail .hz-checkpoint-note { padding-top:6px; border-top:1px solid #E8F0F2; color:#718992; }
        .hz-chart-note { margin:12px 0 0; color:#69848D !important; font-size:.7rem; }
        .hz-integrity { min-height:410px; background:linear-gradient(145deg,rgba(255,255,255,.82),rgba(226,242,250,.86)); }
        .hz-integrity-body { display:grid; grid-template-columns:minmax(138px,.8fr) 1.35fr; align-items:center;
          gap:20px; margin:25px 0 20px; }
        .hz-integrity-ring { position:relative; width:min(100%,156px); aspect-ratio:1; display:grid; place-items:center;
          justify-self:center; }
        .hz-integrity-ring::before { content:""; position:absolute; inset:0; border:12px solid #3FA477; border-radius:50%; }
        .hz-integrity-ring strong { margin-top:-2px; font-size:2rem; letter-spacing:-.055em; }
        .hz-integrity-ring span { position:absolute; top:61%; color:#68838B; font-size:.62rem; }
        .hz-integrity-list { display:grid; gap:0; margin:0; padding:0; list-style:none; }
        .hz-integrity-list li { display:flex; align-items:center; justify-content:space-between; gap:12px;
          min-height:48px; border-bottom:1px solid rgba(13,90,106,.07); color:#587783; font-size:.8rem; }
        .hz-integrity-list li:last-child { border-bottom:0; }
        .hz-integrity-list b { color:#3B936D; font:800 .92rem ui-monospace,Consolas,monospace; }
        .hz-caveat { margin:0; color:#758C94 !important; font-size:.66rem; line-height:1.45; }
        .hz-dataset-stamp { display:inline-block; margin-top:14px; color:#60818D; font-size:.66rem;
          font-weight:800; letter-spacing:.12em; text-decoration:none; text-transform:uppercase; }
        .hz-bottom-grid { grid-template-columns:2.05fr 1fr; margin-top:18px; }
        .hz-labs { min-height:465px; }
        .hz-checkpoint { align-self:center; margin:0 !important; text-align:right; }
        .hz-lab-grid { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:14px;
          margin-top:22px; }
        .hz-lab-tile { position:relative; display:flex; flex-direction:column; justify-content:space-between;
          min-height:168px; padding:22px; border:1px solid transparent; border-radius:25px;
          color:var(--cw-deep); text-decoration:none; overflow:hidden;
          transition:transform var(--cw-motion),box-shadow var(--cw-motion),border-color var(--cw-motion); }
        .hz-lab-tile:hover { color:var(--cw-deep); transform:translateY(-3px); box-shadow:0 15px 28px rgba(30,92,106,.12); }
        .hz-tile-vision { background:var(--cw-blue); }
        .hz-tile-arena { background:var(--cw-mint); }
        .hz-tile-stress { background:var(--cw-sand); }
        .hz-tile-wheel { background:var(--cw-coral); }
        .hz-tile-number { color:#4E7783; font:700 .7rem ui-monospace,Consolas,monospace; }
        .hz-lab-tile strong { font-size:1.12rem; letter-spacing:-.04em; }
        .hz-arrow { position:absolute; right:22px; bottom:17px; font-size:1.5rem; transition:transform var(--cw-motion); }
        .hz-lab-tile:hover .hz-arrow { transform:translate(3px,-3px); }
        .hz-discovery { position:relative; isolation:isolate; overflow:hidden; min-height:465px; padding:30px;
          background:#173F4A; color:#fff; }
        .hz-discovery h2 { position:relative; z-index:2; margin:0 0 14px; color:#fff !important;
          font-size:1.45rem; letter-spacing:-.05em; }
        .hz-discovery nav { position:relative; z-index:2; }
        .hz-discovery nav a { display:flex; align-items:center; justify-content:space-between; gap:15px;
          min-height:54px; border-bottom:1px solid rgba(255,255,255,.11); color:#E8F2F4;
          font-size:.86rem; text-decoration:none; transition:color var(--cw-motion),padding var(--cw-motion); }
        .hz-discovery nav a:hover { padding-left:5px; color:#8EE2CF; }
        .hz-discovery-orb { position:absolute; z-index:0; border-radius:50%; pointer-events:none; }
        .hz-orb-one { right:-55px; bottom:-52px; width:202px; height:202px; background:#126879; }
        .hz-orb-two { right:25px; bottom:-66px; width:106px; height:106px; background:#278A77; opacity:.72; }
        .hz-home-footer { display:flex; justify-content:space-between; gap:14px; padding:15px 4px 0;
          color:#718A92; font-size:.68rem; }
        .hz-future-page { max-width:880px; min-height:55vh; margin:0 auto; padding:clamp(32px,6vw,72px);
          border:1px solid rgba(255,255,255,.85); border-radius:34px; background:rgba(255,255,255,.75);
          box-shadow:var(--cw-shadow); }
        .hz-future-page h1 { margin:20px 0 8px; font-size:clamp(2rem,5vw,3.5rem); letter-spacing:-.06em; }
        .hz-future-page>p:first-of-type { color:#0D7C8F !important; font-size:1.1rem; font-weight:700; }
        .hz-future-copy { max-width:620px; margin:12px 0 28px; color:#5D7B88 !important; line-height:1.7; }
        @media (max-width: 1080px) {
          .block-container { padding-left:22px; padding-right:22px; }
          .hz-page-grid { grid-template-columns:1fr 1fr; }
          .hz-nav { gap:10px; padding-left:18px; }
          .hz-nav-link, .hz-nav-menu summary { padding:0 10px; font-size:.77rem; }
          .hz-nav-links { display:none; }
          .hz-mobile-menu { display:block; }
          .hz-hero-copy { width:46%; }
          .hz-hero h1 { font-size:clamp(3.7rem,6vw,5rem); }
          .hz-hero-visual { right:3%; width:49%; }
          .hz-coral-underline { width:145px; margin-left:160px; }
          .hz-metric { padding:11px 13px; }
          .hz-bottom-grid { grid-template-columns:1.75fr 1fr; }
        }
        @media (min-width: 761px) and (max-width: 900px) {
          .hz-page-grid, .hz-bottom-grid { grid-template-columns:1fr; }
          .hz-hero { height:auto; min-height:0; padding-bottom:128px; }
          .hz-hero-copy { position:relative; top:auto; left:auto; width:auto; max-width:700px;
            padding:48px 5.2% 0; }
          .hz-hero h1 { margin-top:24px; font-size:clamp(3.7rem,8vw,4.5rem); }
          .hz-hero-description { max-width:510px; }
          .hz-hero-visual { position:relative; top:auto; right:auto; width:100%; height:450px;
            margin:6px auto 0; }
          .hz-meter-stage { width:min(56%,430px); max-height:440px; }
          .hz-metric { padding:11px 14px; }
          .hz-metric-blue { top:3%; left:4%; }
          .hz-metric-aqua { top:7%; right:4%; }
          .hz-metric-coral { bottom:4%; left:4%; }
          .hz-illustration-note { left:5.2%; bottom:18px; }
        }
        @media (max-width: 760px) {
          .block-container { padding:10px 14px 28px; }
          .hz-page-grid { grid-template-columns:1fr; gap:14px; margin-top:14px; }
          .hz-card { border-radius:24px; }
          .hz-nav-wrap { margin-bottom:13px; }
          .stApp .block-container, .stApp [data-testid="stMainBlockContainer"] {
            padding-top:10px !important; padding-block-start:10px !important;
          }
          .hz-nav-wrap { margin-bottom:0; }
          .hz-nav { height:60px; min-height:60px; grid-template-columns:1fr auto auto auto; gap:8px; padding:6px 8px 6px 14px; }
          .hz-wordmark { font-size:1rem; }
          .hz-brand { gap:6px; }
          .hz-brand-mark { width:27px; }
          .hz-brand-mark .hz-drop-mark { width:19px; height:25px; }
          .hz-nav-links { display:none; }
          .hz-mobile-menu { display:block; }
          .hz-nav-cta { min-height:44px; padding:0 13px; font-size:.74rem; }
          .hz-language { gap:4px; font-size:.7rem; }
          .hz-language a { display:inline-flex; align-items:center; justify-content:center;
            min-width:24px; min-height:44px; font-size:.72rem; }
          .hz-hero { height:auto; min-height:0; padding:0 0 112px; border-radius:28px; }
          .hz-hero-copy { position:relative; top:auto; left:auto; width:auto; max-width:none; padding:34px 23px 0; }
          .hz-hero h1 { margin-top:22px; font-size:clamp(3.15rem,12vw,4.8rem); line-height:.98;
            font-weight:740; letter-spacing:-.055em; }
          .hz-coral-underline { width:135px; height:12px; margin:8px 0 12px 150px; }
          .hz-hero-description { max-width:500px; font-size:.94rem; }
          .hz-hero-actions { flex-wrap:wrap; gap:9px; margin-top:20px; }
          .hz-hero-actions .hz-button-primary, .hz-button-secondary { min-height:44px; padding:0 16px; font-size:.78rem; }
          .hz-hero-visual { position:relative; top:auto; right:auto; width:100%; height:304px; margin-top:2px; }
          .hz-meter-stage { width:min(79%,330px); max-height:304px; }
          .hz-metric { max-width:148px; padding:9px 10px; border-radius:15px; }
          .hz-metric strong { font-size:1.12rem; }
          .hz-metric span { white-space:normal; font-size:.65rem; line-height:1.3; }
          .hz-metric small { display:block; max-width:140px; font-size:.52rem; line-height:1.2; }
          .hz-metric-blue { top:5%; left:3%; }
          .hz-metric-aqua { top:7%; right:3%; }
          .hz-metric-coral { bottom:5%; left:4%; }
          .hz-waves { height:95px; }
          .hz-illustration-note { position:relative; left:auto; bottom:auto; max-width:none;
            margin:8px 20px 0; font-size:.61rem; }
          .hz-waves { height:95px; }
          .hz-evolution, .hz-integrity, .hz-labs { min-height:0; padding:22px 18px 18px; }
          .hz-chart { height:205px; gap:10px; margin-top:20px; }
          .hz-version summary, .hz-bar-bg { border-radius:20px; }
          .hz-bar-value { font-size:1.05rem; }
          .hz-version-label { font-size:.68rem; }
          .hz-latest-label { font-size:.59rem; }
          .hz-integrity-body { grid-template-columns:110px 1fr; gap:12px; margin:20px 0 14px; }
          .hz-integrity-ring { width:104px; }
          .hz-integrity-ring strong { font-size:1.5rem; }
          .hz-integrity-ring span { font-size:.5rem; }
          .hz-integrity-list li { min-height:42px; font-size:.7rem; }
          .hz-bottom-grid { grid-template-columns:1fr; }
          .hz-checkpoint { max-width:48%; font-size:.67rem !important; }
          .hz-lab-grid { gap:9px; margin-top:17px; }
          .hz-lab-tile { min-height:130px; padding:16px; border-radius:19px; }
          .hz-lab-tile strong { font-size:.95rem; }
          .hz-arrow { right:14px; bottom:12px; font-size:1.25rem; }
          .hz-discovery { min-height:330px; padding:24px; }
          .hz-home-footer { flex-direction:column; gap:5px; font-size:.62rem; }
        }
        @media (max-width:390px) {
          .hz-nav { gap:4px; padding-left:11px; }
          .hz-brand { gap:4px; }
          .hz-brand-mark { width:22px; }
          .hz-brand-mark .hz-drop-mark { width:16px; height:22px; }
          .hz-wordmark { font-size:.82rem; }
          .hz-nav-cta { min-height:44px; padding:0 8px; font-size:.64rem; }
          .hz-mobile-menu summary { width:44px; height:44px; }
          .hz-language { gap:2px; }
          .hz-language a { min-width:22px; font-size:.62rem; }
          .hz-hero h1 { font-size:3rem; }
          .hz-hero-actions { align-items:stretch; }
          .hz-hero-actions a { flex:1; }
          .hz-metric { max-width:132px; padding:8px 9px; }
          .hz-metric strong { font-size:1.02rem; }
          .hz-metric span { font-size:.61rem; }
          .hz-metric small { font-size:.49rem; }
          .hz-chart { gap:6px; }
          .hz-integrity-body { grid-template-columns:90px 1fr; gap:8px; }
          .hz-integrity-ring { width:88px; }
          .hz-integrity-list li { font-size:.64rem; }
        }
        @media (prefers-reduced-motion: reduce) {
          *, *::before, *::after { scroll-behavior:auto !important; animation-duration:.01ms !important;
            animation-iteration-count:1 !important; transition-duration:.01ms !important; }
          .hz-meter-scan-line { animation:none !important; top:50%; opacity:.4; }
        }
        __SHELL_CSS__
        </style>
        """.replace("__SHELL_CSS__", shell_css),
        unsafe_allow_html=True,
    )


def apply_smart_scan_styles() -> None:
    """Extend Clear Water tokens to the interactive recognition workspace."""
    st.markdown(
        """
        <style>
        .hz-scan-page, .hz-history-page { max-width:1420px; margin:0 auto 20px; padding:8px 0 2px; }
        .hz-scan-eyebrow { display:inline-flex; align-items:center; min-height:27px; padding:5px 12px;
          border-radius:999px; background:#DCEFF2; color:#0D7C8F; font-size:.68rem;
          font-weight:800; letter-spacing:.15em; }
        .hz-scan-page h1 { margin:14px 0 3px; color:#0A2E3A; font-size:clamp(2.25rem,5vw,4.1rem);
          font-weight:760; letter-spacing:-.055em; line-height:1.04; }
        .hz-scan-page>p { margin:8px 0 0; color:#5D7B88; font-size:clamp(.95rem,1.5vw,1.12rem); }
        .hz-scan-preprocess-note { max-width:1420px; margin:14px auto 0; color:#5D7B88;
          font-size:.8rem; line-height:1.55; }
        .stApp .st-key-hz-scan-capture,
        .stApp .st-key-hz-scan-intelligence {
          min-width:0; border:1px solid rgba(255,255,255,.92) !important; border-radius:28px !important;
          padding:clamp(14px,2vw,25px) !important; background:rgba(255,255,255,.87) !important;
          box-shadow:0 16px 46px rgba(15,77,91,.075) !important; }
        .stApp .st-key-hz-scan-intelligence {
          background:linear-gradient(145deg,rgba(211,239,227,.92),rgba(232,247,239,.87)) !important; }
        .hz-scan-card-marker { display:block; width:0; height:0; overflow:hidden; }
        .stApp .st-key-hz-scan-capture h3, .stApp .st-key-hz-scan-intelligence h3 {
          color:#0A2E3A; font-size:1.15rem; font-weight:750; letter-spacing:-.035em; }
        .stApp [data-testid="stFileUploaderDropzone"] { min-height:100px; padding:15px; border-radius:18px;
          background:#F7FCFD; border:1.5px dashed #9DCFD7; }
        .stApp [data-testid="stCameraInput"] { border-radius:18px; overflow:hidden; }
        .stApp [data-testid="stImage"] img { border-radius:15px; }
        .stApp [data-testid="stExpander"] { border:1px solid rgba(13,124,143,.16); border-radius:16px;
          background:rgba(226,241,246,.56); }
        .stApp div[role="radiogroup"] { gap:7px; flex-wrap:wrap; }
        .stApp div[role="radiogroup"] label { min-height:42px; padding:8px 13px; border:1px solid #D5E7EB;
          border-radius:999px; background:#fff; color:#365D69; }
        .stApp [data-testid="stWidgetLabel"] p, .stApp label { color:#315765; }
        .stApp .stButton > button, .stApp [data-testid="stDownloadButton"] button {
          min-height:46px; border:1px solid #0D7C8F; border-radius:999px; background:#0D7C8F;
          color:#fff !important; font-weight:750; box-shadow:0 8px 20px rgba(13,124,143,.16); }
        .stApp .stButton > button:hover, .stApp [data-testid="stDownloadButton"] button:hover {
          border-color:#0A6574; background:#0A6574; color:#fff !important; transform:translateY(-1px); }
        .stApp .stButton > button:disabled { border-color:#D6E8EB !important; background:#E2F1F3 !important;
          color:#6D8992 !important; box-shadow:none !important; cursor:not-allowed; }
        .hz-scan-wheel-window { display:grid; grid-template-columns:repeat(5,minmax(0,1fr)); gap:8px;
          width:100%; margin:8px 0 15px; padding:14px; border:1px solid rgba(255,255,255,.15);
          border-radius:22px; background:#0A2E3A; box-shadow:inset 0 0 0 1px rgba(8,53,64,.1); }
        .hz-scan-wheel { display:flex; min-width:0; min-height:84px; align-items:center; justify-content:center;
          flex-direction:column; gap:5px; border:1px solid rgba(255,255,255,.15); border-radius:13px;
          background:#15505C; color:#fff; animation:hz-digit-in .35s ease both; }
        .hz-scan-wheel:nth-child(2) { animation-delay:.05s; } .hz-scan-wheel:nth-child(3) { animation-delay:.1s; }
        .hz-scan-wheel:nth-child(4) { animation-delay:.15s; } .hz-scan-wheel:nth-child(5) { animation-delay:.2s; }
        .hz-scan-wheel b { font:750 clamp(1.8rem,4vw,2.65rem)/1 ui-monospace,Consolas,monospace; }
        .hz-scan-wheel small { color:#BFE4E7; font-size:.66rem; }
        .hz-scan-progress { position:relative; overflow:hidden; margin:10px 0; padding:13px 15px 13px 22px;
          border-radius:14px; background:#DCEFF2; color:#0A6574; font-weight:700; }
        .hz-scan-progress-line { position:absolute; inset:0 auto 0 0; width:22%;
          background:linear-gradient(90deg,transparent,rgba(13,124,143,.2),transparent);
          animation:hz-scan-sweep 1.25s ease-in-out infinite; }
        @keyframes hz-scan-sweep { from { transform:translateX(-120%); } to { transform:translateX(520%); } }
        @keyframes hz-digit-in { from { opacity:.35; transform:translateY(7px); } to { opacity:1; transform:none; } }
        .hz-scan-page [data-testid="stMetric"] { min-width:0; padding:9px 10px; border:1px solid #E0ECEE;
          border-radius:14px; background:rgba(255,255,255,.75); }
        .hz-scan-page [data-testid="stMetricLabel"] { color:#5D7B88; font-size:.7rem; }
        .hz-scan-page [data-testid="stMetricValue"] { color:#0D7C8F; font-size:1.05rem; }
        .hz-history-list { display:grid; grid-template-columns:repeat(auto-fit,minmax(min(100%,310px),1fr));
          gap:12px; margin:14px 0 18px; }
        .hz-history-item { min-width:0; padding:16px 18px; border:1px solid #D7E8E9; border-radius:18px;
          background:rgba(255,255,255,.86); box-shadow:0 8px 24px rgba(15,77,91,.045); }
        .hz-history-item-heading { display:flex; align-items:center; justify-content:space-between; gap:12px;
          margin-bottom:12px; }
        .hz-history-item-heading code { color:#0D7C8F; font:750 1.2rem ui-monospace,Consolas,monospace;
          letter-spacing:.08em; }
        .hz-history-status { display:inline-flex; max-width:65%; padding:6px 9px; border-radius:999px;
          background:#E2F1F6; color:#315765; font-size:.67rem; text-align:center; }
        .hz-status-verified { background:#D3EFE3; color:#247A59; }
        .hz-status-corrected { background:#FBE7C2; color:#85551B; }
        .hz-history-item p { display:grid; grid-template-columns:minmax(90px,.8fr) minmax(0,1.5fr);
          gap:10px; margin:7px 0; color:#718A92; font-size:.72rem; }
        .hz-history-item p span { min-width:0; color:#234B58; font-weight:600; overflow-wrap:anywhere; }
        .hz-scan-page [data-testid="stForm"] { padding:12px; border:1px solid #D8E9E8; border-radius:16px;
          background:rgba(255,255,255,.62); }
        .hz-scan-page [data-testid="stAlert"] { border-radius:15px; }
        .stApp .st-key-hz-scan-intelligence > div { min-width:0; }
        @media(max-width:900px) {
          .stApp:has(.hz-scan-capture-marker) [data-testid="stMainBlockContainer"] > div[data-testid="stHorizontalBlock"] {
            flex-wrap:wrap; gap:16px; }
          .stApp:has(.hz-scan-capture-marker) [data-testid="stMainBlockContainer"] > div[data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
            flex:1 1 100%; min-width:100% !important; width:100% !important; }
        }
        @media(max-width:600px) {
          .hz-scan-page { margin-bottom:14px; }
          .hz-scan-page h1 { font-size:clamp(2rem,10vw,3rem); }
          .stApp .st-key-hz-scan-capture, .stApp .st-key-hz-scan-intelligence {
            padding:13px !important; border-radius:22px !important; }
          .stApp .st-key-hz-scan-capture [data-testid="stHorizontalBlock"],
          .stApp .st-key-hz-scan-intelligence [data-testid="stHorizontalBlock"] {
            flex-wrap:wrap; gap:8px; }
          .stApp .st-key-hz-scan-capture [data-testid="stColumn"],
          .stApp .st-key-hz-scan-intelligence [data-testid="stColumn"] {
            flex:1 1 100%; min-width:100% !important; width:100% !important; }
          .hz-scan-wheel-window { gap:5px; padding:9px; border-radius:17px; }
          .hz-scan-wheel { min-height:68px; border-radius:10px; }
          .hz-scan-wheel b { font-size:clamp(1.55rem,9vw,2.15rem); }
          .stApp .stButton > button, .stApp [data-testid="stDownloadButton"] button { min-height:48px; }
        }
        @media(prefers-reduced-motion:reduce) {
          .hz-scan-wheel, .hz-scan-progress-line { animation-duration:.01ms !important; animation-iteration-count:1 !important; }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
