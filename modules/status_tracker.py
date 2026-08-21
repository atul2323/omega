import json
import streamlit as st
from database.db import get_user_applications, update_application_status

STATUS_PROGRESS_MAP = {
    "Pending": 20,
    "Under Review": 45,
    "Document Verification": 70,
    "Approved": 100,
    "Rejected": 100
}

STATUS_COLOR_MAP = {
    "Pending": "🟡 Pending",
    "Under Review": "🔵 Under Review",
    "Document Verification": "🟠 Document Verification",
    "Approved": "🟢 Approved & Sanctioned",
    "Rejected": "🔴 Rejected"
}

def render_status_tracker_module(user: dict):
    st.header("📊 Application Status Tracker")
    st.caption("Track real-time progress, government department review milestones, and required action items for your submitted scheme applications.")

    apps = get_user_applications(user["id"])

    if not apps:
        st.info("No applications submitted yet. Go to **Autofill & Apply Forms** to submit your first application.")
        return

    st.subheader(f"Your Applications ({len(apps)})")

    for app in apps:
        with st.expander(f"📌 Ref: {app['application_ref']} — {app['scheme_name']} ({app['status']})", expanded=True):
            col1, col2 = st.columns([2, 1])

            with col1:
                st.write(f"**Application Reference ID:** `{app['application_ref']}`")
                st.write(f"**Submission Date:** {app['submitted_at']}")
                st.write(f"**Current Status:** {STATUS_COLOR_MAP.get(app['status'], app['status'])}")
                
                # Visual Stepper Progress Bar
                progress_val = STATUS_PROGRESS_MAP.get(app['status'], 50)
                st.progress(progress_val / 100.0)
                
                # Status milestone indicator
                c_a, c_b, c_c, c_d = st.columns(4)
                c_a.markdown("**1. Submitted** ✅")
                c_b.markdown(f"**2. Review** {'✅' if progress_val >= 45 else '⏳'}")
                c_c.markdown(f"**3. Verification** {'✅' if progress_val >= 70 else '⏳'}")
                c_d.markdown(f"**4. Decision** {'✅' if progress_val == 100 else '⏳'}")

                st.markdown(f"**Official Notes:** {app.get('notes', 'Application under standard processing.')}")
                st.markdown(f"**Next Steps:** {app.get('next_steps', 'Wait for district authority verification.')}")

                # Display submitted form details
                try:
                    form_data = json.loads(app["form_data_json"])
                    with st.popover("👁️ View Submitted Form Data"):
                        st.json(form_data)
                except Exception:
                    pass

            with col2:
                st.markdown("#### 🛠️ Demo Controls: Update Status")
                st.caption("Change status for presentation & demo evaluation purposes:")
                
                new_status = st.selectbox(
                    "Set New Status",
                    ["Pending", "Under Review", "Document Verification", "Approved", "Rejected"],
                    index=["Pending", "Under Review", "Document Verification", "Approved", "Rejected"].index(app['status']) if app['status'] in ["Pending", "Under Review", "Document Verification", "Approved", "Rejected"] else 1,
                    key=f"status_sel_{app['id']}"
                )

                new_notes = st.text_input("Update Note", value=app.get("notes") or "Updated via portal admin demo panel", key=f"notes_{app['id']}")
                new_steps = st.text_area("Next Steps Instructions", value=app.get("next_steps") or "Visit nearest Gram Panchayat office with original Aadhaar.", key=f"steps_{app['id']}", height=80)

                if st.button("💾 Save Status Update", key=f"btn_up_{app['id']}", type="secondary"):
                    update_application_status(app['id'], new_status, new_notes, new_steps)
                    st.success("Status updated successfully!")
                    st.rerun()
