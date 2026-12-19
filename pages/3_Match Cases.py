import os
import traceback

import streamlit as st

from pages.helper import db_queries, match_algo, emailer

DISTANCE_THRESHOLD = 3.0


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
        st.subheader("Potential Match: Missing Person")

        data_col, image_col = st.columns([2, 1])
        labels = ["Name", "Mobile", "Email", "Age", "Last Seen", "Birth Marks"]
        for label, value in zip(labels, case_details):
            data_col.write(f"**{label}:** {value if value is not None else 'N/A'}")

        if confidence is not None:
            data_col.markdown("### Relative match score")
            data_col.progress(
                int(round(confidence)),
                text=f"{confidence:.1f}% (distance-based; not a probability)",
            )
        if distance is not None:
            data_col.caption(f"Face-mesh distance: {distance:.6f}")

        data_col.write(f"**Registered Case ID:** {registered_case_id}")
        data_col.write(f"**Public Submission ID:** {public_case_id}")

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

        st.warning(
            "A similarity result is only a lead. Verify the person's identity manually "
            "using reliable evidence before confirming."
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

if not st.session_state.get("login_status", False):
    st.error("You don't have access to this page.")
else:
    user = st.session_state.get("user")
    is_admin = str(st.session_state.get("role", "")).lower() == "admin"

    st.title("Check for Match")
    st.write("Compare registered missing-person cases with public submissions.")

    if not is_admin:
        st.warning("Only administrators can perform matching.")
    else:
        st.divider()

        if st.button(
            "Refresh and Find Matches",
            type="primary",
            use_container_width=True,
        ):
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
            st.divider()
            st.subheader("Potential Matching Results")
            st.caption(
                "These are candidate matches, not confirmed identities. "
                "Review each result before changing a case status."
            )
            st.write(f"Registered cases with potential matches: {len(results)}")

            for registered_case_id, public_cases in results.items():
                st.divider()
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
                    st.divider()
        elif "match_results" in st.session_state and st.session_state.get("match_message"):
            st.info(st.session_state["match_message"])
        else:
            st.info("Click Refresh and Find Matches to start matching.")
