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

# Email utility functions
async def send_email(to_email: str, subject: str, body: str, attachment_path: Optional[str] = None):
    """Send email with optional attachment."""
    print(f"📧 Attempting to send email to: {to_email}")
    print(f"📧 From: {SENDER_EMAIL}")
    print(f"📧 Subject: {subject}")
    
    if not all([SMTP_USERNAME, SMTP_PASSWORD, SENDER_EMAIL]):
        print("❌ Email configuration not complete")
        print(f"SMTP_USERNAME: {'✅' if SMTP_USERNAME else '❌'}")
        print(f"SMTP_PASSWORD: {'✅' if SMTP_PASSWORD else '❌'}")
        print(f"SENDER_EMAIL: {'✅' if SENDER_EMAIL else '❌'}")
        return False
    
    try:
        print("📧 Creating email message...")
        # Create message
        msg = MIMEMultipart()
        msg['From'] = SENDER_EMAIL
        msg['To'] = to_email
        msg['Subject'] = subject
        
        # Add body
        msg.attach(MIMEText(body, 'html'))
        print("📧 Email body attached")
        
        # Add attachment if provided
        if attachment_path and os.path.exists(attachment_path):
            print(f"📎 Adding attachment: {attachment_path}")
            with open(attachment_path, "rb") as attachment:
                part = MIMEBase('application', 'octet-stream')
                part.set_payload(attachment.read())
                encoders.encode_base64(part)
                part.add_header(
                    'Content-Disposition',
                    f'attachment; filename= {os.path.basename(attachment_path)}',
                )
                msg.attach(part)
            print("📎 Attachment added successfully")
        
        print(f"📧 Connecting to SMTP server: {SMTP_SERVER}:{SMTP_PORT}")
        
        # Method 1: Use aiosmtplib.send (simpler approach)
        try:
            await aiosmtplib.send(
                msg,
                hostname=SMTP_SERVER,
                port=SMTP_PORT,
                start_tls=True,
                username=SMTP_USERNAME,
                password=SMTP_PASSWORD,
                timeout=60,
            )
            print("✅ Email sent successfully using aiosmtplib.send!")
            return True
            
        except Exception as e1:
            print(f"❌ Method 1 failed: {e1}")
            print("🔄 Trying alternative method...")
            
            # Method 2: Manual SMTP connection
            async with aiosmtplib.SMTP(hostname=SMTP_SERVER, port=SMTP_PORT) as server:
                print("🔄 Connected to SMTP server")
                
                # Start TLS only if not already using TLS
                if not server.is_secured:
                    await server.starttls()
                    print("🔄 TLS started")
                
                await server.login(SMTP_USERNAME, SMTP_PASSWORD)
                print("🔄 Authenticated successfully")
                
                await server.send_message(msg)
                print("✅ Email sent successfully using manual connection!")
                return True
        
    except aiosmtplib.SMTPException as e:
        print(f"❌ SMTP Error: {e}")
        return False
    except Exception as e:
        print(f"❌ General Error sending email: {e}")
        print(f"❌ Error type: {type(e).__name__}")
        import traceback
        print(f"❌ Traceback: {traceback.format_exc()}")
        return False

