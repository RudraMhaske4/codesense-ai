import csv
import html as _html
import io
import json
from datetime import datetime

import plotly.graph_objects as go
import plotly.io as pio
import requests
import streamlit as st

# ============================================================
# CONFIG & SESSION STATE
# ============================================================

API_URL = "http://127.0.0.1:8000"

st.set_page_config(
    page_title="CodeSense | Code Quality Platform",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

SEV_COLOR = {"high": "#E5484D", "medium": "#E39A1B", "low": "#3E8BD6"}
STATUS_OPTIONS = ["Open", "In Progress", "Resolved", "Accepted Risk"]

PAGES = [
    "Overview",
    "Explorer",
    "GitHub Analyzer",
    "Risk Analysis",
    "Files",
    "Metrics",
    "Report",
    "AI Assistant",
    "About",
]

if "theme" not in st.session_state:
    st.session_state["theme"] = "Light"
if "ai_history" not in st.session_state:
    st.session_state["ai_history"] = []
if "triage" not in st.session_state:
    st.session_state["triage"] = {}


# ============================================================
# ICONS (pure-CSS masks, no external assets)
# ============================================================

ICONS = {
    "grid": "M4 4h7v7H4z M13 4h7v7h-7z M4 13h7v7H4z M13 13h7v7h-7z",
    "search": "M11 4a7 7 0 1 0 0 14a7 7 0 0 0 0-14z M21 21l-4.5-4.5",
    "alert": "M12 3l10 18H2z M12 10v5 M12 18h.01",
    "folder": "M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z",
    "chart": "M5 20V10 M12 20V4 M19 20v-7",
    "file": "M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z M14 3v5h5 M9 13h6 M9 17h6",
    "spark": "M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8z M19 17l.8 2.2L22 20l-2.2.8L19 23l-.8-2.2L16 20l2.2-.8z",
    "info": "M12 3a9 9 0 1 0 0 18a9 9 0 0 0 0-18z M12 11v5 M12 8h.01",
    "code": "M8 8l-5 4l5 4 M16 8l5 4l-5 4 M14 4l-4 16",
    "pulse": "M3 12h4l3-8l4 16l3-8h4",
    "shield": "M12 3l8 3v6c0 5-3.5 8-8 9c-4.5-1-8-4-8-9V6z",
    "layers": "M12 3l9 5l-9 5l-9-5z M3 13l9 5l9-5",
    "check": "M5 12l5 5L20 7",
    "bolt": "M13 2L4 14h7l-1 8l9-12h-7z",
    "flag": "M5 21V4 M5 4h12l-2 4l2 4H5",
    "clock": "M12 22a10 10 0 1 0 0-20a10 10 0 0 0 0 20z M12 6v6l4 2",
}

NAV_ICONS = [
    "grid",
    "search",
    "code",
    "alert",
    "folder",
    "chart",
    "file",
    "spark",
    "info",
]


def _icon_url(path):
    svg = (
        "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' "
        "stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'>"
        f"<path d='{path}'/></svg>"
    )
    return 'url("data:image/svg+xml;utf8,' + svg.replace("<", "%3C").replace(">", "%3E") + '")'


def build_icon_css(pages):
    css = ""
    for name, path in ICONS.items():
        css += f".ic-{name} {{ --ic: {_icon_url(path)}; }}\n"
    for index, icon in enumerate(NAV_ICONS[: len(pages)], start=1):
        url = _icon_url(ICONS[icon])
        css += (
            f'section[data-testid="stSidebar"] div[role="radiogroup"] label:nth-of-type({index}) p::before '
            f"{{ -webkit-mask: {url} center/contain no-repeat; mask: {url} center/contain no-repeat; }}\n"
        )
    return css


# ============================================================
# DYNAMIC DESIGN SYSTEM (LIGHT & MIDNIGHT)
# ============================================================

def build_theme_css(theme_name):
    is_dark = theme_name == "Midnight"

    if is_dark:
        tokens = """
            --canvas: #0A0A12;
            --canvas-glow-1: rgba(124, 92, 240, .20);
            --canvas-glow-2: rgba(56, 189, 248, .12);
            --card: #121221;
            --card-alt: #18182C;
            --ink: #F3F4F8;
            --ink-2: #B8BCD0;
            --muted: #7F849E;
            --line: #25263E;
            --line-soft: #1E1F35;
            --brand: #7C6CF6;
            --brand-2: #A79BFF;
            --brand-soft: rgba(124, 108, 246, .16);
            --rose: #F26368;   --rose-soft: rgba(242, 99, 104, .14);
            --amber: #F5B041;  --amber-soft: rgba(245, 176, 65, .14);
            --sky: #55A6F0;    --sky-soft: rgba(85, 166, 240, .14);
            --mint: #3AD193;   --mint-soft: rgba(58, 209, 147, .14);
            --shadow: 0 2px 6px rgba(0, 0, 0, .28), 0 14px 32px -18px rgba(0, 0, 0, .55);
            --shadow-lg: 0 4px 12px rgba(0, 0, 0, .38), 0 24px 48px -18px rgba(100, 82, 240, .25);
            --table-hover: #1A1A30;
            --bar-track: #22233B;
            --scroll-thumb: #2E2F4D;
            --scheme: dark;
        """
    else:
        tokens = """
            --canvas: #F6F4EF;
            --canvas-glow-1: rgba(139, 124, 246, .16);
            --canvas-glow-2: rgba(255, 176, 128, .20);
            --card: #FFFFFF;
            --card-alt: #FAF8F4;
            --ink: #16161D;
            --ink-2: #4B4F5C;
            --muted: #8A8D99;
            --line: #E8E4DC;
            --line-soft: #F0EDE6;
            --brand: #4F46E5;
            --brand-2: #8B7CF6;
            --brand-soft: #EEECFD;
            --rose: #E5484D;   --rose-soft: #FDECEC;
            --amber: #B87208;  --amber-soft: #FFF2D8;
            --sky: #2F7FCB;    --sky-soft: #E4F0FB;
            --mint: #1F9D63;   --mint-soft: #E1F5EA;
            --shadow: 0 1px 2px rgba(22, 22, 29, .04), 0 10px 28px -14px rgba(22, 22, 29, .11);
            --shadow-lg: 0 2px 6px rgba(22, 22, 29, .06), 0 22px 44px -18px rgba(60, 50, 140, .26);
            --table-hover: #FBF9FF;
            --bar-track: #F0EDE6;
            --scroll-thumb: #D3CCE6;
            --scheme: light;
        """

    return f"""
@import url('https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600&display=swap');

:root {{
    {tokens}
    --radius: 18px;
    --ease: cubic-bezier(.2, .7, .2, 1);
    --serif: "Instrument Serif", Georgia, serif;
}}

@property --num {{ syntax: "<integer>"; initial-value: 0; inherits: false; }}
@property --p   {{ syntax: "<number>";  initial-value: 0; inherits: false; }}

html, body, .stApp, [data-testid="stAppViewContainer"] {{
    font-family: "Plus Jakarta Sans", "Segoe UI", system-ui, sans-serif;
    color-scheme: var(--scheme);
}}

.stApp {{
    background:
        radial-gradient(960px 540px at 100% -8%, var(--canvas-glow-1), transparent 62%),
        radial-gradient(820px 540px at -8% 108%, var(--canvas-glow-2), transparent 62%),
        var(--canvas);
    background-attachment: fixed;
    color: var(--ink);
}}

[data-testid="stAppViewContainer"] {{ background: transparent; }}
header[data-testid="stHeader"] {{ background: transparent; }}
#MainMenu, footer {{ visibility: hidden; }}

.block-container {{ max-width: 1440px; padding-top: 2rem; padding-bottom: 4.5rem; }}

.stApp p, .stApp li, .stApp label {{ color: var(--ink-2); }}
.stApp h1, .stApp h2, .stApp h3, .stApp h4 {{ color: var(--ink) !important; letter-spacing: -0.3px; }}
[data-testid="stCaptionContainer"] {{ color: var(--muted); }}
code, pre, .mono {{ font-family: "JetBrains Mono", ui-monospace, monospace !important; }}

@keyframes rise     {{ from {{ opacity: 0; transform: translateY(14px); }} to {{ opacity: 1; transform: none; }} }}
@keyframes grow     {{ from {{ transform: scaleX(0); }} to {{ transform: scaleX(1); }} }}
@keyframes pop      {{ from {{ opacity: 0; transform: scale(.86) rotate(-14deg); }} to {{ opacity: 1; transform: none; }} }}
@keyframes countup  {{ from {{ --num: 0; }} to {{ --num: var(--to); }} }}
@keyframes ringfill {{ from {{ --p: 0; }} to {{ --p: var(--to); }} }}
@keyframes blink    {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: .3; }} }}
@keyframes drift    {{ from {{ transform: translate(0, 0) scale(1); }} to {{ transform: translate(-46px, 34px) scale(1.14); }} }}
@keyframes drift2   {{ from {{ transform: translate(0, 0) scale(1.1); }} to {{ transform: translate(40px, -26px) scale(.94); }} }}
@keyframes sheen    {{ from {{ transform: translateX(-130%); }} to {{ transform: translateX(130%); }} }}

.reveal {{ animation: rise .65s var(--ease) both; animation-delay: calc(var(--i, 0) * 70ms); }}
.count {{ counter-reset: n var(--num); animation: countup 1.1s var(--ease) both; }}
.count::before {{ content: counter(n); }}

.ic {{
    display: inline-block; width: 1em; height: 1em; background: currentColor;
    -webkit-mask: var(--ic) center/contain no-repeat; mask: var(--ic) center/contain no-repeat;
    vertical-align: -0.14em;
}}

/* ================= SIDEBAR ================= */
section[data-testid="stSidebar"] {{
    background:
        radial-gradient(420px 320px at 0% 0%, rgba(139, 124, 246, .42), transparent 70%),
        radial-gradient(360px 300px at 100% 100%, rgba(79, 70, 229, .28), transparent 70%),
        linear-gradient(180deg, #16143A 0%, #0D0C21 100%);
    border-right: 1px solid rgba(255, 255, 255, .06);
}}
section[data-testid="stSidebar"] > div {{ padding-top: 1.4rem; }}
section[data-testid="stSidebar"] p,
section[data-testid="stSidebar"] label,
section[data-testid="stSidebar"] span {{ color: #B8B7DA; }}

.brand {{ display: flex; align-items: center; gap: 13px; padding: 2px 4px 20px; }}
.brand-mark {{
    width: 42px; height: 42px; display: grid; place-items: center; border-radius: 13px;
    background: linear-gradient(135deg, #8B7CF6, #4F46E5); color: #FFFFFF;
    font-family: var(--serif); font-size: 22px;
    box-shadow: 0 8px 20px -6px rgba(139, 124, 246, .75), inset 0 1px 0 rgba(255, 255, 255, .35);
}}
.brand-name {{ color: #FFFFFF; font-family: var(--serif); font-size: 24px; line-height: 1.05; }}
.brand-sub  {{ color: #8D8BBE; font-size: 11.5px; margin-top: 2px; }}

.side-label {{
    color: #7E7CB4; font-size: 10.5px; font-weight: 700; letter-spacing: 1.6px;
    text-transform: uppercase; padding: 4px 8px 8px;
}}

section[data-testid="stSidebar"] div[role="radiogroup"] {{ gap: 3px; }}
section[data-testid="stSidebar"] div[role="radiogroup"] label {{
    width: 100%; padding: 9px 14px; border-radius: 12px; border: 1px solid transparent;
    transition: background .2s var(--ease), transform .2s var(--ease); cursor: pointer;
}}
section[data-testid="stSidebar"] div[role="radiogroup"] label > div:first-child {{ display: none; }}
section[data-testid="stSidebar"] div[role="radiogroup"] label:hover {{ background: rgba(255, 255, 255, .06); transform: translateX(3px); }}
section[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) {{
    background: linear-gradient(95deg, rgba(139, 124, 246, .34), rgba(139, 124, 246, .10));
    border-color: rgba(167, 155, 255, .35);
    box-shadow: 0 8px 22px -12px rgba(139, 124, 246, .9);
}}
section[data-testid="stSidebar"] div[role="radiogroup"] label p {{ font-size: 14px; font-weight: 500; display: flex; align-items: center; }}
section[data-testid="stSidebar"] div[role="radiogroup"] label p::before {{
    content: ""; display: inline-block; flex: none; width: 18px; height: 18px;
    margin-right: 12px; background: currentColor; opacity: .85;
}}
section[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) p {{ color: #FFFFFF; font-weight: 600; }}

.side-status {{
    display: flex; align-items: center; gap: 11px; padding: 11px 14px; border-radius: 14px;
    background: rgba(255, 255, 255, .06); border: 1px solid rgba(255, 255, 255, .10);
}}
.side-status b {{ color: #FFFFFF; font-size: 13px; font-weight: 600; display: block; line-height: 1.25; }}
.side-status small {{ color: #8D8BBE; font-size: 11.5px; }}
.dot {{ width: 9px; height: 9px; border-radius: 50%; flex: none; }}
.dot.ok {{ background: #46E0A0; box-shadow: 0 0 0 4px rgba(70, 224, 160, .16); animation: blink 2.4s ease-in-out infinite; }}
.dot.down {{ background: #FF6B73; box-shadow: 0 0 0 4px rgba(255, 107, 115, .16); }}

section[data-testid="stSidebar"] .stButton > button {{
    background: rgba(255, 255, 255, .08); color: #EEF0FF !important;
    border: 1px solid rgba(255, 255, 255, .16); box-shadow: none;
}}
section[data-testid="stSidebar"] .stButton > button:hover {{ background: rgba(255, 255, 255, .15); border-color: rgba(255, 255, 255, .32); }}
section[data-testid="stSidebar"] hr {{ border-color: rgba(255, 255, 255, .08); margin: 1rem 0; }}
.side-foot {{ color: #7573AB; font-size: 11.5px; line-height: 1.6; padding: 2px 8px; }}

/* ================= PAGE HEADER ================= */
.page-head {{ display: flex; justify-content: space-between; align-items: flex-end; gap: 24px; margin-bottom: 24px; }}
.crumb {{ color: var(--muted); font-size: 11.5px; font-weight: 700; letter-spacing: 1.4px; text-transform: uppercase; }}
.crumb span {{ margin: 0 9px; opacity: .5; }}
.page-title {{ color: var(--ink); font-family: var(--serif); font-size: 46px; font-weight: 400; letter-spacing: -1px; margin-top: 6px; line-height: 1.02; }}
.page-desc {{ color: var(--ink-2); font-size: 15px; margin-top: 8px; max-width: 720px; }}
.page-meta {{ text-align: right; white-space: nowrap; }}
.live-pill {{
    display: inline-flex; align-items: center; gap: 8px; padding: 6px 13px; border-radius: 99px;
    background: var(--card); border: 1px solid var(--line); color: var(--ink-2); font-size: 12px; font-weight: 600;
    box-shadow: var(--shadow);
}}
.live-pill i {{ width: 7px; height: 7px; border-radius: 50%; background: #22C07E; animation: blink 2.2s ease-in-out infinite; }}
.meta-value {{ color: var(--muted); font-size: 12.5px; margin-top: 8px; font-variant-numeric: tabular-nums; }}

.sec {{ display: flex; align-items: baseline; justify-content: space-between; margin: 34px 0 14px; gap: 12px; }}
.sec-title {{ color: var(--ink); font-family: var(--serif); font-size: 28px; letter-spacing: -.5px; }}
.sec-note {{ color: var(--muted); font-size: 13px; }}

/* ================= HERO ================= */
.hero {{
    position: relative; overflow: hidden; display: grid; grid-template-columns: 1.4fr 1fr; gap: 34px;
    align-items: center; padding: 40px 44px; border-radius: 26px;
    background: linear-gradient(135deg, #1A1847 0%, #12112E 60%, #1D1548 100%);
    box-shadow: 0 30px 60px -28px rgba(30, 20, 90, .65); margin-bottom: 20px;
    border: 1px solid rgba(255, 255, 255, .08);
}}
.hero::before, .hero::after {{ content: ""; position: absolute; border-radius: 50%; pointer-events: none; }}
.hero::before {{
    width: 560px; height: 560px; right: -140px; top: -260px;
    background: radial-gradient(circle, rgba(139, 124, 246, .75), transparent 66%);
    filter: blur(12px); animation: drift 15s ease-in-out infinite alternate;
}}
.hero::after {{
    width: 460px; height: 460px; left: -120px; bottom: -280px;
    background: radial-gradient(circle, rgba(255, 150, 120, .38), transparent 66%);
    filter: blur(14px); animation: drift2 18s ease-in-out infinite alternate;
}}
.hero-dots {{
    position: absolute; inset: 0; pointer-events: none;
    background-image: radial-gradient(rgba(255, 255, 255, .13) 1px, transparent 1px);
    background-size: 24px 24px;
    -webkit-mask-image: linear-gradient(110deg, transparent 20%, #000 100%);
            mask-image: linear-gradient(110deg, transparent 20%, #000 100%);
}}
.hero > div {{ position: relative; z-index: 1; }}
.hero-eyebrow {{
    display: inline-flex; align-items: center; gap: 9px; padding: 6px 14px; border-radius: 99px;
    background: rgba(255, 255, 255, .09); border: 1px solid rgba(255, 255, 255, .16);
    color: #DAD8FF; font-size: 12px; font-weight: 600;
}}
.hero-eyebrow i {{ width: 7px; height: 7px; border-radius: 50%; background: #46E0A0; animation: blink 2.2s ease-in-out infinite; }}
.hero-title {{ color: #FFFFFF; font-family: var(--serif); font-size: 58px; line-height: 1; letter-spacing: -1.6px; margin-top: 18px; }}
.hero-title em {{
    font-style: italic; background: linear-gradient(95deg, #C9C1FF, #FFC9A8);
    -webkit-background-clip: text; background-clip: text; -webkit-text-fill-color: transparent; padding-right: 6px;
}}
.hero-sub {{ color: #B9B7E0; font-size: 15px; margin-top: 16px; max-width: 520px; line-height: 1.6; }}
.hero-chips {{ display: flex; flex-wrap: wrap; gap: 10px; margin-top: 22px; }}
.gchip {{
    display: inline-flex; align-items: center; gap: 8px; padding: 8px 14px; border-radius: 12px;
    background: rgba(255, 255, 255, .08); border: 1px solid rgba(255, 255, 255, .14);
    color: #ECEBFF; font-size: 13px; font-weight: 500;
}}
.gchip .ic {{ color: #B4A9FF; font-size: 15px; }}

.glass {{
    display: flex; align-items: center; gap: 24px; padding: 26px 28px; border-radius: 24px;
    background: linear-gradient(145deg, rgba(255, 255, 255, .14), rgba(255, 255, 255, .05));
    border: 1px solid rgba(255, 255, 255, .20); backdrop-filter: blur(14px);
    position: relative; overflow: hidden;
}}
.glass::after {{
    content: ""; position: absolute; inset: 0; pointer-events: none;
    background: linear-gradient(110deg, transparent 35%, rgba(255, 255, 255, .12) 50%, transparent 65%);
    animation: sheen 5.5s ease-in-out infinite; animation-delay: 1.5s;
}}
.glass-label {{ color: #B9B7E0; font-size: 11px; font-weight: 700; letter-spacing: 1.5px; text-transform: uppercase; }}
.glass-rating {{ color: #FFFFFF; font-family: var(--serif); font-size: 34px; line-height: 1.1; margin: 5px 0 10px; }}
.grade-pill {{
    display: inline-grid; place-items: center; width: 34px; height: 34px; border-radius: 10px;
    font-weight: 800; font-size: 16px; margin-right: 8px; vertical-align: middle;
    background: rgba(255, 255, 255, .18); border: 1px solid rgba(255, 255, 255, .32); color: #FFFFFF;
}}
.hero .badge {{ background: rgba(255, 255, 255, .13); color: #FFFFFF; border-color: rgba(255, 255, 255, .22); }}

/* ================= KPI CARDS ================= */
.kpi-grid {{ display: grid; grid-template-columns: repeat(var(--cols, 4), 1fr); gap: 16px; }}
.tone-indigo {{ --t: var(--brand); --ts: var(--brand-soft); }}
.tone-rose   {{ --t: var(--rose);  --ts: var(--rose-soft); }}
.tone-amber  {{ --t: var(--amber); --ts: var(--amber-soft); }}
.tone-mint   {{ --t: var(--mint);  --ts: var(--mint-soft); }}
.tone-sky    {{ --t: var(--sky);   --ts: var(--sky-soft); }}
.tone-violet {{ --t: #7C5CF0;      --ts: var(--brand-soft); }}

.kcard {{
    --t: var(--brand); --ts: var(--brand-soft);
    position: relative; overflow: hidden; background: var(--card);
    border: 1px solid var(--line-soft); border-radius: var(--radius);
    padding: 20px 22px; box-shadow: var(--shadow);
    transition: transform .3s var(--ease), box-shadow .3s var(--ease), border-color .3s ease;
}}
.kcard::after {{
    content: ""; position: absolute; right: -34px; top: -34px; width: 112px; height: 112px;
    border-radius: 50%; background: var(--ts); opacity: .75; transition: transform .5s var(--ease);
}}
.kcard:hover {{ transform: translateY(-4px); box-shadow: var(--shadow-lg); border-color: var(--line); }}
.kcard:hover::after {{ transform: scale(1.3); }}
.kicon {{
    position: relative; z-index: 1; width: 40px; height: 40px; border-radius: 12px;
    background: var(--ts); color: var(--t); display: grid; place-items: center; font-size: 19px;
}}
.klabel {{ position: relative; z-index: 1; color: var(--muted); font-size: 11px; font-weight: 700; letter-spacing: 1.2px; text-transform: uppercase; margin-top: 14px; }}
.kvalue {{ position: relative; z-index: 1; color: var(--ink); font-family: var(--serif); font-size: 46px; line-height: 1; letter-spacing: -1.4px; margin-top: 6px; font-variant-numeric: tabular-nums; }}
.ksuffix {{ color: var(--muted); font-family: "Plus Jakarta Sans", sans-serif; font-size: 14.5px; letter-spacing: 0; margin-left: 4px; }}
.knote {{ position: relative; z-index: 1; color: var(--ink-2); font-size: 12.5px; margin-top: 10px; display: inline-flex; align-items: center; gap: 6px; }}
.knote::before {{ content: ""; width: 6px; height: 6px; border-radius: 50%; background: var(--t); }}

/* ================= CARDS ================= */
.card {{
    position: relative; background: var(--card); border: 1px solid var(--line-soft);
    border-radius: var(--radius); box-shadow: var(--shadow); padding: 24px 26px;
}}
.card-head {{ display: flex; justify-content: space-between; align-items: baseline; margin-bottom: 16px; }}
.card-title {{ color: var(--ink); font-family: var(--serif); font-size: 24px; letter-spacing: -.3px; }}
.card-sub {{ color: var(--muted); font-size: 12.5px; font-weight: 500; }}
.min-h {{ min-height: 330px; }}

.ring-wrap {{ position: relative; width: var(--size, 150px); height: var(--size, 150px); flex: none; }}
.ring, .donut {{
    width: 100%; height: 100%; border-radius: 50%;
    -webkit-mask: radial-gradient(farthest-side, transparent calc(100% - var(--thick, 14px)), #000 calc(100% - var(--thick, 14px) + 1px));
            mask: radial-gradient(farthest-side, transparent calc(100% - var(--thick, 14px)), #000 calc(100% - var(--thick, 14px) + 1px));
}}
.ring {{ background: conic-gradient(var(--col) calc(var(--p) * 1%), var(--track, var(--bar-track)) 0); animation: ringfill 1.4s var(--ease) both; }}
.donut {{ animation: pop 1s var(--ease) both; }}
.ring-center {{ position: absolute; inset: 0; display: grid; place-content: center; text-align: center; }}
.ring-num {{ font-family: var(--serif); font-size: calc(var(--size, 150px) * .34); color: var(--ink); line-height: 1; }}
.ring-den {{ color: var(--muted); font-size: 11px; margin-top: 4px; }}
.ring-wrap.dark .ring-num {{ color: #FFFFFF; }}
.ring-wrap.dark .ring-den {{ color: #B9B7E0; }}

.comp {{ display: grid; grid-template-columns: auto 1fr; gap: 30px; align-items: center; }}
.lg-row {{ display: grid; grid-template-columns: 14px 1fr auto 46px; align-items: center; gap: 12px; padding: 11px 0; border-bottom: 1px dashed var(--line); font-size: 14px; }}
.lg-row:last-of-type {{ border-bottom: none; }}
.sw {{ width: 10px; height: 10px; border-radius: 4px; }}
.sw.high {{ background: var(--rose); }} .sw.medium {{ background: #E39A1B; }} .sw.low {{ background: #3E8BD6; }}
.lg-label {{ color: var(--ink-2); font-weight: 500; }}
.lg-count {{ color: var(--ink); font-weight: 700; font-variant-numeric: tabular-nums; }}
.lg-pct {{ color: var(--muted); text-align: right; font-size: 12.5px; }}

.mini-grid {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; margin-top: 18px; }}
.mini {{ background: var(--card-alt); border: 1px solid var(--line-soft); border-radius: 14px; padding: 13px 15px; }}
.mini-label {{ color: var(--muted); font-size: 10.5px; font-weight: 700; letter-spacing: 1px; text-transform: uppercase; }}
.mini-value {{ color: var(--ink); font-family: var(--serif); font-size: 27px; margin-top: 4px; }}

.breach-grid {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; margin-top: 16px; }}
.breach-card {{ background: var(--card); border: 1px solid var(--line-soft); border-radius: 16px; padding: 17px 20px; box-shadow: var(--shadow); }}
.breach-top {{ display: flex; justify-content: space-between; align-items: baseline; }}
.breach-name {{ font-size: 12px; font-weight: 700; letter-spacing: .7px; text-transform: uppercase; color: var(--muted); }}
.breach-count {{ font-family: var(--serif); font-size: 32px; color: var(--ink); line-height: 1; }}
.breach-sub {{ font-size: 12px; color: var(--muted); margin: 6px 0 11px; }}

.hot {{ display: grid; grid-template-columns: 34px 1fr 56px; gap: 14px; align-items: center; padding: 12px 0; border-bottom: 1px dashed var(--line); }}
.hot:last-child {{ border-bottom: none; }}
.hot-rank {{ width: 32px; height: 32px; border-radius: 10px; display: grid; place-items: center; background: var(--brand-soft); color: var(--brand); font-weight: 700; font-size: 13px; }}
.hot-fn {{ font-family: "JetBrains Mono", monospace; font-size: 13.5px; font-weight: 600; color: var(--ink); }}
.hot-file {{ color: var(--muted); font-size: 12px; margin-top: 2px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
.hot-bar {{ height: 7px; border-radius: 99px; background: var(--bar-track); margin-top: 8px; overflow: hidden; }}
.hot-bar i {{ display: block; height: 100%; border-radius: 99px; transform-origin: left; animation: grow 1s var(--ease) both; }}
.hot-val {{ text-align: right; font-family: var(--serif); font-size: 27px; color: var(--ink); line-height: 1; }}
.hot-val small {{ display: block; font-family: "Plus Jakarta Sans", sans-serif; color: var(--muted); font-size: 10px; letter-spacing: .8px; text-transform: uppercase; margin-top: 2px; }}

.tiles {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(195px, 1fr)); gap: 14px; }}
.tile {{ border-radius: 16px; padding: 16px 18px; border: 1px solid var(--line); background: var(--card); min-width: 0; transition: transform .3s var(--ease); }}
.tile:hover {{ transform: translateY(-4px); box-shadow: var(--shadow-lg); }}
.tile.high   {{ background: var(--rose-soft); border-color: rgba(229, 72, 77, .35); }}
.tile.medium {{ background: var(--amber-soft); border-color: rgba(227, 154, 27, .35); }}
.tile.low    {{ background: var(--sky-soft); border-color: rgba(62, 139, 214, .35); }}
.tile-top {{ display: flex; justify-content: space-between; align-items: center; }}
.tile-count {{ font-family: var(--serif); font-size: 36px; line-height: 1; color: var(--ink); }}
.tile-name {{ margin-top: 10px; color: var(--ink); font-weight: 600; font-size: 13.5px; font-family: "JetBrains Mono", monospace; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
.tile-path {{ color: var(--muted); font-size: 11.5px; margin-top: 2px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}

.act-grid {{ display: grid; grid-template-columns: repeat(2, 1fr); gap: 14px; }}
.act {{ display: grid; grid-template-columns: 44px 1fr; gap: 16px; align-items: center; padding: 18px 20px; border-radius: var(--radius); background: var(--card); border: 1px solid var(--line-soft); box-shadow: var(--shadow); }}
.act-ic {{ width: 44px; height: 44px; border-radius: 14px; display: grid; place-items: center; font-size: 20px; background: var(--ts); color: var(--t); }}
.act-text {{ color: var(--ink); font-size: 14.5px; font-weight: 500; line-height: 1.45; }}
.act .badge {{ margin-top: 8px; }}

/* ================= BADGES ================= */
.badge {{ display: inline-flex; align-items: center; padding: 3px 10px 3px 8px; border-radius: 99px; font-size: 11.5px; font-weight: 700; border: 1px solid transparent; white-space: nowrap; }}
.badge::before {{ content: ""; width: 6px; height: 6px; border-radius: 50%; background: currentColor; margin-right: 6px; }}
.badge.high {{ color: var(--rose); background: var(--rose-soft); border-color: rgba(229, 72, 77, .3); }}
.badge.medium {{ color: var(--amber); background: var(--amber-soft); border-color: rgba(227, 154, 27, .3); }}
.badge.low {{ color: var(--sky); background: var(--sky-soft); border-color: rgba(62, 139, 214, .3); }}
.badge.ok {{ color: var(--mint); background: var(--mint-soft); border-color: rgba(31, 157, 99, .3); }}
.badge.neutral {{ color: var(--ink-2); background: var(--card-alt); border-color: var(--line); }}

/* ================= TABLES ================= */
.tbl-wrap {{ background: var(--card); border: 1px solid var(--line-soft); border-radius: var(--radius); box-shadow: var(--shadow); overflow-x: auto; }}
table.tbl {{ width: 100%; border-collapse: collapse; font-size: 13.5px; }}
.tbl th {{ text-align: left; padding: 14px 18px; background: var(--card-alt); color: var(--muted); font-size: 11px; font-weight: 700; letter-spacing: 1.1px; text-transform: uppercase; border-bottom: 1px solid var(--line); white-space: nowrap; }}
.tbl td {{ padding: 12px 18px; color: var(--ink-2); border-bottom: 1px solid var(--line-soft); vertical-align: middle; }}
.tbl tr:last-child td {{ border-bottom: none; }}
.tbl tbody tr:hover {{ background: var(--table-hover); }}
.tbl .num {{ text-align: right; font-variant-numeric: tabular-nums; }}
.tbl .fn {{ font-family: "JetBrains Mono", monospace; color: var(--ink); font-weight: 600; }}
.tbl .path {{ font-family: "JetBrains Mono", monospace; font-size: 12px; color: var(--muted); }}
.tbl .over {{ color: var(--rose); font-weight: 700; }}
.cell-bar {{ display: flex; align-items: center; justify-content: flex-end; gap: 10px; }}
.mbar {{ width: 58px; height: 5px; border-radius: 99px; background: var(--bar-track); overflow: hidden; }}
.mbar i {{ display: block; height: 100%; border-radius: 99px; background: linear-gradient(90deg, var(--brand-2), var(--brand)); }}
.mbar i.hi {{ background: linear-gradient(90deg, #F59A9D, var(--rose)); }}
.bar {{ height: 6px; background: var(--bar-track); border-radius: 99px; overflow: hidden; }}
.bar > i {{ display: block; height: 100%; background: linear-gradient(90deg, var(--brand-2), var(--brand)); border-radius: 99px; }}

/* ================= INSPECTOR & LISTS ================= */
.fn-card {{ overflow: hidden; }}
.fn-card::before {{ content: ""; position: absolute; left: 0; right: 0; top: 0; height: 5px; background: linear-gradient(90deg, var(--brand), var(--brand-2), #FFB088); }}
.fn-head {{ display: flex; justify-content: space-between; align-items: center; gap: 16px; flex-wrap: wrap; }}
.fn-title {{ font-family: "JetBrains Mono", monospace; font-size: 22px; font-weight: 600; color: var(--ink); }}
.fn-path {{ color: var(--muted); font-family: "JetBrains Mono", monospace; font-size: 12.5px; margin-top: 6px; }}
.spec-grid {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; margin-top: 20px; }}
.spec {{ display: flex; align-items: center; gap: 16px; border: 1px solid var(--line-soft); border-radius: 16px; padding: 15px 18px; background: var(--card-alt); }}
.spec-label {{ color: var(--muted); font-size: 10.5px; font-weight: 700; letter-spacing: 1.1px; text-transform: uppercase; }}
.spec-value {{ color: var(--ink); font-family: var(--serif); font-size: 32px; line-height: 1.05; margin: 2px 0; }}
.spec-limit {{ color: var(--muted); font-size: 11.5px; }}
.spec .ring-num {{ font-size: 15px; font-family: "Plus Jakarta Sans", sans-serif; font-weight: 700; }}

.list-item {{ display: grid; grid-template-columns: 30px 1fr; gap: 14px; padding: 12px 0; border-bottom: 1px dashed var(--line); font-size: 14.5px; color: var(--ink); line-height: 1.5; }}
.list-item:last-child {{ border-bottom: none; }}
.li-n {{ width: 26px; height: 26px; border-radius: 9px; display: grid; place-items: center; font-size: 12px; font-weight: 700; background: var(--card-alt); color: var(--ink-2); }}
.li-n.fix {{ background: var(--mint-soft); color: var(--mint); }}
.li-n.warn {{ background: var(--amber-soft); color: var(--amber); }}

/* ================= CALLOUTS ================= */
.callout {{ border: 1px solid var(--line); border-radius: 14px; background: var(--card); padding: 14px 20px 14px 22px; margin: 4px 0 14px; position: relative; overflow: hidden; box-shadow: var(--shadow); }}
.callout::before {{ content: ""; position: absolute; left: 0; top: 0; bottom: 0; width: 5px; background: var(--brand); }}
.callout-title {{ color: var(--ink); font-weight: 700; font-size: 14.5px; }}
.callout-text {{ color: var(--ink-2); font-size: 13.5px; margin-top: 3px; }}
.callout.info::before {{ background: var(--brand); }}
.callout.warn {{ background: var(--amber-soft); }} .callout.warn::before {{ background: var(--amber); }}
.callout.danger {{ background: var(--rose-soft); }} .callout.danger::before {{ background: var(--rose); }}
.callout.success {{ background: var(--mint-soft); }} .callout.success::before {{ background: var(--mint); }}

/* ================= ABOUT ================= */
.grid-2 {{ display: grid; grid-template-columns: repeat(2, 1fr); gap: 16px; }}
.grid-3 {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; }}
.feat {{ background: var(--card); border: 1px solid var(--line-soft); border-radius: var(--radius); padding: 22px 24px; box-shadow: var(--shadow); }}
.feat .kicon {{ margin-bottom: 14px; }}
.feat b {{ color: var(--ink); font-size: 15px; display: block; margin-bottom: 5px; }}
.feat span.d {{ color: var(--muted); font-size: 13.5px; line-height: 1.55; }}
.pipe {{ display: flex; flex-wrap: wrap; align-items: center; gap: 12px; }}
.pipe-step {{ display: inline-flex; align-items: center; gap: 10px; background: var(--card); border: 1px solid var(--line-soft); border-radius: 14px; padding: 11px 18px 11px 12px; color: var(--ink); font-size: 14px; font-weight: 600; box-shadow: var(--shadow); }}
.pipe-step em {{ font-style: normal; width: 24px; height: 24px; border-radius: 8px; display: grid; place-items: center; font-size: 11.5px; color: #fff; background: linear-gradient(135deg, var(--brand-2), var(--brand)); }}
.pipe-arrow {{ color: var(--muted); }}
.stack-row {{ display: flex; justify-content: space-between; padding: 12px 0; border-bottom: 1px dashed var(--line); font-size: 14px; }}
.stack-row:last-child {{ border-bottom: none; }}
.stack-row span {{ color: var(--muted); }}
.stack-row b {{ color: var(--ink); font-weight: 600; }}
.placeholder {{ text-align: center; color: var(--muted); padding: 44px 20px; font-size: 14.5px; line-height: 1.7; }}
.placeholder .ic {{ font-size: 34px; color: var(--brand-2); margin-bottom: 10px; display: block; margin-left: auto; margin-right: auto; }}

/* ================= NATIVE WIDGETS ================= */
.stButton > button, .stDownloadButton > button {{
    background: linear-gradient(135deg, #5B52F0, #4338CA); color: #FFFFFF !important;
    border: none; border-radius: 12px; padding: 10px 20px; font-weight: 600; font-size: 13.5px;
    box-shadow: 0 10px 22px -10px rgba(79, 70, 229, .7);
}}
.stButton > button p, .stDownloadButton > button p {{ color: #FFFFFF !important; }}
[data-testid="stWidgetLabel"] p {{ color: var(--ink-2) !important; font-size: 12.5px !important; font-weight: 700 !important; }}
.stTextInput input, .stNumberInput input, .stTextArea textarea {{
    background: var(--card) !important; color: var(--ink) !important; border: 1px solid var(--line) !important; border-radius: 12px !important;
}}
div[data-baseweb="select"] > div {{ background: var(--card) !important; border: 1px solid var(--line) !important; border-radius: 12px !important; min-height: 44px; }}
div[data-baseweb="select"] span, div[data-baseweb="select"] div {{ color: var(--ink); }}
div[data-baseweb="popover"] ul, div[data-baseweb="popover"] li {{ background: var(--card) !important; color: var(--ink) !important; }}
div[data-testid="stExpander"] details {{ background: var(--card); border: 1px solid var(--line-soft); border-radius: 16px; box-shadow: var(--shadow); }}
div[data-testid="stExpander"] summary p {{ color: var(--ink) !important; font-weight: 600; font-size: 14px; }}
div[data-testid="stPlotlyChart"] {{ background: var(--card); border: 1px solid var(--line-soft); border-radius: var(--radius); box-shadow: var(--shadow); padding: 8px 10px; }}
[data-testid="stCode"], pre {{ border: 1px solid var(--line) !important; border-radius: 14px !important; }}
hr {{ border: none; height: 1px; background: var(--line); margin: 1.5rem 0; }}

@media (max-width: 1000px) {{
    .hero {{ grid-template-columns: 1fr; padding: 30px 24px; }}
    .hero-title {{ font-size: 42px; }}
    .kpi-grid {{ grid-template-columns: repeat(2, 1fr); }}
    .grid-2, .grid-3, .spec-grid, .mini-grid, .act-grid, .comp, .breach-grid {{ grid-template-columns: 1fr; }}
    .page-head {{ flex-direction: column; align-items: flex-start; }}
}}
"""


def configure_plotly_theme(theme_name):
    is_dark = theme_name == "Midnight"
    bg = "#121221" if is_dark else "#FFFFFF"
    grid = "#22233B" if is_dark else "#F0EDE6"
    line = "#2B2D48" if is_dark else "#E8E4DC"
    text = "#B8BCD0" if is_dark else "#4B4F5C"
    title_col = "#F3F4F8" if is_dark else "#16161D"

    pio.templates["codesense"] = go.layout.Template(
        layout=dict(
            font=dict(family="Plus Jakarta Sans, sans-serif", color=text, size=12),
            paper_bgcolor=bg,
            plot_bgcolor=bg,
            colorway=["#7C6CF6", "#E5484D", "#E39A1B", "#22A06B", "#8A8D99"],
            xaxis=dict(gridcolor=grid, linecolor=line, zeroline=False, tickcolor=line),
            yaxis=dict(gridcolor=grid, linecolor=line, zeroline=False, tickcolor=line),
            hoverlabel=dict(bgcolor="#14132B", bordercolor="#2E2F4D", font=dict(color="#FFFFFF")),
            title=dict(font=dict(size=15, color=title_col), x=0.0, xanchor="left"),
            legend=dict(bgcolor="rgba(0,0,0,0)"),
            margin=dict(l=20, r=20, t=54, b=20),
        )
    )
    pio.templates.default = ("plotly_dark" if is_dark else "plotly_white") + "+codesense"


# ============================================================
# HELPERS & ENGINEERING METRICS
# ============================================================

def esc(value):
    return _html.escape(str(value))


def render(markup):
    cleaned = "\n".join(line.strip() for line in markup.splitlines() if line.strip())
    st.markdown(cleaned, unsafe_allow_html=True)


def spacer(height=16):
    st.markdown(f'<div style="height:{height}px"></div>', unsafe_allow_html=True)


def ic(name):
    return f'<i class="ic ic-{name}"></i>'


@st.cache_data(ttl=15, show_spinner=False)
def api_get(endpoint):
    try:
        response = requests.get(f"{API_URL}{endpoint}", timeout=10)
        return response.json() if response.status_code == 200 else None
    except requests.exceptions.RequestException:
        return None


def to_num(value):
    try:
        n = float(value)
        return int(n) if n.is_integer() else n
    except (TypeError, ValueError):
        return 0


def sev_key(severity):
    s = str(severity).lower()
    return "high" if s == "high" else ("medium" if s == "medium" else "low")


def badge(severity):
    return f'<span class="badge {sev_key(severity)}">{esc(str(severity).title())}</span>'


def status_badge(status):
    tone_map = {"Open": "high", "In Progress": "medium", "Resolved": "ok", "Accepted Risk": "neutral"}
    return f'<span class="badge {tone_map.get(status, "neutral")}">{esc(status)}</span>'


def issue_id(risk):
    return f"{risk['file']}::{risk['function']}"


def get_status(risk):
    return st.session_state["triage"].get(issue_id(risk), "Open")


def estimate_debt_minutes(risk, limits):
    base = {"high": 45, "medium": 25, "low": 10}[sev_key(risk["severity"])]
    extra_c = max(0, risk["complexity"] - limits["complexity"]) * 6
    extra_l = max(0, risk["length"] - limits["length"]) * 0.4
    extra_a = max(0, risk["arguments"] - limits["arguments"]) * 5
    return int(round(base + extra_c + extra_l + extra_a))


def format_debt(total_minutes):
    if total_minutes < 60:
        return f"{total_minutes}m"
    hours = total_minutes / 60
    return f"{hours:.1f}h"


def quality_grade(score):
    if score >= 90:
        return "A"
    if score >= 80:
        return "B"
    if score >= 70:
        return "C"
    if score >= 60:
        return "D"
    return "F"


def normalize_risk(risk):
    reasons = risk.get("reasons", [])
    recommendations = risk.get("recommendations", [])
    if isinstance(reasons, str):
        reasons = [reasons]
    if isinstance(recommendations, str):
        recommendations = [recommendations]
    return {
        "function": risk.get("function", risk.get("name", "Unknown")),
        "file": risk.get("file", risk.get("filename", "Unknown")),
        "severity": risk.get("severity", "Medium"),
        "complexity": to_num(risk.get("complexity", 0)),
        "length": to_num(risk.get("length", 0)),
        "arguments": to_num(risk.get("arguments", 0)),
        "reasons": reasons or [],
        "recommendations": recommendations or [],
    }


def collect_risks(report):
    risk_details = report.get("risk_details", [])
    return [normalize_risk(r) for r in risk_details] if isinstance(risk_details, list) else []


def find_file_risks(risks, filename):
    return [r for r in risks if str(r.get("file", "")) == str(filename)]


def file_stats(risks, limits):
    stats = {}
    for r in risks:
        e = stats.setdefault(
            r["file"],
            {"file": r["file"], "issues": 0, "high": 0, "medium": 0, "low": 0, "peak": 0, "debt": 0},
        )
        e["issues"] += 1
        e[sev_key(r["severity"])] += 1
        e["peak"] = max(e["peak"], r["complexity"])
        e["debt"] += estimate_debt_minutes(r, limits)
    return sorted(stats.values(), key=lambda x: (-x["debt"], -x["issues"], x["file"]))


def split_path(path):
    parts = str(path).replace("\\", "/").rstrip("/").split("/")
    return parts[-1], "/".join(parts[:-1]) or "."


def animated(value):
    try:
        n = float(value)
        if n.is_integer() and 0 <= n < 10_000_000:
            return f'<span class="count" style="--to:{int(n)}"></span>'
    except (TypeError, ValueError):
        pass
    return esc(value)


def ring(value, percent, color, size=150, thick=14, dark=False, label="out of 100"):
    track = "rgba(255,255,255,.14)" if dark else "var(--bar-track)"
    dark_class = " dark" if dark else ""
    den = f'<div class="ring-den">{esc(label)}</div>' if label else ""
    return (
        f'<div class="ring-wrap{dark_class}" style="--size:{size}px;--thick:{thick}px">'
        f'<div class="ring" style="--to:{percent};--col:{color};--track:{track}"></div>'
        f'<div class="ring-center"><div class="ring-num">{value}</div>{den}</div></div>'
    )


def page_header(crumb, title, description):
    stamp = datetime.now().strftime("%d %b %Y · %H:%M")
    render(
        f"""
        <div class="page-head reveal">
            <div>
                <div class="crumb">CodeSense<span>/</span>{esc(crumb)}</div>
                <div class="page-title">{esc(title)}</div>
                <div class="page-desc">{esc(description)}</div>
            </div>
            <div class="page-meta">
                <span class="live-pill"><i></i>Live analysis</span>
                <div class="meta-value">Refreshed {stamp}</div>
            </div>
        </div>
        """
    )


def section(title, note=""):
    note_html = f'<div class="sec-note">{esc(note)}</div>' if note else ""
    render(f'<div class="sec"><div class="sec-title">{esc(title)}</div>{note_html}</div>')


def callout(kind, title, text=""):
    body = f'<div class="callout-text">{esc(text)}</div>' if text else ""
    render(f'<div class="callout {kind}"><div class="callout-title">{esc(title)}</div>{body}</div>')


def kpi_cards(items):
    defaults = ["indigo", "violet", "sky", "rose"]
    icons = ["folder", "code", "pulse", "alert"]
    cells = ""
    for i, item in enumerate(items):
        label, value, note = item[0], item[1], item[2]
        suffix = item[3] if len(item) > 3 else ""
        icon = item[4] if len(item) > 4 else icons[i % 4]
        tone = item[5] if len(item) > 5 else defaults[i % 4]
        suffix_html = f'<span class="ksuffix">{esc(suffix)}</span>' if suffix else ""
        cells += (
            f'<div class="kcard tone-{tone} reveal" style="--i:{i}">'
            f'<div class="kicon">{ic(icon)}</div>'
            f'<div class="klabel">{esc(label)}</div>'
            f'<div class="kvalue">{animated(value)}{suffix_html}</div>'
            f'<div class="knote">{esc(note)}</div></div>'
        )
    render(f'<div class="kpi-grid" style="--cols:{len(items)}">{cells}</div>')


def list_items(items, kind, empty):
    if not items:
        return f'<div class="placeholder">{esc(empty)}</div>'
    return "".join(
        f'<div class="list-item"><span class="li-n {kind}">{i}</span><span>{esc(text)}</span></div>'
        for i, text in enumerate(items, start=1)
    )


def risk_table(rows, limits, show_file=True, show_status=True):
    head = "<th>Function</th>"
    if show_file:
        head += "<th>File</th>"
    head += "<th>Severity</th>"
    if show_status:
        head += "<th>Status</th>"
    head += (
        '<th class="num">Complexity</th>'
        '<th class="num">Lines</th>'
        '<th class="num">Params</th>'
        '<th class="num">Est. Debt</th>'
    )
    peak = max((r["complexity"] for r in rows), default=1) or 1
    body = ""
    for r in rows:
        file_cell = f'<td class="path">{esc(r["file"])}</td>' if show_file else ""
        stat_cell = f'<td>{status_badge(get_status(r))}</td>' if show_status else ""
        over_c = r["complexity"] > limits["complexity"]
        over_l = " over" if r["length"] > limits["length"] else ""
        over_a = " over" if r["arguments"] > limits["arguments"] else ""
        pct = r["complexity"] / peak * 100
        debt = format_debt(estimate_debt_minutes(r, limits))
        body += (
            f'<tr><td class="fn">{esc(r["function"])}</td>'
            f"{file_cell}"
            f'<td>{badge(r["severity"])}</td>'
            f"{stat_cell}"
            f'<td class="num"><div class="cell-bar"><span class="{"over" if over_c else ""}">{r["complexity"]}</span>'
            f'<div class="mbar"><i class="{"hi" if over_c else ""}" style="width:{pct:.0f}%"></i></div></div></td>'
            f'<td class="num{over_l}">{r["length"]}</td>'
            f'<td class="num{over_a}">{r["arguments"]}</td>'
            f'<td class="num">{debt}</td></tr>'
        )
    render(
        f'<div class="tbl-wrap"><table class="tbl"><thead><tr>{head}</tr></thead>'
        f"<tbody>{body}</tbody></table></div>"
    )


def show_chart(fig, key):
    config = {"displayModeBar": False}
    try:
        st.plotly_chart(fig, width="stretch", key=key, config=config)
    except TypeError:
        st.plotly_chart(fig, use_container_width=True, key=key, config=config)


def wide_button(label, key):
    try:
        return st.button(label, key=key, width="stretch")
    except TypeError:
        return st.button(label, key=key, use_container_width=True)


def risks_to_csv(rows, limits):
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["function", "file", "severity", "status", "complexity", "length", "arguments", "est_debt_min", "reasons", "recommendations"])
    for r in rows:
        writer.writerow([
            r["function"],
            r["file"],
            r["severity"],
            get_status(r),
            r["complexity"],
            r["length"],
            r["arguments"],
            estimate_debt_minutes(r, limits),
            " | ".join(r["reasons"]),
            " | ".join(r["recommendations"]),
        ])
    return buf.getvalue()


