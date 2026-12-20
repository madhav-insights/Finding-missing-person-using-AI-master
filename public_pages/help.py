import streamlit as st

from pages.helper import db_queries


left, right = st.columns(2, gap="large")

# ---------------------------- LEFT ----------------------------

with left:

    with st.container(border=True):
        st.markdown('<div class="card-title">🚨 Emergency contacts (India)</div>', unsafe_allow_html=True)
        st.markdown(
            """
- **Police / Emergency:** 112
- **Childline (children in need):** 1098

If someone is missing, contact the police first. Only officers can register a case in this system.
            """
        )

    with st.container(border=True):
        st.markdown('<div class="card-title">💡 Tips for a good photo or video</div>', unsafe_allow_html=True)
        st.markdown(
            """
- Use a front-facing view with good lighting.
- Make sure the face is fully visible: no sunglasses, mask or heavy shadow.
- Avoid group photos. In a video, keep the face in view for a few seconds.
- Photos and videos should show a real sighting. Please do not upload edited images.
            """
        )

    with st.container(border=True):
        st.markdown('<div class="card-title">🔎 Check my report</div>', unsafe_allow_html=True)
        st.caption("Enter the reference ID you received after submitting a sighting.")

        ref_id = st.text_input("Reference ID", placeholder="Paste your reference ID", key="help_ref")

        if st.button("Check", key="help_check"):
            if not ref_id.strip():
                st.warning("Please enter a reference ID.")
            else:
                try:
                    rows = db_queries.get_public_case_detail(ref_id.strip())
                except Exception:
                    rows = None

                if rows:
                    st.success("✅ Your report was received and is saved. An officer will review it.")
                else:
                    st.info("No report found with that ID. Check that you copied it completely.")

# ---------------------------- RIGHT ----------------------------

with right:

    with st.container(border=True):
        st.markdown('<div class="card-title">What happens after I report?</div>', unsafe_allow_html=True)
        st.markdown(
            '<div class="step"><div class="step-num">1</div><div>Your report is saved securely.</div></div>'
            '<div class="step"><div class="step-num">2</div>'
            "<div>The system compares the face with registered cases.</div></div>"
            '<div class="step"><div class="step-num">3</div>'
            "<div>An officer verifies any possible match before taking action.</div></div>",
            unsafe_allow_html=True,
        )

    with st.container(border=True):
        st.markdown('<div class="card-title">Frequently Asked Questions</div>', unsafe_allow_html=True)

        with st.expander("Is my mobile number shown publicly?"):
            st.write(
                "No. This portal never shows reporters' details or the families' contact details. "
                "Your details are visible only to the officers who review reports."
            )

        with st.expander("What is shown about each missing person?"):
            st.write(
                "Only the photo, name, age, city, last seen place, birth marks, "
                "registration date and status (Pending or Found)."
            )

        with st.expander("Can I upload a video?"):
            st.write(
                "Yes. Choose Video on the Report Sighting page. Faces found in the video "
                "are extracted and each one is submitted as a separate report."
            )

        with st.expander("Why was no face detected?"):
            st.write(
                "The face may be too small, turned away, covered or in poor light. "
                "Try a clearer, front-facing photo."
            )

        with st.expander("What do Pending and Found mean?"):
            st.write(
                "Pending means the person has not been found yet. Found means an officer "
                "has verified a match and confirmed the person."
            )

        with st.expander("Is a match automatic?"):
            st.write(
                "No. The system only suggests a possible match. An officer must verify "
                "it with reliable evidence before any case is marked as found."
            )
