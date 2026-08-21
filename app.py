import streamlit as st

# Set page config as very first Streamlit command
st.set_page_config(
    page_title="Paperwork & Access — GovTech Inclusion Portal",
    page_icon="🏛️",
    layout="wide",
    initial_sidebar_state="expanded"
)

from database.db import get_or_create_user, get_user_documents, get_user_applications, get_user_reminders
from modules.utils import TRANSLATIONS, inject_accessibility_css, get_gemini_api_key
from modules.ocr_extraction import render_ocr_module
from modules.eligibility_engine import render_eligibility_module, load_schemes
from modules.form_autofill import render_autofill_module
from modules.vernacular_explainer import render_vernacular_explainer_module
from modules.status_tracker import render_status_tracker_module
from modules.document_vault import render_document_vault_module
from modules.settings_ui import render_settings_module

def main():
    # Initialize Session State Variables
    if "app_language" not in st.session_state:
        st.session_state["app_language"] = "English"
    if "high_contrast_mode" not in st.session_state:
        st.session_state["high_contrast_mode"] = False
    if "large_font_mode" not in st.session_state:
        st.session_state["large_font_mode"] = False
    if "current_page" not in st.session_state:
        st.session_state["current_page"] = "Home"

    # Inject Accessibility CSS
    inject_accessibility_css(
        high_contrast=st.session_state["high_contrast_mode"],
        large_font=st.session_state["large_font_mode"]
    )

    lang_dict = TRANSLATIONS.get(st.session_state["app_language"], TRANSLATIONS["English"])

    # Sidebar Navigation & Settings
    with st.sidebar:
        st.title("🏛️ GovTech Access")
        st.caption("Paperwork & Public Service Inclusion Portal")
        st.divider()

        # Language Selector
        selected_lang = st.selectbox(
            f"🌐 {lang_dict['select_language']}",
            list(TRANSLATIONS.keys()),
            index=list(TRANSLATIONS.keys()).index(st.session_state["app_language"])
        )
        if selected_lang != st.session_state["app_language"]:
            st.session_state["app_language"] = selected_lang
            st.rerun()

        st.divider()

        # User Authentication Simulation
        st.subheader("👤 User Profile Session")
        user_name = st.text_input("Name", value=st.session_state.get("user_name", "Ramesh Kumar"))
        user_phone = st.text_input("Mobile No", value=st.session_state.get("user_phone", "9876543210"))
        
        if st.button("Enter / Switch Profile", use_container_width=True):
            st.session_state["user_name"] = user_name
            st.session_state["user_phone"] = user_phone
            st.success("Profile Loaded!")
            st.rerun()

        # Load active user from SQLite DB
        active_user = get_or_create_user(
            name=user_name,
            phone=user_phone,
            income=150000,
            age=32,
            category="OBC",
            state="Delhi",
            occupation="Farmer"
        )
        st.session_state["active_user"] = active_user

        st.divider()

        # Navigation Options
        st.subheader("📌 Navigation")
        nav_options = [
            f"🏠 {lang_dict['home']}",
            f"📄 {lang_dict['upload_doc']}",
            f"🎯 {lang_dict['check_eligibility']}",
            f"✍️ {lang_dict['autofill_forms']}",
            f"🗣️ Vernacular Explainer",
            f"📊 {lang_dict['app_tracker']}",
            f"🔐 {lang_dict['doc_vault']}",
            f"⚙️ {lang_dict['settings']}"
        ]

        # Map internal page names
        page_map = {
            f"🏠 {lang_dict['home']}": "Home",
            f"📄 {lang_dict['upload_doc']}": "Upload Documents",
            f"🎯 {lang_dict['check_eligibility']}": "Check Eligibility",
            f"✍️ {lang_dict['autofill_forms']}": "Autofill Forms",
            f"🗣️ Vernacular Explainer": "Vernacular Explainer",
            f"📊 {lang_dict['app_tracker']}": "Application Tracker",
            f"🔐 {lang_dict['doc_vault']}": "Document Vault",
            f"⚙️ {lang_dict['settings']}": "Settings"
        }

        current_nav_index = 0
        current_p_name = st.session_state.get("current_page", "Home")
        for idx, (label, internal_name) in enumerate(page_map.items()):
            if internal_name == current_p_name:
                current_nav_index = idx
                break

        selected_nav = st.radio(
            "Go to Module:",
            nav_options,
            index=current_nav_index
        )

        st.session_state["current_page"] = page_map[selected_nav]

        st.divider()

        # Quick Accessibility Toggles
        st.subheader("♿ Quick Controls")
        hc_check = st.checkbox("⚡ High Contrast", value=st.session_state["high_contrast_mode"])
        if hc_check != st.session_state["high_contrast_mode"]:
            st.session_state["high_contrast_mode"] = hc_check
            st.rerun()

        lf_check = st.checkbox("🔤 Large Font", value=st.session_state["large_font_mode"])
        if lf_check != st.session_state["large_font_mode"]:
            st.session_state["large_font_mode"] = lf_check
            st.rerun()

        # Gemini API Key Status Badge
        api_key = get_gemini_api_key()
        if api_key:
            st.sidebar.caption("✨ Gemini AI: Active")
        else:
            st.sidebar.caption("⚠️ Gemini AI: No Key Set")

    # Main Body Header
    st.title(lang_dict["app_title"])
    st.caption(lang_dict["app_subtitle"])
    st.divider()

    # Route Page Modules
    active_page = st.session_state["current_page"]
    user_docs = get_user_documents(active_user["id"])

    if active_page == "Home":
        render_home_page(active_user, user_docs)
    elif active_page == "Upload Documents":
        render_ocr_module(active_user)
    elif active_page == "Check Eligibility":
        render_eligibility_module(active_user, user_docs)
    elif active_page == "Autofill Forms":
        render_autofill_module(active_user)
    elif active_page == "Vernacular Explainer":
        render_vernacular_explainer_module()
    elif active_page == "Application Tracker":
        render_status_tracker_module(active_user)
    elif active_page == "Document Vault":
        render_document_vault_module(active_user)
    elif active_page == "Settings":
        render_settings_module(active_user)

