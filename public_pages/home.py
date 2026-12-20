import json
from datetime import datetime
from html import escape
from pathlib import Path

import streamlit as st
from sqlmodel import Session, select

from pages.helper import db_queries
from pages.helper.data_models import RegisteredCases
from pages.helper.db_queries import engine


# India's bounding box (south-west, north-east), used to frame and lock the map
INDIA_BOUNDS = [[6.5, 68.0], [35.8, 97.5]]

CITY_COORDS = {
    "Delhi": (28.6139, 77.2090), "New Delhi": (28.6139, 77.2090),
    "Mumbai": (19.0760, 72.8777), "Bengaluru": (12.9716, 77.5946),
    "Bangalore": (12.9716, 77.5946), "Hyderabad": (17.3850, 78.4867),
    "Chennai": (13.0827, 80.2707), "Kolkata": (22.5726, 88.3639),
    "Pune": (18.5204, 73.8567), "Ahmedabad": (23.0225, 72.5714),
    "Jaipur": (26.9124, 75.7873), "Lucknow": (26.8467, 80.9462),
    "Kanpur": (26.4499, 80.3319), "Nagpur": (21.1458, 79.0882),
    "Indore": (22.7196, 75.8577), "Thane": (19.2183, 72.9781),
    "Bhopal": (23.2599, 77.4126), "Visakhapatnam": (17.6868, 83.2185),
    "Patna": (25.5941, 85.1376), "Vadodara": (22.3072, 73.1812),
    "Surat": (21.1702, 72.8311), "Noida": (28.5355, 77.3910),
    "Gurgaon": (28.4595, 77.0266), "Gurugram": (28.4595, 77.0266),
    "Chandigarh": (30.7333, 76.7794), "Coimbatore": (11.0168, 76.9558),
    "Kochi": (9.9312, 76.2673), "Agra": (27.1767, 78.0081),
    "Varanasi": (25.3176, 82.9739), "Meerut": (28.9845, 77.7064),
    "Raipur": (21.2514, 81.6296), "Ranchi": (23.3441, 85.3096),
    "Guwahati": (26.1445, 91.7362), "Jodhpur": (26.2389, 73.0243),
    "Amritsar": (31.6340, 74.8723), "Jabalpur": (23.1815, 79.9864),
    "Haora": (22.5958, 88.2636), "Faridabad": (28.4089, 77.3178),
    "Dehradun": (30.3165, 78.0322), "Unknown": (20.5937, 78.9629),
}

DARK = st.session_state.get("dark_mode", True)
MAP_BG = "#101a2a" if DARK else "#f3f7fd"


@st.cache_data(ttl=60)
def load_cases():
    """Public-safe fields of every registered case, newest first."""
    with Session(engine) as session:
        rows = session.exec(
            select(
                RegisteredCases.id,
                RegisteredCases.name,
                RegisteredCases.age,
                RegisteredCases.city,
                RegisteredCases.status,
                RegisteredCases.submitted_on,
            ).order_by(RegisteredCases.submitted_on.desc())
        ).all()
    return [tuple(r) for r in rows]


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


def fmt_date(value):
    if value is None:
        return "—"
    if hasattr(value, "strftime"):
        return value.strftime("%d-%m-%Y")
    return str(value)[:10]


def stat_tile(label, value):
    return (
        f'<div class="stat-tile"><div class="stat-label">{escape(str(label))}</div>'
        f'<div class="stat-value">{escape(str(value))}</div></div>'
    )


def badge(status):
    if status == "F":
        return '<span class="badge badge-found">● Found</span>'
    return '<span class="badge badge-pending">● Pending</span>'


# ------------------------------------------------------------
# Load data
# ------------------------------------------------------------

try:
    cases = load_cases()
except Exception as error:
    st.error(f"Could not load cases: {error}")
    st.stop()

now = datetime.now()
total = len(cases)
found = sum(1 for c in cases if c[4] == "F")
pending = total - found
this_month = sum(
    1
    for c in cases
    if hasattr(c[5], "year") and c[5].year == now.year and c[5].month == now.month
)


# ------------------------------------------------------------
# Call-to-action buttons
# ------------------------------------------------------------

cta_1, cta_2, _ = st.columns([1.2, 1.2, 4])

with cta_1:
    st.page_link("public_pages/report_sighting.py", label="Report a Sighting", icon="📝")

with cta_2:
    st.page_link("public_pages/all_cases.py", label="View All Cases", icon="📋")

st.write("")


# ------------------------------------------------------------
# Stat tiles
# ------------------------------------------------------------

tiles = st.columns(4)

for col, (label, value) in zip(
    tiles,
    [
        ("Total Cases", total),
        ("Pending", pending),
        ("Found", found),
        ("This Month", this_month),
    ],
):
    col.markdown(stat_tile(label, value), unsafe_allow_html=True)

