# 🏛️ Paperwork & Access — GovTech Inclusion Portal (PS-10)

> **Objective:** Make government schemes, documents, forms, and claims navigable for people who find them opaque — using OCR, rules-based eligibility checking, autofill, and vernacular explanations — to make essential public services accessible to everyone, including low-literacy and non-English-speaking users.

---

## 🌟 Key Features & Core Modules

### 1. 📄 Document OCR & Field Extraction (`modules/ocr_extraction.py`)
- Upload scanned images (JPG/PNG) or PDF certificates (Aadhaar, PAN, Income Certificate, Caste Certificate, BPL Ration Card, etc.).
- Dual-engine OCR processing combining `pytesseract` / `pdf2image` with **Google Gemini 1.5 Flash Vision API**.
- Parses extracted text into structured JSON fields (Name, DOB/Age, ID Numbers, Income, Category, Issue & Expiry Dates).
- Displays an interactive, editable form for immediate user verification and vault saving.

### 2. 🎯 Rules-Based Scheme Eligibility Engine (`modules/eligibility_engine.py`)
- Evaluates user profile attributes (income, age, caste category, state, occupation, document vault) against an extensible JSON database (`data/schemes.json`) of major government schemes (PM-KISAN, Ayushman Bharat, PMAY Housing, NSAP Pension, NSP Scholarship, MGNREGA, Ladli Behna, etc.).
- Categorizes schemes into:
  - 🟢 **Eligible Schemes** (All criteria & docs verified)
  - 🟡 **Almost Eligible Schemes** (Missing 1 document or borderline requirement)
  - 🔴 **Ineligible Schemes** (Disqualification reason breakdown)
- Integrates Gemini AI to generate plain-language, empathetic vernacular explanations.

### 3. ✍️ Form Autofill & Application Submission (`modules/form_autofill.py`)
- Auto-populates official scheme application forms in 1-click using stored vault documents and user profile data.
- Interactive form preview with full manual override capability.
- Simulated submission generating unique tracking reference IDs (`GOV-SCHEME-2026-XXXX`) stored in SQLite.

### 4. 🗣️ Vernacular & Low-Literacy Explainer (`modules/vernacular_explainer.py`)
- Translates and simplifies complex legal, administrative, and bureaucratic scheme terms into 8 Indian regional languages:
  - **Hindi (हिन्दी)**, **Tamil (தமிழ்)**, **Telugu (తెలుగు)**, **Bengali (বাংলা)**, **Marathi (मराठी)**, **Gujarati (ગુજરાતી)**, **Kannada (ಕನ್ನಡ)**, and **English**.
- Includes a **Read-Aloud Assistant** simulator with bulleted, icon-rich summaries designed specifically for low-literacy users.

### 5. 📊 Application Status Tracker (`modules/status_tracker.py`)
- Real-time dashboard showing application status (`Pending`, `Under Review`, `Document Verification`, `Approved`, `Rejected`).
- Interactive progress stepper visualization and admin demo controls to update statuses.

### 6. 🔐 Document Vault & Expiry Reminders (`modules/document_vault.py`)
- Centralized SQLite storage for uploaded certificates with base64 download capability.
- Tracks certificate expiry dates and scheme deadlines.
- Reminder system with optional email notification support via SMTP.

### 7. ♿ Accessibility & Settings (`modules/settings_ui.py`)
- **High-Contrast Mode** (Yellow/White on Black contrast for visually impaired users).
- **Large Font Mode** for enhanced legibility.
- Live Gemini API Key configuration manager.

---

## 📁 Repository Folder Structure

```
paperwork_access_govtech/
│
├── .streamlit/
│   ├── config.toml               # Streamlit UI theme configuration
│   └── secrets.toml.example      # Example configuration for Gemini API key
│
├── data/
│   └── schemes.json              # Government schemes dataset & eligibility rules
│
├── database/
│   └── db.py                     # SQLite database schema & SQLAlchemy/sqlite3 helpers
│
├── modules/
│   ├── utils.py                  # Gemini API wrapper, translations dictionary, SMTP email
│   ├── ocr_extraction.py         # Dual OCR (Tesseract + Gemini Vision) & field parser
│   ├── eligibility_engine.py     # Rules evaluation engine & plain-language AI
│   ├── form_autofill.py          # Scheme form generator & simulated submission
│   ├── vernacular_explainer.py   # Regional language translator & simplified summaries
│   ├── status_tracker.py         # Application status dashboard & stepper UI
│   ├── document_vault.py         # Encrypted document vault & deadline reminders
│   └── settings_ui.py            # Accessibility controls & Gemini key manager
│
├── app.py                        # Main Streamlit application entrypoint
├── requirements.txt              # Python dependencies
└── README.md                     # Documentation & setup guide
```

---

## ⚡ Quick Start & Installation Guide

### Prerequisites
- Python 3.10 or higher installed.
- (Optional) [Tesseract-OCR](https://github.com/tesseract-ocr/tesseract) and Poppler installed on your system if you want to run offline OCR. (If Tesseract is not installed, the app will seamlessly fallback to Gemini Multimodal Vision API or heuristic parsing).

### 1. Clone & Set Up Directory
Navigate to the project root directory:
```bash
cd paperwork_access_govtech
```

### 2. Install Dependencies
Install all required Python packages:
```bash
pip install -r requirements.txt
```

### 3. Set Up Gemini API Key
You can configure your `GEMINI_API_KEY` in any of the following 3 ways:

#### Option A: Streamlit Secrets (Recommended)
Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml`:
```toml
GEMINI_API_KEY = "AIzaSyYourActualGeminiApiKey"
```

#### Option B: Environment Variable
Set the environment variable in your terminal:
- **Windows PowerShell:**
  ```powershell
  $env:GEMINI_API_KEY="AIzaSyYourActualGeminiApiKey"
  ```
- **Linux/macOS:**
  ```bash
  export GEMINI_API_KEY="AIzaSyYourActualGeminiApiKey"
  ```

#### Option C: In-App Settings Page
You can also enter your Gemini API Key directly inside the web app UI under **Settings ⚙️ -> Gemini AI Configuration**.

---

## 🚀 Running the Streamlit Web Application

Run the following command in your terminal:
```bash
streamlit run app.py
```

The application will launch automatically in your browser at `http://localhost:8501`.

---

## 🛡️ License & Inclusion Mandate
Built with ❤️ for public service inclusion, accessibility, and citizen empowerment.
