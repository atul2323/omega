import json
import base64
import datetime
import streamlit as st
from database.db import get_user_documents, delete_document, create_reminder, get_user_reminders, toggle_reminder_completed, delete_reminder
from modules.utils import send_email_notification

def render_document_vault_module(user: dict):
    st.header("🔐 Document Vault & Expiry Reminders")
    st.caption("Centralized, encrypted repository for all your official government certificates, IDs, and deadline alerts.")

    tab1, tab2 = st.tabs(["📁 Stored Documents Vault", "⏰ Deadline & Expiry Reminders"])

    # Tab 1: Documents Vault
    with tab1:
        docs = get_user_documents(user["id"])
        st.subheader(f"Your Saved Documents ({len(docs)})")

        if not docs:
            st.info("No documents stored in your vault yet. Go to **Upload & Extract Docs** to upload your certificates.")
        else:
            cols = st.columns(2)
            for idx, doc in enumerate(docs):
                with cols[idx % 2]:
                    with st.container(border=True):
                        st.markdown(f"### 📄 {doc['doc_type']}")
                        st.write(f"**File Name:** `{doc['file_name']}`")
                        st.write(f"**Uploaded On:** {doc['created_at']}")
                        
                        exp_date = doc.get("expiry_date", "")
                        if exp_date:
                            st.warning(f"⏳ **Expiry Date:** {exp_date}")

                        # Extracted details preview
                        try:
                            extracted = json.loads(doc.get("extracted_json", "{}"))
                            with st.popover("🔍 View Extracted Metadata"):
                                st.json(extracted)
                        except Exception:
                            pass

                        # File Download / Preview
                        b64_data = doc.get("file_base64")
                        if b64_data:
                            try:
                                file_bytes = base64.b64decode(b64_data)
                                st.download_button(
                                    label="⬇️ Download File",
                                    data=file_bytes,
                                    file_name=doc['file_name'],
                                    mime="application/octet-stream",
                                    key=f"dl_{doc['id']}"
                                )
                            except Exception:
                                pass

                        if st.button("🗑️ Delete Document", key=f"del_doc_{doc['id']}", type="secondary"):
                            delete_document(doc['id'], user["id"])
                            st.success("Document deleted.")
                            st.rerun()

    # Tab 2: Reminders & Deadline Tracking
    with tab2:
        st.subheader("⏰ Reminders & Expiry Monitoring")
        
        # Add new reminder form
        with st.expander("➕ Create New Reminder / Expiry Alert", expanded=False):
            with st.form("add_reminder_form"):
                rem_title = st.text_input("Reminder Title", value="Income Certificate Expiry Renewal")
                rem_desc = st.text_area("Description / Action Plan", value="Apply at Tehsildar office or edistrict portal before deadline.")
                due_dt = st.date_input("Due Date", value=datetime.date.today() + datetime.timedelta(days=30))
                rem_type = st.selectbox("Category", ["Document Expiry", "Scheme Application Deadline", "Verification Appointment", "General"])
                
                send_email_chk = st.checkbox("Send Email Notification Alert to me", value=False)
                user_email = st.text_input("Notification Email Address", value="user@example.com")

                save_rem_btn = st.form_submit_button("🔔 Save Reminder", type="primary")

                if save_rem_btn:
                    rem_id = create_reminder(
                        user_id=user["id"],
                        title=rem_title,
                        description=rem_desc,
                        due_date=str(due_dt),
                        reminder_type=rem_type
                    )

                    if send_email_chk and user_email:
                        sent = send_email_notification(
                            to_email=user_email,
                            subject=f"GovTech Reminder Alert: {rem_title}",
                            body=f"Hello {user['name']},\n\nThis is a reminder regarding: {rem_title}\nDue Date: {due_dt}\nDetails: {rem_desc}\n\nSent via Paperwork & Access Inclusion Portal."
                        )
                        if sent:
                            st.success("Email reminder dispatched!")
                        else:
                            st.info("Reminder saved locally (SMTP credentials not configured in secrets).")

                    st.success("Reminder created successfully!")
                    st.rerun()

        # Display Existing Reminders
        reminders = get_user_reminders(user["id"])
        if not reminders:
            st.info("No active reminders set.")
        else:
            for rem in reminders:
                done_icon = "✅" if rem["is_completed"] else "⏳"
                status_str = "COMPLETED" if rem["is_completed"] else "PENDING"
                
                with st.container(border=True):
                    c1, c2, c3 = st.columns([3, 1, 1])
                    with c1:
                        st.markdown(f"#### {done_icon} {rem['title']} (`{rem['reminder_type']}`)")
                        st.write(f"**Due Date:** `{rem['due_date']}` | **Status:** {status_str}")
                        st.write(rem.get("description", ""))
                    with c2:
                        if st.button("Toggle Complete", key=f"tog_{rem['id']}"):
                            toggle_reminder_completed(rem['id'], user["id"])
                            st.rerun()
                    with c3:
                        if st.button("Delete", key=f"del_rem_{rem['id']}"):
                            delete_reminder(rem['id'], user["id"])
                            st.rerun()