def report_to_markdown(total_files, total_functions, quality_score, rating, grade, avg_c, max_c, total_debt_min, total_risks, high_risks, medium_risks, low_risks, top_risks, limits):
    lines = [
        "# CodeSense Executive Report",
        f"_Generated {datetime.now().strftime('%d %b %Y %H:%M')}_",
        "",
        "## Executive Summary",
        f"- **Maintainability Grade:** {grade} ({quality_score}/100 — {rating})",
        f"- **Estimated Technical Debt:** {format_debt(total_debt_min)}",
        f"- **Files Analyzed:** {total_files}",
        f"- **Functions Analyzed:** {total_functions}",
        f"- **Average / Peak Complexity:** {avg_c} / {max_c}",
        f"- **Open Risks:** {total_risks} (High: {high_risks}, Medium: {medium_risks}, Low: {low_risks})",
        f"- **Active Policy Limits:** Complexity ≤ {limits['complexity']}, Length ≤ {limits['length']}, Params ≤ {limits['arguments']}",
        "",
        "## Top Refactoring Priorities",
    ]
    for r in top_risks[:10]:
        lines.append(
            f"- `{r['function']}` (`{r['file']}`) — **{r['severity']}** | Status: {get_status(r)} | Complexity `{r['complexity']}` | Est. `{format_debt(estimate_debt_minutes(r, limits))}`"
        )
    return "\n".join(lines)


