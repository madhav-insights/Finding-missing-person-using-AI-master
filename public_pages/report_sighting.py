import json
import os
import tempfile
import time
import uuid
from datetime import datetime, timezone

import streamlit as st
from PIL import Image

from pages.helper import db_queries
from pages.helper.data_models import PublicSubmissions
from pages.helper.utils import (
    image_obj_to_numpy,
    extract_face_mesh_landmarks,
    extract_unique_faces_from_video,
)

# Basic spam protection (per browser session)
MAX_REPORTS_PER_SESSION = 5
COOLDOWN_SECONDS = 30

ss = st.session_state
ss.setdefault("sr_ver", 0)
ss.setdefault("sr_sent", 0)
ss.setdefault("sr_last", 0.0)


# ------------------------------------------------------------
# Helpers
# ------------------------------------------------------------

def validate_submission(name, mobile, address, consent):

    errors = []

    if not name.strip():
        errors.append("Your Name is required.")

    if not mobile.strip():
        errors.append("Mobile Number is required.")
    elif not mobile.strip().isdigit() or len(mobile.strip()) != 10:
        errors.append("Mobile Number must be exactly 10 digits.")

    if not address.strip():
        errors.append("Location is required.")

    if not consent:
        errors.append("Please confirm that the information is true.")

    return errors


def save_public_submission(
    sub_name, mobile_number, email, address, birth_marks, landmarks, sub_id=None
):
    """Create and save a timezone-aware public submission."""

    details = PublicSubmissions(
        id=sub_id or str(uuid.uuid4()),
        submitted_by=sub_name.strip(),
        location=address.strip(),
        email=email.strip() or None,
        face_mesh=json.dumps(landmarks),
        mobile=mobile_number.strip(),
        birth_marks=birth_marks.strip() or None,
        status="NF",
        submitted_on=datetime.now(timezone.utc),
    )

    return db_queries.new_public_case(details)


def banner(kind, text):
    st.markdown(f'<div class="notice notice-{kind}">{text}</div>', unsafe_allow_html=True)


def clear_cache(*keys):
    for key in keys:
        ss.pop(key, None)


# ------------------------------------------------------------
# Result of the previous submission
# ------------------------------------------------------------

done = ss.pop("sr_done", None)

if done:
    with st.container(border=True):
        st.markdown(
            '<div class="card-title">✅ Thank you! Your report was received.</div>',
            unsafe_allow_html=True,
        )
        st.caption(
            "An officer will review it. Keep your reference ID(s) to check the status "
            "later on the Help page."
        )
        for ref in done["ids"]:
            st.code(ref, language=None)
    st.write("")


# ------------------------------------------------------------
# Layout
# ------------------------------------------------------------

upload_col, form_col = st.columns([1.1, 1], gap="large")

image_obj = None
video_obj = None
mode = "Image"

# ---------------------------- LEFT: upload ----------------------------

with upload_col:

    with st.container(border=True):

        st.markdown('<div class="card-title">Upload</div>', unsafe_allow_html=True)

        mode = st.radio(
            "Upload type",
            ["Image", "Video"],
            horizontal=True,
            key="sr_mode",
            label_visibility="collapsed",
        )

        # ----- IMAGE -----
        if mode == "Image":

            image_obj = st.file_uploader(
                "Upload photo",
                type=["jpg", "jpeg", "png"],
                key=f"sr_img_{ss['sr_ver']}",
                label_visibility="collapsed",
            )

            if image_obj:

                file_key = f"{image_obj.name}_{image_obj.size}"

                if ss.get("sr_img_key") != file_key:
                    mesh = None
                    try:
                        with st.spinner("Checking the photo..."):
                            image_obj.seek(0)
                            mesh = extract_face_mesh_landmarks(image_obj_to_numpy(image_obj))
                    except Exception as error:
                        st.error(f"Image processing error: {error}")

                    ss["sr_img_key"] = file_key
                    ss["sr_mesh"] = mesh
                    ss["sr_bytes"] = image_obj.getvalue()
                    ss["sr_id"] = str(uuid.uuid4()) if mesh is not None else None

                st.image(ss["sr_bytes"], width=280)

                if ss.get("sr_mesh") is None:
                    banner(
                        "bad",
                        "❌ No face detected. Please upload an image with a clear face.",
                    )
                else:
                    banner("ok", "✅ Face detected successfully")

            else:
                clear_cache("sr_img_key", "sr_mesh", "sr_bytes", "sr_id")
                st.caption("Supported formats: JPG, JPEG, PNG")

        # ----- VIDEO -----
        else:

            video_obj = st.file_uploader(
                "Upload video",
                type=["mp4", "mov", "avi"],
                key=f"sr_vid_{ss['sr_ver']}",
                label_visibility="collapsed",
            )

            if video_obj:

                file_key = f"{video_obj.name}_{video_obj.size}"

                if ss.get("sr_vid_key") != file_key:
                    faces = []
                    tmp_path = None
                    try:
                        with st.spinner("Extracting faces from video..."):
                            suffix = "." + video_obj.name.rsplit(".", 1)[-1]
                            with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
                                tmp.write(video_obj.getvalue())
                                tmp_path = tmp.name
                            faces = extract_unique_faces_from_video(tmp_path)
                    except Exception as error:
                        st.error(f"Video processing error: {error}")
                    finally:
                        if tmp_path and os.path.exists(tmp_path):
                            os.unlink(tmp_path)

                    ss["sr_vid_key"] = file_key
                    ss["sr_faces"] = faces

                faces = ss.get("sr_faces", [])

                if not faces:
                    banner(
                        "bad",
                        "❌ No faces detected in the video. Upload a video with clear "
                        "front-facing views of the person's face.",
                    )
                else:
                    banner("ok", f"✅ Found {len(faces)} unique face(s)")
                    st.caption("Detected faces:")
                    thumbs = st.columns(min(len(faces), 4))
                    for idx, (_, frame_rgb) in enumerate(faces):
                        thumbs[idx % 4].image(frame_rgb, width=100)

            else:
                clear_cache("sr_vid_key", "sr_faces")
                st.caption("Supported formats: MP4, MOV, AVI")


