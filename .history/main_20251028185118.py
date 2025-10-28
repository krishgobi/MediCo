from fastapi import FastAPI, HTTPException, Depends, UploadFile, File, Form
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from typing import List, Optional
import sqlite3
import hashlib
import os
from datetime import datetime, timedelta
import shutil
import asyncio
import aiosmtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
import io
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

app = FastAPI()

# Email configuration
SMTP_SERVER = os.getenv("SMTP_SERVER", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", 587))
SMTP_USERNAME = os.getenv("SMTP_USERNAME")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD")
SENDER_EMAIL = os.getenv("SENDER_EMAIL")

# Database setup
DATABASE_PATH = "users.db"

def init_database():
    """Initialize the SQLite database with all required tables."""
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    
    # Users table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            pin_hash TEXT NOT NULL,
            role TEXT NOT NULL,
            email TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Subjects table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS subjects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            staff TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Medical history table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS medical_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            subject_id INTEGER,
            patient_name TEXT NOT NULL,
            patient_age INTEGER,
            patient_gender TEXT,
            condition_description TEXT,
            diagnosis TEXT,
            treatment TEXT,
            notes TEXT,
            reminder_date DATE,
            reminder_datetime DATETIME,
            file_path TEXT,
            created_by TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (subject_id) REFERENCES subjects (id)
        )
    ''')
    
    conn.commit()
    conn.close()

# Initialize database on startup
init_database()

# Pydantic models
class UserCreate(BaseModel):
    username: str
    pin: str
    role: str
    email: Optional[str] = None

class UserResponse(BaseModel):
    id: int
    username: str
    role: str
    email: Optional[str]
    created_at: str

class UserUpdate(BaseModel):
    email: Optional[str] = None

class SubjectCreate(BaseModel):
    name: str
    staff: str

class SubjectResponse(BaseModel):
    id: int
    name: str
    staff: str
    created_at: str

class MedicalHistoryResponse(BaseModel):
    id: int
    subject_id: int
    subject_name: str
    patient_name: str
    patient_age: Optional[int]
    patient_gender: Optional[str]
    condition_description: Optional[str]
    diagnosis: Optional[str]
    treatment: Optional[str]
    notes: Optional[str]
    reminder_date: Optional[str]
    reminder_datetime: Optional[str]
    file_path: Optional[str]
    created_by: str
    created_at: str

# Utility functions
def hash_pin(pin: str) -> str:
    """Hash a PIN using SHA-256."""
    return hashlib.sha256(pin.encode()).hexdigest()

def get_db_connection():
    """Get database connection."""
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn

# Serve the "static" folder
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/", response_class=HTMLResponse)
def serve_homepage():
    """Serve the welcome HTML page."""
    with open(os.path.join("static", "index.html"), "r", encoding="utf-8") as f:
        html_content = f.read()
    return html_content

@app.get("/admin", response_class=HTMLResponse)
def serve_admin_page():
    """Serve the admin panel HTML page."""
    with open(os.path.join("static", "admin.html"), "r", encoding="utf-8") as f:
        html_content = f.read()
    return html_content

@app.get("/welcome", response_class=HTMLResponse)
def serve_welcome_page():
    """Serve the personalized welcome page."""
    with open(os.path.join("static", "welcome.html"), "r", encoding="utf-8") as f:
        html_content = f.read()
    return html_content

@app.get("/api/hello")
def say_hello():
    """Example backend route."""
    return {"message": "Hello from FastAPI backend!"}

@app.post("/api/users/authenticate-pin")
def authenticate_user_pin(request: dict):
    """Authenticate a user with just their 4-digit PIN."""
    pin = request.get("pin", "")
    
    if len(pin) != 4 or not pin.isdigit():
        return {"success": False, "message": "Invalid PIN format"}
    
    pin_hash = hash_pin(pin)
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute(
        "SELECT * FROM users WHERE pin_hash = ?",
        (pin_hash,)
    )
    user = cursor.fetchone()
    conn.close()
    
    if user:
        return {
            "success": True,
            "user": {
                "id": user["id"],
                "username": user["username"],
                "role": user["role"],
                "email": user["email"],
                "created_at": user["created_at"]
            }
        }
    else:
        return {"success": False, "message": "Invalid PIN. Please check and try again."}

@app.post("/api/users", response_model=UserResponse)
def create_user(user: UserCreate):
    """Create a new user with username and 4-digit PIN."""
    
    print(f"Received user data: {user}")  # Debug log
    
    # Validation
    if len(user.username.strip()) < 3:
        raise HTTPException(status_code=400, detail="Username must be at least 3 characters long")
    
    if len(user.pin) != 4 or not user.pin.isdigit():
        raise HTTPException(status_code=400, detail="PIN must be exactly 4 digits")
    
    if user.role not in ["student", "teacher", "staff"]:
        raise HTTPException(status_code=400, detail="Invalid role. Must be student, teacher, or staff")
    
    # Hash the PIN
    pin_hash = hash_pin(user.pin)
    print(f"PIN hashed successfully")  # Debug log
    
    # Insert into database
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        print(f"Inserting user: {user.username.strip()}, role: {user.role}, email: {user.email}")  # Debug log
        cursor.execute(
            "INSERT INTO users (username, pin_hash, role, email) VALUES (?, ?, ?, ?)",
            (user.username.strip(), pin_hash, user.role, user.email)
        )
        conn.commit()
        user_id = cursor.lastrowid
        print(f"User created with ID: {user_id}")  # Debug log
        
        # Get the created user
        cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        user_row = cursor.fetchone()
        
        result = UserResponse(
            id=user_row["id"],
            username=user_row["username"],
            role=user_row["role"],
            email=user_row["email"],
            created_at=user_row["created_at"]
        )
        print(f"Returning user data: {result}")  # Debug log
        return result
        
    except sqlite3.IntegrityError as e:
        print(f"Database integrity error: {e}")  # Debug log
        raise HTTPException(status_code=400, detail="Username already exists")
    except Exception as e:
        print(f"Unexpected error: {e}")  # Debug log
        raise HTTPException(status_code=500, detail="Internal server error")
    finally:
        conn.close()

@app.get("/api/users", response_model=List[UserResponse])
def get_users():
    """Get all users."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM users ORDER BY created_at DESC")
    users = cursor.fetchall()
    conn.close()
    
    return [
        UserResponse(
            id=user["id"],
            username=user["username"],
            role=user["role"],
            email=user["email"],
            created_at=user["created_at"]
        )
        for user in users
    ]

@app.delete("/api/users/{user_id}")
def delete_user(user_id: int):
    """Delete a user by ID."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Check if user exists
    cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
    user = cursor.fetchone()
    
    if not user:
        conn.close()
        raise HTTPException(status_code=404, detail="User not found")
    
    # Delete the user
    cursor.execute("DELETE FROM users WHERE id = ?", (user_id,))
    conn.commit()
    conn.close()
    
    return {"message": "User deleted successfully"}

@app.put("/api/users/{user_id}", response_model=UserResponse)
def update_user(user_id: int, user_update: UserUpdate):
    """Update user profile."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Check if user exists
    cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
    user = cursor.fetchone()
    
    if not user:
        conn.close()
        raise HTTPException(status_code=404, detail="User not found")
    
    # Update user email
    cursor.execute(
        "UPDATE users SET email = ? WHERE id = ?",
        (user_update.email, user_id)
    )
    conn.commit()
    
    # Get updated user
    cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
    updated_user = cursor.fetchone()
    conn.close()
    
    return UserResponse(
        id=updated_user["id"],
        username=updated_user["username"],
        role=updated_user["role"],
        email=updated_user["email"],
        created_at=updated_user["created_at"]
    )

@app.post("/api/users/authenticate")
def authenticate_user(username: str, pin: str):
    """Authenticate a user with username and PIN."""
    pin_hash = hash_pin(pin)
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute(
        "SELECT * FROM users WHERE username = ? AND pin_hash = ?",
        (username, pin_hash)
    )
    user = cursor.fetchone()
    conn.close()
    
    if user:
        return {
            "success": True,
            "user": {
                "id": user["id"],
                "username": user["username"],
                "role": user["role"]
            }
        }
    else:
        return {"success": False, "message": "Invalid username or PIN"}

# =====================================================
# 🔹 Subjects Management APIs
# =====================================================

@app.post("/api/subjects", response_model=SubjectResponse)
def create_subject(subject: SubjectCreate):
    """Create a new subject."""
    if not subject.name.strip() or not subject.staff.strip():
        raise HTTPException(status_code=400, detail="Subject name and staff are required")
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute(
            "INSERT INTO subjects (name, staff) VALUES (?, ?)",
            (subject.name.strip(), subject.staff.strip())
        )
        conn.commit()
        subject_id = cursor.lastrowid
        
        # Get the created subject
        cursor.execute("SELECT * FROM subjects WHERE id = ?", (subject_id,))
        subject_row = cursor.fetchone()
        
        return SubjectResponse(
            id=subject_row["id"],
            name=subject_row["name"],
            staff=subject_row["staff"],
            created_at=subject_row["created_at"]
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error creating subject: {str(e)}")
    finally:
        conn.close()

@app.get("/api/subjects", response_model=List[SubjectResponse])
def get_subjects():
    """Get all subjects."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM subjects ORDER BY name ASC")
    subjects = cursor.fetchall()
    conn.close()
    
    return [
        SubjectResponse(
            id=subject["id"],
            name=subject["name"],
            staff=subject["staff"],
            created_at=subject["created_at"]
        )
        for subject in subjects
    ]

@app.delete("/api/subjects/{subject_id}")
def delete_subject(subject_id: int):
    """Delete a subject by ID."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Check if subject exists
    cursor.execute("SELECT * FROM subjects WHERE id = ?", (subject_id,))
    subject = cursor.fetchone()
    
    if not subject:
        conn.close()
        raise HTTPException(status_code=404, detail="Subject not found")
    
    # Delete the subject
    cursor.execute("DELETE FROM subjects WHERE id = ?", (subject_id,))
    conn.commit()
    conn.close()
    
    return {"message": "Subject deleted successfully"}

# =====================================================
# 🔹 Medical History Management APIs
# =====================================================

@app.post("/api/medical-history")
async def create_medical_history(
    subject_id: int = Form(...),
    patient_name: str = Form(...),
    patient_age: Optional[int] = Form(None),
    patient_gender: Optional[str] = Form(None),
    condition_description: Optional[str] = Form(None),
    diagnosis: Optional[str] = Form(None),
    treatment: Optional[str] = Form(None),
    notes: Optional[str] = Form(None),
    reminder_date: Optional[str] = Form(None),
    created_by: str = Form(...),
    file: Optional[UploadFile] = File(None)
):
    """Create a new medical history record."""
    
    if not patient_name.strip():
        raise HTTPException(status_code=400, detail="Patient name is required")
    
    # Handle file upload
    file_path = None
    if file and file.filename:
        # Create uploads directory if it doesn't exist
        upload_dir = "uploads"
        os.makedirs(upload_dir, exist_ok=True)
        
        # Generate unique filename
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        file_extension = os.path.splitext(file.filename)[1]
        unique_filename = f"{timestamp}_{file.filename}"
        file_path = os.path.join(upload_dir, unique_filename)
        
        # Save the file
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute('''
            INSERT INTO medical_history (
                subject_id, patient_name, patient_age, patient_gender,
                condition_description, diagnosis, treatment, notes,
                reminder_date, file_path, created_by
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            subject_id, patient_name.strip(), patient_age, patient_gender,
            condition_description, diagnosis, treatment, notes,
            reminder_date, file_path, created_by
        ))
        conn.commit()
        
        return {"message": "Medical history added successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error creating medical history: {str(e)}")
    finally:
        conn.close()

