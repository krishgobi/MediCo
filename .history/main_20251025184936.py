from fastapi import FastAPI, HTTPException, Depends, UploadFile, File, Form
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from typing import List, Optional
import sqlite3
import hashlib
import os
from datetime import datetime
import shutil

app = FastAPI()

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

class UserResponse(BaseModel):
    id: int
    username: str
    role: str
    created_at: str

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
        print(f"Inserting user: {user.username.strip()}, role: {user.role}")  # Debug log
        cursor.execute(
            "INSERT INTO users (username, pin_hash, role) VALUES (?, ?, ?)",
            (user.username.strip(), pin_hash, user.role)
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
