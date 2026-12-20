import datetime
from html import escape

import pandas as pd
import streamlit as st
import streamlit_authenticator as stauth
import yaml
from sqlmodel import Session, select
from yaml import SafeLoader

from pages.helper import db_queries, emailer
from pages.helper.data_models import RegisteredCases
from pages.helper.db_queries import engine

PAGE_SIZE = 10


# ============================================================
# 1. PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="View Submitted Cases",
    page_icon="📋",
    layout="wide",
    initial_sidebar_state="expanded",
)

if "dark_mode" not in st.session_state:
    st.session_state["dark_mode"] = True


# ============================================================
# 2. THEME (identical palette to Home.py)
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


# ============================================================
# 3. CUSTOM CSS
# ============================================================

st.markdown(
    f"""
    <style>

    #MainMenu {{ visibility: hidden; }}
    footer {{ visibility: hidden; }}

    [data-testid="stAppViewContainer"] {{
        background: {BG};
        color: {TEXT};
    }}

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

    /* Page header */

    .page-title {{
        font-size: 34px;
        font-weight: 800;
        color: {TEXT};
        line-height: 1.2;
        margin: 0 0 4px 0;
    }}

    .page-subtitle {{
        color: {MUTED};
        font-size: 15px;
        margin-bottom: 22px;
    }}

    .role-pill {{
        float: right;
        background: {CARD};
        border: 1px solid {BORDER};
        border-radius: 999px;
        padding: 6px 16px;
        font-size: 14px;
        font-weight: 600;
        color: {TEXT};
    }}

    /* Cards */

    [data-testid="stVerticalBlockBorderWrapper"] {{
        background: {CARD};
        border: 1px solid {BORDER};
        border-radius: 14px;
        box-shadow: 0 3px 10px rgba(0,0,0,0.08);
    }}

    .card-title {{
        font-size: 17px;
        font-weight: 700;
        color: {TEXT};
        margin-bottom: 6px;
    }}

    /* Case card pieces */

    .case-name {{
        font-size: 20px;
        font-weight: 750;
        color: {TEXT};
        line-height: 1.3;
    }}

    .case-id {{
        color: {MUTED};
        font-size: 12px;
        margin-bottom: 10px;
    }}

    .badge {{
        display: inline-block;
        border-radius: 999px;
        padding: 3px 12px;
        font-size: 12px;
        font-weight: 700;
        margin-left: 10px;
        vertical-align: middle;
    }}

    .badge-found {{
        background: rgba(34,184,117,0.16);
        color: {OK_TEXT};
    }}

    .badge-nf {{
        background: rgba(239,98,98,0.16);
        color: {BAD_TEXT};
    }}

    .info-row {{
        display: flex;
        gap: 8px;
        padding: 5px 0;
        font-size: 14px;
        color: {TEXT};
        border-bottom: 1px solid {BORDER};
    }}

    .info-row:last-child {{ border-bottom: none; }}

    .info-label {{
        color: {MUTED};
        min-width: 110px;
        font-weight: 600;
    }}

    .match-title {{
        font-size: 13px;
        font-weight: 700;
        color: {MUTED};
        text-transform: uppercase;
        letter-spacing: 0.04em;
        margin-bottom: 4px;
    }}

    /* Inputs */

    [data-testid="stTextInput"] input,
    [data-testid="stNumberInput"] input,
    [data-testid="stDateInput"] input,
    [data-testid="stTextArea"] textarea,
    [data-baseweb="select"] > div {{
        background: {INPUT};
        color: {TEXT};
        border-color: {BORDER};
        border-radius: 8px;
    }}

    [data-testid="stWidgetLabel"] p {{
        font-weight: 600;
        font-size: 14px;
    }}

    /* Expanders */

    [data-testid="stExpander"] {{
        background: {INPUT};
        border: 1px solid {BORDER};
        border-radius: 10px;
    }}

    /* Buttons */

    [data-testid="stButton"] button,
    [data-testid="stFormSubmitButton"] button,
    [data-testid="stDownloadButton"] button,
    div.stDownloadButton > button {{
        background: {ACCENT};
        color: #fff !important;
        border: none;
        border-radius: 8px;
        font-weight: 600;
    }}

    [data-testid="stButton"] button:hover,
    [data-testid="stFormSubmitButton"] button:hover,
    [data-testid="stDownloadButton"] button:hover {{
        filter: brightness(1.12);
    }}

    [data-testid="stButton"] button:disabled {{
        opacity: 0.45;
    }}

    /* Delete button stays red */

    [data-testid="stButton"] button[kind="primary"],
    [data-testid="stBaseButton-primary"] {{
        background: #d9534f;
        color: #fff !important;
    }}

    hr {{ border-color: {BORDER}; }}

    </style>
    """,
    unsafe_allow_html=True,
)