def build_refactor_brief(risk, limits):
    reasons = "\n".join(f"- {x}" for x in risk["reasons"]) or "- Flagged by static analysis"
    recs = "\n".join(f"- {x}" for x in risk["recommendations"]) or "- Decompose into smaller, testable units"
    return (
        f"Refactor `{risk['function']}` in `{risk['file']}` ({risk['severity']} severity).\n\n"
        f"Metrics:\n"
        f"- Cyclomatic complexity: {risk['complexity']} (target <= {limits['complexity']})\n"
        f"- Length: {risk['length']} lines (target <= {limits['length']})\n"
        f"- Parameters: {risk['arguments']} (target <= {limits['arguments']})\n"
        f"- Estimated remediation: {format_debt(estimate_debt_minutes(risk, limits))}\n\n"
        f"Reasons flagged:\n{reasons}\n\n"
        f"Suggested improvements:\n{recs}"
    )


def complexity_chart(rows, limits, title, key, limit=12):
    top = sorted(rows, key=lambda r: r["complexity"], reverse=True)[:limit][::-1]
    if not top:
        return
    peak = max(r["complexity"] for r in top)
    fig = go.Figure(
        go.Bar(
            x=[r["complexity"] for r in top],
            y=[r["function"] for r in top],
            orientation="h",
            marker=dict(color=[SEV_COLOR[sev_key(r["severity"])] for r in top], cornerradius=6),
            text=[r["complexity"] for r in top],
            textposition="outside",
            cliponaxis=False,
            customdata=[r["file"] for r in top],
            hovertemplate="<b>%{y}</b><br>Complexity: %{x}<br>%{customdata}<extra></extra>",
        )
    )
    fig.add_vline(
        x=limits["complexity"],
        line_dash="dash",
        line_color="#94A3B8",
        annotation_text=f"Policy {limits['complexity']}",
        annotation_position="top",
        annotation_font=dict(size=11, color="#94A3B8"),
    )
    fig.update_layout(
        title=title,
        height=max(310, 36 * len(top) + 120),
        showlegend=False,
        bargap=0.38,
        xaxis=dict(title="Cyclomatic complexity", range=[0, max(peak * 1.2, limits["complexity"] + 2)]),
        yaxis=dict(automargin=True),
    )
    show_chart(fig, key)


