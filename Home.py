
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

    div.stButton > button,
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

    # Keep the login screen clean: hide the dashboard sidebar/navigation.
    st.markdown(
        """
        <style>
        [data-testid="stSidebar"] {display: none !important;}
        [data-testid="collapsedControl"] {display: none !important;}
        [data-testid="stHeader"] {background: transparent;}
        .block-container {
            max-width: 1120px !important;
            padding-top: 1.2rem !important;
            padding-bottom: 1.2rem !important;
        }
        .login-shell {
            display: flex;
            width: 100%;
            min-height: 540px;
            overflow: hidden;
            border: 1px solid #d6dfef;
            border-radius: 18px;
            background: #f7f9ff;
            box-shadow: 0 12px 35px rgba(18, 45, 91, 0.14);
        }
        .login-brand {
            width: 48%;
            min-height: 540px;
            padding: 48px 42px;
            display: flex;
            flex-direction: column;
            justify-content: center;
            color: #ffffff;
            background:
                linear-gradient(145deg, rgba(10, 42, 103, .94), rgba(23, 77, 158, .96)),
                radial-gradient(circle at 20% 20%, #5d8bd8, #102c67);
            position: relative;
            box-sizing: border-box;
        }
        .login-brand:after {
            content: "";
            position: absolute;
            right: -55px;
            top: -35px;
            width: 110px;
            height: 620px;
            border-radius: 50%;
            background: #f7f9ff;
            opacity: .98;
        }
        .brand-symbol {
            width: 145px;
            height: 145px;
            border: 4px solid rgba(190, 220, 255, .9);
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 76px;
            margin-bottom: 30px;
            color: #d9eaff;
            background: rgba(255,255,255,.07);
        }
        .brand-title {
            font-size: 29px;
            line-height: 1.2;
            font-weight: 750;
            max-width: 390px;
            margin: 0 0 14px 0;
            color: #ffffff;
        }
        .brand-tagline {
            font-size: 15px;
            font-style: italic;
            color: #e0ebff;
            border-top: 1px solid rgba(255,255,255,.45);
            padding-top: 14px;
            max-width: 330px;
        }
        .login-right {
            width: 52%;
            padding: 42px 58px 34px 35px;
            display: flex;
            flex-direction: column;
            justify-content: center;
            box-sizing: border-box;
            color: #14213d;
            background: #f7f9ff;
        }
        .login-emblem {
            text-align: center;
            font-size: 43px;
            line-height: 1.1;
            margin-bottom: 12px;
        }
        .login-heading {
            text-align: center;
            color: #111b34;
            font-size: 25px;
            font-weight: 750;
            margin: 0 0 5px 0;
        }
        .login-subheading {
            text-align: center;
            color: #65718a;
            font-size: 13px;
            margin: 0 0 25px 0;
        }
        div[data-testid="stTextInput"] label {
            color: #34415b !important;
            font-weight: 600 !important;
        }
        div[data-testid="stTextInput"] input {
            background: #ffffff !important;
            color: #17233d !important;
            border: 1px solid #cbd5e5 !important;
            border-radius: 9px !important;
            min-height: 43px !important;
        }
        div[data-testid="stButton"] button {
            width: 100%;
            min-height: 43px;
            background: #174fa8 !important;
            color: #ffffff !important;
            border: none !important;
            border-radius: 8px !important;
            font-weight: 700 !important;
        }
        div[data-testid="stFormSubmitButton"] button {
            width: 100%;
            min-height: 43px;
            background: #174fa8 !important;
            color: #ffffff !important;
            border: none !important;
            border-radius: 8px !important;
            font-weight: 700 !important;
        }
        @media (max-width: 760px) {
            .login-shell {display: block; min-height: auto;}
            .login-brand, .login-right {width: 100%; min-height: auto;}
            .login-brand {padding: 32px 25px;}
            .login-brand:after {display: none;}
            .brand-symbol {width: 100px; height: 100px; font-size: 54px;}
            .brand-title {font-size: 24px;}
            .login-right {padding: 32px 24px;}
        }
        </style>
        """,
        unsafe_allow_html=True
    )

    left_col, right_col = st.columns([1, 1], gap="small")

    with left_col:
        st.markdown(
            """
            <div class="login-brand">
                <div class="brand-symbol">⌕</div>
                <div class="brand-title">
                    Missing Person<br>Identification System
                </div>
                <div class="brand-tagline">
                    Together for a Safer Society
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

    with right_col:
        st.markdown(
            """
            <div class="login-emblem">🏛️</div>
            <div class="login-heading">Admin / Officer Login</div>
            <div class="login-subheading">
                Secure Access for Authorized Personnel
            </div>
            """,
            unsafe_allow_html=True
        )

        authenticator.login(location="main")

        st.markdown(
            """
            <div style="text-align:center; color:#64748b;
                        font-size:12px; margin-top:10px;">
                Forgot your password? Contact your system administrator.
            </div>
            """,
            unsafe_allow_html=True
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

                map_object = folium.Map(
                    location=[20.5937, 78.9629],
                    zoom_start=5,
                    tiles="CartoDB positron"
                )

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