# ============================================================
# 4. HELPERS
# ============================================================

def _reset_page(key: str):
    """Reset pagination when filters change."""
    st.session_state[key] = 0


def _status_badge(value) -> str:
    if value == "F" or str(value).lower() == "found":
        return '<span class="badge badge-found">● Found</span>'
    return '<span class="badge badge-nf">● Not Found</span>'


def _info_rows(pairs) -> str:
    rows = "".join(
        f'<div class="info-row"><span class="info-label">{escape(str(label))}</span>'
        f"<span>{escape(str(value if value not in (None, '') else '—'))}</span></div>"
        for label, value in pairs
    )
    return rows


def _public_case_to_row(case):
    """Return only the seven fields displayed/exported on this page.

    PublicSubmissions currently contains additional database fields (for
    example face_mesh). Those fields must not be passed to a seven-column
    DataFrame or the public case viewer.
    """
    fields = (
        "id",
        "status",
        "location",
        "mobile",
        "birth_marks",
        "submitted_on",
        "submitted_by",
    )

    if isinstance(case, dict):
        values = [case.get(field) for field in fields]
    elif hasattr(case, "model_dump"):
        data = case.model_dump()
        values = [data.get(field) for field in fields]
    elif hasattr(case, "dict"):
        data = case.dict()
        values = [data.get(field) for field in fields]
    elif all(hasattr(case, field) for field in fields):
        values = [getattr(case, field, None) for field in fields]
    else:
        # Supports tuple/list query results while keeping the expected shape.
        values = list(case)[: len(fields)]
        if len(values) < len(fields):
            values.extend([None] * (len(fields) - len(values)))

    return tuple(values)


def case_viewer(case, is_admin: bool = False):
    case = list(case)
    case_id = case.pop(0)

    matched_with_id = case.pop(-1) if case else ""
    matched_with_id = str(matched_with_id or "").replace("{", "").replace("}", "").strip()

    matched_with_details = None
    if matched_with_id:
        matched_with_details = db_queries.get_public_case_detail(matched_with_id)

    # case is now [name, age, status, last_seen]
    name = case[0] if len(case) > 0 else ""
    age = case[1] if len(case) > 1 else ""
    raw_status = case[2] if len(case) > 2 else ""
    last_seen = case[3] if len(case) > 3 else ""

    status_value = "F" if raw_status == "F" else None

    with st.container(border=True):

        st.markdown(
            f'<div class="case-name">📋 {escape(str(name))}{_status_badge(raw_status)}</div>'
            f'<div class="case-id">Case ID: {escape(str(case_id))}</div>',
            unsafe_allow_html=True,
        )

        data_col, image_col, matched_col = st.columns([3, 1.2, 2.4], gap="large")

        with data_col:
            st.markdown(
                _info_rows([
                    ("Name", name),
                    ("Age", age),
                    ("Status", "Found" if raw_status == "F" else "Not Found"),
                    ("Last Seen", last_seen),
                ]),
                unsafe_allow_html=True,
            )

        with image_col:
            try:
                st.image(f"./resources/{case_id}.jpg", width=140)
            except Exception:
                st.caption("No image")

        with matched_col:
            if matched_with_details:
                details = matched_with_details[0]
                st.markdown(
                    '<div class="match-title">Matched With</div>'
                    + _info_rows([
                        ("Location", details[0]),
                        ("Submitted By", details[1]),
                        ("Mobile", details[2]),
                        ("Birth Marks", details[3]),
                    ]),
                    unsafe_allow_html=True,
                )

        if is_admin and status_value == "F":
            if st.button("📧 Send Notification Email", key=f"email_{case_id}"):
                case_detail_rows = db_queries.get_registered_case_detail(case_id)
                if case_detail_rows:
                    sent = emailer.send_match_notification(case_id, case_detail_rows[0])
                    if sent:
                        complainant_email = (
                            case_detail_rows[0][2] if len(case_detail_rows[0]) > 2 else None
                        )
                        st.success(
                            f"Email sent to {complainant_email or 'configured address'}."
                        )
                    else:
                        st.warning("Email could not be sent. Check SMTP configuration.")

        if is_admin:
            with st.expander("✏️ Edit / Delete"):
                with st.form(key=f"edit_{case_id}"):
                    new_name = st.text_input("Name", value=case[0] if case else "")
                    new_last_seen = st.text_input(
                        "Last Seen", value=case[3] if len(case) > 3 else ""
                    )
                    if st.form_submit_button("💾 Save Changes"):
                        db_queries.update_registered_case(
                            case_id, {"name": new_name, "last_seen": new_last_seen}
                        )
                        st.success("Updated!")
                        st.rerun()

                confirm = st.checkbox(
                    "I confirm I want to permanently delete this case",
                    key=f"del_confirm_{case_id}",
                )
                if st.button("🗑️ Delete Case", key=f"del_{case_id}", type="primary"):
                    if confirm:
                        db_queries.delete_registered_case(case_id)
                        st.success("Case deleted!")
                        st.rerun()
                    else:
                        st.warning("Please tick the confirmation box first.")


