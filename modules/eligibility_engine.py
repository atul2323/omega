import json
from pathlib import Path
import streamlit as st
from modules.utils import call_gemini, TRANSLATIONS

SCHEMES_FILE = Path(__file__).parent.parent / "data" / "schemes.json"

def load_schemes() -> list:
    """Loads schemes from JSON file."""
    if not SCHEMES_FILE.exists():
        return []
    with open(SCHEMES_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def evaluate_scheme_eligibility(user_profile: dict, user_documents: list) -> dict:
    """
    Evaluates user profile and documents against schemes criteria.
    Returns dictionary with keys: 'eligible', 'almost_eligible', 'ineligible'.
    """
    schemes = load_schemes()
    
    # Standardize user values
    user_income = float(user_profile.get("income", 150000))
    user_age = int(user_profile.get("age", 30))
    user_category = str(user_profile.get("category", "General")).upper()
    user_state = str(user_profile.get("state", "Delhi"))
    user_occ = str(user_profile.get("occupation", "Other"))
    user_gender = str(user_profile.get("gender", "All"))

    # Extracted user document types list
    user_doc_types = [d.get("doc_type", "") for d in user_documents]

    eligible = []
    almost_eligible = []
    ineligible = []

    for scheme in schemes:
        criteria = scheme.get("criteria", {})
        reasons_failed = []
        missing_docs = []

        # 1. Income check
        max_income = criteria.get("max_annual_income", 9999999)
        if user_income > max_income:
            income_diff = user_income - max_income
            reasons_failed.append(f"Annual Income (₹{user_income:,.0f}) exceeds the scheme limit of ₹{max_income:,.0f} by ₹{income_diff:,.0f}.")

        # 2. Age check
        min_age = criteria.get("min_age", 0)
        max_age = criteria.get("max_age", 120)
        if user_age < min_age:
            reasons_failed.append(f"Age ({user_age} yrs) is below minimum required age of {min_age} yrs.")
        elif user_age > max_age:
            reasons_failed.append(f"Age ({user_age} yrs) exceeds maximum age limit of {max_age} yrs.")

        # 3. Category check
        allowed_cats = [c.upper() for c in criteria.get("allowed_categories", ["ALL"])]
        if "ALL" not in allowed_cats and user_category not in allowed_cats and "GENERAL BPL" not in allowed_cats:
            reasons_failed.append(f"Category ({user_category}) is not eligible. Required: {', '.join(criteria.get('allowed_categories', []))}.")

        # 4. Gender restriction check
        gender_req = criteria.get("gender_restriction", "All")
        if gender_req != "All" and user_gender.lower() != gender_req.lower():
            reasons_failed.append(f"Scheme is reserved for {gender_req} applicants (User gender: {user_gender}).")

        # 5. Required Documents check
        req_docs = criteria.get("required_documents", [])
        for req_doc in req_docs:
            has_doc = any(req_doc.lower() in d.lower() or d.lower() in req_doc.lower() for d in user_doc_types)
            if not has_doc:
                missing_docs.append(req_doc)

        # Categorization logic
        if len(reasons_failed) == 0 and len(missing_docs) == 0:
            eligible.append({
                "scheme": scheme,
                "status": "Eligible",
                "notes": "You meet all income, age, category, and document requirements!"
            })
        elif len(reasons_failed) == 0 and len(missing_docs) > 0:
            almost_eligible.append({
                "scheme": scheme,
                "status": "Almost Eligible",
                "reasons": [f"Missing Document: {doc}" for doc in missing_docs],
                "missing_docs": missing_docs,
                "notes": f"You match all criteria! Just upload your {', '.join(missing_docs)} to complete application."
            })
        elif len(reasons_failed) == 1 and ("Income" in reasons_failed[0] or len(missing_docs) > 0):
            almost_eligible.append({
                "scheme": scheme,
                "status": "Almost Eligible",
                "reasons": reasons_failed + [f"Missing Document: {doc}" for doc in missing_docs],
                "missing_docs": missing_docs,
                "notes": "Slight income difference or missing supporting document."
            })
        else:
            ineligible.append({
                "scheme": scheme,
                "status": "Ineligible",
                "reasons": reasons_failed,
                "missing_docs": missing_docs,
                "notes": "Criteria not met."
            })

    return {
        "eligible": eligible,
        "almost_eligible": almost_eligible,
        "ineligible": ineligible
    }

def generate_plain_language_eligibility_explanation(scheme_name: str, status: str, reasons: list, lang: str = "English") -> str:
    """Uses Gemini API to generate empathetic vernacular explanation."""
    prompt = f"""
    Explain the following government scheme eligibility result to a low-literacy applicant in simple, friendly, empathetic terms without legal jargon.
    
    Scheme Name: {scheme_name}
    Status: {status}
    Reasons/Missing criteria: {', '.join(reasons) if reasons else 'Fully met'}
    Target Language: {lang}
    
    Provide:
    1. Short summary (2 simple sentences)
    2. What it means for them
    3. Next simple action step to take
    
    Use bullet points and encouraging tone. Keep it under 100 words.
    """
    
    explanation = call_gemini(prompt)
    if explanation:
        return explanation
        
    # Default non-AI fallback
    if status == "Eligible":
        return f"🎉 Great news! You are fully eligible for {scheme_name}. You have met all requirements. Proceed to autofill your form and apply."
    elif status == "Almost Eligible":
        return f"⚠️ You are almost eligible for {scheme_name}! Missing items: {', '.join(reasons)}. Upload these documents to complete your application."
    else:
        return f"❌ Currently you do not meet the criteria for {scheme_name} due to: {', '.join(reasons)}."

def render_eligibility_module(user: dict, user_documents: list):
    st.header("🎯 Government Scheme Eligibility Engine")
    st.caption("Automated rule evaluation comparing your profile and uploaded document vault against official scheme criteria.")

    current_lang = st.session_state.get("app_language", "English")

    # Display active user profile preview
    with st.expander("👤 Active Profile Criteria Evaluated", expanded=False):
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Annual Income", f"₹{user.get('income', 0):,.0f}")
        c2.metric("Age", f"{user.get('age', 0)} yrs")
        c3.metric("Category", user.get('category', 'General'))
        c4.metric("State", user.get('state', 'Delhi'))

    with st.spinner("Evaluating eligibility rules..."):
        results = evaluate_scheme_eligibility(user, user_documents)

    tab1, tab2, tab3 = st.tabs([
        f"✅ Eligible ({len(results['eligible'])})",
        f"⚠️ Almost Eligible ({len(results['almost_eligible'])})",
        f"❌ Ineligible ({len(results['ineligible'])})"
    ])

    # Tab 1: Eligible
    with tab1:
        if not results['eligible']:
            st.info("No fully eligible schemes found based on current profile. Check 'Almost Eligible' tab for schemes with minor missing documents.")
        else:
            for item in results['eligible']:
                scheme = item['scheme']
                with st.container():
                    st.markdown(f"### 🟢 {scheme['name']}")
                    st.write(f"**Department/Domain:** {scheme['category_domain']}")
                    st.write(f"**Benefits:** {scheme['benefits']}")
                    st.write(f"**Description:** {scheme['description']}")
                    
                    if st.button(f"✨ AI Plain Language Explanation ({current_lang})", key=f"ai_exp_e_{scheme['id']}"):
                        exp = generate_plain_language_eligibility_explanation(scheme['name'], "Eligible", [], current_lang)
                        st.info(exp)

                    if st.button(f"✍️ Apply Now for {scheme['id']}", key=f"apply_{scheme['id']}", type="primary"):
                        st.session_state["selected_scheme_for_autofill"] = scheme
                        st.session_state["current_page"] = "Autofill Forms"
                        st.rerun()
                    st.divider()

    # Tab 2: Almost Eligible
    with tab2:
        if not results['almost_eligible']:
            st.info("No almost eligible schemes.")
        else:
            for item in results['almost_eligible']:
                scheme = item['scheme']
                with st.container():
                    st.markdown(f"### 🟡 {scheme['name']}")
                    st.warning(f"**Why Almost Eligible:** {item['notes']}")
                    if item.get("reasons"):
                        st.write("**Specific Requirements Missing:**")
                        for r in item["reasons"]:
                            st.write(f"- {r}")

                    if st.button(f"✨ AI Plain-Language Guide ({current_lang})", key=f"ai_exp_ae_{scheme['id']}"):
                        exp = generate_plain_language_eligibility_explanation(scheme['name'], "Almost Eligible", item.get("reasons", []), current_lang)
                        st.warning(exp)

                    col_a, col_b = st.columns(2)
                    with col_a:
                        if st.button(f"📄 Upload Missing Docs", key=f"up_missing_{scheme['id']}"):
                            st.session_state["current_page"] = "Upload Documents"
                            st.rerun()
                    with col_b:
                        if st.button(f"✍️ Proceed to Form (Override)", key=f"ov_apply_{scheme['id']}"):
                            st.session_state["selected_scheme_for_autofill"] = scheme
                            st.session_state["current_page"] = "Autofill Forms"
                            st.rerun()
                    st.divider()

    # Tab 3: Ineligible
    with tab3:
        if not results['ineligible']:
            st.info("No ineligible schemes.")
        else:
            for item in results['ineligible']:
                scheme = item['scheme']
                with st.container():
                    st.markdown(f"### 🔴 {scheme['name']}")
                    st.error(f"**Disqualification Reasons:**")
                    for r in item["reasons"]:
                        st.write(f"- {r}")

                    if st.button(f"✨ Why Am I Ineligible? (AI Explanation)", key=f"ai_exp_ie_{scheme['id']}"):
                        exp = generate_plain_language_eligibility_explanation(scheme['name'], "Ineligible", item.get("reasons", []), current_lang)
                        st.error(exp)
                    st.divider()
