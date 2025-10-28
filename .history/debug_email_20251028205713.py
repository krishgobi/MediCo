#!/usr/bin/env python3
"""
Comprehensive email debugging script
"""

import asyncio
import aiosmtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from dotenv import load_dotenv
import os
import traceback

# Load environment variables
load_dotenv()

# Email configuration
SMTP_SERVER = os.getenv("SMTP_SERVER", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", 587))
SMTP_USERNAME = os.getenv("SMTP_USERNAME")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD")
SENDER_EMAIL = os.getenv("SENDER_EMAIL")

async def comprehensive_email_test():
    """Comprehensive email testing with detailed debugging."""
    print("🔍 COMPREHENSIVE EMAIL DEBUGGING")
    print("=" * 60)
    
    # Step 1: Configuration Check
    print("📋 STEP 1: Configuration Check")
    print(f"📧 SMTP Server: {SMTP_SERVER}")
    print(f"📧 SMTP Port: {SMTP_PORT}")
    print(f"📧 Username: {SMTP_USERNAME}")
    print(f"📧 Sender Email: {SENDER_EMAIL}")
    print(f"📧 Password: {'✅ Set (' + str(len(SMTP_PASSWORD)) + ' chars)' if SMTP_PASSWORD else '❌ Not Set'}")
    print()
    
    if not all([SMTP_USERNAME, SMTP_PASSWORD, SENDER_EMAIL]):
        print("❌ FAILED: Email configuration incomplete!")
        return False
    
    # Step 2: Connection Test
    print("📋 STEP 2: SMTP Connection Test")
    try:
        print(f"🔄 Testing aiosmtplib.send method...")
        
        # Create a simple test message
        test_msg = MIMEMultipart()
        test_msg['From'] = SENDER_EMAIL
        test_msg['To'] = SENDER_EMAIL
        test_msg['Subject'] = "Connection Test"
        test_msg.attach(MIMEText("Connection test", 'plain'))
        
        # Test the send method
        await aiosmtplib.send(
            test_msg,
            hostname=SMTP_SERVER,
            port=SMTP_PORT,
            start_tls=True,
            username=SMTP_USERNAME,
            password=SMTP_PASSWORD,
            timeout=60,
        )
        print("✅ aiosmtplib.send method works correctly")
        
    except Exception as e:
        print(f"❌ FAILED: aiosmtplib.send error: {e}")
        print(f"❌ Error type: {type(e).__name__}")
        
        # Try alternative method
        try:
            print("🔄 Trying manual SMTP connection...")
            async with aiosmtplib.SMTP(hostname=SMTP_SERVER, port=SMTP_PORT) as server:
                print("✅ Connected to SMTP server")
                
                # Check if TLS is needed
                if not server.is_secured:
                    print("🔄 Starting TLS...")
                    await server.starttls()
                    print("✅ TLS started successfully")
                else:
                    print("✅ Connection already secured")
                
                print("🔄 Authenticating...")
                await server.login(SMTP_USERNAME, SMTP_PASSWORD)
                print("✅ Authentication successful")
                
        except Exception as e2:
            print(f"❌ FAILED: Manual connection error: {e2}")
            traceback.print_exc()
            return False
    
    # Step 3: Email Sending Test
    print("\n📋 STEP 3: Email Sending Test")
    test_recipient = SENDER_EMAIL  # Send to ourselves
    
    try:
        print(f"📧 Preparing email to: {test_recipient}")
        
        # Create message
        msg = MIMEMultipart()
        msg['From'] = SENDER_EMAIL
        msg['To'] = test_recipient
        msg['Subject'] = "🧪 Medico App - Complete Email Test"
        
        # Email body
        body = """
        <html>
        <body style="font-family: Arial, sans-serif;">
            <h2 style="color: #667eea;">🧪 Complete Email Test Successful!</h2>
            <p>This comprehensive test confirms that the Medico Application email system is working correctly.</p>
            <div style="background: #f0f8ff; padding: 15px; border-radius: 8px; margin: 20px 0;">
                <h3>Test Results:</h3>
                <ul>
                    <li>✅ SMTP Connection: Successful</li>
                    <li>✅ TLS Encryption: Enabled</li>
                    <li>✅ Authentication: Successful</li>
                    <li>✅ Email Sending: Successful</li>
                </ul>
            </div>
            <p><strong>Configuration:</strong></p>
            <ul>
                <li>SMTP Server: {smtp_server}</li>
                <li>Port: {port}</li>
                <li>From: {sender}</li>
                <li>To: {recipient}</li>
            </ul>
            <p style="color: green;"><strong>🎉 Email system is fully operational!</strong></p>
        </body>
        </html>
        """.format(
            smtp_server=SMTP_SERVER,
            port=SMTP_PORT,
            sender=SENDER_EMAIL,
            recipient=test_recipient
        )
        
        msg.attach(MIMEText(body, 'html'))
        
        print("🔄 Sending test email...")
        
        # Send email using the same method as main application
        await aiosmtplib.send(
            msg,
            hostname=SMTP_SERVER,
            port=SMTP_PORT,
            start_tls=True,
            username=SMTP_USERNAME,
            password=SMTP_PASSWORD,
            timeout=60,  # Increased timeout
        )
        
        print("✅ STEP 3 SUCCESSFUL: Test email sent!")
        print(f"📧 Check inbox of: {test_recipient}")
        
    except Exception as e:
        print(f"❌ FAILED: Email sending error: {e}")
        print(f"❌ Error type: {type(e).__name__}")
        traceback.print_exc()
        return False
    
    print("\n🎉 ALL TESTS PASSED! Email system is working correctly.")
    return True

if __name__ == "__main__":
    result = asyncio.run(comprehensive_email_test())
    if result:
        print("\n✅ Email system is ready for use in the main application!")
    else:
        print("\n❌ Email system needs to be fixed before use.")