def pareto_complexity_chart(rows, key):
    ordered = sorted(rows, key=lambda r: r["complexity"], reverse=True)[:15]
    if not ordered:
        return
    values = [r["complexity"] for r in ordered]
    total = sum(values) or 1
    cum_pct = []
    running = 0
    for v in values:
        running += v
        cum_pct.append(running / total * 100)

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=[r["function"] for r in ordered],
            y=values,
            name="Complexity",
            marker=dict(color="#7C6CF6", cornerradius=5),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=[r["function"] for r in ordered],
            y=cum_pct,
            name="Cumulative %",
            yaxis="y2",
            mode="lines+markers",
            line=dict(color="#E5484D", width=2.5),
            marker=dict(size=6),
        )
    )
    fig.update_layout(
        title="Pareto complexity concentration (80/20 view)",
        height=340,
        xaxis=dict(tickangle=-30),
        yaxis=dict(title="Complexity"),
        yaxis2=dict(title="Cumulative %", overlaying="y", side="right", range=[0, 105], showgrid=False),
        legend=dict(orientation="h", y=1.12, x=0),
    )
    show_chart(fig, key)


def function_radar_chart(risk, limits, key):
    cats = ["Complexity", "Length", "Parameters"]
    norm = [
        min(risk["complexity"] / max(1, limits["complexity"]) * 100, 200),
        min(risk["length"] / max(1, limits["length"]) * 100, 200),
        min(risk["arguments"] / max(1, limits["arguments"]) * 100, 200),
    ]
    baseline = [100, 100, 100]
    fig = go.Figure()
    fig.add_trace(
        go.Scatterpolar(
            r=baseline + [baseline[0]],
            theta=cats + [cats[0]],
            fill="toself",
            fillcolor="rgba(148, 163, 184, 0.14)",
            line=dict(color="#94A3B8", dash="dash"),
            name="Policy (100%)",
        )
    )
    fig.add_trace(
        go.Scatterpolar(
            r=norm + [norm[0]],
            theta=cats + [cats[0]],
            fill="toself",
            fillcolor="rgba(124, 108, 246, 0.28)",
            line=dict(color="#7C6CF6", width=2.5),
            name=risk["function"],
        )
    )
    fig.update_layout(
        title="Threshold footprint (% of policy)",
        height=300,
        polar=dict(radialaxis=dict(visible=True, range=[0, max(120, max(norm) * 1.1)]), bgcolor="rgba(0,0,0,0)"),
        legend=dict(orientation="h", y=-0.18, x=0.1),
        margin=dict(l=30, r=30, t=54, b=40),
    )
    show_chart(fig, key)


