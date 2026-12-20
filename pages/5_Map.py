import json
from html import escape
from pathlib import Path

import pandas as pd
import streamlit as st
import streamlit_authenticator as stauth
import yaml
from yaml import SafeLoader

from pages.helper import db_queries

# ============================================================
# PAGE SETUP: configuration, theme, CSS, login check, sidebar
# ============================================================

PAGE_TITLE = "Cases by City — India Map"
PAGE_ICON = "🗺️"
PAGE_SUBTITLE = "See where missing person cases are registered across India"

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

try:
    import folium
    from streamlit_folium import st_folium
except ImportError:
    st.error("❌ Map dependencies not installed. Run: `pip install folium streamlit-folium`")
    st.stop()


# India's bounding box (south-west, north-east), used to frame and lock the map
INDIA_BOUNDS = [[6.5, 68.0], [35.8, 97.5]]

# Approximate lat/lon for major Indian cities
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
    "Jaipur": (26.9124, 75.7873),
    "Lucknow": (26.8467, 80.9462),
    "Kanpur": (26.4499, 80.3319),
    "Nagpur": (21.1458, 79.0882),
    "Indore": (22.7196, 75.8577),
    "Thane": (19.2183, 72.9781),
    "Bhopal": (23.2599, 77.4126),
    "Visakhapatnam": (17.6868, 83.2185),
    "Patna": (25.5941, 85.1376),
    "Vadodara": (22.3072, 73.1812),
    "Surat": (21.1702, 72.8311),
    "Noida": (28.5355, 77.3910),
    "Gurgaon": (28.4595, 77.0266),
    "Gurugram": (28.4595, 77.0266),
    "Chandigarh": (30.7333, 76.7794),
    "Coimbatore": (11.0168, 76.9558),
    "Kochi": (9.9312, 76.2673),
    "Agra": (27.1767, 78.0081),
    "Varanasi": (25.3176, 82.9739),
    "Meerut": (28.9845, 77.7064),
    "Raipur": (21.2514, 81.6296),
    "Ranchi": (23.3441, 85.3096),
    "Guwahati": (26.1445, 91.7362),
    "Jodhpur": (26.2389, 73.0243),
    "Amritsar": (31.6340, 74.8723),
    "Jabalpur": (23.1815, 79.9864),
    "Haora": (22.5958, 88.2636),
    "Faridabad": (28.4089, 77.3178),
    "Dehradun": (30.3165, 78.0322),
    "Unknown": (20.5937, 78.9629),
}


@st.cache_data
def load_india_outline():
    """State outlines from assets/india_states.geojson (optional)."""
    here = Path(__file__).resolve().parent
    for base in (here.parent, here, Path.cwd()):
        path = base / "assets" / "india_states.geojson"
        if path.is_file():
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
    return None


counts = db_queries.get_case_counts_by_city()

if not counts:
    st.info("No cases with city data registered yet. Add a city when registering cases.")
    st.stop()

# ---------- Summary tiles ----------

total_found = sum(d["found"] for d in counts.values())
total_nf = sum(d["not_found"] for d in counts.values())

tile_cols = st.columns(4)
for col, (label, value) in zip(
    tile_cols,
    [
        ("Cities", len(counts)),
        ("Total Cases", total_found + total_nf),
        ("Found", total_found),
        ("Not Found", total_nf),
    ],
):
    col.markdown(stat_tile(label, value), unsafe_allow_html=True)

st.write("")

# ---------- Build India map ----------

outline = load_india_outline()

# Optional street-map background (OpenStreetMap needs no API key).
# Without it, the India state outlines themselves form the map, which also
# works offline. If the outline file is missing, fall back to street map.
show_streets = st.toggle(
    "Show street map background",
    value=False,
    help="Adds OpenStreetMap behind the India outline.",
) if outline else True

m = folium.Map(
    location=[22.5, 80.0],
    zoom_start=5,
    min_zoom=4,
    max_zoom=10,
    tiles="OpenStreetMap" if show_streets else None,
    min_lat=INDIA_BOUNDS[0][0] - 6,
    max_lat=INDIA_BOUNDS[1][0] + 6,
    min_lon=INDIA_BOUNDS[0][1] - 10,
    max_lon=INDIA_BOUNDS[1][1] + 10,
    max_bounds=True,
)

# Map background colour matching the app theme (visible around India)
m.get_root().header.add_child(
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
            "fillColor": ("#1f3a5f" if DARK else "#cfe0f5")
            if not show_streets
            else "#2468b7",
            "fillOpacity": 0.9 if not show_streets else 0.10,
        },
    ).add_to(m)

m.fit_bounds(INDIA_BOUNDS)

skipped = []
for city, data in counts.items():
    total = data["found"] + data["not_found"]
    coords = CITY_COORDS.get(city)
    if coords is None:
        for key, val in CITY_COORDS.items():
            if key.lower() == str(city).lower():
                coords = val
                break
    if coords is None:
        skipped.append(city)
        continue

    color = "#e74c3c" if data["not_found"] > 0 else "#27ae60"
    folium.CircleMarker(
        location=coords,
        radius=max(8, min(40, total * 5)),
        color=color,
        fill=True,
        fill_color=color,
        fill_opacity=0.6,
        tooltip=folium.Tooltip(
            f"<b>{escape(str(city))}</b><br>Total: {total}<br>"
            f"Not Found: {data['not_found']}<br>Found: {data['found']}"
        ),
    ).add_to(m)

with st.container(border=True):
    st.markdown('<div class="card-title">📍 Cases across India</div>', unsafe_allow_html=True)

    st_folium(m, width=None, height=600, returned_objects=[])

    st.markdown(
        '<div class="muted" style="margin-top:8px;">'
        '<span style="color:#e74c3c;">●</span> Has unresolved cases &nbsp;&nbsp;'
        '<span style="color:#27ae60;">●</span> All cases resolved &nbsp;&nbsp;'
        "Circle size = number of cases</div>",
        unsafe_allow_html=True,
    )

    if outline is None:
        st.caption("State outlines unavailable: add assets/india_states.geojson to show them.")

    if skipped:
        st.caption(f"Cities without map coordinates (not shown): {', '.join(map(str, skipped))}")

# ---------- City summary ----------

st.write("")

with st.container(border=True):
    st.markdown('<div class="card-title">City Summary</div>', unsafe_allow_html=True)

    df = pd.DataFrame(
        [
            {
                "City": city,
                "Total": d["found"] + d["not_found"],
                "Found": d["found"],
                "Not Found": d["not_found"],
            }
            for city, d in counts.items()
        ]
    ).sort_values("Total", ascending=False).reset_index(drop=True)

    st.dataframe(df, use_container_width=True, hide_index=True)