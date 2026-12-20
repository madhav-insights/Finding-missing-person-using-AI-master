import streamlit as st
import streamlit_authenticator as stauth
import yaml
import pandas as pd

from yaml import SafeLoader
from pages.helper import db_queries


# ============================================================
# 1. PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="Missing Person Management System",
    page_icon="🔎",
    layout="wide",
    initial_sidebar_state="expanded"
)

db_queries.create_db()

if "login_status" not in st.session_state:
    st.session_state["login_status"] = False

if "dark_mode" not in st.session_state:
    st.session_state["dark_mode"] = True


# ============================================================
# 2. THEME CONFIGURATION
# ============================================================

DARK = st.session_state["dark_mode"]

if DARK:
    BG = "#101a2a"
    SIDEBAR = "#111d30"
    CARD = "#1b2a40"
    TEXT = "#f1f5fc"
    MUTED = "#a5b4c8"
    BORDER = "#30425c"
    ACCENT = "#2468b7"
    INPUT = "#182941"
    CHART_BG = "#1b2a40"
    GRID = "#35465e"

else:
    BG = "#f3f7fd"
    SIDEBAR = "#ffffff"
    CARD = "#ffffff"
    TEXT = "#14243d"
    MUTED = "#64748b"
    BORDER = "#d7e2f1"
    ACCENT = "#1559a6"
    INPUT = "#ffffff"
    CHART_BG = "#ffffff"
    GRID = "#e4eaf2"


# ============================================================
# 3. CUSTOM CSS
# ============================================================

st.markdown(
    f"""
    <style>

    #MainMenu {{
        visibility: hidden;
    }}

    footer {{
        visibility: hidden;
    }}

    [data-testid="stAppViewContainer"] {{
        background: {BG};
        color: {TEXT};
    }}

    [data-testid="stHeader"] {{
        background: transparent;
    }}

    [data-testid="stSidebar"] {{
        background: {SIDEBAR};
        border-right: 1px solid {BORDER};
    }}

    /* Hide Streamlit's automatic page list at the top of the sidebar.
       Keep the custom Navigation links defined below. */
    [data-testid="stSidebarNav"] {{
        display: none !important;
    }}

    [data-testid="stSidebar"] * {{
        color: {TEXT};
    }}

    .block-container {{
        max-width: 1500px;
        padding-top: 2rem;
        padding-bottom: 2rem;
    }}

    h1, h2, h3, h4, p, label {{
        color: {TEXT};
    }}

    /* Welcome section */

    .welcome-subtitle {{
        color: {MUTED};
        font-size: 15px;
        line-height: 1.8;
    }}

    /* FIXED METRIC CARDS */

    [data-testid="stMetric"] {{
        background-color: {CARD} !important;
        border: 1px solid {BORDER} !important;
        border-radius: 14px !important;
        padding: 20px !important;
        min-height: 125px;
        box-shadow: 0 3px 10px rgba(0,0,0,0.06);
    }}

    [data-testid="stMetricLabel"] {{
        color: {MUTED} !important;
        font-size: 14px !important;
        font-weight: 600 !important;
    }}

    [data-testid="stMetricValue"] {{
        color: {TEXT} !important;
        font-size: 30px !important;
        font-weight: 750 !important;
    }}

    [data-testid="stMetricDelta"] {{
        font-size: 12px;
    }}

    /* Section headings */

    .section-heading {{
        color: {TEXT};
        font-size: 21px;
        font-weight: 700;
        margin-bottom: 15px;
    }}

    /* Activity cards */

    [data-testid="stVerticalBlockBorderWrapper"] {{
        background: {CARD};
        border-color: {BORDER};
        border-radius: 12px;
    }}

    /* Input fields */

    [data-testid="stTextInput"] input,
    [data-testid="stNumberInput"] input,
    [data-testid="stTextArea"] textarea {{
        background: {INPUT};
        color: {TEXT};
        border-color: {BORDER};
    }}

    /* Expanders */

    [data-testid="stExpander"] {{
        background: {CARD};
        border: 1px solid {BORDER};
        border-radius: 10px;
    }}

    /* Buttons */

    [data-testid="stButton"] button,
    div.stDownloadButton > button {{
        background: {ACCENT};
        color: white !important;
        border: none;
        border-radius: 8px;
        font-weight: 600;
    }}

    hr {{
        border-color: {BORDER};
    }}

    </style>
    """,
    unsafe_allow_html=True
)


# ============================================================
# 4. HELPER FUNCTIONS
# ============================================================

def get_field(record, field, default=None):

    if isinstance(record, dict):
        return record.get(field, default)

    return getattr(record, field, default)


def get_records(username, status):

    result = db_queries.get_registered_cases_count(
        username,
        status
    )

    return list(result) if result else []


def get_case_date(case):

    value = get_field(case, "submitted_on")

    if value is None:
        return None

    try:

        date = pd.to_datetime(
            value,
            errors="coerce",
            utc=True
        )

        if pd.isna(date):
            return None

        return date

    except Exception:
        return None


# ============================================================
# 5. AUTHENTICATION CONFIGURATION
# ============================================================

try:

    with open("login_config.yml", "r") as file:
        config = yaml.load(
            file,
            Loader=SafeLoader
        )

except FileNotFoundError:

    st.error("login_config.yml not found.")
    st.stop()

except Exception as error:

    st.error(f"Unable to load configuration: {error}")
    st.stop()


try:

    authenticator = stauth.Authenticate(
        config["credentials"],
        config["cookie"]["name"],
        config["cookie"]["key"],
        config["cookie"]["expiry_days"]
    )

except Exception as error:

    st.error(f"Authentication error: {error}")
    st.stop()


# ============================================================
# 6. LOGIN PAGE
# ============================================================

