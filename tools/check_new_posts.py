#!/usr/bin/env python3
"""
Check for new posts from Google Forms
Monitors for new responses without posting them
"""

import os
import sys
from datetime import datetime


ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT_DIR)
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from dotenv import load_dotenv
from google_forms_client import GoogleFormsClient
from email_notifier import EmailNotifier


def load_config():
    """Load configuration from environment variables"""
    load_dotenv()
    
    config = {
        'google_form_id': os.getenv('GOOGLE_FORM_ID'),
        'google_credentials_file': os.getenv('GOOGLE_CREDENTIALS_FILE', 'credentials.json'),
        'google_sheet_name': os.getenv('GOOGLE_SHEET_NAME', 'Form Responses 1'),
        'notification_email': os.getenv('NOTIFICATION_EMAIL', 'michael.chan.2009s@gmail.com'),
    }
    
    if not config['google_form_id']:
        print("Error: Google Form ID not configured")
        print("Please set GOOGLE_FORM_ID in .env file")
        return None
    
    return config


def check_new_posts():
    """Check for new unprocessed posts from Google Forms"""
    print("=" * 60)
    print("CHECKING FOR NEW POSTS FROM GOOGLE FORMS")
    print("=" * 60)
    print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    
    # Load configuration
    config = load_config()
    if not config:
        sys.exit(1)
    
    # Initialize Google Forms client
    print("Authenticating with Google Forms...")
    forms_client = GoogleFormsClient(
        credentials_file=config['google_credentials_file']
    )
    
    if not forms_client.authenticate():
        print("✗ Failed to authenticate with Google API")
        sys.exit(1)
    
    print("✓ Successfully authenticated\n")
    
    # Get all responses
    print(f"Fetching responses from: {config['google_sheet_name']}...")
    all_responses = forms_client.get_form_responses(
        spreadsheet_id=config['google_form_id'],
        range_name=config['google_sheet_name']
    )
    
    if not all_responses:
        print("✗ No responses found")
        return
    
    print(f"✓ Total responses: {len(all_responses) - 1} (excluding header)\n")
    
    # Get unprocessed responses (check for colored timestamps)
    print("Checking for unprocessed posts...")
    unprocessed = forms_client.get_unprocessed_responses(
        spreadsheet_id=config['google_form_id'],
        range_name=config['google_sheet_name'],
        check_colored=True  # Skip rows with colored timestamps
    )
    
    if not unprocessed:
        print("✓ No new posts to process\n")
        return
    
    print(f"✓ Found {len(unprocessed)} NEW POST(S)!\n")
    print("=" * 60)
    
    # Display each unprocessed response
    for i, response in enumerate(unprocessed, start=1):
        print(f"\n[Post #{i}]")
        print("-" * 60)
        
        # Display all fields
        for key, value in response.items():
            if key != '_id':
                # Truncate long values
                display_value = value if len(str(value)) <= 50 else str(value)[:47] + "..."
                print(f"  {key}: {display_value}")
        
        print(f"  Status: UNPROCESSED (Ready to post)")
    
    print("\n" + "=" * 60)
    print(f"\nSummary:")
    print(f"  Total new posts: {len(unprocessed)}")
    print(f"  Ready to post: {len(unprocessed)}")
    
    # Send email notification
    print(f"\nSending email notification...")
    notifier = EmailNotifier()
    recipients = [r.strip() for r in config['notification_email'].split(',') if r.strip()]
    print(f"Sending to: {', '.join(recipients)}")
    sent = notifier.send_new_post_notification(
        recipient_email=config['notification_email'],
        post_count=len(unprocessed),
        posts_data=unprocessed
    )
    if sent:
        print("✅ Email notification sent successfully")
    else:
        print("⚠️ Email notification failed for all recipients")
    
    print(f"\nRun 'python ig_autopost.py' to start posting these responses")
    print("=" * 60)


def main():
    """Main function"""
    try:
        check_new_posts()
    except KeyboardInterrupt:
        print("\n\nCheck cancelled by user")
    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
