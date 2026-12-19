import os
import uuid
import json
import tempfile
from datetime import datetime, timezone

import streamlit as st

from pages.helper import db_queries
from pages.helper.data_models import PublicSubmissions

from pages.helper.utils import (
    image_obj_to_numpy,
    extract_face_mesh_landmarks,
    extract_unique_faces_from_video,
)


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Public Submission",
    initial_sidebar_state="collapsed"
)

st.title("Report a Sighting")


# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def validate_submission(name, mobile, address):

    errors = []

    if not name.strip():
        errors.append("Your Name is required.")

    if not mobile.strip():
        errors.append("Mobile Number is required.")

    elif not mobile.strip().isdigit() or len(mobile.strip()) != 10:
        errors.append("Mobile Number must be exactly 10 digits.")

    if not address.strip():
        errors.append("Location is required.")

    return errors


def save_public_submission(
    sub_name,
    mobile_number,
    email,
    address,
    birth_marks,
    landmarks,
    sub_id=None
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
        submitted_on=datetime.now(timezone.utc)
    )

    return db_queries.new_public_case(details)


# --------------------------------------------------
# UPLOAD TYPE
# --------------------------------------------------

upload_mode = st.radio(
    "Upload type",
    options=["Image", "Video"],
    horizontal=True,
)


image_col, form_col = st.columns(2)


# --------------------------------------------------
# IMAGE UPLOAD
# --------------------------------------------------

if upload_mode == "Image":

    with image_col:

        image_obj = st.file_uploader(
            "Upload photo",
            type=["jpg", "jpeg", "png"],
            key="user_submission_img"
        )

        face_mesh = None
        face_detected = False
        unique_id = None

        if image_obj:

            unique_id = str(uuid.uuid4())

            os.makedirs("./resources", exist_ok=True)

            uploaded_file_path = f"./resources/{unique_id}.jpg"

            try:

                with st.spinner("Processing image..."):

                    image_bytes = image_obj.getvalue()

                    with open(uploaded_file_path, "wb") as f:
                        f.write(image_bytes)

                    image_obj.seek(0)

                    st.image(image_obj, width=200)

                    image_numpy = image_obj_to_numpy(image_obj)

                    face_mesh = extract_face_mesh_landmarks(image_numpy)

                    if face_mesh is None:

                        st.error(
                            "No face detected. Please upload "
                            "an image with a clear face."
                        )

                        if os.path.exists(uploaded_file_path):
                            os.remove(uploaded_file_path)

                    else:

                        face_detected = True

                        st.success("Face detected successfully!")

            except Exception as e:

                st.error(f"Image processing error: {e}")

                if os.path.exists(uploaded_file_path):
                    os.remove(uploaded_file_path)


    # --------------------------------------------------
    # IMAGE SUBMISSION FORM
    # --------------------------------------------------

    if image_obj and face_detected:

        with form_col.form(key="image_submission_form"):

            sub_name = st.text_input("Your Name *")

            mobile_number = st.text_input(
                "Your Mobile Number * (10 digits)"
            )

            email = st.text_input("Your Email")

            address = st.text_input(
                "Location where person was seen *"
            )

            birth_marks = st.text_input(
                "Birth Marks / Identifying Features"
            )

            submit_bt = st.form_submit_button("Submit")

            if submit_bt:

                errors = validate_submission(
                    sub_name,
                    mobile_number,
                    address
                )

                if errors:

                    for err in errors:
                        st.error(err)

                else:

                    try:

                        with st.spinner("Submitting your report..."):

                            save_public_submission(
                                sub_name=sub_name,
                                mobile_number=mobile_number,
                                email=email,
                                address=address,
                                birth_marks=birth_marks,
                                landmarks=face_mesh,
                                sub_id=unique_id
                            )

                        st.success(
                            "Submission received successfully. Thank you!"
                        )

                    except Exception as e:

                        st.error(
                            f"Database submission failed: {e}"
                        )


# --------------------------------------------------
# VIDEO UPLOAD
# --------------------------------------------------

else:

    extracted_faces = []

    with image_col:

        video_obj = st.file_uploader(
            "Upload video",
            type=["mp4", "mov", "avi"],
            key="user_submission_video"
        )

        if video_obj:

            tmp_path = None

            try:

                with st.spinner("Extracting faces from video..."):

                    suffix = "." + video_obj.name.rsplit(".", 1)[-1]

                    with tempfile.NamedTemporaryFile(
                        delete=False,
                        suffix=suffix
                    ) as tmp:

                        tmp.write(video_obj.getvalue())
                        tmp_path = tmp.name

                    extracted_faces = extract_unique_faces_from_video(
                        tmp_path
                    )

                if not extracted_faces:

                    st.error(
                        "No faces detected in the video.\n\n"
                        "Please upload a video with clear front-facing "
                        "views of the person's face."
                    )

                else:

                    st.success(
                        f"Found {len(extracted_faces)} unique face(s)."
                    )

                    st.caption("Detected faces:")

                    thumb_cols = st.columns(
                        min(len(extracted_faces), 4)
                    )

                    for idx, (_, frame_rgb) in enumerate(extracted_faces):

                        thumb_cols[idx % 4].image(
                            frame_rgb,
                            width=100
                        )

            except Exception as e:

                st.error(f"Video processing error: {e}")

            finally:

                if tmp_path and os.path.exists(tmp_path):
                    os.unlink(tmp_path)


    # --------------------------------------------------
    # VIDEO SUBMISSION FORM
    # --------------------------------------------------

    if extracted_faces:

        with form_col.form(key="video_submission_form"):

            sub_name = st.text_input("Your Name *")

            mobile_number = st.text_input(
                "Your Mobile Number * (10 digits)"
            )

            email = st.text_input("Your Email")

            address = st.text_input(
                "Location where person was seen *"
            )

            birth_marks = st.text_input(
                "Birth Marks / Identifying Features"
            )

            submit_bt = st.form_submit_button(
                f"Submit {len(extracted_faces)} face(s)"
            )

            if submit_bt:

                errors = validate_submission(
                    sub_name,
                    mobile_number,
                    address
                )

                if errors:

                    for err in errors:
                        st.error(err)

                else:

                    count = 0

                    try:

                        with st.spinner("Submitting reports..."):

                            for landmarks, _ in extracted_faces:

                                save_public_submission(
                                    sub_name=sub_name,
                                    mobile_number=mobile_number,
                                    email=email,
                                    address=address,
                                    birth_marks=birth_marks,
                                    landmarks=landmarks
                                )

                                count += 1

                        st.success(
                            f"{count} submission(s) received successfully. "
                            "Thank you!"
                        )

                    except Exception as e:

                        st.error(
                            f"Submission failed after {count} "
                            f"successful record(s): {e}"
                        )