def ai_payload(risk):
    return {
        "function_name": risk["function"],
        "file": risk["file"],
        "file_name": risk["file"],
        "severity": risk["severity"],
        "complexity": risk["complexity"],
        "length": risk["length"],
        "arguments": risk["arguments"],
        "reasons": risk["reasons"],
        "recommendations": risk["recommendations"],
    }


def run_ai_explain(payload, timeout=90):
    try:
        with st.spinner("Generating explanation..."):
            response = requests.post(f"{API_URL}/ai-explain", json=payload, timeout=timeout)
        if response.status_code == 200:
            result = response.json()
            explanation = result.get(
                "explanation",
                result.get("message", result.get("result", result.get("analysis", str(result)))),
            )
            st.session_state["ai_history"].insert(
                0,
                {
                    "function": payload.get("function_name", "Unknown"),
                    "file": payload.get("file", ""),
                    "severity": payload.get("severity", "Medium"),
                    "time": datetime.now().strftime("%H:%M"),
                    "explanation": str(explanation),
                    "model": result.get("model"),
                },
            )
            st.session_state["ai_history"] = st.session_state["ai_history"][:6]
            callout("success", "Explanation ready")
            st.markdown(str(explanation))
            if result.get("model"):
                st.caption(f"Model: {result['model']}")
        else:
            callout("danger", f"Request failed (HTTP {response.status_code})")
            st.code(response.text[:1500])
    except requests.exceptions.ConnectionError:
        callout("danger", "Cannot reach the backend", "Start FastAPI on port 8000 and try again.")
    except requests.exceptions.Timeout:
        callout("warn", "The request timed out", "Please try again in a moment.")
    except Exception as error:
        callout("danger", "Unexpected error", str(error))


# ============================================================
# SIDEBAR
# ============================================================

with st.sidebar:
    render(
        """
        <div class="brand">
            <div class="brand-mark">C</div>
            <div>
                <div class="brand-name">CodeSense</div>
                <div class="brand-sub">Code Quality Platform</div>
            </div>
        </div>
        <div class="side-label">Workspace</div>
        """
    )

    page = st.radio("Navigation", PAGES, label_visibility="collapsed")

    st.markdown("---")
    render('<div class="side-label">Appearance</div>')
    selected_theme = st.selectbox(
        "Theme",
        ["Light", "Midnight"],
        index=0 if st.session_state["theme"] == "Light" else 1,
        label_visibility="collapsed",
        key="theme_select",
    )
    if selected_theme != st.session_state["theme"]:
        st.session_state["theme"] = selected_theme
        st.rerun()

    st.markdown("---")
    with st.expander("Quality policy limits", expanded=False):
        lim_c = st.slider("Max complexity", 5, 25, 10, key="lim_c")
        lim_l = st.slider("Max lines", 20, 150, 50, step=5, key="lim_l")
        lim_a = st.slider("Max parameters", 2, 12, 5, key="lim_a")

    LIMITS = {"complexity": lim_c, "length": lim_l, "arguments": lim_a}

    st.markdown("---")
    health = api_get("/health")
    if health:
        render(
            """
            <div class="side-status">
                <span class="dot ok"></span>
                <div><b>API connected</b><small>127.0.0.1:8000</small></div>
            </div>
            """
        )
    else:
        render(
            """
            <div class="side-status">
                <span class="dot down"></span>
                <div><b>API unreachable</b><small>127.0.0.1:8000</small></div>
            </div>
            """
        )

    spacer(10)
    if wide_button("Refresh data", "refresh_data"):
        api_get.clear()
        st.rerun()

    st.markdown("---")
    render(
        """
        <div class="side-foot">
            Static analysis for Python repos.<br>
            Policy gates, debt &amp; triage.
        </div>
        """
    )

configure_plotly_theme(st.session_state["theme"])
st.markdown(
    "<style>" + build_theme_css(st.session_state["theme"]) + build_icon_css(PAGES) + "</style>",
    unsafe_allow_html=True,
)


# ============================================================
# FETCH DATA
# ============================================================

report = api_get("/repository-report")
quality = api_get("/quality-score")
risk_summary = api_get("/risk-summary")

if report is None or quality is None or risk_summary is None:
    page_header("Connection", "Backend not reachable", "Start the CodeSense API to load repository data.")
    callout("danger", "Unable to connect to the CodeSense backend", "Start FastAPI, then click Refresh data.")
    st.code("python -m uvicorn backend.main:app --reload --port 8000", language="bash")
    st.stop()


# ============================================================
# DATA PREPARATION
# ============================================================

total_files = report.get("files_analyzed", 0)
total_functions = report.get("functions", 0)
average_complexity = report.get("average_complexity", 0)
maximum_complexity = report.get("maximum_complexity", 0)