st.write("")


# ------------------------------------------------------------
# Recent cases + India map
# ------------------------------------------------------------

recent_col, map_col = st.columns([1.5, 1], gap="large")

with recent_col:

    with st.container(border=True):

        st.markdown('<div class="card-title">Recently registered</div>', unsafe_allow_html=True)

        if not cases:
            st.info("No cases have been registered yet.")
        else:
            rows = "".join(
                f"<tr><td>{escape(str(c[1] or '—'))}</td>"
                f"<td>{escape(str(c[2] or '—'))}</td>"
                f"<td>{escape(str(c[3] or '—'))}</td>"
                f"<td>{badge(c[4])}</td>"
                f"<td>{fmt_date(c[5])}</td></tr>"
                for c in cases[:6]
            )
            st.markdown(
                '<table class="data-table"><tr><th>Name</th><th>Age</th><th>City</th>'
                f"<th>Status</th><th>Registered</th></tr>{rows}</table>",
                unsafe_allow_html=True,
            )

with map_col:

    with st.container(border=True):

        st.markdown('<div class="card-title">🗺️ View Cases by City</div>', unsafe_allow_html=True)

        try:
            import folium
            from streamlit_folium import st_folium
        except ImportError:
            folium = None
            st.caption("Map unavailable. Run: pip install folium streamlit-folium")

        counts = {}
        if folium is not None:
            try:
                counts = db_queries.get_case_counts_by_city()
            except Exception:
                counts = {}

        if folium is not None and not counts:
            st.caption("No cases with city data yet.")

        if folium is not None and counts:

            outline = load_india_outline()

            # The state outlines form the map itself (no basemap tiles / API key).
            # If the outline file is missing, fall back to OpenStreetMap.
            map_obj = folium.Map(
                location=[22.5, 80.0],
                zoom_start=5,
                min_zoom=4,
                max_zoom=10,
                tiles=None if outline else "OpenStreetMap",
                min_lat=INDIA_BOUNDS[0][0] - 6,
                max_lat=INDIA_BOUNDS[1][0] + 6,
                min_lon=INDIA_BOUNDS[0][1] - 10,
                max_lon=INDIA_BOUNDS[1][1] + 10,
                max_bounds=True,
            )

            map_obj.get_root().header.add_child(
                folium.Element(
                    f"<style>.leaflet-container {{ background: {MAP_BG} !important; }}</style>"
                )
            )

            if outline:
                folium.GeoJson(
                    outline,
                    style_function=lambda _f: {
                        "color": "#4aa3ff" if DARK else "#1559a6",
                        "weight": 1.4,
                        "fillColor": "#1f3a5f" if DARK else "#cfe0f5",
                        "fillOpacity": 0.9,
                    },
                ).add_to(map_obj)

            map_obj.fit_bounds(INDIA_BOUNDS)

            for city, data in counts.items():
                coords = CITY_COORDS.get(city)
                if coords is None:
                    for key, val in CITY_COORDS.items():
                        if key.lower() == str(city).lower():
                            coords = val
                            break
                if coords is None:
                    continue

                city_total = data["found"] + data["not_found"]
                color = "#e74c3c" if data["not_found"] > 0 else "#27ae60"
                folium.CircleMarker(
                    location=coords,
                    radius=max(7, min(30, city_total * 4)),
                    color=color,
                    fill=True,
                    fill_color=color,
                    fill_opacity=0.6,
                    tooltip=folium.Tooltip(
                        f"<b>{escape(str(city))}</b><br>Total: {city_total}<br>"
                        f"Pending: {data['not_found']}<br>Found: {data['found']}"
                    ),
                ).add_to(map_obj)

            st_folium(map_obj, width=None, height=360, returned_objects=[])

            st.markdown(
                '<div class="muted"><span style="color:#e74c3c;">●</span> Has pending cases &nbsp;'
                '<span style="color:#27ae60;">●</span> All found</div>',
                unsafe_allow_html=True,
            )


# ------------------------------------------------------------
# How it works
# ------------------------------------------------------------

st.write("")

with st.container(border=True):

    st.markdown('<div class="card-title">How it works</div>', unsafe_allow_html=True)

    st.markdown(
        '<div class="step"><div class="step-num">1</div>'
        "<div>Officers register a missing person with a clear photo.</div></div>"
        '<div class="step"><div class="step-num">2</div>'
        "<div>If you have seen someone, report a sighting with a photo or video.</div></div>"
        '<div class="step"><div class="step-num">3</div>'
        "<div>The system flags a possible match and an officer verifies it before any action.</div></div>",
        unsafe_allow_html=True,
    )
