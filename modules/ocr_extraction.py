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

def parse_extracted_text_with_gemini(raw_text: str, image_pil=None) -> dict:
    """Uses Gemini API to structure document details into clean JSON."""
    system_prompt = """
    You are an expert Indian Government Document Parser AI.
    Your task is to analyze the provided document text or image and extract key personal & certificate information into a structured JSON object.
    
    Keys to extract (if present, else set to empty string or appropriate default):
    - "full_name": string (e.g. "Ramesh Kumar")
    - "dob": string (e.g. "1985-06-15" or "15/06/1985")
    - "age": integer (estimated from DOB or explicit age)
    - "gender": string ("Male", "Female", "Other")
    - "address": string (full residential address)
    - "state": string (Indian state e.g. "Delhi", "Maharashtra", "Tamil Nadu", "Uttar Pradesh", "Bihar")
    - "id_number": string (Aadhaar number, PAN, Voter ID, or Ration card number)
    - "doc_type": string ("Aadhaar Card", "PAN Card", "Income Certificate", "Caste Certificate", "Ration Card", "Land Certificate")
    - "annual_income": float/integer (annual family income in INR numeric format without currency symbol, e.g. 120000)
    - "caste_category": string ("General", "OBC", "SC", "ST", "EWS")
    - "issue_date": string ("YYYY-MM-DD" or "DD/MM/YYYY")
    - "expiry_date": string ("YYYY-MM-DD" or "DD/MM/YYYY" or empty if permanent)
    
    IMPORTANT: Output ONLY raw valid JSON without markdown codeblocks or extra conversational text.
    """
    
    user_prompt = f"Extract structured fields from this government document text:\n\n{raw_text}" if raw_text else "Extract structured fields from this government document image."
    
    response = call_gemini(user_prompt, image_pil=image_pil, system_instruction=system_prompt)
    
    if response:
        try:
            # Clean possible markdown block markers ```json ... ```
            cleaned = response.replace("```json", "").replace("```", "").strip()
            data = json.loads(cleaned)
            return data
        except Exception as e:
            print(f"Gemini JSON parse error: {e}")
    
    # Heuristic Regex Fallback Extractor if Gemini response fails
    return heuristic_regex_parser(raw_text)

def heuristic_regex_parser(text: str) -> dict:
    """Fallback regex extractor when LLM/API is offline."""
    data = {
        "full_name": "",
        "dob": "",
        "age": 30,
        "gender": "All",
        "address": "",
        "state": "Delhi",
        "id_number": "",
        "doc_type": "Identity Document",
        "annual_income": 120000,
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

        process_btn = st.button("🔄 Re-Extract Text & Fields", type="primary", use_container_width=True)

    # Automatic Extraction Trigger on File Upload or Button Click
    if uploaded_file:
        file_id = f"{uploaded_file.name}_{uploaded_file.size}"
        
        # Check if this is a newly uploaded file or user clicked re-extract button
        if st.session_state.get("last_processed_file_id") != file_id or process_btn:
            with st.spinner("⚡ Extracting details automatically from uploaded document..."):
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
                        st.warning(f"Tesseract notice: {e}")
                    
                    extracted_fields = parse_extracted_text_with_gemini(raw_ocr_text, image_pil=image_for_preview)

                elif file_type == "pdf":
                    raw_ocr_text = extract_text_from_pdf_pytesseract(file_bytes)
                    extracted_fields = parse_extracted_text_with_gemini(raw_ocr_text, image_pil=None)

                elif file_type in ["doc", "docx"]:
                    raw_ocr_text = extract_text_from_docx(file_bytes)
                    extracted_fields = parse_extracted_text_with_gemini(raw_ocr_text, image_pil=None)

                # Store in session state for instant UI update
                st.session_state["last_processed_file_id"] = file_id
                st.session_state["active_extracted_fields"] = extracted_fields
                st.session_state["active_file_name"] = uploaded_file.name
                st.session_state["active_file_b64"] = b64_str
                st.session_state["active_raw_ocr"] = raw_ocr_text
                st.toast("✅ Details extracted from document!", icon="🎉")

    with col2:
        st.subheader("2. Extracted Structured Data")
        
        # Display & update extracted fields in real-time
        if "active_extracted_fields" in st.session_state and st.session_state["active_extracted_fields"]:
            fields = st.session_state["active_extracted_fields"]

            with st.form("edit_extracted_fields_form"):
                st.success(f"✅ Details Extracted from `{st.session_state.get('active_file_name', 'document')}`!")
                
                doc_name = st.text_input("Full Name", value=fields.get("full_name") or user.get("name", ""))
                doc_type_val = st.text_input("Document Type", value=fields.get("doc_type") or "Income Certificate")
                id_num = st.text_input("ID / Reference Number", value=fields.get("id_number") or "")
                
                c1, c2 = st.columns(2)
                with c1:
                    age_val = st.number_input("Age", min_value=1, max_value=120, value=int(fields.get("age") or user.get("age", 30)))
                    annual_inc = st.number_input("Annual Income (₹)", min_value=0, value=int(fields.get("annual_income") or user.get("income", 150000)))
                with c2:
                    gender_opt = ["Male", "Female", "Other"]
                    g_idx = 0 if fields.get("gender") == "Male" else (1 if fields.get("gender") == "Female" else (2 if fields.get("gender") == "Other" else 0))
                    gender_val = st.selectbox("Gender", gender_opt, index=g_idx)
                    
                    cat_opt = ["General", "OBC", "SC", "ST", "EWS"]
                    c_val = str(fields.get("caste_category") or "General").upper()
                    c_idx = cat_opt.index(c_val) if c_val in cat_opt else 0
                    category_val = st.selectbox("Category / Caste", cat_opt, index=c_idx)
                
                state_val = st.text_input("State", value=fields.get("state") or user.get("state", "Delhi"))
                address_val = st.text_area("Address", value=fields.get("address") or "")
                
                e1, e2 = st.columns(2)
                with e1:
                    issue_dt = st.text_input("Issue Date", value=fields.get("issue_date") or "2023-01-10")
                with e2:
                    exp_dt = st.text_input("Expiry Date (if applicable)", value=fields.get("expiry_date") or "2026-12-31")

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

                    # Also update active user profile
                    update_user_profile(
                        user_id=user["id"],
                        name=doc_name if doc_name else user["name"],
                        income=annual_inc,
                        age=age_val,
                        category=category_val,
                        state=state_val,
                        gender=gender_val
                    )

                    st.success("🎉 Document saved securely to your Vault and Profile updated!")
                    st.balloons()

        else:
            st.info("👈 Please upload a document (JPG, PNG, PDF, DOC, DOCX) on the left. Extraction will run automatically on upload!")

        # Show raw OCR inspect option
        if "active_raw_ocr" in st.session_state and st.session_state["active_raw_ocr"]:
            with st.expander("🔍 Inspect Raw Extracted OCR Text"):
                st.code(st.session_state["active_raw_ocr"], language="text")