if not st.session_state.get("authentication_status"):

    # Login page matching the supplied reference design.
    # streamlit_authenticator still performs the real credential validation.
    import base64
    import os
    import streamlit.components.v1 as components

    def svg_uri(svg: str) -> str:
        return "data:image/svg+xml;base64," + base64.b64encode(
            svg.encode("utf-8")
        ).decode("ascii")

    # ---------- Emblem (uses your real image if you add one) ----------
    # Put the Government of India emblem at one of these paths for the exact look.
    EMBLEM_FILES = [
        "assets/emblem.png", "assets/emblem.jpg",
        "emblem.png", "emblem.jpg", "static/emblem.png",
    ]
    base_dir = os.path.dirname(os.path.abspath(__file__))
    emblem_src = None
    for rel in EMBLEM_FILES:
        path = os.path.join(base_dir, rel)
        if os.path.exists(path):
            mime = "image/jpeg" if path.endswith(".jpg") else "image/png"
            with open(path, "rb") as f:
                emblem_src = (
                    f"data:{mime};base64,"
                    + base64.b64encode(f.read()).decode("ascii")
                )
            break

    if emblem_src is None:
        # Fallback: simple stylised emblem drawn in SVG
        emblem_src = svg_uri("""
        <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 84">
          <g fill="#6b6f7a">
            <ellipse cx="19" cy="22" rx="9" ry="12"/>
            <ellipse cx="45" cy="22" rx="9" ry="12"/>
            <ellipse cx="32" cy="20" rx="10" ry="14"/>
            <circle cx="19" cy="9" r="5"/>
            <circle cx="45" cy="9" r="5"/>
            <circle cx="32" cy="5" r="6"/>
            <rect x="8" y="35" width="48" height="15" rx="2"/>
            <path d="M6 52 Q32 45 58 52 Q52 66 32 68 Q12 66 6 52 Z"/>
          </g>
          <circle cx="32" cy="42.5" r="5.5" fill="none" stroke="#fff" stroke-width="1.2"/>
          <path d="M32 37v11M26.5 42.5h11M28 38.6l8 7.8M36 38.6l-8 7.8"
                stroke="#fff" stroke-width=".7"/>
          <text x="32" y="80" text-anchor="middle" font-size="7"
                fill="#6b6f7a" font-family="Arial">सत्यमेव जयते</text>
        </svg>""")

    # ---------- Magnifier + person + scan frame (left panel) ----------
    ICON_URI = svg_uri("""
    <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200">
      <defs>
        <clipPath id="lens"><circle cx="90" cy="90" r="54"/></clipPath>
        <linearGradient id="lg" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stop-color="#5f92e0" stop-opacity=".55"/>
          <stop offset="1" stop-color="#2a5fb8" stop-opacity=".35"/>
        </linearGradient>
      </defs>
      <g fill="none" stroke="#8fb5ee" stroke-width="3" stroke-linecap="square">
        <path d="M10 46V10h36"/><path d="M154 10h36v36"/>
        <path d="M10 154v36h36"/><path d="M154 190h36v-36"/>
      </g>
      <circle cx="90" cy="90" r="54" fill="url(#lg)"/>
      <g clip-path="url(#lens)" fill="#9cc2f4">
        <circle cx="90" cy="72" r="19"/>
        <path d="M44 150c0-30 20-44 46-44s46 14 46 44z"/>
      </g>
      <circle cx="90" cy="90" r="54" fill="none" stroke="#b4d3f8" stroke-width="8"/>
      <line x1="131" y1="131" x2="172" y2="172" stroke="#b4d3f8"
            stroke-width="15" stroke-linecap="round"/>
    </svg>""")

    # ---------- Curved divider between the two panels ----------
    CURVE_URI = svg_uri("""
    <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 90 600"
         preserveAspectRatio="none">
      <defs>
        <linearGradient id="band" x1="0" y1="0" x2="1" y2="0">
          <stop offset="0" stop-color="#3567c0"/>
          <stop offset=".55" stop-color="#8fb0e6"/>
          <stop offset="1" stop-color="#dfe8f8"/>
        </linearGradient>
      </defs>
      <path d="M72 0C30 160 16 420 38 600H90V0Z" fill="url(#band)"/>
      <path d="M90 0V600H66C48 430 62 170 90 0Z" fill="#f7f9fe"/>
    </svg>""")

    # ---------- Light skyline at the bottom of the right panel ----------
    SKYLINE_URI = svg_uri("""
    <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 90">
      <g fill="#d3def2">
        <rect x="0" y="70" width="600" height="20"/>
        <rect x="14" y="56" width="22" height="16"/>
        <rect x="40" y="48" width="18" height="24"/>
        <path d="M66 72V58A15 15 0 0 1 96 58V72Z"/>
        <rect x="80" y="34" width="2" height="12"/>
        <rect x="108" y="42" width="7" height="30"/>
        <path d="M107 42l4.5-9 4.5 9Z"/>
        <rect x="130" y="52" width="40" height="20"/>
        <rect x="180" y="58" width="30" height="14"/>
        <rect x="236" y="54" width="128" height="18"/>
        <path d="M270 54V48A30 30 0 0 1 330 48V54Z"/>
        <rect x="299" y="12" width="2" height="8"/>
        <path d="M244 54A10 10 0 0 1 264 54Z"/>
        <path d="M336 54A10 10 0 0 1 356 54Z"/>
        <rect x="278" y="54" width="3" height="18" fill="#c3d2ec"/>
        <rect x="290" y="54" width="3" height="18" fill="#c3d2ec"/>
        <rect x="307" y="54" width="3" height="18" fill="#c3d2ec"/>
        <rect x="319" y="54" width="3" height="18" fill="#c3d2ec"/>
        <path fill-rule="evenodd"
              d="M404 72V38H452V72Z M418 72V52A10 10 0 0 1 438 52V72Z"/>
        <rect x="478" y="44" width="10" height="28"/>
        <path d="M477 44l6-10 6 10Z"/>
        <path d="M500 72V60A14 14 0 0 1 528 60V72Z"/>
        <rect x="540" y="50" width="24" height="22"/>
        <rect x="570" y="58" width="22" height="14"/>
      </g>
    </svg>""")

    USER_ICON = svg_uri("""
    <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="#3f5179">
      <circle cx="12" cy="8" r="4.2"/>
      <path d="M4 21c0-4.6 3.6-7.2 8-7.2s8 2.6 8 7.2z"/>
    </svg>""")

    LOCK_ICON = svg_uri("""
    <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">
      <rect x="4.5" y="10.5" width="15" height="10.5" rx="2.2" fill="#3f5179"/>
      <path d="M8 10.5V8a4 4 0 0 1 8 0v2.5" fill="none"
            stroke="#3f5179" stroke-width="2.2"/>
    </svg>""")

    USER_ICON_F = USER_ICON.replace(
        "data:image/svg+xml;base64,", ""
    )
    USER_ICON_F = svg_uri(base64.b64decode(USER_ICON_F).decode().replace("#3f5179", "#2457b3"))
    LOCK_ICON_F = svg_uri(base64.b64decode(LOCK_ICON.replace(
        "data:image/svg+xml;base64,", "")).decode().replace("#3f5179", "#2457b3"))

    def _badge(inner):
        return svg_uri(
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
            'stroke="#2457b3" stroke-width="2" stroke-linecap="round" '
            'stroke-linejoin="round">' + inner + '</svg>'
        )
    BADGE_LOCK = _badge('<rect x="5" y="11" width="14" height="9" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/>')
    BADGE_SHIELD = _badge('<path d="M12 3l7 3v5c0 4.5-3 8-7 10-4-2-7-5.5-7-10V6z"/><path d="M9 12l2 2 4-4"/>')
    BADGE_CLOCK = _badge('<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>')

    W_SEL = (
        ':is(div[data-testid="stVerticalBlockBorderWrapper"]:has(.login-right-marker), '
        'div[data-testid="stLayoutWrapper"]:has(> div[data-testid="stVerticalBlock"] '
        '> div[data-testid="stElementContainer"] .login-right-marker))'
    )

    login_css = """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

    :root { --card-h: clamp(540px, calc(100vh - 80px), 780px); }
    [data-testid="stSidebar"],
    [data-testid="collapsedControl"],
    [data-testid="stHeader"],
    [data-testid="stToolbar"],
    [data-testid="stDecoration"],
    .stAppDeployButton { display: none !important; }
    [data-testid="stAppViewContainer"] {
        background:
            radial-gradient(circle at 12% 18%, #d6e3fa 0, transparent 38%),
            radial-gradient(circle at 88% 85%, #d3e0f7 0, transparent 40%),
            radial-gradient(rgba(36,87,179,.07) 1px, transparent 1px),
            #edf2f9 !important;
        background-size: auto, auto, 22px 22px, auto !important;
    }
    html, body, [data-testid="stAppViewContainer"],
    [data-testid="stMain"], section.main { overflow: hidden !important; }
    .block-container {
        max-width: 1180px !important;
        padding: max(6px, calc((100vh - var(--card-h)) / 2 - 32px)) 24px 0 !important;
    }
    /* invisible helper iframe must not take any space */
    div[data-testid="stElementContainer"]:has(iframe[height="0"]) {
        position: absolute; height: 0; overflow: hidden; opacity: 0;
    }

    /* One joined card: remove the gap between the two columns */
    div[data-testid="stHorizontalBlock"] { gap: 0 !important; }

    /* ---------------- LEFT PANEL ---------------- */
    .lp {
        position: relative;
        height: var(--card-h);
        box-sizing: border-box;
        border-radius: 20px 0 0 20px;
        overflow: hidden;
        display: flex;
        align-items: center;
        font-family: 'Inter', 'Segoe UI', sans-serif;
        background:
            linear-gradient(160deg, rgba(12,44,110,.80) 0%, rgba(9,38,100,.92) 55%, rgba(8,30,84,.97) 100%),
            radial-gradient(circle at 50% 32%, rgba(255,255,255,.55) 0 8px, transparent 9px),
            radial-gradient(ellipse at 50% 108%, rgba(255,255,255,.45) 0 14px, transparent 15px),
            radial-gradient(circle at 50% 32%, rgba(255,255,255,.35) 0 6px, transparent 7px),
            #14418f;
        background-size: 100% 100%, 46px 54px, 46px 54px, 62px 70px, auto;
        background-position: 0 0, 0 0, 0 0, 20px 26px, 0 0;
        box-shadow: 0 10px 30px rgba(20,55,105,.15);
    }
    .lp-curve {
        position: absolute; top: 0; right: -1px; bottom: 0; width: 90px;
        background: url("__CURVE__") no-repeat;
        background-size: 100% 100%;
        z-index: 2;
    }
    .lp-content { position: relative; z-index: 3; padding: 0 80px 0 52px; }
    .lp-icon { width: 190px; height: 190px; display: block; margin: 0 0 26px 14px; }
    .lp-title {
        color: #fff; font-size: 36px; line-height: 1.16;
        font-weight: 800; letter-spacing: -.4px; margin: 0 0 14px;
    }
    .lp-bar { width: 66px; height: 3px; background: #f28c28; border-radius: 2px; margin-bottom: 16px; }
    .lp-tag { color: #d6e5ff; font-size: 17px; font-style: italic; font-weight: 400; }

    /* ---------------- RIGHT PANEL ---------------- */
    __W__ {
        height: var(--card-h);
        box-sizing: border-box;
        padding: 24px clamp(40px, 10%, 120px) 70px !important;
        border: 0 !important;
        border-radius: 0 20px 20px 0 !important;
        background-color: #f7f9fe !important;
        background-image: url("__SKYLINE__") !important;
        background-repeat: no-repeat !important;
        background-position: center bottom !important;
        background-size: 100% auto !important;
        box-shadow: 0 10px 30px rgba(20,55,105,.12);
        overflow: hidden;
        font-family: 'Inter', 'Segoe UI', sans-serif;
    }
    __W__
        div[data-testid="stVerticalBlock"] { gap: .85rem; }

    .login-head { text-align: center; }
    .login-emblem { height: 74px; margin-bottom: 14px; }
    .login-title {
        color: #0f1b3d; font-size: 28px; font-weight: 800;
        line-height: 1.2; margin: 0 0 6px;
    }
    .login-sub { color: #46526d; font-size: 15px; margin: 0 0 8px; }

    /* Form: no card/border/title/labels */
    [data-testid="stForm"] {
        border: 0 !important; padding: 0 !important; background: transparent !important;
    }
    [data-testid="stForm"] h1, [data-testid="stForm"] h2,
    [data-testid="stForm"] h3, [data-testid="stForm"] h4 { display: none !important; }
    [data-testid="stForm"] label,
    [data-testid="stForm"] [data-testid="stWidgetLabel"] {
        position: absolute !important; width: 1px; height: 1px;
        overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap;
    }
    [data-testid="InputInstructions"] { display: none !important; }

    /* Input boxes */
    [data-testid="stForm"] div[data-baseweb="input"] {
        height: 48px; background: #fff !important;
        border: 1px solid #d3dbe9 !important; border-radius: 10px !important;
        box-shadow: 0 1px 2px rgba(20,40,90,.04);
    }
    [data-testid="stForm"] div[data-baseweb="input"]:focus-within {
        border-color: #2457b3 !important;
        box-shadow: 0 0 0 3px rgba(36,87,179,.14) !important;
    }
    [data-testid="stForm"] input {
        height: 46px !important;
        background-color: transparent !important;
        background-repeat: no-repeat !important;
        background-position: 15px center !important;
        background-size: 21px 21px !important;
        padding: 0 12px 0 46px !important;
        color: #17233d !important; font-size: 16px !important;
        font-family: 'Inter', 'Segoe UI', sans-serif !important;
    }
    [data-testid="stForm"] input::placeholder { color: #66748f !important; opacity: 1 !important; }
    [data-testid="stForm"] input[type="text"],
    [data-testid="stForm"] input[aria-label="Username"] {
        background-image: url("__USER__") !important;
    }
    [data-testid="stForm"] input[type="password"],
    [data-testid="stForm"] input[aria-label="Password"] {
        background-image: url("__LOCK__") !important;
    }
    [data-testid="stForm"] div[data-baseweb="input"] > div:last-child,
    [data-testid="stForm"] div[data-baseweb="input"] button {
        background: transparent !important; color: #3f5179 !important;
    }
    [data-testid="stForm"] div[data-baseweb="input"] svg { fill: #3f5179 !important; }

    /* Login button */
    div[data-testid="stFormSubmitButton"] { margin-top: 4px; width: 100% !important; }
    div[data-testid="stFormSubmitButton"] button p {
        font-size: 17px !important; font-weight: 700 !important; color: #fff !important;
    }
    [data-testid="stForm"] div[data-baseweb="base-input"] { background: transparent !important; }
    .login-head, .login-head * { font-family: 'Inter', 'Segoe UI', sans-serif !important; }
    div[data-testid="stFormSubmitButton"] button {
        width: 100% !important; height: 48px !important; min-height: 48px !important;
        background: #2457b3 !important; color: #fff !important;
        border: 0 !important; border-radius: 10px !important;
        font-size: 17px !important; font-weight: 700 !important;
        letter-spacing: .2px;
        transition: filter .18s ease, box-shadow .18s ease, transform .18s ease;
    }
    div[data-testid="stFormSubmitButton"] button:hover {
        filter: brightness(1.08); transform: translateY(-1px);
        box-shadow: 0 6px 14px rgba(36,87,179,.28);
    }

    /* "Forgot Password?" link-style button */
    __W__ [data-testid="stButton"] {
        text-align: center;
    }
    __W__ [data-testid="stButton"] button {
        background: transparent !important; border: 0 !important;
        box-shadow: none !important; padding: 0 !important; min-height: 0 !important;
        color: #2457b3 !important; font-size: 15px !important; font-weight: 500 !important;
    }
    __W__ [data-testid="stButton"] button:hover {
        text-decoration: underline; background: transparent !important;
    }
    __W__ [data-testid="stButton"] button p {
        color: #2457b3 !important; font-size: 15px !important; font-weight: 500 !important;
    }
    div[data-testid="stAlert"] { border-radius: 10px !important; font-size: 13px !important; }


    /* ---------- Interactive typing behaviour ---------- */
    [data-testid="stForm"] div[data-baseweb="base-input"] { background: transparent !important; }
    [data-testid="stForm"] input {
        caret-color: #2457b3 !important;
        transition: background-image .15s ease;
    }
    [data-testid="stForm"] input::placeholder { transition: opacity .15s ease, color .15s ease; }
    /* hint text vanishes as soon as the field is clicked; only the blinking cursor remains */
    [data-testid="stForm"] input:focus::placeholder { color: transparent !important; opacity: 0 !important; }
    [data-testid="stForm"] input[aria-label="Username"]:focus { background-image: url("__USER_F__") !important; }
    [data-testid="stForm"] input[aria-label="Password"]:focus { background-image: url("__LOCK_F__") !important; }
    [data-testid="stForm"] div[data-baseweb="input"]:hover { border-color: #9db6e3 !important; }

    /* Full-width Login button + text size */
    div[data-testid="stFormSubmitButton"] { width: 100% !important; }
    div[data-testid="stFormSubmitButton"] button p,
    div[data-testid="stFormSubmitButton"] button div { font-size: 17px !important; font-weight: 700 !important; color: #fff !important; }
    .login-head, .login-head * { font-family: 'Inter', 'Segoe UI', sans-serif !important; }
    __W__ [data-testid="stButton"] button p { font-size: 15px !important; font-weight: 500 !important; color: #2457b3 !important; }


    /* ---------- Streamlit-version-proof fixes ---------- */
    __W__ > div[data-testid="stVerticalBlock"] {
        border: 0 !important; padding: 0 !important;
        background: transparent !important; height: 100% !important;
        justify-content: center;
    }
    [data-testid="stForm"] [data-testid="stTextInputRootElement"] {
        height: 48px; background: #fff !important;
        border: 1px solid #d3dbe9 !important; border-radius: 10px !important;
        box-shadow: 0 1px 2px rgba(20,40,90,.04);
        transition: border-color .15s ease, box-shadow .15s ease;
    }
    [data-testid="stForm"] [data-testid="stTextInputRootElement"]:hover {
        border-color: #9db6e3 !important;
    }
    [data-testid="stForm"] [data-testid="stTextInputRootElement"]:focus-within {
        border-color: #2457b3 !important;
        box-shadow: 0 0 0 3px rgba(36,87,179,.16) !important;
    }
    [data-testid="stForm"] [data-testid="stTextInputRootElement"] > div,
    [data-testid="stForm"] [data-testid="stTextInputRootElement"] button {
        background: transparent !important;
    }
    div[data-testid="stElementContainer"]:has(> div[data-testid="stFormSubmitButton"]),
    div[data-testid="stFormSubmitButton"] { width: 100% !important; }
    __W__ div[data-testid="stElementContainer"]:has(> div[data-testid="stButton"]) {
        width: 100% !important;
    }
    __W__ div[data-testid="stButton"] {
        display: flex !important; justify-content: center !important; width: 100% !important;
    }

    div[data-testid="stElementContainer"]:has(div[data-testid="stFormSubmitButton"]) { width: 100% !important; }
    div:has(> div[data-testid="stFormSubmitButton"]) { width: 100% !important; }
    div[data-testid="stFormSubmitButton"] > button,
    div[data-testid="stFormSubmitButton"] button { width: 100% !important; }
    div[data-testid="stFormSubmitButton"] button,
    __W__ [data-testid="stButton"] button { font-family: 'Inter', 'Segoe UI', sans-serif !important; }

    .lp-top {
        position: absolute; z-index: 3; top: 30px; left: 52px;
        color: #a9c6f3; font-size: 11.5px; font-weight: 600; letter-spacing: 2px;
        display: flex; align-items: center; gap: 10px;
    }
    .lp-top i { width: 22px; height: 2px; background: #f28c28; display: inline-block; }
    .lp-feats {
        position: absolute; z-index: 3; left: 52px; bottom: 30px; right: 60px;
        display: flex; flex-wrap: wrap; gap: 10px;
    }
    .lp-feats span {
        color: #e4eeff; font-size: 12.5px; font-weight: 500; white-space: nowrap;
        padding: 7px 12px; border-radius: 999px;
        background: rgba(255,255,255,.09); border: 1px solid rgba(255,255,255,.18);
        backdrop-filter: blur(2px);
    }
    .lp-feats span:before { content: ""; display: inline-block; width: 6px; height: 6px;
        border-radius: 50%; background: #6fb1ff; margin-right: 8px; vertical-align: 1px; }

    .login-badges {
        display: flex; justify-content: center; gap: 22px;
        margin-top: 10px; padding-top: 16px; border-top: 1px solid #e1e8f4;
    }
    .lb { display: flex; align-items: center; gap: 9px; text-align: left; }
    .lb img { width: 34px; height: 34px; padding: 7px; box-sizing: border-box;
        background: #e6eefb; border-radius: 50%; }
    .lb b { display: block; color: #1b2a4a; font-size: 12.5px; font-weight: 700; line-height: 1.2; }
    .lb small { color: #66748f; font-size: 11px; }
    .login-foot { text-align: center; color: #7a87a1; font-size: 11.5px; margin-top: 4px; }

    /* Shorter screens: compact everything so no scrolling is needed */
    @media (max-height: 800px) {
        .block-container { padding-top: 6px !important; }
        :root { --card-h: clamp(480px, calc(100vh - 56px), 720px); }
        .lp-icon { width: 140px; height: 140px; margin-bottom: 18px; }
        .lp-title { font-size: 30px; }
        .login-emblem { height: 56px !important; margin-bottom: 8px !important; }
        .login-title { font-size: 25px !important; }
        .login-sub { font-size: 13.5px !important; }
        __W__ div[data-testid="stVerticalBlock"] { gap: .6rem !important; }
        [data-testid="stForm"] [data-testid="stTextInputRootElement"] { height: 44px !important; }
        [data-testid="stForm"] input { height: 42px !important; }
        div[data-testid="stFormSubmitButton"] button { height: 44px !important; min-height: 44px !important; }
        .login-foot { display: none; }
    }
    @media (max-height: 660px) {
        .login-badges, .lp-feats { display: none; }
        .lp-icon { width: 110px; height: 110px; }
        __W__ { padding-bottom: 50px !important; }
    }
    @media (max-height: 560px) {
        html, body, [data-testid="stAppViewContainer"],
        [data-testid="stMain"], section.main { overflow: auto !important; }
    }

    /* Small screens: stack panels */
    @media (max-width: 720px) {
        .block-container { padding: 1rem .6rem !important; }
        .lp { height: auto; padding: 30px 0; border-radius: 20px 20px 0 0; }
        .lp-curve { display: none; }
        .lp-content { padding: 0 28px; }
        .lp-icon { width: 120px; height: 120px; margin-left: 0; }
        .lp-title { font-size: 25px; }
        __W__ {
            height: auto; min-height: 520px; padding: 26px 22px 90px !important;
            border-radius: 0 0 20px 20px !important;
        }
    }
    </style>
    """
    PANEL = (
        ':is(__W__, '
        'div[data-testid="stLayoutWrapper"]:has(> div[data-testid="stVerticalBlock"] '
        '> div[data-testid="stElementContainer"] .login-right-marker))'
    )
    login_css = (
        login_css
        .replace("__W__", PANEL)
        .replace("__CURVE__", CURVE_URI)
        .replace("__SKYLINE__", SKYLINE_URI)
        .replace("__USER__", USER_ICON)
        .replace("__LOCK__", LOCK_ICON)
        .replace("__USER_F__", USER_ICON_F)
        .replace("__LOCK_F__", LOCK_ICON_F)
        .replace("__W__", W_SEL)
    )
    st.markdown(login_css, unsafe_allow_html=True)

    left_col, right_col = st.columns([0.95, 1.05], gap="small")

    # ---------------- LEFT: branding ----------------
    with left_col:
        st.markdown(
            '<section class="lp">'
            '<div class="lp-curve"></div>'
            '<div class="lp-top"><i></i>NATIONAL PUBLIC SAFETY PORTAL</div>'
            '<div class="lp-content">'
            f'<img class="lp-icon" src="{ICON_URI}" alt="">'
            '<div class="lp-title">Missing Person<br>Identification System</div>'
            '<div class="lp-bar"></div>'
            '<div class="lp-tag">Together for a Safer Society</div>'
            '</div>'
            '<div class="lp-feats"><span>Face Recognition</span>'
            '<span>Case Tracking</span><span>Instant Alerts</span></div>'
            '</section>',
            unsafe_allow_html=True
        )

    # ---------------- RIGHT: login form ----------------
    with right_col:
        with st.container(border=True):
            st.markdown(
                '<span class="login-right-marker"></span>'
                '<div class="login-head">'
                f'<img class="login-emblem" src="{emblem_src}" alt="Emblem">'
                '<div class="login-title">Admin / Officer Login</div>'
                '<div class="login-sub">Secure Access for Authorized Personnel</div>'
                '</div>',
                unsafe_allow_html=True
            )

            # Real authentication, password visibility toggle and sessions.
            authenticator.login(location="main")

            if st.button("Forgot Password?", key="forgot_password_btn"):
                st.session_state["show_forgot_help"] = True

            if st.session_state.get("show_forgot_help"):
                st.info(
                    "Please contact your system administrator "
                    "to reset your password."
                )

            st.markdown(
                '<div class="login-badges">'
                f'<div class="lb"><img src="{BADGE_LOCK}" alt=""><div><b>Encrypted</b><small>Secure session</small></div></div>'
                f'<div class="lb"><img src="{BADGE_SHIELD}" alt=""><div><b>Role-based</b><small>Authorized access</small></div></div>'
                f'<div class="lb"><img src="{BADGE_CLOCK}" alt=""><div><b>Audited</b><small>Activity logged</small></div></div>'
                '</div>'
                '<div class="login-foot">© 2026 Missing Person Identification System · Authorized use only</div>',
                unsafe_allow_html=True
            )

    # Show "Username" / "Password" as in-field placeholders
    # (the authenticator renders them as labels, which are hidden by the CSS).
    components.html(
        """
        <script>
        const doc = window.parent.document;
        function setPlaceholders() {
            doc.querySelectorAll('input[aria-label="Username"]')
               .forEach(i => i.placeholder = 'Username');
            doc.querySelectorAll('input[aria-label="Password"]')
               .forEach(i => i.placeholder = 'Password');
        }
        setPlaceholders();
        new MutationObserver(setPlaceholders)
            .observe(doc.body, {childList: true, subtree: true});
        </script>
        """,
        height=0
    )