quality_score = quality.get("quality_score", 0)
rating = quality.get("rating", "Unknown")
score_num = max(0.0, min(100.0, float(to_num(quality_score))))
grade = quality_grade(score_num)

total_risks = risk_summary.get("total_risks", 0)
high_risks = risk_summary.get("high_risks", 0)
medium_risks = risk_summary.get("medium_risks", 0)
low_risks = max(0, total_risks - high_risks - medium_risks)

all_risks = collect_risks(report)
all_files = file_stats(all_risks, LIMITS)

total_debt_min = sum(estimate_debt_minutes(r, LIMITS) for r in all_risks if get_status(r) != "Resolved")
breach_c = sum(1 for r in all_risks if r["complexity"] > LIMITS["complexity"])
breach_l = sum(1 for r in all_risks if r["length"] > LIMITS["length"])
breach_a = sum(1 for r in all_risks if r["arguments"] > LIMITS["arguments"])


# ============================================================
# PAGE: OVERVIEW
# ============================================================

if page == "Overview":
    page_header(
        "Overview",
        "Repository overview",
        "Executive health, technical debt and complexity across the analysed codebase.",
    )

    if score_num >= 85:
        status_label, status_class, ring_dark = "Healthy", "ok", "#4ADE9A"
    elif score_num >= 60:
        status_label, status_class, ring_dark = "Needs attention", "medium", "#FFC24D"
    else:
        status_label, status_class, ring_dark = "Critical", "high", "#FF6B73"

    hero_ring = ring(animated(quality_score), score_num, ring_dark, size=140, thick=13, dark=True, label="out of 100")

    render(
        f"""
        <div class="hero reveal">
            <div class="hero-dots"></div>
            <div>
                <span class="hero-eyebrow"><i></i>Live repository analysis</span>
                <div class="hero-title">Your codebase,<br><em>at a glance.</em></div>
                <div class="hero-sub">
                    Quality, maintainability grade and estimated technical debt across
                    {esc(total_files)} files and {esc(total_functions)} functions.
                </div>
                <div class="hero-chips">
                    <span class="gchip">{ic("folder")}{esc(total_files)} files</span>
                    <span class="gchip">{ic("code")}{esc(total_functions)} functions</span>
                    <span class="gchip">{ic("clock")}Debt {format_debt(total_debt_min)}</span>
                    <span class="gchip">{ic("alert")}{esc(total_risks)} open risks</span>
                </div>
            </div>
            <div>
                <div class="glass">
                    {hero_ring}
                    <div>
                        <div class="glass-label">Maintainability</div>
                        <div class="glass-rating"><span class="grade-pill">{grade}</span>{esc(rating)}</div>
                        <span class="badge {status_class}">{status_label}</span>
                    </div>
                </div>
            </div>
        </div>
        """
    )

    kpi_cards(
        [
            ("Files analysed", total_files, "Python source files", "", "folder", "indigo"),
            ("Functions", total_functions, f"Avg complexity {average_complexity}", "", "code", "violet"),
            ("Tech debt", format_debt(total_debt_min), "Estimated remediation", "", "clock", "amber"),
            ("Open risks", total_risks, f"{high_risks} high · {medium_risks} medium", "", "alert", "rose"),
        ]
    )

    if all_risks:
        total_r = len(all_risks)
        render(
            f"""
            <div class="breach-grid reveal" style="--i:2">
                <div class="breach-card">
                    <div class="breach-top">
                        <span class="breach-name">Complexity &gt; {LIMITS['complexity']}</span>
                        <span class="breach-count">{breach_c}</span>
                    </div>
                    <div class="breach-sub">{breach_c / total_r * 100:.0f}% of flagged functions</div>
                    <div class="bar"><i style="width:{breach_c / total_r * 100:.0f}%;background:var(--rose)"></i></div>
                </div>
                <div class="breach-card">
                    <div class="breach-top">
                        <span class="breach-name">Length &gt; {LIMITS['length']} lines</span>
                        <span class="breach-count">{breach_l}</span>
                    </div>
                    <div class="breach-sub">{breach_l / total_r * 100:.0f}% of flagged functions</div>
                    <div class="bar"><i style="width:{breach_l / total_r * 100:.0f}%;background:var(--amber)"></i></div>
                </div>
                <div class="breach-card">
                    <div class="breach-top">
                        <span class="breach-name">Parameters &gt; {LIMITS['arguments']}</span>
                        <span class="breach-count">{breach_a}</span>
                    </div>
                    <div class="breach-sub">{breach_a / total_r * 100:.0f}% of flagged functions</div>
                    <div class="bar"><i style="width:{breach_a / total_r * 100:.0f}%;background:var(--brand)"></i></div>
                </div>
            </div>
            """
        )

    section("Risk landscape", "How findings are distributed and where complexity concentrates")
    comp_col, hot_col = st.columns([1.05, 1], gap="large")

    with comp_col:
        if total_risks:
            counts = [
                ("high", "High severity", high_risks, "#E5484D"),
                ("medium", "Medium severity", medium_risks, "#E39A1B"),
                ("low", "Low severity", low_risks, "#3E8BD6"),
            ]
            stops, cursor = [], 0.0
            for _, _, count, color in counts:
                if not count:
                    continue
                share = count / total_risks * 100
                stops.append(f"{color} {cursor:.2f}% {cursor + share:.2f}%")
                cursor += share

            donut = (
                '<div class="ring-wrap" style="--size:172px;--thick:20px">'
                f'<div class="donut" style="background:conic-gradient({", ".join(stops)})"></div>'
                f'<div class="ring-center"><div class="ring-num">{animated(total_risks)}</div>'
                '<div class="ring-den">open risks</div></div></div>'
            )
            legend = "".join(
                f'<div class="lg-row"><span class="sw {key}"></span>'
                f'<span class="lg-label">{label}</span>'
                f'<span class="lg-count">{animated(count)}</span>'
                f'<span class="lg-pct">{count / total_risks * 100:.0f}%</span></div>'
                for key, label, count, _ in counts
            )
            high_share = f"{high_risks / total_risks * 100:.0f}%"
            body = f'<div class="comp">{donut}<div>{legend}</div></div>'
        else:
            high_share = "0%"
            body = '<div class="callout success"><div class="callout-title">No open risks</div></div>'

        render(
            f"""
            <div class="card min-h reveal" style="--i:1">
                <div class="card-head">
                    <div class="card-title">Risk composition</div>
                    <div class="card-sub">{total_risks} findings</div>
                </div>
                {body}
                <div class="mini-grid">
                    <div class="mini"><div class="mini-label">Avg complexity</div><div class="mini-value">{esc(average_complexity)}</div></div>
                    <div class="mini"><div class="mini-label">Peak complexity</div><div class="mini-value">{esc(maximum_complexity)}</div></div>
                    <div class="mini"><div class="mini-label">High share</div><div class="mini-value">{high_share}</div></div>
                </div>
            </div>
            """
        )

    with hot_col:
        hotspots = sorted(all_risks, key=lambda r: r["complexity"], reverse=True)[:5]
        peak = max((r["complexity"] for r in hotspots), default=1) or 1
        gradients = {
            "high": "linear-gradient(90deg,#F7A8AB,#E5484D)",
            "medium": "linear-gradient(90deg,#F6CB86,#E39A1B)",
            "low": "linear-gradient(90deg,#9CC6EE,#3E8BD6)",
        }
        rows = "".join(
            f'<div class="hot"><div class="hot-rank">{rank}</div>'
            f'<div><div class="hot-fn">{esc(item["function"])}</div>'
            f'<div class="hot-file">{esc(item["file"])} · est. {format_debt(estimate_debt_minutes(item, LIMITS))}</div>'
            f'<div class="hot-bar"><i style="width:{item["complexity"] / peak * 100:.0f}%;background:{gradients[sev_key(item["severity"])]}"></i></div></div>'
            f'<div class="hot-val">{item["complexity"]}<small>complexity</small></div></div>'
            for rank, item in enumerate(hotspots, start=1)
        ) or '<div class="placeholder">No risky functions to rank.</div>'

        render(
            f"""
            <div class="card min-h reveal" style="--i:2">
                <div class="card-head">
                    <div class="card-title">Top hotspots</div>
                    <div class="card-sub">Highest complexity</div>
                </div>
                {rows}
            </div>
            """
        )

    section("Risk map", "Files ranked by estimated debt and coloured by highest severity")
    if all_files:
        tiles = ""
        for item in all_files[:12]:
            worst = "high" if item["high"] else ("medium" if item["medium"] else "low")
            name, folder = split_path(item["file"])
            tiles += (
                f'<div class="tile {worst}" title="{esc(item["file"])}">'
                f'<div class="tile-top"><span class="tile-count">{item["issues"]}</span>{badge(worst)}</div>'
                f'<div class="tile-name">{esc(name)}</div>'
                f'<div class="tile-path">{esc(folder)} · {format_debt(item["debt"])}</div></div>'
            )
        render(f'<div class="tiles reveal">{tiles}</div>')
    else:
        callout("success", "No files with detected risks")

    section("Recommended actions", "Generated from your live policy limits and metrics")
    actions = []
    if high_risks > 0:
        actions.append(("rose", "alert", "high", "Critical", f"Prioritise fixing {high_risks} high-severity issue(s)."))
    if medium_risks > 0:
        actions.append(("amber", "flag", "medium", "Important", f"Review {medium_risks} medium-severity issue(s)."))
    if breach_c > 0:
        actions.append(("violet", "bolt", "medium", "Policy", f"{breach_c} function(s) exceed your max complexity of {LIMITS['complexity']}."))
    if total_debt_min > 120:
        actions.append(("sky", "clock", "low", "Debt", f"Schedule a refactoring sprint (~{format_debt(total_debt_min)} total)."))
    if score_num >= 85 and total_risks == 0:
        actions.append(("mint", "check", "ok", "On track", "Repository passes quality gates cleanly."))

    cards = "".join(
        f'<div class="act tone-{tone} reveal" style="--i:{index}">'
        f'<div class="act-ic">{ic(icon)}</div>'
        f'<div><div class="act-text">{esc(text)}</div><span class="badge {kind}">{label}</span></div></div>'
        for index, (tone, icon, kind, label, text) in enumerate(actions)
    )
    render(f'<div class="act-grid">{cards}</div>')


# ============================================================
# PAGE: EXPLORER
# ============================================================

elif page == "Explorer":
    page_header(
        "Explorer",
        "Code intelligence explorer",
        "Inspect flagged functions, compare against your policy limits, and generate refactor briefs.",
    )

    if not all_risks:
        callout("success", "No code risks detected", "The analysed repository has no flagged functions.")
    else:
        files = sorted({r["file"] for r in all_risks})
        pick_file, pick_function = st.columns(2, gap="large")
        with pick_file:
            selected_file = st.selectbox("File", files, key="explorer_file")
        file_risks = find_file_risks(all_risks, selected_file)
        with pick_function:
            selected_index = st.selectbox(
                "Function",
                list(range(len(file_risks))),
                format_func=lambda i: file_risks[i]["function"],
                key=f"explorer_function_{selected_file}",
            )

        risk = file_risks[selected_index]
        rid = issue_id(risk)
        spacer(10)

        specs = [
            ("Complexity", "complexity", f"Policy ≤ {LIMITS['complexity']}"),
            ("Length", "length", f"Policy ≤ {LIMITS['length']} lines"),
            ("Parameters", "arguments", f"Policy ≤ {LIMITS['arguments']}"),
        ]
        spec_html = ""
        for label, key, limit_text in specs:
            value = risk[key]
            limit = max(1, LIMITS[key])
            percent = min(value / limit, 1) * 100
            color = "#E5484D" if value > limit else "#7C6CF6"
            spec_html += (
                '<div class="spec">'
                f'{ring(value, percent, color, size=78, thick=9, label="")}'
                f'<div><div class="spec-label">{label}</div>'
                f'<div class="spec-value">{value}</div>'
                f'<div class="spec-limit">{limit_text}</div></div></div>'
            )

        render(
            f"""
            <div class="card fn-card reveal">
                <div class="fn-head">
                    <div>
                        <div class="fn-title">{esc(risk["function"])}</div>
                        <div class="fn-path">{esc(risk["file"])} · Est. remediation {format_debt(estimate_debt_minutes(risk, LIMITS))}</div>
                    </div>
                    <div>{badge(risk["severity"])} &nbsp; {status_badge(get_status(risk))}</div>
                </div>
                <div class="spec-grid">{spec_html}</div>
            </div>
            """
        )

        spacer(16)
        main_col, side_col = st.columns([1.45, 1], gap="large")

        with main_col:
            render(
                f"""
                <div class="card reveal" style="--i:1">
                    <div class="card-head"><div class="card-title">Why it was flagged</div></div>
                    {list_items(risk["reasons"], "warn", "No detailed reason was provided.")}
                </div>
                """
            )
            spacer(16)
            render(
                f"""
                <div class="card reveal" style="--i:2">
                    <div class="card-head"><div class="card-title">Recommended improvements</div></div>
                    {list_items(risk["recommendations"], "fix", "No specific recommendation was provided.")}
                </div>
                """
            )
            spacer(16)
            with st.expander("Copyable PR / AI Refactor Brief"):
                st.code(build_refactor_brief(risk, LIMITS), language="markdown")

        with side_col:
            function_radar_chart(risk, LIMITS, key=f"radar_{selected_file}_{selected_index}")
            spacer(12)

            current_status = get_status(risk)
            new_status = st.selectbox(
                "Triage status",
                STATUS_OPTIONS,
                index=STATUS_OPTIONS.index(current_status),
                key=f"explorer_status_{rid}",
            )
            if new_status != current_status:
                st.session_state["triage"][rid] = new_status
                st.rerun()

            spacer(8)
            if wide_button("Generate AI explanation", "explorer_ai_explain"):
                run_ai_explain(ai_payload(risk), timeout=60)


