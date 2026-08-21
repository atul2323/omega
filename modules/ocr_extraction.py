import json
import re
import io
import base64
from PIL import Image
import streamlit as st

# Imports for OCR with fallback handling
try:
    import pytesseract
    PYTESSERACT_AVAILABLE = True
except ImportError:
    PYTESSERACT_AVAILABLE = False

try:
    from pdf2image import convert_from_bytes
    PDF2IMAGE_AVAILABLE = True
except ImportError:
    PDF2IMAGE_AVAILABLE = False

from modules.utils import call_gemini, get_gemini_api_key
from database.db import save_document, update_user_profile

def extract_text_from_image_pytesseract(image_pil: Image.Image) -> str:
    """Extracts raw text from PIL Image using pytesseract."""
    if not PYTESSERACT_AVAILABLE:
        return ""
    try:
        text = pytesseract.image_to_string(image_pil)
        return text.strip()
    except Exception as e:
        print(f"Pytesseract Error: {e}")
        return ""

def extract_text_from_pdf_pytesseract(pdf_bytes: bytes) -> str:
    """Extracts text from PDF bytes by converting pages to images."""
    if not (PYTESSERACT_AVAILABLE and PDF2IMAGE_AVAILABLE):
        return ""
    try:
        images = convert_from_bytes(pdf_bytes)
        full_text = []
        for img in images:
            text = pytesseract.image_to_string(img)
            full_text.append(text)
        return "\n".join(full_text).strip()
    except Exception as e:
        print(f"PDF OCR Error: {e}")
        return ""

def parse_extracted_text_with_gemini(raw_text: str = "", image_pil=None, pdf_bytes=None, mime_type: str = "") -> dict:
    """Uses Gemini API to structure document details directly into clean JSON."""
    system_prompt = """
    You are an expert Indian Government Document Parser AI.
    Analyze the provided document (image, PDF, or text) and extract the EXACT personal & certificate information belonging to the document holder.
    
    Return a valid JSON object with the following fields:
    - "full_name": string (Exact full name of the person on the document)
    - "dob": string (Date of birth if present e.g. YYYY-MM-DD or DD/MM/YYYY)
    - "age": integer (Extracted or estimated age)
    - "gender": string ("Male", "Female", or "Other")
    - "address": string (Full residential address listed on document)
    - "state": string (Indian state name e.g. "Delhi", "Maharashtra", "Tamil Nadu", "Uttar Pradesh", "Bihar", etc.)
    - "id_number": string (Aadhaar, PAN, Voter ID, Ration Card, or Certificate reference number)
    - "doc_type": string (Type of document e.g. "Aadhaar Card", "PAN Card", "Income Certificate", "Caste Certificate", "Ration Card")
    - "annual_income": float/integer (Numeric annual family income in INR if present, else 0)
    - "caste_category": string ("General", "OBC", "SC", "ST", "EWS")
    - "issue_date": string (Issue date YYYY-MM-DD or DD/MM/YYYY)
    - "expiry_date": string (Expiry date YYYY-MM-DD or DD/MM/YYYY, or empty if permanent)
    
    IMPORTANT: Output ONLY pure raw valid JSON without markdown codeblocks or conversational text.
    """
    
    user_prompt = "Extract all key details from this uploaded government document into JSON format."
    if raw_text:
        user_prompt += f"\n\nDocument Text:\n{raw_text}"
    
    # Track Gemini Call Attempt
    st.session_state["last_gemini_call_attempted"] = True
    
    response = call_gemini(
        prompt=user_prompt,
        image_pil=image_pil,
        pdf_bytes=pdf_bytes,
        mime_type=mime_type,
        system_instruction=system_prompt
    )
    
    if response:
        try:
            cleaned = response.replace("```json", "").replace("```", "").strip()
            data = json.loads(cleaned)
            st.session_state["last_gemini_response_status"] = f"Success (Extracted {len(data)} fields)"
            print(f"[GEMINI EXTRACTION SUCCESS] Extracted data: {data}")
            return data
        except Exception as e:
            print(f"Gemini JSON parse error: {e}")
            st.session_state["last_gemini_response_status"] = f"JSON Parse Error: {e}"
    else:
        st.session_state["last_gemini_response_status"] = "Gemini returned empty (Fallback used)"
        print("[GEMINI EXTRACTION FALLBACK] Falling through to heuristic_regex_parser")
    
    # Heuristic Regex Fallback Extractor if Gemini response fails
    return heuristic_regex_parser(raw_text)

