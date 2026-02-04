#!/usr/bin/env python3
"""
Test script for email notifier
Tests if the email configuration and sending works correctly
"""

import os
import sys
from dotenv import load_dotenv


ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT_DIR)
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from email_notifier import EmailNotifier


def test_email_configuration():
    """Test if email configuration is properly set up"""
    print("=" * 60)
    print("EMAIL NOTIFIER TEST")
    print("=" * 60)
    print()
    
    load_dotenv()
    
    sender_email = os.getenv('SENDER_EMAIL')
    sender_password = os.getenv('SENDER_PASSWORD')
    notification_email = os.getenv('NOTIFICATION_EMAIL', 'michael.chan.2009s@gmail.com')
    recipients = [r.strip() for r in notification_email.split(',') if r.strip()]
    
    print("1. Checking configuration...")
    print("-" * 60)
    
    if not sender_email:
        print("✗ SENDER_EMAIL not configured in .env")
        return False
    else:
        print(f"✓ SENDER_EMAIL: {sender_email}")
    
    if not sender_password:
        print("✗ SENDER_PASSWORD not configured in .env")
        return False
    else:
        print(f"✓ SENDER_PASSWORD: {'*' * len(sender_password)} (hidden)")
    
    print(f"✓ NOTIFICATION_EMAIL: {', '.join(recipients)}")
    print()
    
    # Show email-specific instructions
    if sender_email.endswith("@qq.com"):
        print("📝 QQ Email Instructions:")
        print("-" * 60)
        print("1. Go to: https://mail.qq.com")
        print("2. Account Security → Authorization Code")
        print("3. Enable IMAP/SMTP and generate authorization code")
        print("4. Use the authorization code as SENDER_PASSWORD (not your QQ password)")
        print()
    elif sender_email.endswith("@gmail.com"):
        print("📝 Gmail Instructions:")
        print("-" * 60)
        print("1. Enable 2-Step Verification on your Google Account")
        print("2. Go to: https://myaccount.google.com/apppasswords")
        print("3. Generate an App Password for Mail")
        print("4. Use the 16-character app password as SENDER_PASSWORD")
        print()
    
    return True


def send_test_email():
    """Send a test email"""
    print("2. Sending test email...")
    print("-" * 60)
    
    notifier = EmailNotifier()
    
    # Create sample post data
    test_posts = [
        {
            "Timestamp": "2025-12-12 10:30:45",
            "Your Name": "Test User",
            "Photo URL": "https://example.com/photo.jpg",
            "Caption": "This is a test post for email notifier",
            "Status": "Test"
        }
    ]
    
    recipient_email = os.getenv('NOTIFICATION_EMAIL', 'michael.chan.2009s@gmail.com')
    recipients = [r.strip() for r in recipient_email.split(',') if r.strip()]

    print(f"Sending to: {', '.join(recipients)}")
    success = notifier.send_new_post_notification(
        recipient_email=recipient_email,
        post_count=1,
        posts_data=test_posts
    )
    
    print()
    
    if success:
        print("✓ Email sent successfully!")
        print()
        print("=" * 60)
        print("EMAIL NOTIFIER IS WORKING")
        print("=" * 60)
        return True
    else:
        print("✗ Failed to send email. Check your configuration.")
        print()
        print("=" * 60)
        print("EMAIL NOTIFIER TEST FAILED")
        print("=" * 60)
        return False


def main():
    """Main test function"""
    try:
        # Check configuration
        if not test_email_configuration():
            print()
            print("Please configure SENDER_EMAIL and SENDER_PASSWORD in .env file")
            sys.exit(1)
        
        # Send test email
        if not send_test_email():
            sys.exit(1)
        
    except KeyboardInterrupt:
        print("\n\nTest cancelled by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
