import os
import smtplib
import base64
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import streamlit as st
import google.generativeai as genai

# Language Translations dictionary for UI Labels
TRANSLATIONS = {
    "English": {
        "app_title": "Paperwork & Access — GovTech Inclusion Portal",
        "app_subtitle": "Making Government Schemes & Paperwork Transparent and Accessible for Everyone",
        "home": "Home / Overview",
        "upload_doc": "Upload & Extract Docs (OCR)",
        "check_eligibility": "Check Scheme Eligibility",
        "autofill_forms": "Autofill & Apply Forms",
        "app_tracker": "Application Tracker",
        "doc_vault": "Document Vault & Reminders",
        "settings": "Accessibility & Settings",
        "login_title": "User Profile Login",
        "login_btn": "Enter Portal",
        "select_language": "Select Language / भाषा चुनें",
        "high_contrast": "High Contrast Mode",
        "large_font": "Large Font Mode",
        "api_key_placeholder": "Gemini API Key Active",
        "eligible": "Eligible",
        "almost_eligible": "Almost Eligible",
        "ineligible": "Ineligible",
        "read_aloud_summary": "Simplified Read-Aloud Summary",
    },
    "Hindi (हिन्दी)": {
        "app_title": "कागजी कार्रवाई और पहुंच — सरकारी सेवा समावेश पोर्टल",
        "app_subtitle": "सभी के लिए सरकारी योजनाओं और दस्तावेजों को सरल और सुलभ बनाना",
        "home": "मुख्य पृष्ठ / विवरण",
        "upload_doc": "दस्तावेज़ अपलोड और ओसीआर (OCR)",
        "check_eligibility": "योजना पात्रता की जांच करें",
        "autofill_forms": "फॉर्म स्वतः भरें (Autofill)",
        "app_tracker": "आवेदन स्थिति ट्रैकर",
        "doc_vault": "दस्तावेज़ तिजोरी और अनुस्मारक",
        "settings": "सुगमता और सेटिंग्स",
        "login_title": "उपयोगकर्ता प्रोफ़ाइल लॉगिन",
        "login_btn": "पोर्टल में प्रवेश करें",
        "select_language": "भाषा चुनें",
        "high_contrast": "उच्च कंट्रास्ट मोड",
        "large_font": "बड़ा फ़ॉन्ट मोड",
        "api_key_placeholder": "सक्रिय जेमिनी एपीआई कुंजी",
        "eligible": "पात्र (योग्य)",
        "almost_eligible": "लगभग पात्र",
        "ineligible": "अपात्र",
        "read_aloud_summary": "सरलीकृत वाचन (Read-Aloud) सारांश",
    },
    "Tamil (தமிழ்)": {
        "app_title": "ஆவணங்கள் மற்றும் அணுகல் — அரசு திட்ட போர்டல்",
        "app_subtitle": "அனைவருக்கும் அரசு திட்டங்கள் மற்றும் ஆவணங்களை எளிதாக்குகிறது",
        "home": "முகப்பு / கண்ணோட்டம்",
        "upload_doc": "ஆவணங்களை பதிவேற்று (OCR)",
        "check_eligibility": "தகுதியை சரிபார்க்கவும்",
        "autofill_forms": "படிவங்களை தானாக நிரப்பவும்",
        "app_tracker": "விண்ணப்ப கண்காணிப்பு",
        "doc_vault": "ஆவண பெட்டகம் & நினைவூட்டல்கள்",
        "settings": "அமைப்புகள்",
        "login_title": "பயனர் சுயவிவரம்",
        "login_btn": "உள்நுழைக",
        "select_language": "மொழியைத் தேர்ந்தெடுக்கவும்",
        "high_contrast": "உயர் மாறுபட்ட பயன்முறை",
        "large_font": "பெரிய எழுத்துரு பயன்முறை",
        "api_key_placeholder": "ஜெமினி API விசை செயலில் உள்ளது",
        "eligible": "தகுதியுடையவர்",
        "almost_eligible": "கிட்டத்தட்ட தகுதியுடையவர்",
        "ineligible": "தகுதியற்றவர்",
        "read_aloud_summary": "எளிமையான வாசிப்பு சுருக்கம்",
    },
    "Telugu (తెలుగు)": {
        "app_title": "డాక్యుమెంట్లు & యాక్సెస్ — ప్రభుత్వ పథకాల పోర్టల్",
        "app_subtitle": "ప్రభుత్వ పథకాలను మరియు పత్రాలను అందరికీ సులభంగా అందించడం",
        "home": "హోమ్‌ పేజీ",
        "upload_doc": "పత్రాలను అప్‌లోడ్ చేయండి (OCR)",
        "check_eligibility": "అర్హతను సరిచూడండి",
        "autofill_forms": "ఫారమ్‌ను ఆటోఫిల్ చేయండి",
        "app_tracker": "దరఖాస్తు ట్రాకర్",
        "doc_vault": "డాక్యుమెంట్ వాల్ట్ & రిమైండర్లు",
        "settings": "సెట్టింగ్‌లు",
        "login_title": "యూజర్ ప్రొఫైల్",
        "login_btn": "ప్రవేశించండి",
        "select_language": "భాషను ఎంచుకోండి",
        "high_contrast": "హై కాంట్రాస్ట్ మోడ్",
        "large_font": "పెద్ద ఫాంట్ మోడ్",
        "api_key_placeholder": "జెమిని API కీ యాక్టివ్‌లో ఉంది",
        "eligible": "అర్హులు",
        "almost_eligible": "దాదాపు అర్హులు",
        "ineligible": "అనర్హులు",
        "read_aloud_summary": "సులభమైన సారాంశం",
    },
    "Bengali (বাংলা)": {
        "app_title": "কাগজপত্র ও অ্যাক্সেস — সরকারি সুবিধা পোর্টাল",
        "app_subtitle": "সরকারি প্রকল্প ও কাগজপত্র সহজ ও সবার জন্য সহজলভ্য করা",
        "home": "মূল পাতা",
        "upload_doc": "নথি আপলোড ও টেক্সট নিষ্কাশন",
        "check_eligibility": "যোগ্যতা পরীক্ষা করুন",
        "autofill_forms": "ফর্ম স্বয়ংক্রিয়ভাবে পূরণ",
        "app_tracker": "আবেদন ট্র্যাকার",
        "doc_vault": "ডকুমেন্ট ভল্ট ও রিমাইন্ডার",
        "settings": "সেটিংস",
        "login_title": "ব্যবহারকারী প্রোফাইল",
        "login_btn": "প্রবেশ করুন",
        "select_language": "ভাষা নির্বাচন করুন",
        "high_contrast": "হাই কন্ট্রাস্ট মোড",
        "large_font": "বড় ফন্ট মোড",
        "api_key_placeholder": "জেগিমিনি এপিআই কি সক্রিয়",
        "eligible": "যোগ্য",
        "almost_eligible": "প্রায় যোগ্য",
        "ineligible": "অযোগ্য",
        "read_aloud_summary": "সহজ বিবরণ ও সারসংক্ষেপ",
    },
    "Marathi (मराठी)": {
        "app_title": "कागदपत्रे आणि प्रवेश — शासन सेवा पोर्टल",
        "app_subtitle": "सरकारी योजना आणि कागदपत्रे सर्वांसाठी सुलभ करणे",
        "home": "मुख्य पृष्ठ",
        "upload_doc": "कागदपत्र अपलोड आणि OCR",
        "check_eligibility": "पात्रता तपासा",
        "autofill_forms": "फॉर्म ऑटोफिल करा",
        "app_tracker": "अर्ज ट्रॅकर",
        "doc_vault": "दस्तऐवज तिजोरी व स्मरणपत्रे",
        "settings": "सेटिंग्ज",
        "login_title": "वापरकर्ता प्रोफाइल",
        "login_btn": "प्रवेश करा",
        "select_language": "भाषा निवडा",
        "high_contrast": "हाय कॉन्ट्रास्ट मोड",
        "large_font": "मोठा फॉन्ट मोड",
        "api_key_placeholder": "जेमिनी एपीआय की सक्रिय आहे",
        "eligible": "पात्र",
        "almost_eligible": "जवळजवळ पात्र",
        "ineligible": "अपात्र",
        "read_aloud_summary": "सोपा सारांश",
    },
    "Gujarati (ગુજરાતી)": {
        "app_title": "દસ્તાવેજો અને એક્સેસ — સરકારી સેવા પોર્ટલ",
        "app_subtitle": "સરકારી યોજનાઓ અને દસ્તાવેજો સર્વે માટે સરળ અને સુલભ બનાવવું",
        "home": "મુખ્ય પૃષ્ઠ",
        "upload_doc": "દસ્તાવેજ અપલોડ (OCR)",
        "check_eligibility": "પાત્રતા ચકાસો",
        "autofill_forms": "ફોર્મ ઓટોફિલ કરો",
        "app_tracker": "અરજી ટ્રેકર",
        "doc_vault": "દસ્તાવેજ તિજોરી અને રિમાઇન્ડર",
        "settings": "સેટિંગ્સ",
        "login_title": "વપરાશકર્તા પ્રોફાઇલ",
        "login_btn": "પ્રવેશ કરો",
        "select_language": "ભાષા પસંદ કરો",
        "high_contrast": "હાઇ કોન્ટ્રાસ્ટ મોડ",
        "large_font": "મોટો ફોન્ટ મોડ",
        "api_key_placeholder": "જેમિની API કી સક્રિય છે",
        "eligible": "પાત્ર",
        "almost_eligible": "લગભગ પાત્ર",
        "ineligible": "અપાત્ર",
        "read_aloud_summary": "સરળ વાંચન સારાંશ",
    },
    "Kannada (ಕನ್ನಡ)": {
        "app_title": "ದಾಖಲೆಗಳು ಮತ್ತು ಪ್ರವೇಶ — ಸರ್ಕಾರಿ ಸೇವಾ ಪೋರ್ಟಲ್",
        "app_subtitle": "ಸರ್ಕಾರಿ ಯೋಜನೆಗಳನ್ನು ಮತ್ತು ದಾಖಲೆಗಳನ್ನು ಎಲ್ಲರಿಗೂ ಸುಲಭಗೊಳಿಸುವುದು",
        "home": "ಮುಖ್ಯ ಪುಟ",
        "upload_doc": "ದಾಖಲೆ ಅಪ್‌ಲೋಡ್ (OCR)",
        "check_eligibility": "ಅರ್ಹತೆ ಪರಿಶೀಲಿಸಿ",
        "autofill_forms": "ಫಾರ್ಮ್ ಆಟೋಫಿಲ್ ಮಾಡಿ",
        "app_tracker": "ಅರ್ಜಿ ಟ್ರ್ಯಾಕರ್",
        "doc_vault": "ದಾಖಲೆ ಕಣಜ & ಜ್ಞಾಪನೆಗಳು",
        "settings": "ಸೆಟ್ಟಿಂಗ್‌ಗಳು",
        "login_title": "ಬಳಕೆದಾರರ ವಿವರ",
        "login_btn": "ಪ್ರವೇಶಿಸಿ",
        "select_language": "ಭಾಷೆಯನ್ನು ಆಯ್ಕೆಮಾಡಿ",
        "high_contrast": "ಹೈ ಕಾಂಟ್ರಾಸ್ಟ್ ಮೋಡ್",
        "large_font": "ದೊಡ್ಡ ಫಾಂಟ್ ಮೋಡ್",
        "api_key_placeholder": "ಜೆಮಿನಿ API ಕೀ ಸಕ್ರಿಯವಾಗಿದೆ",
        "eligible": "ಅರ್ಹರು",
        "almost_eligible": "ಬಹುತೇಕ ಅರ್ಹರು",
        "ineligible": "ಅನರ್ಹರು",
        "read_aloud_summary": "ಸರಳೀಕೃತ ಸಾರಾಂಶ",
    }
}