# ============================================================
# 7. MAIN DASHBOARD
# ============================================================

if st.session_state.get("authentication_status"):

    username = st.session_state["username"]

    st.session_state["login_status"] = True
    st.session_state["user"] = username

    user_info = config["credentials"]["usernames"][username]

    role = str(user_info.get("role", "Officer"))
    officer_name = str(user_info.get("name", "Officer"))
    area = str(user_info.get("area", ""))
    city = str(user_info.get("city", ""))

    st.session_state["role"] = role

    # --------------------------------------------------------
    # SIDEBAR
    # --------------------------------------------------------

    with st.sidebar:

        st.markdown("## 🔎 Missing Person Management System")

        st.divider()

        st.markdown("### Navigation")

        st.page_link(
            "Home.py",
            label="Home",
            icon="🏠"
        )

        st.page_link(
            "pages/1_Register New Case.py",
            label="Register New Case",
            icon="📝"
        )

        st.page_link(
            "pages/2_All Cases.py",
            label="All Cases",
            icon="📋"
        )

        st.page_link(
            "pages/3_Match Cases.py",
            label="Match Cases",
            icon="🔍"
        )

        st.page_link(
            "pages/5_Map.py",
            label="Map",
            icon="🗺️"
        )

        st.page_link(
            "pages/4_Help.py",
            label="Help",
            icon="❓"
        )

        st.divider()

        st.markdown("### Appearance")

        st.toggle(
            "Dark Mode",
            key="dark_mode"
        )

        st.caption(
            "Switch between light and dark appearance."
        )

        st.divider()

        authenticator.logout(
            "Logout",
            "sidebar"
        )

    # --------------------------------------------------------
    # FETCH DATABASE RECORDS
    # --------------------------------------------------------

    try:

        found_cases = get_records(username, "F")

        not_found_cases = get_records(username, "NF")

    except Exception as error:

        st.error(f"Unable to retrieve cases: {error}")
        st.stop()

    total_cases = (
        len(found_cases) + len(not_found_cases)
    )

    # --------------------------------------------------------
    # PREPARE ACTIVITY DATA
    # --------------------------------------------------------

    activity_records = []

    for case in found_cases:

        activity_records.append({

            "id": str(get_field(case, "id", "N/A")),

            "name": str(
                get_field(case, "name", "Unknown")
            ),

            "status": "Found",

            "date": get_case_date(case)

        })

    for case in not_found_cases:

        activity_records.append({

            "id": str(get_field(case, "id", "N/A")),

            "name": str(
                get_field(case, "name", "Unknown")
            ),

            "status": "Not Found",

            "date": get_case_date(case)

        })

    valid_activities = [

        item for item in activity_records

        if item["date"] is not None

    ]

    # --------------------------------------------------------
    # WELCOME HEADER
    # --------------------------------------------------------

    header_col, profile_col = st.columns([4, 1])

    with header_col:

        st.title(f"Welcome, {officer_name}")

        st.markdown(
            '<p class="welcome-subtitle">'
            'Track and manage missing person cases efficiently.'
            '</p>',
            unsafe_allow_html=True
        )

        location_text = ", ".join(
            value for value in [area, city] if value
        )

        if location_text:
            st.caption(f"📍 {location_text}")

    with profile_col:

        st.write("")

        st.info(f"👤 {role}")

    st.divider()

    # ========================================================
    # 8. DASHBOARD OVERVIEW - FIXED METRIC CARDS
    # ========================================================

    st.markdown("## Dashboard Overview")

    current_month = pd.Timestamp.now(
        tz="UTC"
    ).strftime("%Y-%m")

    this_month_count = sum(
        1
        for item in valid_activities
        if item["date"].strftime("%Y-%m") == current_month
    )

    c1, c2, c3, c4 = st.columns(4, gap="medium")

    with c1:

        st.metric(
            label="👥 Total Cases",
            value=total_cases
        )

    with c2:

        st.metric(
            label="🟢 Found Cases",
            value=len(found_cases)
        )

    with c3:

        st.metric(
            label="🔴 Not Found",
            value=len(not_found_cases)
        )

    with c4:

        st.metric(
            label="📅 This Month",
            value=this_month_count
        )

    st.write("")
    st.divider()

    # ========================================================
    # 9. CASES TREND + RECENT ACTIVITIES
    # ========================================================

    left_col, right_col = st.columns(
        [1.5, 1],
        gap="large"
    )

    # --------------------------------------------------------
    # CASES TREND
    # --------------------------------------------------------

    with left_col:

        st.markdown(
            '<div class="section-heading">📈 Cases Trend</div>',
            unsafe_allow_html=True
        )

        if valid_activities:

            try:

                import plotly.graph_objects as go

                today = pd.Timestamp.now(tz="UTC")

                months = pd.date_range(
                    end=today.normalize().replace(day=1),
                    periods=6,
                    freq="MS",
                    tz="UTC"
                )

                month_labels = [
                    month.strftime("%b")
                    for month in months
                ]

                found_values = []
                not_found_values = []

                for month in months:

                    month_key = month.strftime("%Y-%m")

                    found_total = 0
                    not_found_total = 0

                    for item in valid_activities:

                        if item["date"].strftime("%Y-%m") == month_key:

                            if item["status"] == "Found":
                                found_total += 1

                            else:
                                not_found_total += 1

                    found_values.append(found_total)
                    not_found_values.append(not_found_total)

                fig = go.Figure()

                fig.add_trace(
                    go.Scatter(
                        x=month_labels,
                        y=found_values,
                        name="Found",
                        mode="lines+markers",
                        line=dict(
                            color="#22b875",
                            width=3
                        ),
                        marker=dict(size=8)
                    )
                )

                fig.add_trace(
                    go.Scatter(
                        x=month_labels,
                        y=not_found_values,
                        name="Not Found",
                        mode="lines+markers",
                        line=dict(
                            color="#ef6262",
                            width=3
                        ),
                        marker=dict(size=8)
                    )
                )

                fig.update_layout(
                    height=320,
                    autosize=True,
                    margin=dict(
                        l=15,
                        r=15,
                        t=20,
                        b=35
                    ),
                    paper_bgcolor=CHART_BG,
                    plot_bgcolor=CHART_BG,
                    font=dict(
                        color=TEXT,
                        size=12
                    ),
                    legend=dict(
                        orientation="h",
                        y=-0.2
                    ),
                    xaxis=dict(
                        title=None,
                        showgrid=False,
                        color=MUTED
                    ),
                    yaxis=dict(
                        title=None,
                        rangemode="tozero",
                        dtick=1,
                        gridcolor=GRID,
                        color=MUTED
                    ),
                    hovermode="x unified"
                )

                st.plotly_chart(
                    fig,
                    use_container_width=True,
                    theme=None
                )

                st.caption(
                    "Monthly registration trend: Found vs Not Found"
                )

            except ImportError:

                st.warning(
                    "Install Plotly using: pip install plotly"
                )

            except Exception as error:

                st.error(
                    f"Unable to generate trend: {error}"
                )

        else:

            st.info(
                "No valid registration dates available for the trend."
            )

    # --------------------------------------------------------
    # RECENT ACTIVITIES
    # --------------------------------------------------------

    with right_col:

        st.markdown(
            '<div class="section-heading">🕒 Recent Activities</div>',
            unsafe_allow_html=True
        )

        if valid_activities:

            recent = sorted(
                valid_activities,
                key=lambda item: item["date"],
                reverse=True
            )[:5]

            for item in recent:

                with st.container(border=True):

                    st.markdown(
                        f"**📋 {item['name']}**"
                    )

                    st.caption(
                        f"Case ID: {item['id']}"
                    )

                    if item["status"] == "Found":

                        st.success("● Found")

                    else:

                        st.error("● Not Found")

                    st.caption(
                        "🕒 " + item["date"].strftime(
                            "%d %b %Y, %I:%M %p"
                        )
                    )

        else:

            st.info(
                "No recent registered cases with valid dates."
            )

    st.divider()

    # ========================================================
    # 10. RECENT REGISTERED CASES
    # ========================================================

    st.markdown("## 📋 Recent Registered Cases")

    if valid_activities:

        recent_table = sorted(
            valid_activities,
            key=lambda item: item["date"],
            reverse=True
        )[:10]

        table_data = []

        for item in recent_table:

            table_data.append({

                "Case ID": item["id"],

                "Name": item["name"],

                "Status": item["status"],

                "Registration Date": item["date"].strftime(
                    "%d-%m-%Y %I:%M %p"
                )

            })

        st.dataframe(
            pd.DataFrame(table_data),
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info("No registered cases available.")

    # ========================================================
    # 11. MAP SECTION
    # ========================================================

    with st.expander("🗺️ View Cases by City"):

        try:

            import folium
            from streamlit_folium import st_folium

            CITY_COORDS = {

                "Delhi": (28.6139, 77.2090),
                "New Delhi": (28.6139, 77.2090),
                "Mumbai": (19.0760, 72.8777),
                "Bengaluru": (12.9716, 77.5946),
                "Bangalore": (12.9716, 77.5946),
                "Hyderabad": (17.3850, 78.4867),
                "Chennai": (13.0827, 80.2707),
                "Kolkata": (22.5726, 88.3639),
                "Pune": (18.5204, 73.8567),
                "Ahmedabad": (23.0225, 72.5714),
                "Jaipur": (26.9124, 75.7872),
                "Lucknow": (26.8467, 80.9462),
                "Noida": (28.5355, 77.3910),
                "Gurgaon": (28.4595, 77.0266),
                "Gurugram": (28.4595, 77.0266),
                "Patna": (25.5941, 85.1376),
                "Agra": (27.1767, 78.0081),
                "Surat": (21.1702, 72.8311),
                "Vadodara": (22.3072, 73.1812),
                "Amritsar": (31.6340, 74.8723),
                "Dehradun": (30.3165, 78.0322),
                "Bhopal": (23.2599, 77.4126),
                "Indore": (22.7196, 75.8577),
                "Ranchi": (23.3441, 85.3096),
                "Guwahati": (26.1445, 91.7362),
                "Visakhapatnam": (17.6868, 83.2185)

            }

            city_counts = db_queries.get_case_counts_by_city()

            if city_counts:

                # India state outlines (optional file). They form the map
                # itself, so no basemap tiles or API key are needed.
                import json
                from pathlib import Path

                outline = None
                outline_path = (
                    Path(__file__).resolve().parent
                    / "assets"
                    / "india_states.geojson"
                )
                if outline_path.is_file():
                    with open(outline_path, "r", encoding="utf-8") as f:
                        outline = json.load(f)

                show_streets = st.toggle(
                    "Show street map background",
                    value=False,
                    key="home_show_streets",
                    help="Adds OpenStreetMap behind the India outline."
                ) if outline else True

                INDIA_BOUNDS = [[6.5, 68.0], [35.8, 97.5]]

                map_object = folium.Map(
                    location=[22.5, 80.0],
                    zoom_start=5,
                    min_zoom=4,
                    max_zoom=10,
                    tiles="OpenStreetMap" if show_streets else None,
                    min_lat=INDIA_BOUNDS[0][0] - 6,
                    max_lat=INDIA_BOUNDS[1][0] + 6,
                    min_lon=INDIA_BOUNDS[0][1] - 10,
                    max_lon=INDIA_BOUNDS[1][1] + 10,
                    max_bounds=True
                )

                # Background colour matching the app theme
                map_object.get_root().header.add_child(
                    folium.Element(
                        f"<style>.leaflet-container {{ background: {BG} !important; }}</style>"
                    )
                )

                if outline:
                    folium.GeoJson(
                        outline,
                        name="India",
                        style_function=lambda _f: {
                            "color": "#4aa3ff" if DARK else "#1559a6",
                            "weight": 1.4,
                            "fillColor": (
                                ("#1f3a5f" if DARK else "#cfe0f5")
                                if not show_streets
                                else "#2468b7"
                            ),
                            "fillOpacity": 0.9 if not show_streets else 0.10
                        }
                    ).add_to(map_object)

                map_object.fit_bounds(INDIA_BOUNDS)

                for city_name, data in city_counts.items():

                    coords = CITY_COORDS.get(city_name)

                    if coords is None:

                        for key, value in CITY_COORDS.items():

                            if key.lower() == str(city_name).lower():
                                coords = value
                                break

                    if coords is None:
                        continue

                    found = data["found"]
                    not_found = data["not_found"]

                    total = found + not_found

                    color = (
                        "#e74c3c"
                        if not_found > 0
                        else "#27ae60"
                    )

                    folium.CircleMarker(
                        location=coords,
                        radius=max(7, min(30, total * 4)),
                        color=color,
                        fill=True,
                        fill_color=color,
                        fill_opacity=0.65,
                        tooltip=(
                            f"{city_name} | Total: {total} | "
                            f"Found: {found} | "
                            f"Not Found: {not_found}"
                        )
                    ).add_to(map_object)

                st_folium(
                    map_object,
                    width=None,
                    height=430,
                    returned_objects=[]
                )

            else:

                st.info("No city-wise cases available.")

        except ImportError:

            st.warning(
                "Install map packages using: "
                "pip install folium streamlit-folium"
            )

        except Exception as error:

            st.error(f"Map error: {error}")


# ============================================================
# 12. AUTHENTICATION ERROR HANDLING
# ============================================================

elif st.session_state.get("authentication_status") is False:

    st.error(
        "Username or password is incorrect. Please try again."
    )

elif st.session_state.get("authentication_status") is None:

    st.session_state["login_status"] = False