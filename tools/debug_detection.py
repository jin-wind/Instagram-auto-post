#!/usr/bin/env python3
"""
Debug script to diagnose post detection issues
Helps identify why new posts aren't being detected on the first scan
"""

import os
import sys


ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT_DIR)
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from dotenv import load_dotenv
from google_forms_client import GoogleFormsClient


def main():
    """Main debug function"""
    print("=" * 70)
    print("POST DETECTION DEBUGGING TOOL")
    print("=" * 70)
    
    load_dotenv()
    
    google_form_id = os.getenv('GOOGLE_FORM_ID')
    google_credentials_file = os.getenv('GOOGLE_CREDENTIALS_FILE', 'credentials.json')
    google_sheet_name = os.getenv('GOOGLE_SHEET_NAME', 'Form Responses 1')
    processed_file = 'processed_responses.txt'
    
    if not google_form_id:
        print("Error: GOOGLE_FORM_ID not configured")
        sys.exit(1)
    
    # Initialize client
    print("\n1. Authenticating with Google Forms...")
    forms_client = GoogleFormsClient(
        credentials_file=google_credentials_file
    )
    
    if not forms_client.authenticate():
        print("✗ Failed to authenticate")
        sys.exit(1)
    
    print("✓ Authenticated\n")
    
    # Get all responses
    print("2. Fetching all responses from Google Sheet...")
    all_responses = forms_client.get_form_responses(
        spreadsheet_id=google_form_id,
        range_name=google_sheet_name
    )
    
    if not all_responses:
        print("✗ No responses found")
        sys.exit(1)
    
    total_rows = len(all_responses)
    total_data_rows = total_rows - 1  # Exclude header
    print(f"✓ Total rows in sheet: {total_rows}")
    print(f"✓ Total data rows: {total_data_rows}\n")
    
    # Show last 5 responses
    print("3. Last 5 responses in sheet:")
    print("-" * 70)
    headers = all_responses[0]
    
    for i, row in enumerate(all_responses[-5:], start=max(1, total_rows - 4)):
        print(f"\nRow {i}:")
        for j, header in enumerate(headers):
            value = row[j] if j < len(row) else ''
            display_value = value if len(str(value)) <= 50 else str(value)[:47] + "..."
            print(f"  {header}: {display_value}")
    
    # Check processed file
    print("\n4. Checking processed responses file...")
    if os.path.exists(processed_file):
        with open(processed_file, 'r') as f:
            processed_ids = f.readlines()
        print(f"✓ Found {len(processed_ids)} processed response IDs")
        print("\nLast 5 processed IDs:")
        for pid in processed_ids[-5:]:
            print(f"  - {pid.strip()}")
    else:
        print(f"⚠️  Processed file '{processed_file}' does not exist (all posts will be considered new)")
    
    # Get unprocessed responses
    print("\n5. Checking for unprocessed (new) posts...")
    unprocessed = forms_client.get_unprocessed_responses(
        spreadsheet_id=google_form_id,
        range_name=google_sheet_name,
        check_colored=False  # Don't skip colored ones yet
    )
    
    if not unprocessed:
        print("✗ No unprocessed responses found")
        print("\n⚠️  DIAGNOSIS:")
        print("  This means ALL responses are marked as processed in processed_responses.txt")
        print("  To fix:")
        print("    Option 1: Delete or backup processed_responses.txt (will reprocess all)")
        print("    Option 2: Check that timestamps in the spreadsheet match the saved IDs")
    else:
        print(f"✓ Found {len(unprocessed)} unprocessed response(s)\n")
        print("Unprocessed responses details:")
        print("-" * 70)
        for i, response in enumerate(unprocessed, start=1):
            print(f"\nResponse #{i}:")
            for key, value in response.items():
                if key != '_id':
                    display_value = value if len(str(value)) <= 50 else str(value)[:47] + "..."
                    print(f"  {key}: {display_value}")
            print(f"  _id: {response['_id']}")
            print(f"  _row_num: {response['_row_num']}")
    
    # Check with color detection
    print("\n6. Checking for unprocessed posts with color detection enabled...")
    unprocessed_with_color = forms_client.get_unprocessed_responses(
        spreadsheet_id=google_form_id,
        range_name=google_sheet_name,
        check_colored=True
    )
    
    if unprocessed_with_color:
        print(f"✓ Found {len(unprocessed_with_color)} unprocessed response(s) (with color check)")
    else:
        print("✗ No unprocessed responses found (with color check)")
    
    # Summary
    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)
    print(f"Total responses in sheet: {total_data_rows}")
    print(f"Processed responses: {len(processed_ids) if os.path.exists(processed_file) else 'N/A'}")
    print(f"Unprocessed responses (without color check): {len(unprocessed)}")
    print(f"Unprocessed responses (with color check): {len(unprocessed_with_color)}")
    
    if len(unprocessed) == 0 and total_data_rows > 0:
        print("\n⚠️  ISSUE DETECTED:")
        print("All responses are marked as processed!")
        print("New posts won't be detected until you clear the processed file.")
    
    print("\n" + "=" * 70)


if __name__ == "__main__":
    main()