# ---------------------- Is the upload accepted? ----------------------

image_ok = bool(image_obj and ss.get("sr_mesh") is not None)
video_ok = bool(video_obj and ss.get("sr_faces"))
accepted = image_ok if mode == "Image" else video_ok


# ------------------------- RIGHT: details form -------------------------

with form_col:

    if not accepted:

        with st.container(border=True):
            st.markdown('<div class="card-title">Your Details</div>', unsafe_allow_html=True)
            st.caption(
                "Upload a photo or video with a clear face first. "
                "The details form will appear once it is accepted."
            )

    else:

        n_faces = 1 if mode == "Image" else len(ss["sr_faces"])

        with st.form(key="sighting_form"):

            with st.container(border=True):

                st.markdown('<div class="card-title">Your Details</div>', unsafe_allow_html=True)

                sub_name = st.text_input("Your Name *", placeholder="Enter your name")
                mobile_number = st.text_input(
                    "Mobile Number *", placeholder="Enter 10-digit mobile number"
                )
                email = st.text_input("Email", placeholder="Enter email (optional)")
                address = st.text_input(
                    "Location where the person was seen *", placeholder="Enter location"
                )
                birth_marks = st.text_input(
                    "Birth Marks / Identifying Features", placeholder="Optional"
                )
                consent = st.checkbox(
                    "I confirm that the information I am giving is true to the best of my knowledge."
                )

            submit = st.form_submit_button(
                "➤  Submit Report" if n_faces == 1 else f"➤  Submit {n_faces} faces",
                use_container_width=True,
            )

            if submit:

                errors = validate_submission(sub_name, mobile_number, address, consent)

                wait = COOLDOWN_SECONDS - (time.time() - ss["sr_last"])
                if ss["sr_sent"] >= MAX_REPORTS_PER_SESSION:
                    errors.append("You have reached the report limit for this session.")
                elif wait > 0:
                    errors.append(f"Please wait {int(wait) + 1} seconds before sending another report.")

                if errors:
                    for err in errors:
                        st.error(err)

                else:
                    saved_ids = []
                    os.makedirs("./resources", exist_ok=True)

                    try:
                        with st.spinner("Submitting your report..."):

                            if mode == "Image":
                                sub_id = ss["sr_id"]
                                with open(f"./resources/{sub_id}.jpg", "wb") as f:
                                    f.write(ss["sr_bytes"])

                                save_public_submission(
                                    sub_name, mobile_number, email, address,
                                    birth_marks, ss["sr_mesh"], sub_id=sub_id,
                                )
                                saved_ids.append(sub_id)

                            else:
                                for landmarks, frame_rgb in ss["sr_faces"]:
                                    sub_id = str(uuid.uuid4())
                                    try:
                                        Image.fromarray(frame_rgb).save(f"./resources/{sub_id}.jpg")
                                    except Exception:
                                        pass  # the report is still saved without a thumbnail

                                    save_public_submission(
                                        sub_name, mobile_number, email, address,
                                        birth_marks, landmarks, sub_id=sub_id,
                                    )
                                    saved_ids.append(sub_id)

                        ss["sr_sent"] += 1
                        ss["sr_last"] = time.time()
                        ss["sr_done"] = {"ids": saved_ids}

                        # Reset the uploaders and cached results for the next report
                        clear_cache("sr_img_key", "sr_mesh", "sr_bytes", "sr_id", "sr_vid_key", "sr_faces")
                        ss["sr_ver"] += 1
                        st.rerun()

                    except Exception as error:
                        st.error(
                            f"Submission failed after {len(saved_ids)} successful record(s): {error}"
                        )