# ============================================================
# PAGE: GITHUB ANALYZER
# ============================================================

elif page == "GitHub Analyzer":
    page_header(
        "GitHub Analyzer",
        "Analyse any Python repository",
        "Scan public GitHub repositories and evaluate code quality, complexity and maintainability.",
    )

    section(
        "Repository input",
        "Enter the URL of a public GitHub repository",
    )

    with st.container(border=True):
        github_url = st.text_input(
            "GitHub repository URL",
            placeholder="https://github.com/owner/repository",
            key="github_repository_url",
        )

        analyze_clicked = st.button(
            "Analyse Repository",
            type="primary",
            use_container_width=True,
            key="analyse_github_repository",
        )

    if analyze_clicked:
        if not github_url.strip():
            st.warning("Please enter a GitHub repository URL.")

        else:
            try:
                with st.spinner(
                    "Fetching repository and analysing Python files..."
                ):
                    response = requests.post(
                        f"{API_URL}/analyze-github",
                        json={"repo_url": github_url.strip()},
                        timeout=180,
                    )

                if response.status_code == 200:
                    result = response.json()

                    st.session_state["github_analysis_result"] = result
                    st.success("Repository analysis completed successfully!")

                else:
                    st.error(
                        f"Analysis failed (HTTP {response.status_code})"
                    )
                    try:
                        st.error(response.json().get("detail", response.text))
                    except ValueError:
                        st.code(response.text[:1500])

            except requests.exceptions.Timeout:
                st.error(
                    "The analysis timed out. Try a smaller repository."
                )

            except requests.exceptions.ConnectionError:
                st.error(
                    "Cannot connect to the backend. "
                    "Make sure FastAPI is running."
                )

            except Exception as error:
                st.error(f"Unexpected error: {error}")

    github_result = st.session_state.get(
        "github_analysis_result"
    )

    if github_result:
        st.markdown("---")

        repository_name = github_result.get(
            "repository", "Unknown repository"
        )

        page_header(
            "Analysis Results",
            repository_name,
            f"Default branch: {github_result.get('default_branch', 'Unknown')}",
        )

        st.markdown(
            f"**Repository:** [{repository_name}]"
            f"({github_result.get('repository_url', '')})"
        )

        summary = github_result.get("summary", {})
        metrics = github_result.get("code_metrics", {})
        quality = github_result.get("quality", {})
        risk_summary = github_result.get("risk_summary", {})
        risks = github_result.get("risk_details", [])
        files = github_result.get("files", [])

        kpi_cards(
            [
                (
                    "Files analysed",
                    summary.get("files_analyzed", 0),
                    "Python files",
                    "",
                    "folder",
                    "indigo",
                ),
                (
                    "Lines of code",
                    summary.get("total_lines_of_code", 0),
                    "Total source lines",
                    "",
                    "code",
                    "violet",
                ),
                (
                    "Functions",
                    summary.get("total_functions", 0),
                    "Detected functions",
                    "",
                    "chart",
                    "sky",
                ),
                (
                    "Classes",
                    summary.get("total_classes", 0),
                    "Detected classes",
                    "",
                    "layers",
                    "amber",
                ),
            ]
        )

        section("Repository quality", "Overall maintainability assessment")

        score_col, detail_col = st.columns([1, 2])

        with score_col:
            st.metric(
                "Quality score",
                f"{quality.get('quality_score', 0)}/100",
            )
            st.metric(
                "Rating",
                quality.get("rating", "Unknown"),
            )

        with detail_col:
            st.metric(
                "Average complexity",
                metrics.get("average_complexity", 0),
            )
            st.metric(
                "Maximum complexity",
                metrics.get("maximum_complexity", 0),
            )
            st.metric(
                "Average function length",
                metrics.get("average_function_length", 0),
            )

        section("Risk summary", "Detected code quality issues")

        r1, r2, r3 = st.columns(3)

        r1.metric(
            "Total risks",
            risk_summary.get("total_risks", 0),
        )
        r2.metric(
            "High risks",
            risk_summary.get("high_risks", 0),
        )
        r3.metric(
            "Medium risks",
            risk_summary.get("medium_risks", 0),
        )

        if risks:
            st.dataframe(
                [
                    {
                        "File": risk.get("file"),
                        "Function": risk.get("function"),
                        "Severity": risk.get("severity"),
                        "Complexity": risk.get("complexity"),
                        "Length": risk.get("length"),
                        "Arguments": risk.get("arguments"),
                        "Reasons": ", ".join(
                            risk.get("reasons", [])
                        ),
                    }
                    for risk in risks
                ],
                use_container_width=True,
                hide_index=True,
            )

            section(
                "Improvement recommendations",
                "Suggested actions from the risk engine",
            )

            for risk in risks:
                with st.expander(
                    f"{risk['function']} · {risk['severity']} · {risk['file']}"
                ):
                    st.markdown("**Why this function was flagged**")

                    for reason in risk.get("reasons", []):
                        st.write(f"• {reason}")

                    st.markdown("**Recommended improvements**")

                    for recommendation in risk.get(
                        "recommendations", []
                    ):
                        st.write(f"• {recommendation}")

        else:
            st.success(
                "No risks were detected by the current risk rules."
            )

        section(
            "Scanned Python files",
            "Browse the files included in this analysis",
        )

        for file_result in files:
            filename = file_result.get("file", "Unknown file")

            with st.expander(filename):
                if "error" in file_result:
                    st.warning(file_result["error"])
                    continue

                st.write(
                    f"Lines of code: "
                    f"{file_result.get('lines_of_code', 0)}"
                )

                st.write(
                    f"Functions: "
                    f"{len(file_result.get('functions', []))}"
                )

                st.write(
                    f"Classes: "
                    f"{len(file_result.get('classes', []))}"
                )

                if file_result.get("functions"):
                    st.dataframe(
                        file_result["functions"],
                        use_container_width=True,
                        hide_index=True,
                    )

        st.download_button(
            "Download GitHub Analysis JSON",
            data=json.dumps(
                github_result,
                indent=2,
                default=str,
            ),
            file_name="codesense-github-analysis.json",
            mime="application/json",
            use_container_width=True,
        )

# ============================================================
# PAGE: RISK ANALYSIS
# ============================================================

elif page == "Risk Analysis":
    page_header(
        "Risk Analysis",
        "Risk analysis & triage",
        "Filter, prioritise, update remediation status, and export your engineering backlog.",
    )

    resolved_count = sum(1 for r in all_risks if get_status(r) == "Resolved")
    kpi_cards(
        [
            ("Total issues", total_risks, "All detected findings", "", "layers", "indigo"),
            ("High severity", high_risks, "Fix first", "", "alert", "rose"),
            ("Tech debt", format_debt(total_debt_min), "Remaining open effort", "", "clock", "amber"),
            ("Resolved", resolved_count, "Marked done this session", "", "check", "mint"),
        ]
    )

    section("Issue backlog", "Filter and sort detected issues")
    c1, c2, c3, c4 = st.columns([1, 1, 1, 1.5], gap="medium")
    with c1:
        severity_filter = st.selectbox("Severity", ["All", "High", "Medium", "Low"])
    with c2:
        status_filter = st.selectbox("Status", ["All"] + STATUS_OPTIONS)
    with c3:
        sort_by = st.selectbox("Sort by", ["Severity + Complexity", "Est. Debt (desc)", "Complexity (desc)", "Length (desc)"])
    with c4:
        query = st.text_input("Search", placeholder="Function or file name").strip().lower()

    filtered = [
        r
        for r in all_risks
        if (severity_filter == "All" or sev_key(r["severity"]) == severity_filter.lower())
        and (status_filter == "All" or get_status(r) == status_filter)
        and (not query or query in str(r["function"]).lower() or query in str(r["file"]).lower())
    ]

    if not filtered:
        callout("success", "No issues match the current filters")
    else:
        if sort_by == "Severity + Complexity":
            ordered = sorted(filtered, key=lambda r: ({"high": 0, "medium": 1, "low": 2}[sev_key(r["severity"])], -r["complexity"]))
        elif sort_by == "Est. Debt (desc)":
            ordered = sorted(filtered, key=lambda r: -estimate_debt_minutes(r, LIMITS))
        elif sort_by == "Complexity (desc)":
            ordered = sorted(filtered, key=lambda r: -r["complexity"])
        else:
            ordered = sorted(filtered, key=lambda r: -r["length"])

        c_cap, c_dl = st.columns([3, 1])
        with c_cap:
            st.caption(f"{len(ordered)} issue(s) shown")
        with c_dl:
            st.download_button(
                "Export CSV",
                data=risks_to_csv(ordered, LIMITS),
                file_name="codesense-risks.csv",
                mime="text/csv",
                use_container_width=True,
            )

        risk_table(ordered, LIMITS)

        section("Quick triage", "Update status or review reasons for top issues")
        for r in ordered[:20]:
            rid = issue_id(r)
            cur = get_status(r)
            with st.expander(f"{r['function']}  ·  {str(r['severity']).title()}  ·  {cur}  ·  {r['file']}"):
                s_col, why_col, fix_col = st.columns([0.8, 1.1, 1.1], gap="large")
                with s_col:
                    updated = st.selectbox(
                        "Status",
                        STATUS_OPTIONS,
                        index=STATUS_OPTIONS.index(cur),
                        key=f"triage_{rid}",
                    )
                    if updated != cur:
                        st.session_state["triage"][rid] = updated
                        st.rerun()
                    st.caption(f"Est. debt: **{format_debt(estimate_debt_minutes(r, LIMITS))}**")
                with why_col:
                    render('<div class="card-title" style="margin-bottom:6px">Why flagged</div>' + list_items(r["reasons"], "warn", "No reason provided."))
                with fix_col:
                    render('<div class="card-title" style="margin-bottom:6px">Recommendation</div>' + list_items(r["recommendations"], "fix", "No recommendation provided."))


# ============================================================
# PAGE: FILES
# ============================================================

