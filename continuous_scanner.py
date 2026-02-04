#!/usr/bin/env python3
"""
Continuous Google Forms Scanner with Email Notification
Keeps scanning for new posts and sends emails immediately without delay
After sending email, starts a timer before next scan
"""

import os
import sys
import time
from datetime import datetime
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
        'scan_interval': int(os.getenv('SCAN_INTERVAL', '60')),  # Default 60 seconds
    }
    
    if not config['google_form_id']:
        print("Error: Google Form ID not configured")
        print("Please set GOOGLE_FORM_ID in .env file")
        return None
    
    return config


def initialize_scanner(config):
    """Initialize Google Forms client for scanning"""
    print("Initializing scanner...")
    print("Authenticating with Google Forms...")
    
    forms_client = GoogleFormsClient(
        credentials_file=config['google_credentials_file']
    )
    
    if not forms_client.authenticate():
        print("✗ Failed to authenticate with Google API")
        return None
    
    print("✓ Successfully authenticated with Google Forms API\n")
    return forms_client


def continuous_scan(forms_client, config):
    """Main continuous scanning loop"""
    scan_count = 0
    last_processed_count = 0
    
    print("=" * 70)
    print("CONTINUOUS GOOGLE FORMS SCANNER STARTED")
    print("=" * 70)
    print(f"Scan Interval: {config['scan_interval']} seconds")
    print(f"Notification Email: {config['notification_email']}")
    print("=" * 70)
    print(f"\nStarting continuous scan at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    
    try:
        while True:
            scan_count += 1
            scan_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            
            print(f"\n{'─' * 70}")
            print(f"[Scan #{scan_count}] {scan_time}")
            print(f"{'─' * 70}")
            
            try:
                # Fetch all responses
                print("📊 Fetching responses from Google Sheet...")
                all_responses = forms_client.get_form_responses(
                    spreadsheet_id=config['google_form_id'],
                    range_name=config['google_sheet_name']
                )
                
                if not all_responses:
                    print("⚠️  No responses found in sheet yet")
                    time.sleep(config['scan_interval'])
                    continue
                
                print(f"✓ Total responses in sheet: {len(all_responses) - 1} (excluding header)")
                
                # Get unprocessed responses
                print("🔍 Checking for unprocessed (new) posts...")
                unprocessed = forms_client.get_unprocessed_responses(
                    spreadsheet_id=config['google_form_id'],
                    range_name=config['google_sheet_name'],
                    check_colored=True  # Skip rows with colored timestamps
                )
                
                if not unprocessed:
                    print("✓ No new posts found")
                    print(f"⏳ Timer started: Next scan in {config['scan_interval']} seconds...")
                    time.sleep(config['scan_interval'])
                    continue
                
                # New posts detected!
                new_posts_count = len(unprocessed) - last_processed_count
                
                if new_posts_count > 0:
                    print(f"\n🎉 FOUND {new_posts_count} NEW POST(S)!")
                    print("=" * 70)
                    
                    # Display new posts
                    for i, response in enumerate(unprocessed[-new_posts_count:], start=1):
                        print(f"\n[New Post #{i}]")
                        print("-" * 70)
                        
                        for key, value in response.items():
                            if key != '_id':
                                display_value = value if len(str(value)) <= 60 else str(value)[:57] + "..."
                                print(f"  {key}: {display_value}")
                    
                    print("\n" + "=" * 70)
                    
                    # Send email notification IMMEDIATELY without delay
                    print("\n📧 SENDING EMAIL NOTIFICATION...")
                    notifier = EmailNotifier()
                    email_sent = notifier.send_new_post_notification(
                        recipient_email=config['notification_email'],
                        post_count=new_posts_count,
                        posts_data=unprocessed[-new_posts_count:]
                    )
                    
                    if email_sent:
                        print("\n✅ EMAIL SENT SUCCESSFULLY!")
                        last_processed_count = len(unprocessed)
                    else:
                        print("\n⚠️  EMAIL NOTIFICATION FAILED - Will retry on next scan")
                else:
                    print(f"✓ No new posts since last scan")
                
                # After email sent, start timer
                print(f"\n⏳ Timer started: Next scan in {config['scan_interval']} seconds...")
                print(f"   [Will resume scanning at {(datetime.fromtimestamp(time.time() + config['scan_interval'])).strftime('%H:%M:%S')}]")
                time.sleep(config['scan_interval'])
                
            except Exception as e:
                print(f"\n✗ Error during scan: {e}")
                import traceback
                traceback.print_exc()
                print(f"\n⏳ Waiting {config['scan_interval']} seconds before retry...")
                time.sleep(config['scan_interval'])
    
    except KeyboardInterrupt:
        print(f"\n\n{'═' * 70}")
        print("SCANNER STOPPED BY USER")
        print(f"{'═' * 70}")
        print(f"Total scans completed: {scan_count}")
        print(f"Stopped at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        sys.exit(0)


def main():
    """Main function"""
    # Load configuration
    config = load_config()
    if not config:
        sys.exit(1)
    
    # Initialize scanner
    forms_client = initialize_scanner(config)
    if not forms_client:
        sys.exit(1)
    
    # Start continuous scanning
    continuous_scan(forms_client, config)


if __name__ == "__main__":
    main()