def generate_history_pdf(history_record, subject_name: str) -> str:
    """Generate PDF for medical history record."""
    try:
        # Create PDF in memory
        buffer = io.BytesIO()
        p = canvas.Canvas(buffer, pagesize=letter)
        width, height = letter
        
        # Header
        p.setFont("Helvetica-Bold", 16)
        p.drawString(50, height - 50, "Medical History Record")
        
        # Patient Info
        y = height - 100
        p.setFont("Helvetica-Bold", 12)
        p.drawString(50, y, f"Patient: {history_record['patient_name']}")
        y -= 25
        
        if history_record['patient_age']:
            p.drawString(50, y, f"Age: {history_record['patient_age']}")
            y -= 25
        
        if history_record['patient_gender']:
            p.drawString(50, y, f"Gender: {history_record['patient_gender']}")
            y -= 25
        
        p.drawString(50, y, f"Subject: {subject_name}")
        y -= 25
        
        p.drawString(50, y, f"Created by: {history_record['created_by']}")
        y -= 25
        
        p.drawString(50, y, f"Date: {history_record['created_at']}")
        y -= 40
        
        # Medical Details
        p.setFont("Helvetica", 10)
        
        if history_record['condition_description']:
            p.drawString(50, y, "Condition:")
            y -= 15
            # Wrap text
            lines = history_record['condition_description'].split('\n')
            for line in lines:
                if len(line) > 80:
                    words = line.split(' ')
                    current_line = ""
                    for word in words:
                        if len(current_line + word) < 80:
                            current_line += word + " "
                        else:
                            p.drawString(70, y, current_line.strip())
                            y -= 15
                            current_line = word + " "
                    if current_line:
                        p.drawString(70, y, current_line.strip())
                        y -= 15
                else:
                    p.drawString(70, y, line)
                    y -= 15
            y -= 10
        
        if history_record['diagnosis']:
            p.drawString(50, y, "Diagnosis:")
            y -= 15
            p.drawString(70, y, history_record['diagnosis'])
            y -= 25
        
        if history_record['treatment']:
            p.drawString(50, y, "Treatment:")
            y -= 15
            p.drawString(70, y, history_record['treatment'])
            y -= 25
        
        if history_record['notes']:
            p.drawString(50, y, "Notes:")
            y -= 15
            p.drawString(70, y, history_record['notes'])
        
        p.save()
        
        # Save to file
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"medical_history_{history_record['patient_name']}_{timestamp}.pdf"
        filepath = os.path.join("uploads", filename)
        
        os.makedirs("uploads", exist_ok=True)
        with open(filepath, "wb") as f:
            f.write(buffer.getvalue())
        
        return filepath
    except Exception as e:
        print(f"Error generating PDF: {e}")
        return None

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
    reminder_time: Optional[str] = Form(None),
    created_by: str = Form(...),
    file: Optional[UploadFile] = File(None)
):
    """Create a new medical history record."""
    
    if not patient_name.strip():
        raise HTTPException(status_code=400, detail="Patient name is required")
    
    # Combine reminder date and time
    reminder_datetime = None
    if reminder_date and reminder_time:
        try:
            reminder_datetime = f"{reminder_date} {reminder_time}"
            # Validate datetime format
            datetime.strptime(reminder_datetime, "%Y-%m-%d %H:%M")
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid reminder date/time format")
    
    # Handle file upload
    file_path = None
    if file and file.filename:
        upload_dir = "uploads"
        os.makedirs(upload_dir, exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        file_extension = os.path.splitext(file.filename)[1]
        unique_filename = f"{timestamp}_{file.filename}"
        file_path = os.path.join(upload_dir, unique_filename)
        
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute('''
            INSERT INTO medical_history (
                subject_id, patient_name, patient_age, patient_gender,
                condition_description, diagnosis, treatment, notes,
                reminder_date, reminder_datetime, file_path, created_by
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            subject_id, patient_name.strip(), patient_age, patient_gender,
            condition_description, diagnosis, treatment, notes,
            reminder_date, reminder_datetime, file_path, created_by
        ))
        conn.commit()
        history_id = cursor.lastrowid
        
        # Get the created record with subject name
        cursor.execute('''
            SELECT mh.*, s.name as subject_name 
            FROM medical_history mh 
            LEFT JOIN subjects s ON mh.subject_id = s.id 
            WHERE mh.id = ?
        ''', (history_id,))
        history_record = cursor.fetchone()
        
        # Get user email for notification
        cursor.execute("SELECT email FROM users WHERE username = ?", (created_by,))
        user = cursor.fetchone()
        user_email = user["email"] if user and user["email"] else None
        
        # Send immediate confirmation email if user has email
        if user_email:
            asyncio.create_task(send_confirmation_email(
                history_record, user_email
            ))
        
        # Schedule reminder email if datetime is set and user has email
        if reminder_datetime and user_email:
            asyncio.create_task(schedule_reminder_email(
                history_record, user_email, reminder_datetime
            ))
        
        return {"message": "Medical history added successfully", "id": history_id}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error creating medical history: {str(e)}")
    finally:
        conn.close()

async def send_confirmation_email(history_record, user_email: str):
    """Send immediate confirmation email when medical history is created."""
    print(f"🔔 Sending confirmation email to: {user_email}")
    try:
        subject_name = history_record.get("subject_name", "Unknown Subject")
        
        # Send confirmation email
        subject = f"Medical History Record Created - {history_record['patient_name']}"
        body = f"""
        <html>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                <h2 style="color: #667eea; border-bottom: 2px solid #667eea; padding-bottom: 10px;">
                    📋 Medical History Record Created Successfully
                </h2>
                <p>Hello <strong>{history_record['created_by']}</strong>,</p>
                <p>Your medical history record has been successfully created and saved in the system.</p>
                
                <div style="background: #f8f9fc; padding: 20px; border-radius: 10px; margin: 20px 0;">
                    <h3 style="color: #667eea; margin-top: 0;">Record Details:</h3>
                    <ul style="list-style: none; padding: 0;">
                        <li style="margin: 8px 0;"><strong>📚 Subject:</strong> {subject_name}</li>
                        <li style="margin: 8px 0;"><strong>👤 Patient:</strong> {history_record['patient_name']}</li>
                        {f'<li style="margin: 8px 0;"><strong>🎂 Age:</strong> {history_record["patient_age"]}</li>' if history_record.get('patient_age') else ''}
                        {f'<li style="margin: 8px 0;"><strong>⚧ Gender:</strong> {history_record["patient_gender"]}</li>' if history_record.get('patient_gender') else ''}
                        {f'<li style="margin: 8px 0;"><strong>🩺 Condition:</strong> {history_record["condition_description"]}</li>' if history_record.get('condition_description') else ''}
                        {f'<li style="margin: 8px 0;"><strong>🔍 Diagnosis:</strong> {history_record["diagnosis"]}</li>' if history_record.get('diagnosis') else ''}
                        {f'<li style="margin: 8px 0;"><strong>💊 Treatment:</strong> {history_record["treatment"]}</li>' if history_record.get('treatment') else ''}
                        {f'<li style="margin: 8px 0;"><strong>⏰ Reminder Set:</strong> {history_record["reminder_datetime"]}</li>' if history_record.get('reminder_datetime') else ''}
                        <li style="margin: 8px 0;"><strong>📅 Created:</strong> {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}</li>
                    </ul>
                </div>
                
                {f'<p><strong>📝 Notes:</strong> {history_record["notes"]}</p>' if history_record.get('notes') else ''}
                
                <div style="background: #e3f2fd; padding: 15px; border-radius: 8px; margin: 20px 0;">
                    <p style="margin: 0; color: #1976d2;">
                        <strong>💡 Tip:</strong> You can view all your medical history records by clicking 
                        "📋 View History" in your dashboard navigation.
                    </p>
                </div>
                
                <p style="margin-top: 30px;">
                    Best regards,<br>
                    <strong style="color: #667eea;">Medico Application Team</strong>
                </p>
                
                <div style="text-align: center; margin-top: 30px; padding: 15px; background: #f5f5f5; border-radius: 8px;">
                    <small style="color: #666;">
                        This is an automated confirmation email. Please do not reply to this email.
                    </small>
                </div>
            </div>
        </body>
        </html>
        """
        
        email_sent = await send_email(user_email, subject, body)
        if email_sent:
            print(f"✅ Confirmation email sent successfully to {user_email} for patient {history_record['patient_name']}")
        else:
            print(f"❌ Failed to send confirmation email to {user_email}")
        
        return email_sent
        
    except Exception as e:
        print(f"❌ Error in send_confirmation_email: {e}")
        import traceback
        print(f"❌ Traceback: {traceback.format_exc()}")
        return False

async def schedule_reminder_email(history_record, user_email: str, reminder_datetime: str):
    """Schedule reminder email to be sent 30 minutes before reminder time."""
    print(f"🔔 REMINDER SCHEDULING STARTED")
    print(f"📧 User Email: {user_email}")
    print(f"⏰ Reminder DateTime: {reminder_datetime}")
    print(f"👤 Patient: {history_record.get('patient_name', 'Unknown')}")
    
    try:
        # Parse the reminder datetime
        reminder_dt = datetime.strptime(reminder_datetime, "%Y-%m-%d %H:%M")
        notification_time = reminder_dt - timedelta(minutes=30)
        now = datetime.now()
        
        print(f"📅 Reminder Time: {reminder_dt.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"📧 Email Send Time: {notification_time.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"🕐 Current Time: {now.strftime('%Y-%m-%d %H:%M:%S')}")
        
        if notification_time > now:
            wait_seconds = (notification_time - now).total_seconds()
            print(f"⏳ Will wait {wait_seconds:.1f} seconds ({wait_seconds/60:.1f} minutes)")
            print(f"✅ REMINDER SCHEDULED SUCCESSFULLY - Email will be sent at {notification_time.strftime('%H:%M:%S')}")
            
            # Wait until it's time to send
            await asyncio.sleep(wait_seconds)
            
            print(f"🚀 TIME TO SEND REMINDER EMAIL!")
            print(f"📧 Sending to: {user_email}")
            
            # Generate PDF
            subject_name = history_record.get("subject_name", "Unknown Subject")
            pdf_path = generate_history_pdf(history_record, subject_name)
            
            # Send email
            subject = f"Medical History Reminder - {history_record['patient_name']}"
            body = f"""
            <html>
            <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
                <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                    <h2 style="color: #667eea; border-bottom: 2px solid #667eea; padding-bottom: 10px;">
                        ⏰ Medical History Reminder
                    </h2>
                    <p>This is a scheduled reminder for your medical history record:</p>
                    
                    <div style="background: #fff3cd; padding: 20px; border-radius: 10px; margin: 20px 0; border-left: 4px solid #ffc107;">
                        <h3 style="color: #856404; margin-top: 0;">📋 Appointment Details:</h3>
                        <ul style="list-style: none; padding: 0;">
                            <li style="margin: 8px 0;"><strong>👤 Patient:</strong> {history_record['patient_name']}</li>
                            <li style="margin: 8px 0;"><strong>📚 Subject:</strong> {subject_name}</li>
                            <li style="margin: 8px 0;"><strong>⏰ Scheduled Time:</strong> {reminder_datetime}</li>
                            <li style="margin: 8px 0;"><strong>📧 Reminder Sent:</strong> {now.strftime('%Y-%m-%d %H:%M:%S')}</li>
                        </ul>
                    </div>
                    
                    {f'<div style="background: #f8f9fc; padding: 15px; border-radius: 8px; margin: 20px 0;"><p><strong>🩺 Condition:</strong> {history_record["condition_description"]}</p></div>' if history_record.get('condition_description') else ''}
                    {f'<div style="background: #f8f9fc; padding: 15px; border-radius: 8px; margin: 20px 0;"><p><strong>🔍 Diagnosis:</strong> {history_record["diagnosis"]}</p></div>' if history_record.get('diagnosis') else ''}
                    {f'<div style="background: #f8f9fc; padding: 15px; border-radius: 8px; margin: 20px 0;"><p><strong>💊 Treatment:</strong> {history_record["treatment"]}</p></div>' if history_record.get('treatment') else ''}
                    
                    <p>Please find the detailed medical history attached as a PDF.</p>
                    
                    <p style="margin-top: 30px;">
                        Best regards,<br>
                        <strong style="color: #667eea;">Medico Application Team</strong>
                    </p>
                </div>
            </body>
            </html>
            """
            
            email_sent = await send_email(user_email, subject, body, pdf_path)
            
            if email_sent:
                print(f"✅ REMINDER EMAIL SENT SUCCESSFULLY to {user_email}")
            else:
                print(f"❌ FAILED to send reminder email to {user_email}")
            
            # Clean up PDF file after sending
            if pdf_path and os.path.exists(pdf_path):
                os.remove(pdf_path)
                print(f"🗑️ Cleaned up PDF file: {pdf_path}")
                
        else:
            print(f"⚠️ REMINDER TIME HAS ALREADY PASSED!")
            print(f"   Notification time was: {notification_time.strftime('%Y-%m-%d %H:%M:%S')}")
            print(f"   Current time is: {now.strftime('%Y-%m-%d %H:%M:%S')}")
            print(f"   Difference: {(now - notification_time).total_seconds()} seconds ago")
            
    except Exception as e:
        print(f"❌ ERROR IN REMINDER SCHEDULING: {e}")
        import traceback
        print(f"❌ Traceback: {traceback.format_exc()}")
                    <li><strong>Subject:</strong> {subject_name}</li>
                    <li><strong>Reminder Time:</strong> {reminder_datetime}</li>
                </ul>
                <p>Please find the detailed medical history attached as a PDF.</p>
                <p>Best regards,<br>Medico Application Team</p>
            </body>
            </html>
            """
            
            await send_email(user_email, subject, body, pdf_path)
            
            # Clean up PDF file after sending
            if pdf_path and os.path.exists(pdf_path):
                os.remove(pdf_path)
                
    except Exception as e:
        print(f"Error in reminder email scheduling: {e}")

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
            reminder_datetime=record["reminder_datetime"],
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
            reminder_datetime=record["reminder_datetime"],
            file_path=record["file_path"],
            created_by=record["created_by"],
            created_at=record["created_at"]
        )
        for record in records
    ]

@app.get("/api/medical-history/user/{username}", response_model=List[MedicalHistoryResponse])
def get_medical_history_by_user(username: str):
    """Get medical history records created by a specific user."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT 
            mh.*,
            s.name as subject_name
        FROM medical_history mh
        LEFT JOIN subjects s ON mh.subject_id = s.id
        WHERE mh.created_by = ?
        ORDER BY mh.created_at DESC
    ''', (username,))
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
            reminder_datetime=record["reminder_datetime"],
            file_path=record["file_path"],
            created_by=record["created_by"],
            created_at=record["created_at"]
        )
        for record in records
    ]

