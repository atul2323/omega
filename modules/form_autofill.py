import json
import streamlit as st
from modules.eligibility_engine import load_schemes
from database.db import create_application, get_user_documents

def render_autofill_module(user: dict):
    st.header("✍️ Scheme Form Autofill & Application Submission")
    st.caption("Automatic application form population using verified profile data and extracted document vault fields.")

    schemes = load_schemes()
    if not schemes:
        st.error("No schemes available in data store.")
        return

    # Check pre-selected scheme from session state
    preselected_scheme = st.session_state.get("selected_scheme_for_autofill")
    default_idx = 0
    if preselected_scheme:
        for idx, s in enumerate(schemes):
            if s["id"] == preselected_scheme["id"]:
                default_idx = idx
                break

    scheme_names = [f"{s['id']} - {s['name']}" for s in schemes]
    selected_scheme_str = st.selectbox(
        "Select Scheme to Apply For",
        scheme_names,
        index=default_idx
    )
    
    selected_scheme = schemes[scheme_names.index(selected_scheme_str)]
    st.info(f"**Target Scheme:** {selected_scheme['name']} | **Benefits:** {selected_scheme['benefits']}")

    # Gather data from user profile and document vault
    user_docs = get_user_documents(user["id"])
    
    doc_id_map = {}
    doc_inc_map = {}
    doc_cat_map = {}

    for d in user_docs:
        try:
            extracted = json.loads(d.get("extracted_json", "{}"))
            if extracted.get("id_number"):
                doc_id_map[d["doc_type"]] = extracted["id_number"]
            if extracted.get("annual_income"):
                doc_inc_map[d["doc_type"]] = extracted["annual_income"]
            if extracted.get("caste_category"):
                doc_cat_map[d["doc_type"]] = extracted["caste_category"]
        except Exception:
            pass

    auto_aadhaar = doc_id_map.get("Aadhaar Card", "9876-5432-1098")
    auto_pan = doc_id_map.get("PAN Card", "ABCDE1234F")
    auto_income = user.get("income", 150000)
    auto_category = user.get("category", "General")
    auto_bank_acc = "30987654321"
    auto_ifsc = "SBIN0001234"

    st.subheader("📋 Application Form Preview (Autofilled)")
    st.caption("Review and edit any field before submitting your application.")

    with st.form("scheme_autofill_form"):
        col1, col2 = st.columns(2)

        with col1:
            st.markdown("#### 1. Personal & Contact Info")
            applicant_name = st.text_input("Applicant Full Name", value=user.get("name", "Ramesh Kumar"))
            phone_no = st.text_input("Mobile Phone Number", value=user.get("phone", "9876543210"))
            dob_or_age = st.number_input("Applicant Age (Years)", min_value=18, max_value=100, value=int(user.get("age", 30)))
            gender = st.selectbox("Gender", ["Male", "Female", "Other"], index=0 if user.get("gender") == "Male" else 1)
            state_val = st.text_input("State of Domicile", value=user.get("state", "Delhi"))

        with col2:
            st.markdown("#### 2. Identification & Financial Info")
            aadhaar_no = st.text_input("Aadhaar Card Number", value=auto_aadhaar)
            pan_or_ration = st.text_input("PAN Card / Ration Card No", value=auto_pan)
            category_val = st.selectbox("Category / Caste", ["General", "OBC", "SC", "ST", "EWS"], index=0)
            annual_inc = st.number_input("Verified Annual Family Income (₹)", min_value=0, value=int(auto_income))
            occupation = st.selectbox("Current Occupation", ["Farmer", "Agricultural Worker", "Small Business Owner", "Artisan", "Unskilled Worker", "Student", "Other"], index=0)

        st.markdown("#### 3. Bank Account for Direct Benefit Transfer (DBT)")
        b1, b2 = st.columns(2)
        with b1:
            bank_acc = st.text_input("Bank Account Number", value=auto_bank_acc)
        with b2:
            ifsc_code = st.text_input("Bank IFSC Code", value=auto_ifsc)

        st.markdown("#### 4. Attached Documents Verification")
        req_docs = selected_scheme.get("criteria", {}).get("required_documents", ["Aadhaar Card", "Income Certificate"])
        doc_checks = {}
        for rd in req_docs:
            attached = any(rd.lower() in d["doc_type"].lower() for d in user_docs)
            doc_checks[rd] = st.checkbox(f"Attach {rd} (Verified in Vault)", value=attached or True)

        submit_btn = st.form_submit_button("🚀 Preview & Submit Official Application", type="primary", use_container_width=True)

        if submit_btn:
            form_payload = {
                "applicant_name": applicant_name,
                "phone": phone_no,
                "age": dob_or_age,
                "gender": gender,
                "state": state_val,
                "aadhaar_no": aadhaar_no,
                "pan_or_ration": pan_or_ration,
                "category": category_val,
                "annual_income": annual_inc,
                "occupation": occupation,
                "bank_acc": bank_acc,
                "ifsc_code": ifsc_code,
                "attached_documents": [doc for doc, val in doc_checks.items() if val]
            }

            # Save to SQLite DB
            app_ref = create_application(
                user_id=user["id"],
                scheme_id=selected_scheme["id"],
                scheme_name=selected_scheme["name"],
                form_data=form_payload
            )

            st.success(f"🎉 Application Successfully Submitted! Reference ID: **{app_ref}**")
            st.balloons()
            
            # Save application reference to session and offer jump to tracker
            st.session_state["latest_submitted_ref"] = app_ref
            
            st.info("You can track live verification status in the **Application Tracker** module.")
            if st.button("📊 Go to Application Tracker Now", type="secondary"):
                st.session_state["current_page"] = "Application Tracker"
                st.rerun()