def heuristic_regex_parser(text: str) -> dict:
    """Fallback regex extractor when LLM/API is offline."""
    data = {
        "full_name": "",
        "dob": "",
        "age": 0,
        "gender": "Male",
        "address": "",
        "state": "",
        "id_number": "",
        "doc_type": "Government Document",
        "annual_income": 0,
        "caste_category": "General",
        "issue_date": "",
        "expiry_date": ""
    }
    
    if not text:
        return data

    # Extract ID numbers (Aadhaar 12-digit, PAN 10-char)
    aadhaar_match = re.search(r'\b\d{4}\s?\d{4}\s?\d{4}\b', text)
    pan_match = re.search(r'\b[A-Z]{5}\d{4}[A-Z]{1}\b', text)
    if aadhaar_match:
        data["id_number"] = aadhaar_match.group(0)
        data["doc_type"] = "Aadhaar Card"
    elif pan_match:
        data["id_number"] = pan_match.group(0)
        data["doc_type"] = "PAN Card"

    # Extract Income
    income_match = re.search(r'(?:Rs\.?|INR|Income|Annual Income)[:\s]*([0-9,]+)', text, re.IGNORECASE)
    if income_match:
        inc_str = income_match.group(1).replace(",", "")
        if inc_str.isdigit():
            data["annual_income"] = int(inc_str)
            data["doc_type"] = "Income Certificate"

    # Extract Category
    if re.search(r'\b(SC|Scheduled Caste)\b', text, re.IGNORECASE):
        data["caste_category"] = "SC"
        data["doc_type"] = "Caste Certificate"
    elif re.search(r'\b(ST|Scheduled Tribe)\b', text, re.IGNORECASE):
        data["caste_category"] = "ST"
        data["doc_type"] = "Caste Certificate"
    elif re.search(r'\b(OBC|Other Backward)\b', text, re.IGNORECASE):
        data["caste_category"] = "OBC"
        data["doc_type"] = "Caste Certificate"

    # Extract Name candidate
    name_match = re.search(r'(?:Name|Full Name)[:\s]+([A-Za-z\s]{3,30})', text)
    if name_match:
        data["full_name"] = name_match.group(1).strip()

    return data

def extract_text_from_docx(doc_bytes: bytes) -> str:
    """Extracts text from Word .docx or .doc files using docx library or zip/xml fallback."""
    try:
        import docx
        doc = docx.Document(io.BytesIO(doc_bytes))
        text = "\n".join([p.text for p in doc.paragraphs if p.text]).strip()
        if text:
            return text
    except Exception:
        pass

    # Zipfile XML fallback for .docx
    try:
        import zipfile
        import xml.etree.ElementTree as ET
        with zipfile.ZipFile(io.BytesIO(doc_bytes)) as z:
            xml_content = z.read('word/document.xml')
            tree = ET.fromstring(xml_content)
            texts = [node.text for node in tree.iter() if node.text]
            return " ".join(texts).strip()
    except Exception:
        pass

    # Plaintext / decoded string fallback
    try:
        text = doc_bytes.decode('utf-8', errors='ignore')
        printable = "".join([c if c.isalnum() or c in " \n\r\t.,:-" else " " for c in text])
        return re.sub(r'\s+', ' ', printable).strip()
    except Exception:
        return ""

