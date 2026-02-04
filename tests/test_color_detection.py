#!/usr/bin/env python3
"""
Test script to verify the fixed color detection
"""

import os
import sys
from dotenv import load_dotenv


ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT_DIR)
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from google_forms_client import GoogleFormsClient

def test_color_detection():
    """Test the color detection fix"""
    print("="*60)
    print("Testing Color Detection Fix")
    print("="*60)
    
    load_dotenv()
    
    config = {
        'google_form_id': os.getenv('GOOGLE_FORM_ID'),
        'google_credentials_file': os.getenv('GOOGLE_CREDENTIALS_FILE', 'credentials.json'),
        'google_sheet_name': os.getenv('GOOGLE_SHEET_NAME', 'Form Responses 1'),
    }
    
    if not config['google_form_id']:
        print("Error: GOOGLE_FORM_ID not set in .env")
        return False
    
    # Initialize client
    forms_client = GoogleFormsClient(
        credentials_file=config['google_credentials_file']
    )
    
    if not forms_client.authenticate():
        print("✗ Failed to authenticate")
        return False
    
    print("✓ Authenticated\n")
    
    # Test get_cell_formatting
    print("Testing get_cell_formatting()...")
    formatting = forms_client.get_cell_formatting(
        spreadsheet_id=config['google_form_id'],
        range_name=config['google_sheet_name']
    )
    
    if formatting is not None:
        print(f"✓ Got formatting data")
        if formatting:
            print(f"  Found {len(formatting)} rows with colors:")
            for row_idx in sorted(formatting.keys())[:5]:  # Show first 5
                print(f"    Row {row_idx} (sheet row {row_idx + 1}): Has color")
        else:
            print(f"  No colored cells found (this is OK)")
    else:
        print(f"✗ Failed to get formatting data")
        return False
    
    print()
    
    # Test get_unprocessed_responses with color checking
    print("Testing get_unprocessed_responses() with check_colored=True...")
    unprocessed = forms_client.get_unprocessed_responses(
        spreadsheet_id=config['google_form_id'],
        range_name=config['google_sheet_name'],
        check_colored=True
    )
    
    print(f"✓ Found {len(unprocessed)} unprocessed responses")
    if unprocessed:
        print(f"  First response: {unprocessed[0].get('時間戳記', 'N/A')}")
    
    print("\n" + "="*60)
    print("✓ Test completed successfully!")
    print("="*60)
    return True

if __name__ == "__main__":
    success = test_color_detection()
    sys.exit(0 if success else 1)
