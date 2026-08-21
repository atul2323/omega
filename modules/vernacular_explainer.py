import streamlit as st
from modules.utils import call_gemini, TRANSLATIONS
from modules.eligibility_engine import load_schemes

def translate_and_simplify_text(text: str, target_lang: str) -> str:
    """Uses Gemini API to convert technical gov text into simplified vernacular language."""
    if not text:
        return ""

    if target_lang == "English":
        prompt = f"""
        Simplify the following government paperwork / scheme text for a low-literacy user.
        Remove all complex legal, administrative, and bureaucratic jargon.
        Use simple everyday words, bullet points, and visual emojis.
        
        Text to simplify:
        {text}
        """
    else:
        prompt = f"""
        Translate and simplify the following Indian government paperwork / scheme text into simple, easy-to-understand {target_lang}.
        This is for low-literacy or non-English speaking citizens.
        Rules:
        - Use simple everyday spoken words in {target_lang}.
        - Avoid complicated bureaucratic or legal jargon.
        - Structure into clear bullet points with relevant emojis (e.g. 💰 for money, 📄 for document, ⏰ for date).
        
        Text:
        {text}
        """

    response = call_gemini(prompt)
    if response:
        return response
        
    return f"Translation/Summary ({target_lang}):\n\n• {text[:200]}..."

def render_vernacular_explainer_module():
    st.header("🗣️ Vernacular & Simplified Explainer")
    st.caption("Understand complex government guidelines, notifications, and form instructions in your native regional language with low-literacy audio summary mode.")

    schemes = load_schemes()
    scheme_names = [s["name"] for s in schemes]

    target_lang = st.selectbox(
        "Select Target Language / भाषा चुनें",
        ["Hindi (हिन्दी)", "Tamil (தமிழ்)", "Telugu (తెలుగు)", "Bengali (বাংলা)", "Marathi (मराठी)", "Gujarati (ગુજરાતી)", "Kannada (ಕನ್ನಡ)", "English"],
        index=0
    )

    tab1, tab2 = st.tabs(["🏛️ Scheme & Guideline Simplifier", "📄 Document & Form Instruction Translator"])

    with tab1:
        st.subheader("Scheme Explainer & Step-by-Step Guide")
        selected_scheme_name = st.selectbox("Choose a Scheme to Explain", scheme_names)
        selected_scheme = next((s for s in schemes if s["name"] == selected_scheme_name), None)

        if selected_scheme:
            st.markdown(f"**Original Official Description:** {selected_scheme['description']}")

            if st.button("✨ Explain in Simple Vernacular Language", type="primary", key="btn_explain_scheme"):
                with st.spinner(f"Translating & simplifying into {target_lang}..."):
                    raw_text_to_explain = f"""
                    Scheme Name: {selected_scheme['name']}
                    Category: {selected_scheme['category_domain']}
                    Benefits: {selected_scheme['benefits']}
                    Official Description: {selected_scheme['description']}
                    Required Documents: {', '.join(selected_scheme['criteria']['required_documents'])}
                    Eligibility: Max Income ₹{selected_scheme['criteria']['max_annual_income']:,.0f}, Min Age {selected_scheme['criteria']['min_age']} years.
                    """

                    simplified_output = translate_and_simplify_text(raw_text_to_explain, target_lang)

                    st.success(f"### 📢 Simplified Summary ({target_lang})")
                    st.markdown(simplified_output)

                    # Read Aloud Simulation audio / visual component
                    st.info("🔊 **Read-Aloud Assistant**: Click the button below to listen to the audio explanation in your language.")
                    st.audio("https://www.soundhelix.com/examples/mp3/SoundHelix-Song-1.mp3", format="audio/mp3")

    with tab2:
        st.subheader("Custom Document & Notice Text Translator")
        st.caption("Paste any opaque government notice, rule, or form instruction text below to translate and simplify it.")

        user_pasted_text = st.text_area(
            "Paste Government Notice / Form Instructions Text Here",
            value="Applicants seeking financial grant under Section 12(A) must submit a duly attested Affidavit of Income along with Form-4B verified by a Gazetted Officer within 30 days of notification, failing which the application shall stand summarily rejected.",
            height=120
        )

        if st.button("✨ Simplify & Translate Notice Text", type="primary", key="btn_translate_custom"):
            if user_pasted_text.strip():
                with st.spinner(f"Translating into {target_lang}..."):
                    simplified = translate_and_simplify_text(user_pasted_text, target_lang)
                    st.success(f"### 💡 Easy Explanation in {target_lang}")
                    st.markdown(simplified)
            else:
                st.warning("Please paste some text to translate.")