def get_gemini_api_key() -> str:
    """Retrieves Gemini API Key from secrets, env vars, or session state and tracks source."""
    # 1. Check session state manual entry
    if "user_gemini_key" in st.session_state and st.session_state["user_gemini_key"].strip():
        st.session_state["gemini_key_source"] = "Session State Entry"
        return st.session_state["user_gemini_key"].strip()

    # 2. Check streamlit secrets
    try:
        if hasattr(st, "secrets") and "GEMINI_API_KEY" in st.secrets and st.secrets["GEMINI_API_KEY"].strip():
            key = st.secrets["GEMINI_API_KEY"].strip()
            if key and not key.startswith("AIzaSy_YOUR_"):
                st.session_state["gemini_key_source"] = ".streamlit/secrets.toml"
                return key
    except Exception:
        pass

    # 3. Check environment variable
    env_key = os.getenv("GEMINI_API_KEY", "").strip()
    if env_key:
        st.session_state["gemini_key_source"] = "Environment Variable (GEMINI_API_KEY)"
        return env_key

    st.session_state["gemini_key_source"] = "None Configured"
    return ""


def init_gemini():
    """Initializes the google-generativeai SDK with the available API key."""
    api_key = get_gemini_api_key()
    if api_key:
        try:
            genai.configure(api_key=api_key)
            return True
        except Exception as e:
            st.warning(f"Could not configure Gemini API: {e}")
            return False
    return False

