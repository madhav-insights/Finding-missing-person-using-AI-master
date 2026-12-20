from html import escape
from urllib.parse import quote

import streamlit as st
from sqlmodel import Session, select

from pages.helper.data_models import RegisteredCases
from pages.helper.db_queries import engine

PAGE_SIZE = 10

# Put the public address of this portal here (used in WhatsApp share text).
APP_URL = ""

AGE_GROUPS = {
    "All ages": None,
    "Child (0–12)": (0, 12),
    "Teen (13–17)": (13, 17),
    "Adult (18–59)": (18, 59),
    "Senior (60+)": (60, 200),
}


@st.cache_data(ttl=60)
def load_cases():
    """Public-safe fields only: no Aadhaar, phone numbers, email or full address."""
    with Session(engine) as session:
        rows = session.exec(
            select(
                RegisteredCases.id,
                RegisteredCases.name,
                RegisteredCases.age,
                RegisteredCases.city,
                RegisteredCases.last_seen,
                RegisteredCases.birth_marks,
                RegisteredCases.status,
                RegisteredCases.submitted_on,
            ).order_by(RegisteredCases.submitted_on.desc())
        ).all()
    return [tuple(r) for r in rows]


def fmt_date(value):
    if value is None:
        return "—"
    if hasattr(value, "strftime"):
        return value.strftime("%d-%m-%Y")
    return str(value)[:10]


def to_age(value):
    try:
        return int(str(value).strip())
    except (ValueError, TypeError):
        return None


def badge(status):
    if status == "F":
        return '<span class="badge badge-found">● Found</span>'
    return '<span class="badge badge-pending">● Pending</span>'


def info_rows(pairs):
    return "".join(
        f'<div class="info-row"><span class="info-label">{escape(str(k))}</span>'
        f"<span>{escape(str(v if v not in (None, '') else '—'))}</span></div>"
        for k, v in pairs
    )


def reset_page():
    st.session_state["pub_page"] = 0


def case_card(case):
    case_id, name, age, city, last_seen, birth_marks, status, submitted_on = case

    with st.container(border=True):

        st.markdown(
            f'<div class="case-name">{escape(str(name or "Unknown"))}{badge(status)}</div>',
            unsafe_allow_html=True,
        )

        image_col, info_col = st.columns([1, 2.2])

        with image_col:
            try:
                st.image(f"./resources/{case_id}.jpg", use_container_width=True)
            except Exception:
                st.caption("No image")

        with info_col:
            st.markdown(
                info_rows([
                    ("Age", age),
                    ("City", city),
                    ("Last Seen", last_seen),
                    ("Birth Marks", birth_marks),
                    ("Registered", fmt_date(submitted_on)),
                ]),
                unsafe_allow_html=True,
            )

        # Share a Pending case so more people can help look for the person
        if status != "F":
            text = (
                f"Missing person: {name}, age {age}. Last seen: {last_seen} ({city}). "
                "If you have seen them, please report a sighting."
            )
            if APP_URL:
                text += f" {APP_URL}"
            st.link_button(
                "Share on WhatsApp",
                f"https://wa.me/?text={quote(text)}",
                icon="📲",
            )


# ------------------------------------------------------------
# Load data
# ------------------------------------------------------------

try:
    cases = load_cases()
except Exception as error:
    st.error(f"Could not load cases: {error}")
    st.stop()


# ------------------------------------------------------------
# Filters
# ------------------------------------------------------------

cities = sorted({str(c[3]).strip() for c in cases if c[3] and str(c[3]).strip()})

with st.container(border=True):

    f1, f2, f3 = st.columns([1.2, 2, 1.2])

    status_filter = f1.selectbox(
        "Filter by Status",
        ["All", "Pending", "Found"],
        on_change=reset_page,
    )

    search = f2.text_input(
        "🔍 Search by Name or City",
        placeholder="Type to filter…",
        on_change=reset_page,
    )

    date_filter = f3.date_input("Registered on or after", value=None, on_change=reset_page)

    f4, f5, _ = st.columns([1.2, 1.2, 3.2])

    city_filter = f4.selectbox("City", ["All cities"] + cities, on_change=reset_page)
    age_filter = f5.selectbox("Age group", list(AGE_GROUPS.keys()), on_change=reset_page)


# ------------------------------------------------------------
# Apply filters
# ------------------------------------------------------------

filtered = []

needle = search.strip().casefold()
age_range = AGE_GROUPS[age_filter]

for case in cases:
    status = case[6]

    if status_filter == "Pending" and status == "F":
        continue
    if status_filter == "Found" and status != "F":
        continue

    if needle and needle not in f"{case[1] or ''} {case[3] or ''}".casefold():
        continue

    if city_filter != "All cities" and str(case[3] or "").strip() != city_filter:
        continue

    if age_range is not None:
        age = to_age(case[2])
        if age is None or not (age_range[0] <= age <= age_range[1]):
            continue

    if date_filter:
        submitted = case[7]
        if submitted is None or str(submitted)[:10] < str(date_filter):
            continue

    filtered.append(case)

st.write("")


# ------------------------------------------------------------
# List + pagination
# ------------------------------------------------------------

if not filtered:
    st.info("No cases match your filters.")
    st.stop()

total = len(filtered)
total_pages = max(1, (total + PAGE_SIZE - 1) // PAGE_SIZE)
page = max(0, min(st.session_state.get("pub_page", 0), total_pages - 1))
st.session_state["pub_page"] = page

page_items = filtered[page * PAGE_SIZE : (page + 1) * PAGE_SIZE]

for i in range(0, len(page_items), 2):
    left, right = st.columns(2, gap="large")
    with left:
        case_card(page_items[i])
    if i + 1 < len(page_items):
        with right:
            case_card(page_items[i + 1])

prev_col, info_col, next_col = st.columns([1, 3, 1])

if prev_col.button("◀ Prev", disabled=page == 0, key="pub_prev"):
    st.session_state["pub_page"] = page - 1
    st.rerun()

info_col.markdown(
    f"<div style='text-align:center; padding-top:6px;' class='muted'>"
    f"Page {page + 1} of {total_pages} · {total} record(s)</div>",
    unsafe_allow_html=True,
)

if next_col.button("Next ▶", disabled=page >= total_pages - 1, key="pub_next"):
    st.session_state["pub_page"] = page + 1
    st.rerun()