def render_home_page(user: dict, user_docs: list):
    user_apps = get_user_applications(user["id"])
    user_rems = get_user_reminders(user["id"])
    schemes = load_schemes()

    st.markdown("""
    ### 🤝 Empowering Every Citizen with Transparent Government Access
    This platform breaks down literacy, language, and administrative barriers to public services.
    Using **OCR**, **Rules-Based Eligibility AI**, **Autofill**, and **Vernacular Explanations**, citizens can navigate complex government paperwork effortlessly.
    """)

    # Quick Metrics Row
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Supported Schemes", f"{len(schemes)} Active")
    c2.metric("Saved Vault Docs", len(user_docs))
    c3.metric("Applications Submitted", len(user_apps))
    c4.metric("Pending Reminders", len([r for r in user_rems if not r["is_completed"]]))

    st.divider()

    # Quick Action Cards
    st.subheader("⚡ Quick Assistance Actions")
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        with st.container(border=True):
            st.markdown("### 📄 1. Upload Doc")
            st.caption("Upload Aadhaar, Income or Caste certificates to extract details.")
            if st.button("Start OCR Upload", key="home_nav_ocr", use_container_width=True):
                st.session_state["current_page"] = "Upload Documents"
                st.rerun()

    with col2:
        with st.container(border=True):
            st.markdown("### 🎯 2. Check Eligibility")
            st.caption("Find which government schemes you qualify for automatically.")
            if st.button("Run Eligibility Engine", key="home_nav_elig", use_container_width=True):
                st.session_state["current_page"] = "Check Eligibility"
                st.rerun()

    with col3:
        with st.container(border=True):
            st.markdown("### ✍️ 3. Autofill Form")
            st.caption("Auto-populate official scheme forms in 1 click.")
            if st.button("Open Form Autofill", key="home_nav_auto", use_container_width=True):
                st.session_state["current_page"] = "Autofill Forms"
                st.rerun()

    with col4:
        with st.container(border=True):
            st.markdown("### 🗣️ 4. Vernacular Explainer")
            st.caption("Translate & hear scheme rules in your native language.")
            if st.button("Open Vernacular Tool", key="home_nav_vern", use_container_width=True):
                st.session_state["current_page"] = "Vernacular Explainer"
                st.rerun()

    st.divider()

    # Supported Regional Languages Banner
    st.subheader("🌐 Supported Regional Languages")
    st.markdown("""
    | Language | Native Script | Audio & AI Simplification Support |
    |---|---|---|
    | **Hindi** | हिन्दी | Full Vernacular Translation & Read-Aloud |
    | **Tamil** | தமிழ் | Full Vernacular Translation & Read-Aloud |
    | **Telugu** | తెలుగు | Full Vernacular Translation & Read-Aloud |
    | **Bengali** | বাংলা | Full Vernacular Translation & Read-Aloud |
    | **Marathi** | मराठी | Full Vernacular Translation & Read-Aloud |
    | **Gujarati** | ગુજરાતી | Full Vernacular Translation & Read-Aloud |
    | **Kannada** | ಕನ್ನಡ | Full Vernacular Translation & Read-Aloud |
    | **English** | Plain English | Low-Literacy Simplified Summaries |
    """)

if __name__ == "__main__":
    main()
