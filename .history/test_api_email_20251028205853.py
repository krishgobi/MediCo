#!/usr/bin/env python3
"""
Test the web API email functionality
"""

import requests
import json

def test_api_email():
    """Test email functionality through the web API."""
    print("🧪 Testing Web API Email Functionality")
    print("=" * 50)
    
    base_url = "http://localhost:8000"
    
    # First, let's check if we have any users in the system
    try:
        print("📋 Step 1: Checking for existing users...")
        users_response = requests.get(f"{base_url}/api/users")
        
        if users_response.status_code == 200:
            users = users_response.json()
            print(f"✅ Found {len(users)} users in system")
            
            # Find a user with an email
            user_with_email = None
            for user in users:
                if user.get('email'):
                    user_with_email = user
                    break
            
            if user_with_email:
                print(f"📧 Found user with email: {user_with_email['username']} ({user_with_email['email']})")
                
                # Test email functionality
                print("📋 Step 2: Testing email API...")
                email_response = requests.post(f"{base_url}/api/test-email/{user_with_email['username']}")
                
                if email_response.status_code == 200:
                    result = email_response.json()
                    print("✅ Email API test successful!")
                    print(f"📧 Email sent to: {result['email']}")
                    print(f"⏰ Timestamp: {result['timestamp']}")
                    return True
                else:
                    print(f"❌ Email API test failed: {email_response.status_code}")
                    print(f"Response: {email_response.text}")
                    return False
            else:
                print("❌ No users with email found. Add an email to a user first.")
                return False
        else:
            print(f"❌ Failed to get users: {users_response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Error testing API: {e}")
        return False

if __name__ == "__main__":
    result = test_api_email()
    if result:
        print("\n🎉 Web API email functionality is working!")
    else:
        print("\n❌ Web API email functionality needs attention.")
        print("💡 Try adding an email to a user in the web interface first.")