def public_case_viewer(case):
    case = list(case)
    case_id = str(case.pop(0))

    labels = [
        "Status", "Location", "Mobile", "Birth Marks", "Submitted on", "Submitted by"
    ]
    values = dict(zip(labels, case))

    with st.container(border=True):

        st.markdown(
            f'<div class="case-name">🌐 Public Case{_status_badge(values.get("Status"))}</div>'
            f'<div class="case-id">Case ID: {escape(case_id)}</div>',
            unsafe_allow_html=True,
        )

        data_col, image_col, _ = st.columns([3, 1.2, 2.4], gap="large")

        rows = []
        for label in labels:
            value = values.get(label)
            if label == "Status":
                value = "Found" if value == "F" else "Not Found"
            rows.append((label, value))

        with data_col:
            st.markdown(_info_rows(rows), unsafe_allow_html=True)

        with image_col:
            try:
                st.image(f"./resources/{case_id}.jpg", width=140)
            except Exception:
                st.caption("No image")


def paginate(items: list, page_key: str):
    """Return current page and a function that renders pagination controls."""
    total = len(items)
    total_pages = max(1, (total + PAGE_SIZE - 1) // PAGE_SIZE)
    page = max(0, min(st.session_state.get(page_key, 0), total_pages - 1))
    st.session_state[page_key] = page
    paginated = items[page * PAGE_SIZE : (page + 1) * PAGE_SIZE]

    def render_controls():
        col_prev, col_info, col_next = st.columns([1, 3, 1])
        if col_prev.button("◀ Prev", disabled=page == 0, key=f"{page_key}_prev"):
            st.session_state[page_key] = page - 1
            st.rerun()
        col_info.markdown(
            f"<div style='text-align:center; padding-top:6px; color:{MUTED}'>"
            f"Page {page + 1} of {total_pages} · {total} record(s)</div>",
            unsafe_allow_html=True,
        )
        if col_next.button(
            "Next ▶", disabled=page >= total_pages - 1, key=f"{page_key}_next"
        ):
            st.session_state[page_key] = page + 1
            st.rerun()

    return paginated, render_controls


# ============================================================
# 5. ACCESS CHECK (login happens on Home.py)
# ============================================================

if not st.session_state.get("login_status"):
    st.warning("You don't have access to this page. Please log in first.")
    st.page_link("Home.py", label="Go to Login", icon="🏠")
    st.stop()

user = st.session_state.user
role = str(st.session_state.get("role", "Officer"))
is_admin = role.lower() == "admin"


# ============================================================
# 6. SIDEBAR (same as Home.py)
# ============================================================

authenticator = None
try:
    with open("login_config.yml", "r") as file:
        _config = yaml.load(file, Loader=SafeLoader)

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


# ============================================================
# 7. PAGE HEADER + FILTERS
# ============================================================

st.markdown(
    f'<span class="role-pill">👤 {escape(role)}</span>'
    '<div class="page-title">View Submitted Cases</div>'
    '<div class="page-subtitle">Search, filter and manage registered missing person cases</div>',
    unsafe_allow_html=True,
)

with st.container(border=True):

    filter_col, search_col, date_col = st.columns([2, 3, 2])

    status = filter_col.selectbox(
        "Filter by Status",
        options=["All", "Not Found", "Found", "Public Cases"],
        on_change=_reset_page,
        args=("page_reg",),
    )

    search_name = search_col.text_input(
        "🔍 Search by Name",
        placeholder="Type a name to filter…",
        on_change=_reset_page,
        args=("page_reg",),
    )

    date_filter = date_col.date_input("Filter by Date (on or after)", value=None)


# ============================================================
# 8. CASE LIST
# ============================================================

if status == "Public Cases":
    # Normalize each ORM object to the seven fields used by this page.
    raw_public_cases = db_queries.fetch_public_cases(False, "All")
    cases_data = [_public_case_to_row(case) for case in raw_public_cases]

    if search_name:
        needle = search_name.casefold()
        cases_data = [
            row for row in cases_data
            if needle in " ".join(str(value or "") for value in row).casefold()
        ]

    if date_filter:
        cases_data = [
            row for row in cases_data
            if row[5] is not None and str(row[5])[:10] >= str(date_filter)
        ]

    if cases_data:
        df = pd.DataFrame(
            cases_data,
            columns=[
                "ID", "Status", "Location", "Mobile", "Birth Marks",
                "Submitted On", "Submitted By",
            ],
        )
        df["Status"] = (
            df["Status"].map({"F": "Found", "NF": "Not Found"}).fillna(df["Status"])
        )
        st.download_button(
            "📥 Download as CSV",
            data=df.to_csv(index=False),
            file_name="public_cases.csv",
            mime="text/csv",
        )

    if not cases_data:
        st.info("No public cases found.")
    else:
        paginated, render_controls = paginate(cases_data, "page_pub")
        for case in paginated:
            public_case_viewer(case)
        render_controls()

else:
    cases_data = list(db_queries.fetch_registered_cases(user, status))

    if search_name:
        needle = search_name.casefold()
        cases_data = [
            case for case in cases_data
            if needle in str(case[1] or "").casefold()
        ]

    if date_filter:
        date_dt = datetime.datetime.combine(date_filter, datetime.time.min)
        with Session(engine) as session:
            query = select(
                RegisteredCases.id,
                RegisteredCases.name,
                RegisteredCases.age,
                RegisteredCases.status,
                RegisteredCases.last_seen,
                RegisteredCases.matched_with,
            ).where(RegisteredCases.submitted_on >= date_dt)

            if str(user).strip().lower() not in ("admin", "administrator"):
                query = query.where(RegisteredCases.submitted_by == user)

            if status != "All":
                status_filter = "F" if status == "Found" else "NF"
                query = query.where(RegisteredCases.status == status_filter)

            cases_data = list(session.exec(query).all())

        if search_name:
            needle = search_name.casefold()
            cases_data = [
                case for case in cases_data
                if needle in str(case[1] or "").casefold()
            ]

    if cases_data:
        df = pd.DataFrame(
            cases_data,
            columns=["ID", "Name", "Age", "Status", "Last Seen", "Matched With"],
        )
        df["Status"] = (
            df["Status"].map({"F": "Found", "NF": "Not Found"}).fillna(df["Status"])
        )
        st.download_button(
            "📥 Download as CSV",
            data=df.to_csv(index=False),
            file_name="registered_cases.csv",
            mime="text/csv",
        )

    if not cases_data:
        st.info("No cases found.")
    else:
        paginated, render_controls = paginate(cases_data, "page_reg")
        for case in paginated:
            case_viewer(case, is_admin=is_admin)
        render_controls()