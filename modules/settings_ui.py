import streamlit as st
from modules.utils import get_gemini_api_key
from database.db import update_user_profile

def render_settings_module(user: dict):
    st.header("⚙️ Accessibility, Language & System Settings")
    st.caption("Customize display options, manage your profile, and configure AI credentials.")

    tab1, tab2, tab3 = st.tabs(["♿ Accessibility & Language", "👤 Edit Profile", "🔑 Gemini AI Configuration"])

    # Tab 1: Accessibility & Language
    with tab1:
        st.subheader("1. Display Accessibility Settings")
        
        high_contrast = st.toggle("High Contrast Mode (Yellow on Black for Visually Impaired)", value=st.session_state.get("high_contrast_mode", False))
        large_font = st.toggle("Large Font Mode (Increased Legibility)", value=st.session_state.get("large_font_mode", False))

        if high_contrast != st.session_state.get("high_contrast_mode", False):
            st.session_state["high_contrast_mode"] = high_contrast
            st.rerun()

        if large_font != st.session_state.get("large_font_mode", False):
            st.session_state["large_font_mode"] = large_font
            st.rerun()

        st.subheader("2. Language Preference")
        selected_lang = st.selectbox(
            "App Vernacular Language",
            ["English", "Hindi (हिन्दी)", "Tamil (தமிழ்)", "Telugu (తెలుగు)", "Bengali (বাংলা)", "Marathi (मराठी)", "Gujarati (ગુજરાતી)", "Kannada (ಕನ್ನಡ)"],
            index=["English", "Hindi (हिन्दी)", "Tamil (தமிழ்)", "Telugu (తెలుగు)", "Bengali (বাংলা)", "Marathi (मराठी)", "Gujarati (ગુજરાતી)", "Kannada (ಕನ್ನಡ)"].index(st.session_state.get("app_language", "English")) if st.session_state.get("app_language") in ["English", "Hindi (हिन्दी)", "Tamil (தமிழ்)", "Telugu (తెలుగు)", "Bengali (বাংলা)", "Marathi (मराठी)", "Gujarati (ગુજરાતી)", "Kannada (ಕನ್ನಡ)"] else 0
        )

        if selected_lang != st.session_state.get("app_language"):
            st.session_state["app_language"] = selected_lang
            st.success(f"App language updated to {selected_lang}")
            st.rerun()

    # Tab 2: User Profile
    with tab2:
        st.subheader("Update User Profile Attributes")
        with st.form("edit_profile_form"):
            p_name = st.text_input("Name", value=user.get("name", ""))
            p_phone = st.text_input("Phone Number", value=user.get("phone", ""))
            p_income = st.number_input("Annual Family Income (₹)", min_value=0, value=int(user.get("income", 150000)))
            p_age = st.number_input("Age", min_value=1, max_value=120, value=int(user.get("age", 30)))
            p_cat = st.selectbox("Category", ["General", "OBC", "SC", "ST", "EWS"], index=["General", "OBC", "SC", "ST", "EWS"].index(user.get("category", "General")) if user.get("category") in ["General", "OBC", "SC", "ST", "EWS"] else 0)
            p_state = st.text_input("State", value=user.get("state", "Delhi"))
            p_occ = st.selectbox("Occupation", ["Farmer", "Agricultural Worker", "Small Business Owner", "Artisan", "Unskilled Worker", "Student", "Homemaker", "Other"], index=0)

            save_p_btn = st.form_submit_button("💾 Save Profile Changes", type="primary")

            if save_p_btn:
                update_user_profile(
                    user_id=user["id"],
                    name=p_name,
                    phone=p_phone,
                    income=p_income,
                    age=p_age,
                    category=p_cat,
                    state=p_state,
                    occupation=p_occ
                )
                st.success("Profile updated successfully!")
                st.rerun()

    # Tab 3: Gemini API Config
    with tab3:
        st.subheader("Google Gemini API Credentials")
        
        current_key = get_gemini_api_key()
        if current_key:
            masked_key = current_key[:6] + "..." + current_key[-4:] if len(current_key) > 10 else "***"
            st.success(f"✅ Active Gemini API Key Detected: `{masked_key}`")
        else:
            st.warning("⚠️ No Gemini API Key found in environment variables or `.streamlit/secrets.toml`.")

        user_key = st.text_input("Enter/Override Gemini API Key", type="password", value=st.session_state.get("user_gemini_key", ""))
        
        if st.button("💾 Save Custom API Key", type="primary"):
            st.session_state["user_gemini_key"] = user_key.strip()
            st.success("Custom Gemini API Key saved to session!")
            st.rerun()

        st.caption("Note: You can get a free Gemini API key from Google AI Studio (https://aistudio.google.com).")