@app.get("/api/medical-history", response_model=List[MedicalHistoryResponse])
def get_medical_history():
    """Get all medical history records."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT 
            mh.*,
            s.name as subject_name
        FROM medical_history mh
        LEFT JOIN subjects s ON mh.subject_id = s.id
        ORDER BY mh.created_at DESC
    ''')
    records = cursor.fetchall()
    conn.close()
    
    return [
        MedicalHistoryResponse(
            id=record["id"],
            subject_id=record["subject_id"],
            subject_name=record["subject_name"] or "Unknown Subject",
            patient_name=record["patient_name"],
            patient_age=record["patient_age"],
            patient_gender=record["patient_gender"],
            condition_description=record["condition_description"],
            diagnosis=record["diagnosis"],
            treatment=record["treatment"],
            notes=record["notes"],
            reminder_date=record["reminder_date"],
            file_path=record["file_path"],
            created_by=record["created_by"],
            created_at=record["created_at"]
        )
        for record in records
    ]

@app.get("/api/medical-history/subject/{subject_id}", response_model=List[MedicalHistoryResponse])
def get_medical_history_by_subject(subject_id: int):
    """Get medical history records for a specific subject."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT 
            mh.*,
            s.name as subject_name
        FROM medical_history mh
        LEFT JOIN subjects s ON mh.subject_id = s.id
        WHERE mh.subject_id = ?
        ORDER BY mh.created_at DESC
    ''', (subject_id,))
    records = cursor.fetchall()
    conn.close()
    
    return [
        MedicalHistoryResponse(
            id=record["id"],
            subject_id=record["subject_id"],
            subject_name=record["subject_name"] or "Unknown Subject",
            patient_name=record["patient_name"],
            patient_age=record["patient_age"],
            patient_gender=record["patient_gender"],
            condition_description=record["condition_description"],
            diagnosis=record["diagnosis"],
            treatment=record["treatment"],
            notes=record["notes"],
            reminder_date=record["reminder_date"],
            file_path=record["file_path"],
            created_by=record["created_by"],
            created_at=record["created_at"]
        )
        for record in records
    ]
