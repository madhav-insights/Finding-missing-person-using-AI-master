"""
Public portal entry file.

Run with:   streamlit run mobile_app.py

This file draws the shared look (theme, sidebar, page header) and then runs
the selected page from the public_pages/ folder. Using st.navigation means the
officers' pages/ folder is NOT exposed in this public app.
"""

from html import escape

import streamlit as st


# ============================================================
# 1. PAGE CONFIGURATION (must be the first Streamlit call)
# ============================================================

st.set_page_config(
    page_title="Missing Person Portal",
    page_icon="🔎",
    layout="wide",
    initial_sidebar_state="expanded",
)

if "dark_mode" not in st.session_state:
    st.session_state["dark_mode"] = True


# ============================================================
# 2. THEME (same palette as Home.py)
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
    DROP_BG = "#16243a"
    OK_TEXT = "#27c985"
    BAD_TEXT = "#ef6262"
    WARN_TEXT = "#e0a526"
else:
    BG = "#f3f7fd"
    SIDEBAR = "#ffffff"
    CARD = "#ffffff"
    TEXT = "#14243d"
    MUTED = "#64748b"
    BORDER = "#d7e2f1"
    ACCENT = "#1559a6"
    INPUT = "#ffffff"
    DROP_BG = "#f7faff"
    OK_TEXT = "#127a4d"
    BAD_TEXT = "#c0392b"
    WARN_TEXT = "#9a6b00"


# ============================================================
# 3. CUSTOM CSS (shared by all public pages)
# ============================================================

st.markdown(
    f"""
    <style>

    #MainMenu {{ visibility: hidden; }}
    footer {{ visibility: hidden; }}

    [data-testid="stAppViewContainer"] {{ background: {BG}; color: {TEXT}; }}
    [data-testid="stHeader"] {{ background: transparent; }}

    [data-testid="stSidebar"] {{
        background: {SIDEBAR};
        border-right: 1px solid {BORDER};
    }}

    [data-testid="stSidebarNav"] {{ display: none !important; }}
    [data-testid="stSidebar"] * {{ color: {TEXT}; }}

    .block-container {{
        max-width: 1500px;
        padding-top: 2rem;
        padding-bottom: 2rem;
    }}

    h1, h2, h3, h4, p, label {{ color: {TEXT}; }}

    /* ---------- Header ---------- */

    .page-title {{
        font-size: 34px; font-weight: 800; color: {TEXT};
        line-height: 1.2; margin: 0 0 4px 0;
    }}
    .page-subtitle {{ color: {MUTED}; font-size: 15px; margin-bottom: 22px; }}
    .role-pill {{
        float: right; background: {CARD}; border: 1px solid {BORDER};
        border-radius: 999px; padding: 6px 16px;
        font-size: 14px; font-weight: 600; color: {TEXT};
    }}

    /* ---------- Cards ---------- */

    [data-testid="stVerticalBlockBorderWrapper"] {{
        background: {CARD}; border: 1px solid {BORDER};
        border-radius: 14px; box-shadow: 0 3px 10px rgba(0,0,0,0.08);
    }}
    .card-title {{ font-size: 17px; font-weight: 700; color: {TEXT}; margin-bottom: 6px; }}
    .muted {{ color: {MUTED}; font-size: 14px; }}

    [data-testid="stForm"] {{
        border: none !important; padding: 0 !important; background: transparent !important;
    }}

    /* ---------- Stat tiles ---------- */

    .stat-tile {{
        background: {CARD}; border: 1px solid {BORDER}; border-radius: 14px;
        padding: 16px 20px; box-shadow: 0 3px 10px rgba(0,0,0,0.08);
    }}
    .stat-label {{ color: {MUTED}; font-size: 14px; font-weight: 600; }}
    .stat-value {{ color: {TEXT}; font-size: 30px; font-weight: 750; }}

    /* ---------- Status badges + info rows ---------- */

    .badge {{
        display: inline-block; border-radius: 999px; padding: 3px 12px;
        font-size: 12px; font-weight: 700; margin-left: 10px; vertical-align: middle;
    }}
    .badge-found {{ background: rgba(34,184,117,0.16); color: {OK_TEXT}; }}
    .badge-pending {{ background: rgba(240,176,48,0.16); color: {WARN_TEXT}; }}

    .case-name {{ font-size: 19px; font-weight: 750; color: {TEXT}; line-height: 1.3; margin-bottom: 6px; }}
    .info-row {{
        display: flex; gap: 8px; padding: 4px 0; font-size: 14px;
        color: {TEXT}; border-bottom: 1px solid {BORDER};
    }}
    .info-row:last-child {{ border-bottom: none; }}
    .info-label {{ color: {MUTED}; min-width: 96px; font-weight: 600; }}

    .data-table {{ width: 100%; border-collapse: collapse; font-size: 14px; }}
    .data-table th {{
        text-align: left; color: {MUTED}; font-weight: 600;
        padding: 8px 10px; border-bottom: 1px solid {BORDER};
    }}
    .data-table td {{ padding: 8px 10px; border-bottom: 1px solid {BORDER}; color: {TEXT}; }}
    .data-table .badge {{ margin-left: 0; }}

    /* ---------- Notices ---------- */

    .notice {{ border-radius: 8px; padding: 10px 14px; font-size: 14px; font-weight: 600; margin-top: 10px; }}
    .notice-ok {{ background: rgba(34,184,117,0.16); color: {OK_TEXT}; }}
    .notice-warn {{ background: rgba(240,176,48,0.16); color: {WARN_TEXT}; }}
    .notice-bad {{ background: rgba(239,98,98,0.16); color: {BAD_TEXT}; }}

    .step {{ display: flex; gap: 10px; align-items: flex-start; margin-bottom: 8px; font-size: 14px; }}
    .step-num {{
        width: 22px; height: 22px; border-radius: 50%; background: {ACCENT}; color: #fff;
        text-align: center; font-weight: 700; font-size: 12px; line-height: 22px; flex-shrink: 0;
    }}

    /* ---------- Upload zone ---------- */

    [data-testid="stFileUploader"] section {{
        background: {DROP_BG}; border: 2px dashed {BORDER};
        border-radius: 12px; padding: 24px 16px;
    }}
    [data-testid="stFileUploader"] section:hover {{ border-color: {ACCENT}; }}
    [data-testid="stFileUploader"] small {{ color: {MUTED}; }}
    [data-testid="stFileUploader"] button {{
        background: {ACCENT}; color: #fff !important; border: none;
        border-radius: 8px; font-weight: 600;
    }}

    /* ---------- Inputs ---------- */

    [data-testid="stTextInput"] input,
    [data-testid="stNumberInput"] input,
    [data-testid="stDateInput"] input,
    [data-testid="stTextArea"] textarea,
    [data-baseweb="select"] > div {{
        background: {INPUT}; color: {TEXT};
        border-color: {BORDER}; border-radius: 8px;
    }}
    [data-testid="stTextInput"] input:focus,
    [data-testid="stTextArea"] textarea:focus {{
        border-color: {ACCENT}; box-shadow: 0 0 0 1px {ACCENT};
    }}
    [data-testid="stWidgetLabel"] p {{ font-weight: 600; font-size: 14px; }}

    [data-testid="stExpander"] {{
        background: {INPUT}; border: 1px solid {BORDER}; border-radius: 10px;
    }}

    /* ---------- Buttons and links ---------- */

    [data-testid="stButton"] button,
    [data-testid="stFormSubmitButton"] button,
    [data-testid="stDownloadButton"] button,
    [data-testid="stLinkButton"] a {{
        background: {ACCENT}; color: #fff !important; border: none;
        border-radius: 8px; font-weight: 600; padding: 0.55rem 1rem;
    }}
    [data-testid="stButton"] button:hover,
    [data-testid="stFormSubmitButton"] button:hover,
    [data-testid="stLinkButton"] a:hover {{ filter: brightness(1.12); }}
    [data-testid="stButton"] button:disabled {{ opacity: 0.45; }}

    /* Page links in the main area look like buttons */
    [data-testid="stMain"] [data-testid="stPageLink-NavLink"] {{
        background: {ACCENT}; border-radius: 8px; justify-content: center;
        padding: 0.55rem 1rem;
    }}
    [data-testid="stMain"] [data-testid="stPageLink-NavLink"] p {{
        color: #fff !important; font-weight: 600;
    }}
    [data-testid="stMain"] [data-testid="stPageLink-NavLink"]:hover {{ filter: brightness(1.12); }}

    hr {{ border-color: {BORDER}; }}

    </style>
    """,
    unsafe_allow_html=True,
)


