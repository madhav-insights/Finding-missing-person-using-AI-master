import streamlit as st
from html import escape

import streamlit_authenticator as stauth
import yaml
from yaml import SafeLoader


# ============================================================
# PAGE SETUP: configuration, theme, CSS, login check, sidebar
# ============================================================

PAGE_TITLE = "Help"
PAGE_ICON = "❓"
PAGE_SUBTITLE = "How to use the Missing Person Management System"

st.set_page_config(
    page_title=PAGE_TITLE,
    page_icon=PAGE_ICON,
    layout="wide",
    initial_sidebar_state="expanded",
)

if "dark_mode" not in st.session_state:
    st.session_state["dark_mode"] = True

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
    OK_TEXT = "#27c985"
    BAD_TEXT = "#ef6262"
else:
    BG = "#f3f7fd"
    SIDEBAR = "#ffffff"
    CARD = "#ffffff"
    TEXT = "#14243d"
    MUTED = "#64748b"
    BORDER = "#d7e2f1"
    ACCENT = "#1559a6"
    INPUT = "#ffffff"
    OK_TEXT = "#127a4d"
    BAD_TEXT = "#c0392b"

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

    [data-testid="stVerticalBlockBorderWrapper"] {{
        background: {CARD}; border: 1px solid {BORDER};
        border-radius: 14px; box-shadow: 0 3px 10px rgba(0,0,0,0.08);
    }}

    .card-title {{ font-size: 17px; font-weight: 700; color: {TEXT}; margin-bottom: 6px; }}
    .muted {{ color: {MUTED}; font-size: 14px; }}

    .badge {{
        display: inline-block; border-radius: 999px; padding: 3px 12px;
        font-size: 12px; font-weight: 700; margin-left: 10px; vertical-align: middle;
    }}
    .badge-found {{ background: rgba(34,184,117,0.16); color: {OK_TEXT}; }}
    .badge-nf {{ background: rgba(239,98,98,0.16); color: {BAD_TEXT}; }}

    .info-row {{
        display: flex; gap: 8px; padding: 5px 0; font-size: 14px;
        color: {TEXT}; border-bottom: 1px solid {BORDER};
    }}
    .info-row:last-child {{ border-bottom: none; }}
    .info-label {{ color: {MUTED}; min-width: 110px; font-weight: 600; }}

    .stat-tile {{
        background: {CARD}; border: 1px solid {BORDER}; border-radius: 14px;
        padding: 16px 20px; box-shadow: 0 3px 10px rgba(0,0,0,0.08);
    }}
    .stat-label {{ color: {MUTED}; font-size: 14px; font-weight: 600; }}
    .stat-value {{ color: {TEXT}; font-size: 30px; font-weight: 750; }}

    .notice {{ border-radius: 8px; padding: 10px 14px; font-size: 14px; font-weight: 600; margin: 8px 0; }}
    .notice-warn {{ background: rgba(240,176,48,0.16); color: #e0a526; }}

    [data-testid="stTextInput"] input,
    [data-testid="stNumberInput"] input,
    [data-testid="stDateInput"] input,
    [data-testid="stTextArea"] textarea,
    [data-baseweb="select"] > div {{
        background: {INPUT}; color: {TEXT};
        border-color: {BORDER}; border-radius: 8px;
    }}

    [data-testid="stWidgetLabel"] p {{ font-weight: 600; font-size: 14px; }}

    [data-testid="stExpander"] {{
        background: {INPUT}; border: 1px solid {BORDER}; border-radius: 10px;
    }}

    [data-testid="stButton"] button,
    [data-testid="stFormSubmitButton"] button,
    [data-testid="stDownloadButton"] button {{
        background: {ACCENT}; color: #fff !important; border: none;
        border-radius: 8px; font-weight: 600; padding: 0.6rem 1rem;
    }}

    [data-testid="stButton"] button:hover,
    [data-testid="stFormSubmitButton"] button:hover,
    [data-testid="stDownloadButton"] button:hover {{ filter: brightness(1.12); }}

    [data-testid="stButton"] button:disabled {{ opacity: 0.45; }}

    hr {{ border-color: {BORDER}; }}

    </style>
    """,
    unsafe_allow_html=True,
)


# ---------- Small display helpers ----------

def stat_tile(label, value) -> str:
    return (
        f'<div class="stat-tile"><div class="stat-label">{escape(str(label))}</div>'
        f'<div class="stat-value">{escape(str(value))}</div></div>'
    )


def status_badge(value) -> str:
    if value == "F" or str(value).lower() == "found":
        return '<span class="badge badge-found">● Found</span>'
    return '<span class="badge badge-nf">● Not Found</span>'


def info_rows(pairs) -> str:
    return "".join(
        f'<div class="info-row"><span class="info-label">{escape(str(k))}</span>'
        f"<span>{escape(str(v if v not in (None, '') else '—'))}</span></div>"
        for k, v in pairs
    )


# ---------- Access check (login happens on Home.py) ----------

if not st.session_state.get("login_status"):
    st.warning("You don't have access to this page. Please log in first.")
    st.page_link("Home.py", label="Go to Login", icon="🏠")
    st.stop()

user = st.session_state.get("user")
role = str(st.session_state.get("role", "Officer"))
is_admin = role.lower() == "admin"


# ---------- Sidebar (same as Home.py) ----------

authenticator = None
try:
    with open("login_config.yml", "r") as _file:
        _config = yaml.load(_file, Loader=SafeLoader)

    authenticator = stauth.Authenticate(
        _config["credentials"],
        _config["cookie"]["name"],
        _config["cookie"]["key"],
        _config["cookie"]["expiry_days"],
    )
except Exception:
    authenticator = None

with st.sidebar:

    st.markdown("## 🔎 Missing Person Management System")

    st.divider()

    st.markdown("### Navigation")

    st.page_link("Home.py", label="Home", icon="🏠")
    st.page_link("pages/1_Register New Case.py", label="Register New Case", icon="📝")
    st.page_link("pages/2_All Cases.py", label="All Cases", icon="📋")
    st.page_link("pages/3_Match Cases.py", label="Match Cases", icon="🔍")
    st.page_link("pages/5_Map.py", label="Map", icon="🗺️")
    st.page_link("pages/4_Help.py", label="Help", icon="❓")

    st.divider()

    st.markdown("### Appearance")

    st.toggle("Dark Mode", key="dark_mode")

    st.caption("Switch between light and dark appearance.")

    st.divider()

    if authenticator is not None:
        authenticator.logout("Logout", "sidebar")
    elif st.button("Logout", key="logout_fallback", use_container_width=True):
        st.session_state["login_status"] = False
        st.session_state["authentication_status"] = None
        st.switch_page("Home.py")


# ---------- Page header ----------

st.markdown(
    f'<span class="role-pill">👤 {escape(role)}</span>'
    f'<div class="page-title">{escape(PAGE_TITLE)}</div>'
    f'<div class="page-subtitle">{escape(PAGE_SUBTITLE)}</div>',
    unsafe_allow_html=True,
)


# ============================================================
# PAGE CONTENT
# ============================================================

left, right = st.columns(2, gap="large")

with left:

    with st.container(border=True):
        st.markdown('<div class="card-title">📝 Registering a New Case</div>', unsafe_allow_html=True)
        st.markdown(
            """
1. Open **Register New Case** and upload a clear, front-facing photo (JPG, JPEG or PNG).
2. The system detects the face. If several faces are found, pick the right person.
3. Once the photo is accepted, the details form appears.
4. Fill in the required fields (**Name**, **City**, **Last Seen** and the complainant's name and phone) and press **Submit Case**.

Mobile numbers must be 10 digits and Aadhaar numbers 12 digits.
            """
        )

    with st.container(border=True):
        st.markdown('<div class="card-title">📋 Viewing and Managing Cases</div>', unsafe_allow_html=True)
        st.markdown(
            """
- **All Cases** lists your registered cases. Filter by status, name or date.
- Use **Download as CSV** to export the filtered list.
- Choose **Public Cases** in the status filter to see public sightings.
- Administrators can edit, delete, or send a notification email for found cases.
            """
        )

with right:

    with st.container(border=True):
        st.markdown('<div class="card-title">🔍 Matching Cases</div>', unsafe_allow_html=True)
        st.markdown(
            """
- Only administrators can run matching.
- Press **Refresh and Find Matches** to compare pending cases with public sightings.
- The score is based on face distance and is **not a probability**. Treat every result as a lead.
- Verify identity with reliable evidence before choosing **Confirm Match and Mark as Found**.
            """
        )

    with st.container(border=True):
        st.markdown('<div class="card-title">🗺️ Map</div>', unsafe_allow_html=True)
        st.markdown(
            """
- The **Map** page shows cases by city across India.
- Red circles have unresolved cases; green circles have all cases resolved.
- A bigger circle means more cases. Hover over a circle for the counts.
- Cases only appear on the map when a **City** was entered at registration.
            """
        )

    with st.container(border=True):
        st.markdown('<div class="card-title">💡 Tips for Good Photos</div>', unsafe_allow_html=True)
        st.markdown(
            """
- Use good lighting and a front-facing view.
- Make sure the face is not covered by sunglasses, masks or heavy shadows.
- Avoid group photos where possible; use a recent, high-resolution image.
            """
        )

st.write("")

with st.container(border=True):
    st.markdown('<div class="card-title">Frequently Asked Questions</div>', unsafe_allow_html=True)

    with st.expander("Why can't I see the details form?"):
        st.write("The form only appears after a photo is uploaded and a face is detected in it.")

    with st.expander("Why is a case missing from the map?"):
        st.write("The case has no city, or the city isn't in the map's list of known cities.")

    with st.expander("Why can't I open Match Cases?"):
        st.write("Matching is limited to administrator accounts.")

    with st.expander("The page says I don't have access."):
        st.write("Log in from the Home page first, then open the page from the sidebar.")