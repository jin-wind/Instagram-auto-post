#!/usr/bin/env python3
"""
Verbose Monitor - Real-time post detection monitoring
Shows detailed information about what's being detected
Useful for troubleshooting detection issues
"""

import os
import sys
import time
from datetime import datetime


ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT_DIR)
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from dotenv import load_dotenv
from google_forms_client import GoogleFormsClient


def main():
    """Main verbose monitoring function"""
    load_dotenv()
    
    google_form_id = os.getenv('GOOGLE_FORM_ID')
    google_credentials_file = os.getenv('GOOGLE_CREDENTIALS_FILE', 'credentials.json')
    google_sheet_name = os.getenv('GOOGLE_SHEET_NAME', 'Form Responses 1')
    scan_interval = int(os.getenv('SCAN_INTERVAL', '5'))
    
    if not google_form_id:
        print("Error: GOOGLE_FORM_ID not configured")
        sys.exit(1)
    
    print("=" * 80)
    print("VERBOSE DETECTION MONITOR")
    print("=" * 80)
    print(f"Google Sheet: {google_sheet_name}")
    print(f"Scan Interval: {scan_interval}s")
    print(f"Press Ctrl+C to stop\n")
    
    # Initialize client
    print("Authenticating with Google Forms...")
    forms_client = GoogleFormsClient(
        credentials_file=google_credentials_file
    )
    
    if not forms_client.authenticate():
        print("✗ Failed to authenticate")
        sys.exit(1)
    
    print("✓ Authenticated\n")
    
    # Load initial processed IDs
    processed_file = 'processed_responses.txt'
    initial_processed = set()
    if os.path.exists(processed_file):
        with open(processed_file, 'r') as f:
            initial_processed = set(line.strip() for line in f)
    
    print(f"Initial processed count: {len(initial_processed)}")
    print("-" * 80 + "\n")
    
    try:
        scan_count = 0
        while True:
            scan_count += 1
            scan_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            
            print(f"[Scan #{scan_count}] {scan_time}")
            
            try:
                # Get all responses
                all_responses = forms_client.get_form_responses(
                    spreadsheet_id=google_form_id,
                    range_name=google_sheet_name
                )
                
                if not all_responses:
                    print("  ⚠️  No responses found\n")
                    time.sleep(scan_interval)
                    continue
                
                total_rows = len(all_responses) - 1
                print(f"  📊 Total responses: {total_rows}")
                
                # Load currently processed IDs
                current_processed = set()
                if os.path.exists(processed_file):
                    with open(processed_file, 'r') as f:
                        current_processed = set(line.strip() for line in f)
                
                print(f"  📋 Processed: {len(current_processed)}")
                
                # Get unprocessed responses
                unprocessed = forms_client.get_unprocessed_responses(
                    spreadsheet_id=google_form_id,
                    range_name=google_sheet_name,
                    check_colored=False
                )
                
                unprocessed_count = len(unprocessed)
                print(f"  ✓ Unprocessed: {unprocessed_count}")
                
                # Show details of unprocessed posts
                if unprocessed_count > 0:
                    print(f"\n  New/Unprocessed Posts:")
                    for i, post in enumerate(unprocessed, start=1):
                        print(f"\n    [{i}] Row {post.get('_row_num')}")
                        print(f"        ID: {post.get('_id')}")
                        
                        # Show content preview
                        for key, value in post.items():
                            if key not in ['_id', '_row_num', 'Timestamp']:
                                if value:
                                    preview = str(value)[:50] + "..." if len(str(value)) > 50 else str(value)
                                    print(f"        {key}: {preview}")
                
                # Show new posts since initial load
                newly_unprocessed = current_processed - initial_processed
                if newly_unprocessed and scan_count > 1:
                    print(f"\n  🆕 Recently marked as processed:")
                    for pid in list(newly_unprocessed)[-3:]:  # Show last 3
                        print(f"     - {pid}")
                
                print()  # Blank line
                
            except Exception as e:
                print(f"  ✗ Error: {e}\n")
                import traceback
                traceback.print_exc()
            
            # Wait before next scan
            print(f"  ⏳ Next scan in {scan_interval}s...\n")
            time.sleep(scan_interval)
    
    except KeyboardInterrupt:
        print("\n\n" + "=" * 80)
        print("MONITORING STOPPED")
        print("=" * 80)
        print(f"Total scans: {scan_count}")
        print(f"Final processed count: {len(current_processed) if 'current_processed' in locals() else 'N/A'}")


if __name__ == "__main__":
    main()
