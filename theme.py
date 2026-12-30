"""Disco visual theme: Sequoia Analytics "Audio Intelligence / Listening Division".

Colorway sampled from the login logo:
  black #050605, signal orange #FF8A3D, rust #3C2311 (the crosshair).

Usage in app.py, right after st.set_page_config(...):
    from theme import apply_theme, login_header
    apply_theme()
and at the top of the login screen:
    login_header()
"""
from pathlib import Path

import streamlit as st

# Palette
BLACK = "#050605"        # page background
PANEL = "#0E0B07"        # cards, sidebar, inputs
RUST = "#3C2311"         # borders, dividers (logo crosshair)
ORANGE_DIM = "#8A4C23"   # hover borders, secondary accents
ORANGE_MID = "#C76C30"   # muted accents
ORANGE = "#FF8A3D"       # primary accent (logo orange)
TEXT = "#F2E6DA"         # warm off-white body text
MUTED = "#A08670"        # labels, captions

# Ordered ramp for charts (e.g. genre breakdowns), brightest first
CHART_COLORS = [ORANGE, "#FFB27F", ORANGE_MID, "#E9A06B", ORANGE_DIM, "#6B3B1B", "#D9C3AE"]

LOGO_PATH = Path(__file__).with_name("assets") / "disco_logo.png"

_CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Michroma&family=Chakra+Petch:wght@400;500;600&display=swap');

:root {{
  --disco-black: {BLACK};
  --disco-panel: {PANEL};
  --disco-rust: {RUST};
  --disco-orange: {ORANGE};
  --disco-orange-dim: {ORANGE_DIM};
  --disco-text: {TEXT};
  --disco-muted: {MUTED};
}}

/* Base */
html, body, .stApp, [data-testid="stAppViewContainer"] {{
  background: var(--disco-black);
  color: var(--disco-text);
  font-family: 'Chakra Petch', system-ui, sans-serif;
}}
[data-testid="stHeader"] {{ background: transparent; }}
.stApp p, .stApp li, .stApp label, .stApp div {{ font-family: 'Chakra Petch', system-ui, sans-serif; }}
[data-testid="stIconMaterial"] {{ font-family: 'Material Symbols Rounded' !important; }}
.stApp a {{ color: var(--disco-orange); }}

/* Headings: wide, uppercase, tracked out like the wordmark */
.stApp h1, .stApp h2, .stApp h3 {{
  font-family: 'Michroma', sans-serif !important;
  font-weight: 400;
  text-transform: uppercase;
  letter-spacing: 0.18em;
  color: var(--disco-orange);
}}
.stApp h1 {{ font-size: 2.1rem; }}
.stApp h2 {{ font-size: 1.35rem; }}
.stApp h3 {{ font-size: 1.05rem; }}
.stApp h4, .stApp h5, .stApp h6 {{
  text-transform: uppercase;
  letter-spacing: 0.12em;
  color: var(--disco-orange);
}}
[data-testid="stCaptionContainer"], .stApp small {{ color: var(--disco-muted); letter-spacing: 0.04em; }}
.stApp hr {{ border-color: var(--disco-rust); }}

