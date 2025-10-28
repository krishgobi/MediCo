#!/usr/bin/env python3
"""
Test reminder email scheduling with near-future time
"""

import requests
import json
from datetime import datetime, timedelta

def test_reminder_scheduling():
    """Test reminder scheduling with a time 2 minutes from now."""
    print("🧪 Testing Reminder Email Scheduling")
    print("=" * 50)
    
    base_url = "http://localhost:8000"
    
    # Calculate a time 2 minutes from now for testing
    future_time = datetime.now() + timedelta(minutes=2)
    reminder_date = future_time.strftime("%Y-%m-%d")
    reminder_time = future_time.strftime("%H:%M")
    
    print(f"⏰ Setting reminder for: {reminder_date} {reminder_time}")
    print(f"📧 Email should be sent at: {(future_time - timedelta(minutes=30)).strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Get users to find one with email
    try:
        users_response = requests.get(f"{base_url}/api/users")
        if users_response.status_code == 200:
            users = users_response.json()
            user_with_email = None
            for user in users:
                if user.get('email'):
                    user_with_email = user
                    break
            
            if user_with_email:
                print(f"👤 Using user: {user_with_email['username']} ({user_with_email['email']})")
                
                # Get subjects
                subjects_response = requests.get(f"{base_url}/api/subjects")
                if subjects_response.status_code == 200:
                    subjects = subjects_response.json()
                    if subjects:
                        subject_id = subjects[0]['id']
                        print(f"📚 Using subject: {subjects[0]['name']}")
                        
                        # Create medical history with reminder
                        form_data = {
                            'subject_id': subject_id,
                            'patient_name': 'Test Patient for Reminder',
                            'patient_age': 30,
                            'patient_gender': 'Male',
                            'condition_description': 'Test condition for reminder email',
                            'diagnosis': 'Test diagnosis',
                            'treatment': 'Test treatment',
                            'reminder_date': reminder_date,
                            'reminder_time': reminder_time,
                            'created_by': user_with_email['username'],
                            'notes': 'This is a test record to verify reminder email scheduling'
                        }
                        
                        print("📤 Creating medical history record...")
                        response = requests.post(f"{base_url}/api/medical-history", data=form_data)
                        
                        if response.status_code == 200:
                            result = response.json()
                            print(f"✅ Medical history created successfully!")
                            print(f"📋 Record ID: {result['id']}")
                            print(f"📧 Check server logs for reminder scheduling details")
                            print(f"⏰ Reminder email should be sent in ~{(future_time - timedelta(minutes=30) - datetime.now()).total_seconds()/60:.1f} minutes")
                            return True
                        else:
                            print(f"❌ Failed to create medical history: {response.status_code}")
                            print(f"Response: {response.text}")
                            return False
                    else:
                        print("❌ No subjects found. Create a subject first.")
                        return False
                else:
                    print(f"❌ Failed to get subjects: {subjects_response.status_code}")
                    return False
            else:
                print("❌ No users with email found.")
                return False
        else:
            print(f"❌ Failed to get users: {users_response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

if __name__ == "__main__":
    result = test_reminder_scheduling()
    if result:
        print("\n🎯 Test submitted! Check server terminal for debugging output.")
    else:
        print("\n❌ Test failed. Check the issues above.")