@app.post("/api/test-email/{username}")
async def test_email(username: str):
    """Send a test email to verify email functionality."""
    print(f"🧪 Test email requested for user: {username}")
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        # Get user email
        cursor.execute("SELECT email FROM users WHERE username = ?", (username,))
        user = cursor.fetchone()
        
        if not user or not user["email"]:
            print(f"❌ User {username} not found or no email address set")
            raise HTTPException(status_code=404, detail="User not found or no email address set")
        
        user_email = user["email"]
        print(f"📧 Found user email: {user_email}")
        
        # Send test email
        subject = "🧪 Test Email from Medico Application"
        body = f"""
        <html>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                <h2 style="color: #667eea; border-bottom: 2px solid #667eea; padding-bottom: 10px;">
                    🧪 Email Test Successful!
                </h2>
                <p>Hello <strong>{username}</strong>,</p>
                <p>This is a test email to verify that your email configuration is working correctly.</p>
                
                <div style="background: #e8f5e8; padding: 20px; border-radius: 10px; margin: 20px 0; border-left: 4px solid #4caf50;">
                    <h3 style="color: #2e7d32; margin-top: 0;">✅ Email System Status: Active</h3>
                    <ul style="list-style: none; padding: 0;">
                        <li style="margin: 8px 0;">📧 <strong>Email:</strong> {user_email}</li>
                        <li style="margin: 8px 0;">👤 <strong>Username:</strong> {username}</li>
                        <li style="margin: 8px 0;">⏰ <strong>Test Time:</strong> {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}</li>
                        <li style="margin: 8px 0;">🔔 <strong>Notifications:</strong> Enabled</li>
                    </ul>
                </div>
                
                <div style="background: #fff3cd; padding: 15px; border-radius: 8px; margin: 20px 0; border-left: 4px solid #ffc107;">
                    <p style="margin: 0; color: #856404;">
                        <strong>📋 What this means:</strong><br>
                        • You will receive confirmation emails when you create medical history records<br>
                        • You will get reminder emails 30 minutes before scheduled reminders<br>
                        • All emails will include relevant attachments and details
                    </p>
                </div>
                
                <p style="margin-top: 30px;">
                    Best regards,<br>
                    <strong style="color: #667eea;">Medico Application Team</strong>
                </p>
                
                <div style="text-align: center; margin-top: 30px; padding: 15px; background: #f5f5f5; border-radius: 8px;">
                    <small style="color: #666;">
                        This is a test email. If you received this, your email notifications are working perfectly!
                    </small>
                </div>
            </div>
        </body>
        </html>
        """
        
        print("🔄 Attempting to send test email...")
        email_sent = await send_email(user_email, subject, body)
        
        if email_sent:
            print(f"✅ Test email sent successfully to {user_email}")
            return {
                "message": "Test email sent successfully!", 
                "email": user_email,
                "timestamp": datetime.now().isoformat(),
                "status": "success"
            }
        else:
            print(f"❌ Failed to send test email to {user_email}")
            raise HTTPException(status_code=500, detail="Failed to send test email. Check server logs for details.")
        
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except Exception as e:
        print(f"❌ Error in test_email endpoint: {e}")
        import traceback
        print(f"❌ Traceback: {traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=f"Error sending test email: {str(e)}")
    finally:
        conn.close()

if __name__ == "__main__":
    import uvicorn  
    uvicorn.run(app, host="0.0.0.0", port=8000) 