def render_ocr_module(user: dict):
    st.header("📄 Document OCR & Field Extraction")
    st.caption("Upload scanned government documents or certificates (Aadhaar, Income Certificate, Caste Certificate, Ration Card, etc.) to automatically extract key details.")

    # Check Gemini API Key status banner & key input helper
    api_key = get_gemini_api_key()
    key_source = st.session_state.get("gemini_key_source", "None Configured")

    if api_key:
        st.info(f"✨ **Gemini AI Status:** Connected & Active (Key Source: `{key_source}`)")
    else:
        st.warning(f"⚠️ **Gemini API Key is missing!** Key Source: `{key_source}`. Enter your Gemini API Key below:")
        k_in = st.text_input("Enter Gemini API Key", type="password", key="ocr_page_gemini_key_input")
        if k_in:
            st.session_state["user_gemini_key"] = k_in.strip()
            st.success("✅ Gemini API Key saved! Refreshing page...")
            st.rerun()

    col1, col2 = st.columns([1, 1])

    with col1:
        st.subheader("1. Upload Document")
        uploaded_file = st.file_uploader(
            "Choose an Image (JPG, PNG), PDF, or Word Document (DOC, DOCX)",
            type=["jpg", "jpeg", "png", "pdf", "doc", "docx"],
            help="Supported documents: Aadhaar Card, PAN Card, Income Certificate, Caste Certificate, BPL Ration Card, etc."
        )

        doc_type_hint = st.selectbox(
            "Document Type Category (Optional Hint)",
            ["Auto Detect", "Aadhaar Card", "PAN Card", "Income Certificate", "Caste Certificate", "Ration Card", "Land / Farmer Certificate"],
            index=0
        )

        process_btn = st.button("🔄 Re-Extract Text & Fields with Gemini", type="primary", use_container_width=True)

    # State Clearing & Automatic Extraction Trigger on File Upload
    if uploaded_file:
        file_id = f"{uploaded_file.name}_{uploaded_file.size}"
        
        # Check if this is a NEW file upload or explicit re-extract button click
        if st.session_state.get("last_processed_file_id") != file_id or process_btn:
            # 1. CLEAR STALE EXTRACTION DATA FROM PREVIOUS DOCUMENT
            st.session_state["active_extracted_fields"] = None
            st.session_state["active_file_name"] = None
            st.session_state["active_file_b64"] = None
            st.session_state["active_raw_ocr"] = None

            with st.spinner(f"⚡ Extracting details for `{uploaded_file.name}` with Gemini AI..."):
                file_bytes = uploaded_file.read()
                b64_str = base64.b64encode(file_bytes).decode('utf-8')
                
                file_type = uploaded_file.name.split('.')[-1].lower()
                extracted_fields = None
                image_for_preview = None
                raw_ocr_text = ""

                if file_type in ["jpg", "jpeg", "png"]:
                    try:
                        image_for_preview = Image.open(io.BytesIO(file_bytes))
                        raw_ocr_text = extract_text_from_image_pytesseract(image_for_preview)
                    except Exception as e:
                        print(f"Tesseract notice: {e}")
                    
                    extracted_fields = parse_extracted_text_with_gemini(
                        raw_text=raw_ocr_text,
                        image_pil=image_for_preview
                    )

                elif file_type == "pdf":
                    raw_ocr_text = extract_text_from_pdf_pytesseract(file_bytes)
                    extracted_fields = parse_extracted_text_with_gemini(
                        raw_text=raw_ocr_text,
                        pdf_bytes=file_bytes,
                        mime_type="application/pdf"
                    )

                elif file_type in ["doc", "docx"]:
                    raw_ocr_text = extract_text_from_docx(file_bytes)
                    extracted_fields = parse_extracted_text_with_gemini(
                        raw_text=raw_ocr_text
                    )

                # Store FRESH extracted data in session state
                st.session_state["last_processed_file_id"] = file_id
                st.session_state["active_extracted_fields"] = extracted_fields
                st.session_state["active_file_name"] = uploaded_file.name
                st.session_state["active_file_b64"] = b64_str
                st.session_state["active_raw_ocr"] = raw_ocr_text
                st.toast(f"✅ Details extracted for {uploaded_file.name}!", icon="🎉")

    else:
        # If user cleared/removed file uploader, clear active document session state
        st.session_state["last_processed_file_id"] = None
        st.session_state["active_extracted_fields"] = None
        st.session_state["active_file_name"] = None

    with col2:
        st.subheader("2. Extracted Structured Data")
        
        # Display & update extracted fields strictly isolated from user profile
        if "active_extracted_fields" in st.session_state and st.session_state["active_extracted_fields"]:
            fields = st.session_state["active_extracted_fields"]

            # Log status badge for extraction
            gemini_status = st.session_state.get("last_gemini_response_status", "Active")
            st.caption(f"🤖 **Extraction Engine Log:** {gemini_status}")

            # Check if any key fields are missing from document
            missing_fields = []
            if not fields.get("full_name"): missing_fields.append("Full Name")
            if not fields.get("id_number"): missing_fields.append("ID Number")
            if not fields.get("annual_income"): missing_fields.append("Annual Income")
            if not fields.get("state"): missing_fields.append("State")

            if missing_fields:
                st.warning(f"⚠️ Could not auto-extract: **{', '.join(missing_fields)}**. Please review and fill them manually below.")

            # Dynamic form key forces Streamlit to reset widget state on new file upload
            form_key = f"edit_extracted_fields_form_{st.session_state.get('last_processed_file_id', 'default')}"
            
            with st.form(key=form_key):
                st.success(f"✅ Extracted Details for `{st.session_state.get('active_file_name', 'document')}`:")
                
                # STRICT FIELD POPULATION: NO USER PROFILE FALLBACKS (e.g. user.get("name"))
                doc_name = st.text_input("Full Name", value=str(fields.get("full_name") or ""))
                doc_type_val = st.text_input("Document Type", value=str(fields.get("doc_type") or "Government Document"))
                id_num = st.text_input("ID / Reference Number", value=str(fields.get("id_number") or ""))
                
                c1, c2 = st.columns(2)
                with c1:
                    age_val = st.number_input("Age", min_value=0, max_value=120, value=int(fields.get("age") or 0))
                    annual_inc = st.number_input("Annual Income (₹)", min_value=0, value=int(fields.get("annual_income") or 0))
                with c2:
                    gender_opt = ["Male", "Female", "Other"]
                    g_val = str(fields.get("gender") or "Male").capitalize()
                    g_idx = gender_opt.index(g_val) if g_val in gender_opt else 0
                    gender_val = st.selectbox("Gender", gender_opt, index=g_idx)
                    
                    cat_opt = ["General", "OBC", "SC", "ST", "EWS"]
                    c_val = str(fields.get("caste_category") or "General").upper()
                    c_idx = cat_opt.index(c_val) if c_val in cat_opt else 0
                    category_val = st.selectbox("Category / Caste", cat_opt, index=c_idx)
                
                state_val = st.text_input("State", value=str(fields.get("state") or ""))
                address_val = st.text_area("Address", value=str(fields.get("address") or ""))
                
                e1, e2 = st.columns(2)
                with e1:
                    issue_dt = st.text_input("Issue Date", value=str(fields.get("issue_date") or ""))
                with e2:
                    exp_dt = st.text_input("Expiry Date (if applicable)", value=str(fields.get("expiry_date") or ""))

                save_doc_btn = st.form_submit_button("💾 Save Document to Vault & Update Profile", type="primary", use_container_width=True)


                if save_doc_btn:
                    updated_data = {
                        "full_name": doc_name,
                        "doc_type": doc_type_val,
                        "id_number": id_num,
                        "age": age_val,
                        "annual_income": annual_inc,
                        "gender": gender_val,
                        "caste_category": category_val,
                        "state": state_val,
                        "address": address_val,
                        "issue_date": issue_dt,
                        "expiry_date": exp_dt
                    }
                    
                    # Save to DB
                    save_document(
                        user_id=user["id"],
                        doc_type=doc_type_val,
                        file_name=st.session_state.get("active_file_name", "document.png"),
                        extracted_data=updated_data,
                        file_b64=st.session_state.get("active_file_b64", ""),
                        expiry_date=exp_dt
                    )

                    # Update user profile ONLY with verified entered values
                    update_user_profile(
                        user_id=user["id"],
                        name=doc_name if doc_name else user["name"],
                        income=annual_inc if annual_inc > 0 else user["income"],
                        age=age_val if age_val > 0 else user["age"],
                        category=category_val,
                        state=state_val if state_val else user["state"],
                        gender=gender_val
                    )

                    st.success(f"🎉 Saved {doc_type_val} for '{doc_name}' to Vault & Profile!")
                    st.balloons()

        else:
            st.info("👈 Please upload a document (JPG, PNG, PDF, DOC, DOCX) on the left. Extraction will run automatically on upload!")

        # Show raw OCR inspect option
        if "active_raw_ocr" in st.session_state and st.session_state["active_raw_ocr"]:
            with st.expander("🔍 Inspect Raw Extracted OCR Text"):
                st.code(st.session_state["active_raw_ocr"], language="text")


