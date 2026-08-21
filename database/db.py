import sqlite3
import json
import os
import datetime
from pathlib import Path

DB_PATH = Path(__file__).parent / "paperwork_govtech.db"

def get_connection():
    """Returns a SQLite connection object with row factory set to sqlite3.Row."""
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initializes the database schema if tables do not exist."""
    conn = get_connection()
    cursor = conn.cursor()

    # Users Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT UNIQUE NOT NULL,
            income REAL DEFAULT 0,
            age INTEGER DEFAULT 18,
            category TEXT DEFAULT 'General',
            state TEXT DEFAULT 'All',
            occupation TEXT DEFAULT 'Other',
            gender TEXT DEFAULT 'All',
            disability_status TEXT DEFAULT 'None',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Documents Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            doc_type TEXT NOT NULL,
            file_name TEXT NOT NULL,
            extracted_json TEXT,
            file_base64 TEXT,
            expiry_date TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    ''')

    # Applications Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS applications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            application_ref TEXT UNIQUE NOT NULL,
            user_id INTEGER NOT NULL,
            scheme_id TEXT NOT NULL,
            scheme_name TEXT NOT NULL,
            form_data_json TEXT,
            status TEXT DEFAULT 'Under Review',
            submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            notes TEXT,
            next_steps TEXT,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    ''')

    # Reminders Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS reminders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            description TEXT,
            due_date TEXT NOT NULL,
            reminder_type TEXT DEFAULT 'General',
            is_completed INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    ''')

    conn.commit()
    conn.close()

# User Helpers
def get_or_create_user(name: str, phone: str, **kwargs) -> dict:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE phone = ?", (phone,))
    row = cursor.fetchone()
    if row:
        user = dict(row)
        conn.close()
        return user

    # Create new user
    cursor.execute('''
        INSERT INTO users (name, phone, income, age, category, state, occupation, gender, disability_status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        name,
        phone,
        kwargs.get('income', 150000),
        kwargs.get('age', 30),
        kwargs.get('category', 'General'),
        kwargs.get('state', 'Delhi'),
        kwargs.get('occupation', 'Farmer'),
        kwargs.get('gender', 'All'),
        kwargs.get('disability_status', 'None')
    ))
    conn.commit()
    user_id = cursor.lastrowid
    cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
    user = dict(cursor.fetchone())
    conn.close()
    return user

def update_user_profile(user_id: int, **kwargs):
    conn = get_connection()
    cursor = conn.cursor()
    fields = []
    values = []
    for k, v in kwargs.items():
        if k in ['name', 'phone', 'income', 'age', 'category', 'state', 'occupation', 'gender', 'disability_status']:
            fields.append(f"{k} = ?")
            values.append(v)
    if fields:
        values.append(user_id)
        cursor.execute(f"UPDATE users SET {', '.join(fields)} WHERE id = ?", tuple(values))
        conn.commit()
    conn.close()

# Document Helpers
def save_document(user_id: int, doc_type: str, file_name: str, extracted_data: dict, file_b64: str = "", expiry_date: str = "") -> int:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO documents (user_id, doc_type, file_name, extracted_json, file_base64, expiry_date)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (user_id, doc_type, file_name, json.dumps(extracted_data), file_b64, expiry_date))
    conn.commit()
    doc_id = cursor.lastrowid
    conn.close()
    return doc_id

def get_user_documents(user_id: int) -> list:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM documents WHERE user_id = ? ORDER BY id DESC", (user_id,))
    rows = cursor.fetchall()
    docs = [dict(r) for r in rows]
    conn.close()
    return docs

def delete_document(doc_id: int, user_id: int):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM documents WHERE id = ? AND user_id = ?", (doc_id, user_id))
    conn.commit()
    conn.close()

# Application Helpers
def create_application(user_id: int, scheme_id: str, scheme_name: str, form_data: dict, app_ref: str = None) -> str:
    if not app_ref:
        timestamp = datetime.datetime.now().strftime("%Y%m%d%H%M%S")
        app_ref = f"GOV-{scheme_id[:6]}-{timestamp[-6:]}"

    conn = get_connection()
    cursor = conn.cursor()

    default_steps = "1. Application submitted to portal.\n2. Verification by Block Development Officer pending.\n3. Physical document audit standard procedure."

    cursor.execute('''
        INSERT INTO applications (application_ref, user_id, scheme_id, scheme_name, form_data_json, status, notes, next_steps)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        app_ref,
        user_id,
        scheme_id,
        scheme_name,
        json.dumps(form_data),
        "Under Review",
        "Submitted via Paperwork & Access Inclusion Portal.",
        default_steps
    ))
    conn.commit()
    conn.close()
    return app_ref

def get_user_applications(user_id: int) -> list:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM applications WHERE user_id = ? ORDER BY id DESC", (user_id,))
    rows = cursor.fetchall()
    apps = [dict(r) for r in rows]
    conn.close()
    return apps

def update_application_status(app_id: int, new_status: str, notes: str = "", next_steps: str = ""):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE applications
        SET status = ?, notes = ?, next_steps = ?
        WHERE id = ?
    ''', (new_status, notes, next_steps, app_id))
    conn.commit()
    conn.close()

# Reminder Helpers
def create_reminder(user_id: int, title: str, description: str, due_date: str, reminder_type: str = "General") -> int:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO reminders (user_id, title, description, due_date, reminder_type)
        VALUES (?, ?, ?, ?, ?)
    ''', (user_id, title, description, due_date, reminder_type))
    conn.commit()
    rem_id = cursor.lastrowid
    conn.close()
    return rem_id

def get_user_reminders(user_id: int) -> list:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM reminders WHERE user_id = ? ORDER BY due_date ASC", (user_id,))
    rows = cursor.fetchall()
    rems = [dict(r) for r in rows]
    conn.close()
    return rems

def toggle_reminder_completed(reminder_id: int, user_id: int):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE reminders SET is_completed = CASE WHEN is_completed = 1 THEN 0 ELSE 1 END WHERE id = ? AND user_id = ?", (reminder_id, user_id))
    conn.commit()
    conn.close()

def delete_reminder(reminder_id: int, user_id: int):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM reminders WHERE id = ? AND user_id = ?", (reminder_id, user_id))
    conn.commit()
    conn.close()

# Auto Initialize DB on import
init_db()