elif page == "Files":
    page_header("Files", "File explorer", "Review code quality issues and technical debt file by file.")

    if not all_files:
        callout("success", "No files with detected risks")
    else:
        kpi_cards(
            [
                ("Affected files", len(all_files), f"of {total_files} analysed", "", "folder", "indigo"),
                ("Issues", total_risks, "Across all files", "", "layers", "rose"),
                ("Top debt file", format_debt(all_files[0]["debt"]), all_files[0]["file"], "", "clock", "amber"),
            ]
        )

        section("Severity concentration", "Top offending files broken down by severity")
        top_f = all_files[:10][::-1]
        labels = [split_path(f["file"])[0] for f in top_f]
        fig = go.Figure()
        for key, name in [("high", "High"), ("medium", "Medium"), ("low", "Low")]:
            fig.add_trace(
                go.Bar(
                    name=name,
                    y=labels,
                    x=[f[key] for f in top_f],
                    orientation="h",
                    marker=dict(color=SEV_COLOR[key]),
                    customdata=[f["file"] for f in top_f],
                    hovertemplate="<b>%{customdata}</b><br>" + name + ": %{x}<extra></extra>",
                )
            )
        fig.update_layout(
            barmode="stack",
            title="Stacked risks by file (top 10)",
            height=max(300, 34 * len(top_f) + 120),
            xaxis=dict(title="Issue count"),
            legend=dict(orientation="h", y=-0.18, x=0),
        )
        show_chart(fig, "files_stacked")

        section("Files by technical debt")
        rows = ""
        max_debt = max(item["debt"] for item in all_files) or 1
        for item in all_files:
            over = " over" if item["peak"] > LIMITS["complexity"] else ""
            rows += (
                f'<tr><td class="path" style="color:var(--ink)">{esc(item["file"])}</td>'
                f'<td class="num">{item["issues"]}</td>'
                f'<td class="num">{item["high"]}</td>'
                f'<td class="num">{item["medium"]}</td>'
                f'<td class="num">{item["low"]}</td>'
                f'<td class="num{over}">{item["peak"]}</td>'
                f'<td class="num">{format_debt(item["debt"])}</td>'
                f'<td style="min-width:130px"><div class="bar"><i style="width:{item["debt"] / max_debt * 100:.0f}%"></i></div></td></tr>'
            )
        render(
            f"""
            <div class="tbl-wrap"><table class="tbl">
            <thead><tr><th>File</th><th class="num">Issues</th><th class="num">High</th><th class="num">Med</th><th class="num">Low</th><th class="num">Peak C.</th><th class="num">Est. Debt</th><th>Share</th></tr></thead>
            <tbody>{rows}</tbody></table></div>
            """
        )

        section("Inspect a file", "Functions flagged in the selected file")
        selected_file = st.selectbox("File", [item["file"] for item in all_files], key="files_file")
        file_risks = find_file_risks(all_risks, selected_file)
        risk_table(sorted(file_risks, key=lambda r: -r["complexity"]), LIMITS, show_file=False)


# ============================================================
# PAGE: METRICS
# ============================================================

elif page == "Metrics":
    page_header("Metrics", "Code metrics", "Quantitative analysis of complexity concentration and distribution.")

    kpi_cards(
        [
            ("Average complexity", average_complexity, "Across all functions", "", "pulse", "indigo"),
            ("Maximum complexity", maximum_complexity, "Most complex function", "", "bolt", "rose"),
            ("Functions", total_functions, "Analysed in total", "", "code", "violet"),
        ]
    )

    if not all_risks:
        spacer(14)
        callout("success", "No risk metrics available")
    else:
        section("Concentration", "80/20 Pareto analysis of repository complexity")
        pareto_complexity_chart(all_risks, "metrics_pareto")

        section("Distribution", "Flagged functions by complexity and size")
        bar_col, scatter_col = st.columns(2, gap="large")
        with bar_col:
            complexity_chart(all_risks, LIMITS, "Complexity by risky function", "metrics_complexity", limit=12)
        with scatter_col:
            fig = go.Figure()
            for key, label in [("high", "High"), ("medium", "Medium"), ("low", "Low")]:
                group = [r for r in all_risks if sev_key(r["severity"]) == key]
                if not group:
                    continue
                fig.add_trace(
                    go.Scatter(
                        x=[r["length"] for r in group],
                        y=[r["complexity"] for r in group],
                        mode="markers",
                        name=label,
                        marker=dict(
                            size=[12 + r["arguments"] * 3 for r in group],
                            color=SEV_COLOR[key],
                            opacity=0.82,
                            line=dict(color="#FFFFFF", width=2),
                        ),
                        text=[r["function"] for r in group],
                        hovertemplate="<b>%{text}</b><br>Lines: %{x}<br>Complexity: %{y}<extra></extra>",
                    )
                )
            fig.update_layout(
                title="Length vs complexity (bubble size = parameters)",
                height=max(310, 36 * min(len(all_risks), 12) + 120),
                xaxis=dict(title="Function length (lines)"),
                yaxis=dict(title="Cyclomatic complexity"),
                legend=dict(orientation="h", y=-0.2, x=0),
            )
            show_chart(fig, "metrics_scatter")

        spacer(10)
        hist_fig = go.Figure(
            go.Histogram(
                x=[r["complexity"] for r in all_risks],
                nbinsx=12,
                marker=dict(color="#7C6CF6", line=dict(color="#FFFFFF", width=1)),
            )
        )
        hist_fig.add_vline(
            x=LIMITS["complexity"],
            line_dash="dash",
            line_color="#E5484D",
            annotation_text=f"Policy {LIMITS['complexity']}",
            annotation_position="top right",
        )
        hist_fig.update_layout(
            title="Complexity distribution across flagged functions",
            height=290,
            xaxis=dict(title="Cyclomatic complexity"),
            yaxis=dict(title="Function count"),
        )
        show_chart(hist_fig, "metrics_histogram")

        section("All risk metrics")
        risk_table(sorted(all_risks, key=lambda r: -r["complexity"]), LIMITS)


# ============================================================
# PAGE: REPORT
# ============================================================

elif page == "Report":
    page_header("Report", "Repository report", "Complete machine-generated analysis and executive exports.")

    kpi_cards(
        [
            ("Grade", grade, f"{quality_score}/100 ({rating})", "", "shield", "mint"),
            ("Tech debt", format_debt(total_debt_min), "Estimated effort", "", "clock", "amber"),
            ("Files", total_files, "Analysed", "", "folder", "indigo"),
            ("Risks", total_risks, f"{high_risks} high · {medium_risks} medium", "", "alert", "rose"),
        ]
    )

    section("Exports", "Download raw JSON or a shareable Markdown executive summary")
    report_json = json.dumps(report, indent=2, default=str)
    report_md = report_to_markdown(
        total_files,
        total_functions,
        quality_score,
        rating,
        grade,
        average_complexity,
        maximum_complexity,
        total_debt_min,
        total_risks,
        high_risks,
        medium_risks,
        low_risks,
        sorted(all_risks, key=lambda r: -r["complexity"]),
        LIMITS,
    )

    dl1, dl2, _ = st.columns([1, 1, 2])
    with dl1:
        st.download_button("Download JSON Report", data=report_json, file_name="codesense-report.json", mime="application/json", use_container_width=True)
    with dl2:
        st.download_button("Download Markdown Summary", data=report_md, file_name="codesense-summary.md", mime="text/markdown", use_container_width=True)

    section("Detailed report", "Raw output from the analysis engine")
    st.code(report_json, language="json")


# ============================================================
# PAGE: AI ASSISTANT
# ============================================================

elif page == "AI Assistant":
    page_header("AI Assistant", "AI code explainer", "Get plain-language explanations and practical refactoring guidance.")

    options = ["Enter details manually"] + [f"{r['function']}  ·  {r['file']}" for r in all_risks]
    choice = st.selectbox("Start from a detected risk", list(range(len(options))), format_func=lambda i: options[i], key="ai_choice")
    source = all_risks[choice - 1] if choice > 0 else None

    default = source or {
        "function": "risky_function",
        "file": "main.py",
        "severity": "Medium",
        "complexity": 6,
        "length": 20,
        "arguments": 5,
        "reasons": ["Too many arguments"],
        "recommendations": ["Group related arguments into a configuration object or data class."],
    }

    spacer(10)
    form_col, result_col = st.columns([1, 1.15], gap="large")
    with form_col:
        suffix = f"_{choice}"
        ai_function = st.text_input("Function name", value=str(default["function"]), key="ai_function" + suffix)
        ai_filename = st.text_input("File name", value=str(default["file"]), key="ai_filename" + suffix)
        severities = ["Low", "Medium", "High"]
        ai_severity = st.selectbox("Risk severity", severities, index=severities.index(sev_key(default["severity"]).title()), key="ai_severity" + suffix)

        n1, n2, n3 = st.columns(3)
        with n1:
            ai_complexity = st.number_input("Complexity", min_value=1, value=max(1, int(default["complexity"])), key="ai_complexity" + suffix)
        with n2:
            ai_length = st.number_input("Length", min_value=1, value=max(1, int(default["length"])), key="ai_length" + suffix)
        with n3:
            ai_arguments = st.number_input("Arguments", min_value=0, value=int(default["arguments"]), key="ai_arguments" + suffix)

        ai_reasons = st.text_area("Detected reasons (one per line)", value="\n".join(default["reasons"]), key="ai_reasons" + suffix)
        ai_recommendations = st.text_area("Recommendations (one per line)", value="\n".join(default["recommendations"]), key="ai_recommendations" + suffix)
        generate = wide_button("Generate explanation", "generate_ai_explanation")

    with result_col:
        if generate:
            run_ai_explain(
                {
                    "function_name": ai_function,
                    "file": ai_filename,
                    "file_name": ai_filename,
                    "severity": ai_severity,
                    "complexity": ai_complexity,
                    "length": ai_length,
                    "arguments": ai_arguments,
                    "reasons": [line.strip() for line in ai_reasons.splitlines() if line.strip()],
                    "recommendations": [line.strip() for line in ai_recommendations.splitlines() if line.strip()],
                }
            )
        else:
            render(
                f"""
                <div class="card min-h reveal" style="display:grid;place-items:center">
                    <div class="placeholder">
                        {ic("spark")}
                        The explanation will appear here.<br>
                        Review the details on the left, then press <b>Generate explanation</b>.
                    </div>
                </div>
                """
            )

    if st.session_state["ai_history"]:
        section("Session history", "Recent explanations generated in this session")
        for item in st.session_state["ai_history"]:
            with st.expander(f"{item['function']} · {item['severity']} · {item['time']}"):
                st.markdown(item["explanation"])
                if item.get("model"):
                    st.caption(f"Model: {item['model']}")


# ============================================================
# PAGE: ABOUT
# ============================================================

elif page == "About":
    page_header("About", "About CodeSense", "An enterprise-grade code quality and repository analysis platform.")

    capabilities = [
        ("folder", "indigo", "Repository scanning", "Discovers and analyses every Python file."),
        ("code", "violet", "AST analysis", "Parses code structure with the Python AST."),
        ("pulse", "sky", "Pareto complexity", "Pinpoints the 20% of functions driving 80% of risk."),
        ("clock", "amber", "Tech debt modeling", "Converts complexity and severity into remediation hours."),
        ("shield", "mint", "Policy gates & grades", "Live threshold sliders and A–F maintainability scoring."),
        ("alert", "rose", "Triage workflow", "Track issues from Open to Resolved with CSV/MD exports."),
    ]
    cards = "".join(
        f'<div class="feat tone-{tone} reveal" style="--i:{i}"><div class="kicon">{ic(icon)}</div>'
        f'<b>{esc(title)}</b><span class="d">{esc(text)}</span></div>'
        for i, (icon, tone, title, text) in enumerate(capabilities)
    )
    section("Capabilities")
    render(f'<div class="grid-3">{cards}</div>')

    section("How it works", "From repository to triage")
    steps = ["Repository", "AST Scanner", "Risk Engine", "Debt Model", "FastAPI", "CodeSense UI", "Triage"]
    pipeline = '<span class="pipe-arrow">→</span>'.join(
        f'<span class="pipe-step reveal" style="--i:{i}"><em>{i + 1}</em>{esc(step)}</span>'
        for i, step in enumerate(steps)
    )
    render(f'<div class="pipe">{pipeline}</div>')

    section("Technology")
    render(
        """
        <div class="grid-2">
            <div class="card">
                <div class="card-head"><div class="card-title">Platform</div></div>
                <div class="stack-row"><span>Backend</span><b>Python · FastAPI</b></div>
                <div class="stack-row"><span>Analysis</span><b>Python AST · static analysis</b></div>
                <div class="stack-row"><span>Frontend</span><b>Streamlit · Plotly</b></div>
            </div>
            <div class="card">
                <div class="card-head"><div class="card-title">Standards</div></div>
                <div class="stack-row"><span>Grading</span><b>Maintainability A–F</b></div>
                <div class="stack-row"><span>Prioritisation</span><b>Pareto 80/20 + Tech Debt</b></div>
                <div class="stack-row"><span>Workflow</span><b>Policy sliders + Triage queue</b></div>
            </div>
        </div>
        """
    )