# ============================================================
# 4. PAGES (files live in the public_pages/ folder)
# ============================================================

pages = [
    st.Page("public_pages/home.py", title="Home", icon="🏠", default=True),
    st.Page("public_pages/all_cases.py", title="All Cases", icon="📋"),
    st.Page("public_pages/report_sighting.py", title="Report Sighting", icon="📝"),
    st.Page("public_pages/help.py", title="Help", icon="❓"),
]

try:
    nav = st.navigation(pages, position="hidden")
except TypeError:  # older Streamlit: default nav is hidden by the CSS above
    nav = st.navigation(pages)


# ============================================================
# 5. SIDEBAR
# ============================================================

with st.sidebar:

    st.markdown("## 🔎 Missing Person Management System")

    st.divider()

    st.markdown("### Navigation")

    st.page_link("public_pages/home.py", label="Home", icon="🏠")
    st.page_link("public_pages/all_cases.py", label="All Cases", icon="📋")
    st.page_link("public_pages/report_sighting.py", label="Report Sighting", icon="📝")
    st.page_link("public_pages/help.py", label="Help", icon="❓")

    st.divider()

    st.markdown("### Appearance")

    st.toggle("Dark Mode", key="dark_mode")

    st.caption("Switch between light and dark appearance.")


# ============================================================
# 6. PAGE HEADER + RUN THE SELECTED PAGE
# ============================================================

HEADERS = {
    "Home": (
        "Welcome to the Missing Person Portal",
        "Browse registered cases or report a sighting. Every report is reviewed by an officer.",
    ),
    "All Cases": (
        "View Registered Cases",
        "Cases registered by officers. Pending cases are still being searched for.",
    ),
    "Report Sighting": (
        "Report a Sighting",
        "Upload a photo or video of the person you saw and tell us where.",
    ),
    "Help": (
        "Help",
        "How to use the portal and what to do in an emergency",
    ),
}

title, subtitle = HEADERS.get(nav.title, (nav.title, ""))

st.markdown(
    '<span class="role-pill">🌐 Public Portal</span>'
    f'<div class="page-title">{escape(title)}</div>'
    f'<div class="page-subtitle">{escape(subtitle)}</div>',
    unsafe_allow_html=True,
)

nav.run()