/* Sidebar */
[data-testid="stSidebar"] {{
  background: var(--disco-panel);
  border-right: 1px solid var(--disco-rust);
}}
[data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3 {{ font-size: 0.95rem; }}

/* Buttons: outlined orange, fill on hover; primary is solid */
.stButton > button, .stDownloadButton > button, .stFormSubmitButton > button,
[data-testid^="stBaseButton"] {{
  background: transparent;
  color: var(--disco-orange);
  border: 1px solid var(--disco-orange);
  border-radius: 0;
  text-transform: uppercase;
  letter-spacing: 0.14em;
  font-weight: 600;
}}
.stButton > button:hover, .stDownloadButton > button:hover, .stFormSubmitButton > button:hover,
[data-testid^="stBaseButton"]:hover {{
  background: var(--disco-orange);
  color: var(--disco-black);
  border-color: var(--disco-orange);
}}
button[kind="primary"], [data-testid="stBaseButton-primary"], [data-testid="stBaseButton-primaryFormSubmit"] {{
  background: var(--disco-orange);
  color: var(--disco-black);
}}
button[kind="primary"]:hover, [data-testid="stBaseButton-primary"]:hover {{
  background: #FFA366;
}}

/* Inputs */
div[data-baseweb="input"], div[data-baseweb="textarea"], div[data-baseweb="select"] > div {{
  background: var(--disco-panel) !important;
  border: 1px solid var(--disco-rust) !important;
  border-radius: 0 !important;
}}
div[data-baseweb="input"]:focus-within, div[data-baseweb="textarea"]:focus-within {{
  border-color: var(--disco-orange) !important;
}}
.stApp input, .stApp textarea {{ color: var(--disco-text) !important; caret-color: var(--disco-orange); }}

/* Metrics: panel with an orange edge, value in the wordmark face */
[data-testid="stMetric"] {{
  background: var(--disco-panel);
  border: 1px solid var(--disco-rust);
  border-left: 3px solid var(--disco-orange);
  padding: 0.8rem 1rem;
}}
[data-testid="stMetricLabel"] * {{
  text-transform: uppercase;
  letter-spacing: 0.14em;
  color: var(--disco-muted) !important;
  font-size: 0.75rem;
}}
[data-testid="stMetricValue"] {{
  font-family: 'Michroma', sans-serif !important;
  color: var(--disco-orange);
}}

/* Tabs: box style */
[data-baseweb="tab-list"] {{ border-bottom: none !important; gap: 0 !important; }}
[data-baseweb="tab"] {{
  border: 1px solid var(--disco-rust) !important;
  padding: 12px 18px !important;
  font-size: 13px !important;
  font-weight: 600 !important;
  text-transform: uppercase;
  letter-spacing: 0.16em;
  color: var(--disco-orange) !important;
  background: transparent !important;
}}
[data-baseweb="tab"][aria-selected="true"] {{
  background: var(--disco-orange) !important;
  color: var(--disco-black) !important;
  border-color: var(--disco-orange) !important;
}}
[data-baseweb="tab-highlight"] {{ display: none !important; }}

/* Sidebar operator toggles */
[data-testid="stSidebar"] [data-baseweb="radio"] {{
  border: 1px solid var(--disco-rust) !important;
  padding: 10px 0 !important;
  margin: 0 !important;
  background: transparent !important;
  justify-content: center;
}}
[data-testid="stSidebar"] [data-baseweb="radio"] > div:first-child {{
  display: none !important;
}}
[data-testid="stSidebar"] [data-baseweb="radio"]:has(input:checked) {{
  background: var(--disco-orange) !important;
  border-color: var(--disco-orange) !important;
}}
[data-testid="stSidebar"] [data-baseweb="radio"]:has(input:checked) > div:last-child {{
  color: var(--disco-black) !important;
}}
[data-testid="stSidebar"] [role="radiogroup"] {{
  gap: 0 !important;
}}

/* Bordered containers (st.container(border=True)) */
[data-testid="stVerticalBlockBorderWrapper"] {{
  background: var(--disco-panel) !important;
  border-color: var(--disco-rust) !important;
  border-radius: 0 !important;
}}

/* Expanders, alerts, JSON, tables */
[data-testid="stExpander"] details {{
  background: var(--disco-panel);
  border: 1px solid var(--disco-rust);
  border-radius: 0;
}}
[data-testid="stExpander"] summary:hover {{ color: var(--disco-orange); }}
[data-testid="stAlert"] {{ border-radius: 0; }}
[data-testid="stJson"] {{ background: var(--disco-panel); border: 1px solid var(--disco-rust); }}
[data-testid="stDataFrame"] {{ border: 1px solid var(--disco-rust); }}

/* Progress and spinners */
[data-testid="stProgress"] > div > div > div > div {{ background: var(--disco-orange); }}

/* Scrollbar */
::-webkit-scrollbar {{ width: 8px; height: 8px; }}
::-webkit-scrollbar-track {{ background: var(--disco-black); }}
::-webkit-scrollbar-thumb {{ background: var(--disco-rust); }}
::-webkit-scrollbar-thumb:hover {{ background: var(--disco-orange-dim); }}

/* Triple-stripe rule from the logo: st.markdown(STRIPES, unsafe_allow_html=True) */
.disco-stripes {{ margin: 0.75rem 0 1.25rem; }}
.disco-stripes span {{ display: block; height: 3px; background: var(--disco-orange); margin: 4px 0; }}
.disco-stripes span:nth-child(2) {{ opacity: 0.7; }}
.disco-stripes span:nth-child(3) {{ opacity: 0.4; }}

/* Overrides for Disco's older inline styles */
.disco-header {{ font-family: 'Michroma', sans-serif !important; font-weight: 400 !important; color: var(--disco-orange) !important; text-shadow: 0 0 28px rgba(255,138,61,0.35) !important; }}
.disco-sub {{ font-family: 'Chakra Petch', sans-serif !important; font-weight: 600 !important; color: var(--disco-muted) !important; }}
.success-box, .warning-box, .error-box, .info-box {{ border-radius: 0 !important; background: var(--disco-panel) !important; color: var(--disco-text); }}
.success-box {{ border: 1px solid var(--disco-orange) !important; border-left-width: 3px !important; }}
.info-box {{ border: 1px solid var(--disco-orange-dim) !important; border-left-width: 3px !important; }}
.warning-box {{ border: 1px solid #E0A030 !important; border-left-width: 3px !important; }}
.error-box {{ border: 1px solid #E5484D !important; border-left-width: 3px !important; }}

/* Signal Lock reticle: outer ring pulses while a reel is processing */
.disco-ring-pulse {{ transform-box: fill-box; transform-origin: center; animation: disco-pulse 1.2s ease-in-out infinite alternate; }}
@keyframes disco-pulse {{ from {{ transform: scale(1.18); opacity: 0.4; }} to {{ transform: scale(1); opacity: 1; }} }}
@media (prefers-reduced-motion: reduce) {{ .disco-ring-pulse {{ animation: none; }} }}
</style>
"""

STRIPES = '<div class="disco-stripes"><span></span><span></span><span></span></div>'

_RING_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" width="36" height="36">'
    '<rect width="512" height="512" rx="72" fill="#050605"/>'
    '<g fill="none" stroke="#FF8A3D" stroke-width="26">'
    '<circle cx="256" cy="256" r="200"/><circle cx="256" cy="256" r="100"/>'
    '</g><circle cx="256" cy="256" r="32" fill="#FF8A3D"/></svg>'
)


def apply_theme() -> None:
    """Inject the Disco CSS. Call once per run, right after st.set_page_config()."""
    st.markdown(_CSS, unsafe_allow_html=True)


def login_header() -> None:
    """Centered logo for the login screen. Falls back to a text wordmark if the image is missing."""
    _, mid, _ = st.columns([1, 2, 1])
    with mid:
        if LOGO_PATH.exists():
            st.image(str(LOGO_PATH))
        else:
            st.markdown("# DISCO")
            st.markdown(STRIPES, unsafe_allow_html=True)


def stripes() -> None:
    """Draw the logo's triple-stripe divider."""
    st.markdown(STRIPES, unsafe_allow_html=True)


def sidebar_brand() -> None:
    """Ring mark + DISCO + LISTENING DIVISION for the sidebar top."""
    st.markdown(
        f'<div style="display:flex;align-items:center;gap:10px;margin-bottom:4px">'
        f'{_RING_SVG}'
        f'<div>'
        f'<div style="font-family:\'Michroma\',sans-serif;color:{ORANGE};font-size:16px;'
        f'letter-spacing:0.18em">DISCO</div>'
        f'<div style="font-size:11px;color:{MUTED};letter-spacing:0.16em;'
        f'text-transform:uppercase">LISTENING DIVISION</div>'
        f'</div></div>',
        unsafe_allow_html=True,
    )