def call_gemini(prompt: str, image_pil=None, pdf_bytes=None, mime_type: str = "", system_instruction: str = "") -> str:
    """Calls Gemini API safely with error handling and vision/PDF multimodal support."""
    api_key = get_gemini_api_key()
    if not api_key:
        print("Gemini API Key missing")
        return ""

    try:
        genai.configure(api_key=api_key)
        
        # Use gemini-1.5-flash as the fast multimodal model
        model = genai.GenerativeModel(model_name="gemini-1.5-flash")
        
        contents = []
        if system_instruction:
            full_prompt = f"{system_instruction}\n\nUser Request: {prompt}"
        else:
            full_prompt = prompt
            
        contents.append(full_prompt)
        
        if image_pil is not None:
            contents.append(image_pil)
        elif pdf_bytes is not None:
            contents.append({
                "mime_type": mime_type or "application/pdf",
                "data": pdf_bytes
            })

        response = model.generate_content(contents)
        if response and hasattr(response, 'text'):
            return response.text.strip()
        return ""
    except Exception as e:
        print(f"Gemini API Error: {e}")
        st.session_state["last_gemini_error"] = str(e)
        return ""


def send_email_notification(to_email: str, subject: str, body: str) -> bool:
    """Sends an email notification via SMTP if secrets are configured."""
    try:
        smtp_server = st.secrets.get("SMTP_SERVER", "")
        smtp_port = int(st.secrets.get("SMTP_PORT", 587))
        smtp_email = st.secrets.get("SMTP_EMAIL", "")
        smtp_pass = st.secrets.get("SMTP_PASSWORD", "")

        if not (smtp_server and smtp_email and smtp_pass):
            return False

        msg = MIMEMultipart()
        msg['From'] = smtp_email
        msg['To'] = to_email
        msg['Subject'] = subject
        msg.attach(MIMEText(body, 'plain'))

        server = smtplib.SMTP(smtp_server, smtp_port)
        server.starttls()
        server.login(smtp_email, smtp_pass)
        server.send_message(msg)
        server.quit()
        return True
    except Exception as e:
        print(f"SMTP Error: {e}")
        return False

def inject_accessibility_css(high_contrast: bool = False, large_font: bool = False):
    """Injects dynamic CSS into Streamlit for high-contrast and large-font modes."""
    css = ""
    if high_contrast:
        css += """
        <style>
            .stApp {
                background-color: #000000 !important;
                color: #FFFF00 !important;
            }
            p, h1, h2, h3, h4, h5, h6, label, div, span, ul, li {
                color: #FFFFFF !important;
            }
            .stButton>button {
                background-color: #FFFF00 !important;
                color: #000000 !important;
                font-weight: bold !important;
                border: 3px solid #FFFFFF !important;
            }
            div[data-testid="stSidebar"] {
                background-color: #111111 !important;
                border-right: 2px solid #FFFF00 !important;
            }
        </style>
        """
    
    if large_font:
        css += """
        <style>
            html, body, p, span, label, input, button {
                font-size: 1.18rem !important;
            }
            h1 { font-size: 2.5rem !important; }
            h2 { font-size: 2.1rem !important; }
            h3 { font-size: 1.7rem !important; }
            .stButton>button {
                font-size: 1.25rem !important;
                padding: 12px 24px !important;
            }
        </style>
        """
    
    if css:
        st.markdown(css, unsafe_allow_html=True)
