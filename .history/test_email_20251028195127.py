#!/usr/bin/env python3
"""
Test email functionality independently
"""

import asyncio
import aiosmtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from dotenv import load_dotenv
import os

# Load environment variables
load_dotenv()

# Email configuration
SMTP_SERVER = os.getenv("SMTP_SERVER", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", 587))
SMTP_USERNAME = os.getenv("SMTP_USERNAME")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD")
SENDER_EMAIL = os.getenv("SENDER_EMAIL")

async def test_email_connection():
    """Test email connection and sending."""
    print("🧪 Testing Email Configuration")
    print("=" * 50)
    
    # Check configuration
    print(f"📧 SMTP Server: {SMTP_SERVER}")
    print(f"📧 SMTP Port: {SMTP_PORT}")
    print(f"📧 Username: {SMTP_USERNAME}")
    print(f"📧 Sender Email: {SENDER_EMAIL}")
    print(f"📧 Password: {'✅ Set' if SMTP_PASSWORD else '❌ Not Set'}")
    print()
    
    if not all([SMTP_USERNAME, SMTP_PASSWORD, SENDER_EMAIL]):
        print("❌ Email configuration incomplete!")
        return False
    
    # Test recipient (you can change this to any email for testing)
    test_recipient = input("Enter test email address: ").strip()
    if not test_recipient:
        print("❌ No test email provided!")
        return False
    
    try:
        print(f"📧 Sending test email to: {test_recipient}")
        
        # Create message
        msg = MIMEMultipart()
        msg['From'] = SENDER_EMAIL
        msg['To'] = test_recipient
        msg['Subject'] = "🧪 Medico App Email Test"
        
        # Email body
        body = """
        <html>
        <body style="font-family: Arial, sans-serif;">
            <h2 style="color: #667eea;">🧪 Email Test Successful!</h2>
            <p>This is a test email from the Medico Application.</p>
            <p><strong>Configuration Details:</strong></p>
            <ul>
                <li>SMTP Server: {smtp_server}</li>
                <li>Port: {port}</li>
                <li>Sender: {sender}</li>
                <li>Test Time: {timestamp}</li>
            </ul>
            <p style="color: green;"><strong>✅ Email system is working correctly!</strong></p>
        </body>
        </html>
        """.format(
            smtp_server=SMTP_SERVER,
            port=SMTP_PORT,
            sender=SENDER_EMAIL,
            timestamp=asyncio.get_event_loop().time()
        )
        
        msg.attach(MIMEText(body, 'html'))
        
        print("🔄 Connecting to SMTP server...")
        # Send email
        await aiosmtplib.send(
            msg,
            hostname=SMTP_SERVER,
            port=SMTP_PORT,
            start_tls=True,
            username=SMTP_USERNAME,
            password=SMTP_PASSWORD,
            timeout=30,
        )
        
        print("✅ Test email sent successfully!")
        print(f"📧 Check inbox of: {test_recipient}")
        return True
        
    except Exception as e:
        print(f"❌ Error sending test email: {e}")
        print(f"❌ Error type: {type(e).__name__}")
        return False

if __name__ == "__main__":
    asyncio.run(test_email_connection())