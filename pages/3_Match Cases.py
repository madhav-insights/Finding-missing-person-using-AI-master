import os
import traceback

import streamlit as st
from html import escape

import streamlit_authenticator as stauth
import yaml
from yaml import SafeLoader

from pages.helper import db_queries, match_algo, emailer

DISTANCE_THRESHOLD = 3.0

# ============================================================
# PAGE SETUP: configuration, theme, CSS, login check, sidebar
# ============================================================

PAGE_TITLE = "Check for Match"
PAGE_ICON = "🔍"
PAGE_SUBTITLE = "Compare registered missing-person cases with public submissions"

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


def confidence_from_distance(distance):
    """Display a relative score based on the configured distance threshold."""
    if distance is None:
        return None
    return max(0.0, min(100.0, (1.0 - float(distance) / DISTANCE_THRESHOLD) * 100))


def case_viewer(registered_case_id, public_case_id, confidence=None, distance=None):
    registered_case_id = str(registered_case_id)
    public_case_id = str(public_case_id)

    try:
        case_result = db_queries.get_registered_case_detail(registered_case_id)
        if not case_result:
            st.error("Registered case not found.")
            return

        case_details = case_result[0]

        with st.container(border=True):

            st.markdown(
                '<div class="card-title">Potential Match: Missing Person</div>',
                unsafe_allow_html=True,
            )

            data_col, image_col = st.columns([2, 1], gap="large")

            labels = ["Name", "Mobile", "Email", "Age", "Last Seen", "Birth Marks"]
            pairs = [
                (label, value if value is not None else "N/A")
                for label, value in zip(labels, case_details)
            ]
            pairs += [
                ("Registered Case ID", registered_case_id),
                ("Public Submission ID", public_case_id),
            ]
            data_col.markdown(info_rows(pairs), unsafe_allow_html=True)

            if confidence is not None:
                data_col.markdown(
                    '<div class="card-title" style="margin-top:14px;">Relative match score</div>',
                    unsafe_allow_html=True,
                )
                data_col.progress(
                    int(round(confidence)),
                    text=f"{confidence:.1f}% (distance-based; not a probability)",
                )
            if distance is not None:
                data_col.caption(f"Face-mesh distance: {distance:.6f}")

            image_path = os.path.join("resources", f"{registered_case_id}.jpg")
            if os.path.isfile(image_path):
                image_col.image(image_path, caption="Registered Person", width=250)
            else:
                image_col.warning("Registered person image unavailable.")

            pending_cases = db_queries.get_not_confirmed_registered_cases("admin")
            pending_ids = {str(case.id) for case in pending_cases}
            if registered_case_id not in pending_ids:
                st.info("This registered case is no longer pending confirmation.")
                return

            st.markdown(
                '<div class="notice notice-warn">⚠️ A similarity result is only a lead. '
                "Verify the person's identity manually using reliable evidence "
                "before confirming.</div>",
                unsafe_allow_html=True,
            )

            confirm_key = f"confirm_{registered_case_id}_{public_case_id}"
            if st.button(
                "Confirm Match and Mark as Found",
                key=confirm_key,
                type="primary",
            ):
                try:
                    db_queries.update_found_status(registered_case_id, public_case_id)
                    st.success("Case successfully marked as FOUND.")

                    notification_key = f"email_{registered_case_id}_{public_case_id}"
                    if not st.session_state.get(notification_key, False):
                        try:
                            sent = emailer.send_match_notification(
                                registered_case_id, case_details
                            )
                            if sent:
                                st.session_state[notification_key] = True
                                if len(case_details) > 2 and case_details[2]:
                                    st.info(f"Notification sent to {case_details[2]}")
                            else:
                                st.warning(
                                    "Case updated, but email notification failed. "
                                    "Check SMTP configuration."
                                )
                        except Exception as email_error:
                            st.warning(f"Email error: {email_error}")

                    st.rerun()
                except Exception as update_error:
                    traceback.print_exc()
                    st.error(f"Could not update case: {update_error}")

    except Exception as error:
        traceback.print_exc()
        st.error(f"Could not load matched case: {error}")


# ------------------------- PAGE -------------------------

if not is_admin:
    st.warning("Only administrators can perform matching.")
else:
    with st.container(border=True):

        st.markdown(
            '<div class="card-title">Run Matching</div>'
            '<div class="muted" style="margin-bottom:12px;">'
            "Compares every pending registered case against public sightings.</div>",
            unsafe_allow_html=True,
        )

        run_match = st.button(
            "🔄  Refresh and Find Matches",
            type="primary",
            use_container_width=True,
        )

    if run_match:
        st.session_state["match_results"] = {}
        st.session_state["match_message"] = ""

        with st.spinner("Comparing registered cases with public sightings..."):
            try:
                result = match_algo.match(
                    distance_threshold=DISTANCE_THRESHOLD,
                    status="NF",
                )

                if not isinstance(result, dict) or "status" not in result:
                    st.error("The matching algorithm returned an invalid response.")
                elif not result.get("status"):
                    st.error(result.get("message", "Matching failed."))
                else:
                    st.session_state["match_results"] = result.get("result", {})
                    st.session_state["match_message"] = result.get("message", "")
                    if st.session_state["match_results"]:
                        st.success(result.get("message", "Matching completed."))
                    else:
                        st.info(result.get("message", "No potential matches found."))

            except Exception as error:
                traceback.print_exc()
                st.error(f"Matching error: {error}")

    results = st.session_state.get("match_results", {})
    if results:
        st.write("")
        st.markdown("## Potential Matching Results")
        st.caption(
            "These are candidate matches, not confirmed identities. "
            "Review each result before changing a case status."
        )

        st.markdown(
            stat_tile("Registered cases with potential matches", len(results)),
            unsafe_allow_html=True,
        )

        for registered_case_id, public_cases in results.items():
            st.write("")
            st.markdown(f"### Registered Case: `{registered_case_id}`")

            for public_case in public_cases:
                if isinstance(public_case, (tuple, list)):
                    public_case_id = public_case[0]
                    distance = float(public_case[1]) if len(public_case) > 1 else None
                else:
                    public_case_id = public_case
                    distance = None

                confidence = confidence_from_distance(distance)
                case_viewer(
                    registered_case_id=registered_case_id,
                    public_case_id=public_case_id,
                    confidence=confidence,
                    distance=distance,
                )
    elif "match_results" in st.session_state and st.session_state.get("match_message"):
        st.info(st.session_state["match_message"])
    else:
        st.info("Click Refresh and Find Matches to start matching.")