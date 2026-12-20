import os
import uuid
import json

import streamlit as st
import streamlit_authenticator as stauth
import yaml
from yaml import SafeLoader

from pages.helper.data_models import RegisteredCases
from pages.helper import db_queries
from pages.helper.utils import image_obj_to_numpy, detect_all_faces, draw_face_boxes


# ============================================================
# 1. PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="Register New Case",
    page_icon="📝",
    layout="wide",
    initial_sidebar_state="expanded",
)

if "dark_mode" not in st.session_state:
    st.session_state["dark_mode"] = True

if "nc_upload_ver" not in st.session_state:
    st.session_state["nc_upload_ver"] = 0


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
    DROP_BG = "#16243a"
    OK_TEXT = "#27c985"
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

    /* Cards (same style as Home.py activity cards) */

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

    /* The form itself is invisible: the cards inside provide the look */

    [data-testid="stForm"] {{
        border: none !important;
        padding: 0 !important;
        background: transparent !important;
    }}

    /* Drag & drop zone */

    [data-testid="stFileUploader"] section {{
        background: {DROP_BG};
        border: 2px dashed {BORDER};
        border-radius: 12px;
        padding: 24px 16px;
    }}

    [data-testid="stFileUploader"] section:hover {{ border-color: {ACCENT}; }}

    [data-testid="stFileUploader"] small {{ color: {MUTED}; }}

    [data-testid="stFileUploader"] button {{
        background: {ACCENT};
        color: #fff !important;
        border: none;
        border-radius: 8px;
        font-weight: 600;
    }}

    /* Inputs */

    [data-testid="stTextInput"] input,
    [data-testid="stNumberInput"] input,
    [data-testid="stTextArea"] textarea {{
        background: {INPUT};
        color: {TEXT};
        border: 1px solid {BORDER};
        border-radius: 8px;
    }}

    [data-testid="stTextInput"] input:focus,
    [data-testid="stNumberInput"] input:focus,
    [data-testid="stTextArea"] textarea:focus {{
        border-color: {ACCENT};
        box-shadow: 0 0 0 1px {ACCENT};
    }}

    [data-testid="stNumberInput"] button {{
        background: {INPUT};
        color: {TEXT} !important;
        border-color: {BORDER};
    }}

    [data-testid="stWidgetLabel"] p {{
        font-weight: 600;
        font-size: 14px;
    }}

    /* Face status banners */

    .face-ok {{
        background: rgba(34,184,117,0.16);
        color: {OK_TEXT};
        border-radius: 8px;
        padding: 10px 14px;
        font-size: 14px;
        font-weight: 600;
        margin-top: 10px;
    }}

    .face-warn {{
        background: rgba(240,176,48,0.16);
        color: #e0a526;
        border-radius: 8px;
        padding: 10px 14px;
        font-size: 14px;
        font-weight: 600;
        margin: 10px 0;
    }}

    .face-bad {{
        background: rgba(239,98,98,0.16);
        color: #ef6262;
        border-radius: 8px;
        padding: 10px 14px;
        font-size: 14px;
        font-weight: 600;
        margin-top: 10px;
    }}

    /* Buttons (including form submit + logout) */

    [data-testid="stButton"] button,
    [data-testid="stFormSubmitButton"] button {{
        background: {ACCENT};
        color: #fff !important;
        border: none;
        border-radius: 8px;
        font-weight: 600;
        padding: 0.6rem 1rem;
    }}

    [data-testid="stButton"] button:hover,
    [data-testid="stFormSubmitButton"] button:hover {{
        filter: brightness(1.12);
    }}

    hr {{ border-color: {BORDER}; }}

    </style>
    """,
    unsafe_allow_html=True,
)


# ============================================================
# 4. ACCESS CHECK (login happens on Home.py)
# ============================================================

if not st.session_state.get("login_status"):
    st.warning("You don't have access to this page. Please log in first.")
    st.page_link("Home.py", label="Go to Login", icon="🏠")
    st.stop()

user = st.session_state.get("user")
role = str(st.session_state.get("role", "Officer"))


# ============================================================
# 5. SIDEBAR (same as Home.py)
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
# 6. PAGE HEADER
# ============================================================

st.markdown(
    f'<span class="role-pill">👤 {role}</span>'
    '<div class="page-title">Register New Case</div>'
    '<div class="page-subtitle">'
    "Upload photo and provide details of the missing person"
    "</div>",
    unsafe_allow_html=True,
)

if st.session_state.pop("nc_saved", False):
    st.success("✅ Case registered successfully.")


# ============================================================
# 7. TWO-COLUMN LAYOUT
# ============================================================

image_col, form_col = st.columns([1.1, 1], gap="large")

faces = []
image_numpy = None
unique_id = None
selected_face_idx = None
image_obj = None


# ------------------------------------------------------------
# LEFT: PHOTO UPLOAD + FACE DETECTION
# ------------------------------------------------------------

with image_col:

    with st.container(border=True):

        st.markdown(
            '<div class="card-title">Upload Photo</div>',
            unsafe_allow_html=True,
        )

        image_obj = st.file_uploader(
            "Upload Photo",
            type=["jpg", "jpeg", "png"],
            key=f"new_case_{st.session_state['nc_upload_ver']}",
            label_visibility="collapsed",
        )

        if image_obj:

            # Cache detection results keyed by file identity
            file_key = f"{image_obj.name}_{image_obj.size}"

            if st.session_state.get("nc_file_key") != file_key:

                new_id = str(uuid.uuid4())
                os.makedirs("./resources", exist_ok=True)
                uploaded_file_path = "./resources/" + new_id + ".jpg"

                with open(uploaded_file_path, "wb") as f:
                    f.write(image_obj.read())
                image_obj.seek(0)

                with st.spinner("Detecting faces..."):
                    image_numpy_new = image_obj_to_numpy(image_obj)
                    detected = detect_all_faces(image_numpy_new, max_faces=5)

                if not detected:
                    # Remove orphaned image
                    if os.path.exists(uploaded_file_path):
                        os.remove(uploaded_file_path)
                    st.session_state["nc_file_key"] = file_key
                    st.session_state["nc_faces"] = []
                    st.session_state["nc_image_numpy"] = None
                    st.session_state["nc_unique_id"] = None
                    st.session_state["nc_uploaded_path"] = None
                else:
                    st.session_state["nc_file_key"] = file_key
                    st.session_state["nc_faces"] = detected
                    st.session_state["nc_image_numpy"] = image_numpy_new
                    st.session_state["nc_unique_id"] = new_id
                    st.session_state["nc_uploaded_path"] = uploaded_file_path

            faces = st.session_state.get("nc_faces", [])
            image_numpy = st.session_state.get("nc_image_numpy")
            unique_id = st.session_state.get("nc_unique_id")

            if not faces:

                st.markdown(
                    '<div class="face-bad">❌ No face detected in this image. '
                    "Use a well-lit, front-facing photo with one clear face.</div>",
                    unsafe_allow_html=True,
                )

            elif len(faces) == 1:

                selected_face_idx = 0
                annotated = draw_face_boxes(image_numpy, faces, selected_idx=0)
                st.image(annotated, use_container_width=True)
                st.markdown(
                    '<div class="face-ok">✅ Face detected successfully</div>',
                    unsafe_allow_html=True,
                )

            else:

                st.markdown(
                    f'<div class="face-warn">⚠️ {len(faces)} faces detected. '
                    "Select the person to register:</div>",
                    unsafe_allow_html=True,
                )

                options = [f"Face {i + 1}" for i in range(len(faces))]

                choice = st.radio(
                    "Select face",
                    options,
                    horizontal=True,
                    key="nc_face_choice",
                )

                selected_face_idx = options.index(choice)

                annotated = draw_face_boxes(
                    image_numpy, faces, selected_idx=selected_face_idx
                )
                st.image(annotated, use_container_width=True)

                st.markdown(
                    f'<div class="face-ok">✅ Using Face {selected_face_idx + 1} '
                    "for registration</div>",
                    unsafe_allow_html=True,
                )

        else:

            # Uploader cleared: reset cached state
            for k in [
                "nc_file_key",
                "nc_faces",
                "nc_image_numpy",
                "nc_unique_id",
                "nc_uploaded_path",
            ]:
                st.session_state.pop(k, None)

            st.caption("Supported formats: JPG, JPEG, PNG")


# ------------------------------------------------------------
# RIGHT: DETAILS FORM
# ------------------------------------------------------------

face_ready = bool(image_obj and faces and selected_face_idx is not None)

with form_col:

    if face_ready:

        with st.form(key="new_case_form", clear_on_submit=False):

            with st.container(border=True):

                st.markdown(
                    '<div class="card-title">Personal Details</div>',
                    unsafe_allow_html=True,
                )

                name = st.text_input("Name *", placeholder="Enter name")
                father_name = st.text_input("Father's Name", placeholder="Enter father's name")
                age = st.number_input(
                    "Age",
                    min_value=1,
                    max_value=120,
                    value=None,
                    step=1,
                    placeholder="Enter age",
                )
                mobile_number = st.text_input(
                    "Mobile Number", placeholder="Enter 10-digit mobile number"
                )
                adhaar_card = st.text_input(
                    "Aadhaar Card", placeholder="Enter 12-digit Aadhaar number"
                )
                address = st.text_input("Address", placeholder="Enter address")
                city = st.text_input("City *", placeholder="Enter city")
                birthmarks = st.text_input("Birth Marks", placeholder="Enter birth marks")
                last_seen = st.text_input("Last Seen *", placeholder="Enter last seen location")
                description = st.text_area(
                    "Description (optional)", placeholder="Any other details", height=90
                )

            with st.container(border=True):

                st.markdown(
                    '<div class="card-title">Complainant Details</div>',
                    unsafe_allow_html=True,
                )

                complainant_name = st.text_input(
                    "Complainant Name *", placeholder="Enter complainant name"
                )
                complainant_phone = st.text_input(
                    "Complainant Phone *", placeholder="Enter 10-digit phone number"
                )
                complainant_email = st.text_input(
                    "Complainant Email", placeholder="Enter email address"
                )

            submit_bt = st.form_submit_button(
                "➤  Submit Case", use_container_width=True
            )

            if submit_bt:

                errors = []

                if not face_ready:
                    errors.append("❌ Upload a photo with a detected face first.")
                if not name.strip():
                    errors.append("❌ Name is required.")
                if not city.strip():
                    errors.append("❌ City is required.")
                if not last_seen.strip():
                    errors.append("❌ Last Seen location is required.")
                if not complainant_name.strip():
                    errors.append("❌ Complainant Name is required.")
                if not complainant_phone.strip():
                    errors.append("❌ Complainant Phone is required.")
                elif (
                    not complainant_phone.strip().isdigit()
                    or len(complainant_phone.strip()) != 10
                ):
                    errors.append("❌ Complainant Phone must be exactly 10 digits.")
                if mobile_number.strip() and (
                    not mobile_number.strip().isdigit()
                    or len(mobile_number.strip()) != 10
                ):
                    errors.append("❌ Mobile Number must be exactly 10 digits.")
                if adhaar_card.strip() and (
                    not adhaar_card.strip().isdigit() or len(adhaar_card.strip()) != 12
                ):
                    errors.append("❌ Aadhaar Card must be exactly 12 digits.")

                if errors:
                    for err in errors:
                        st.error(err)
                else:
                    selected_landmarks = faces[selected_face_idx]["landmarks"]

                    new_case_details = RegisteredCases(
                        id=unique_id,
                        submitted_by=user,
                        name=name.strip(),
                        father_name=father_name.strip(),
                        age=str(age) if age is not None else "",
                        complainant_mobile=complainant_phone.strip(),
                        complainant_name=complainant_name.strip(),
                        complainant_email=complainant_email.strip() or None,
                        face_mesh=json.dumps(selected_landmarks),
                        adhaar_card=adhaar_card.strip(),
                        birth_marks=birthmarks.strip(),
                        address=address.strip(),
                        city=city.strip() or None,
                        last_seen=last_seen.strip(),
                        description=description.strip() or None,
                        status="NF",
                        matched_with="",
                    )

                    db_queries.register_new_case(new_case_details)

                    # Reset so the next case starts clean (new uploader + new id)
                    for k in [
                        "nc_file_key",
                        "nc_faces",
                        "nc_image_numpy",
                        "nc_unique_id",
                        "nc_uploaded_path",
                        "nc_face_choice",
                    ]:
                        st.session_state.pop(k, None)

                    st.session_state["nc_upload_ver"] += 1
                    st.session_state["nc_saved"] = True
                    st.rerun()

    else:

        with st.container(border=True):

            st.markdown(
                '<div class="card-title">Personal Details</div>',
                unsafe_allow_html=True,
            )

            if image_obj and not faces:
                st.caption(
                    "No face was detected, so details can't be entered. "
                    "Upload a clearer, front-facing photo."
                )
            elif image_obj and faces:
                st.caption("Select the person to register to continue.")
            else:
                st.caption(
                    "Upload a photo with a clear face. The details form "
                    "will appear once the photo is accepted."
                )