#!/usr/bin/env python3
"""
Test script to verify cookie-based login functionality
Run this to verify your setup without doing a full post
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv


ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT_DIR)
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

# Load environment variables
load_dotenv()

# Import the Instagram poster
from instagram_poster import InstagramPoster

def test_cookie_login():
    """Test the cookie login system"""
    
    username = os.getenv('IG_USERNAME')
    password = os.getenv('IG_PASSWORD')
    
    if not username or not password:
        print("❌ Error: IG_USERNAME and IG_PASSWORD not set in .env file")
        return False
    
    print("\n" + "="*50)
    print("COOKIE LOGIN SYSTEM TEST")
    print("="*50)
    
    # Create poster instance
    poster = InstagramPoster(username, password, headless=False)  # Non-headless for testing
    
    # Check if cookies directory exists
    print(f"\nCookie directory: {poster.cookies_dir}")
    print(f"Cookies directory exists: {poster.cookies_dir.exists()}")
    
    # Check if cookie file exists
    print(f"\nCookie file path: {poster.cookies_file}")
    print(f"Cookie file exists: {poster.cookies_file.exists()}")
    
    if poster.cookies_file.exists():
        print(f"✓ Found saved cookies for user: {username}")
    else:
        print(f"ℹ No saved cookies found (this is OK for first run)")
    
    # Attempt login
    print("\n" + "-"*50)
    print("Attempting login...")
    print("-"*50)
    
    success = poster.login()
    
    if success:
        print("\n" + "="*50)
        print("✓ LOGIN SUCCESSFUL!")
        print("="*50)
        
        # Check if cookies were saved
        if poster.cookies_file.exists():
            print(f"✓ Cookies saved to: {poster.cookies_file}")
            
            # Get file size
            file_size = poster.cookies_file.stat().st_size
            print(f"  File size: {file_size} bytes")
        
        # Close the browser
        poster.close(force_quit=True)
        print("\n✓ Test completed successfully!")
        return True
    else:
        print("\n" + "="*50)
        print("❌ LOGIN FAILED")
        print("="*50)
        print("\nPossible causes:")
        print("  1. Invalid credentials")
        print("  2. Instagram security challenge (check browser)")
        print("  3. Network issues")
        print("  4. Instagram API changes")
        
        # Close the browser
        poster.close(force_quit=True)
        return False

def cleanup_cookies():
    """Option to delete cookies for testing fresh login"""
    from pathlib import Path
    
    cookies_dir = Path(__file__).parent / "cookies"
    
    if cookies_dir.exists():
        print(f"\n🗑️  Found cookies directory: {cookies_dir}")
        print("Contents:")
        for file in cookies_dir.glob("*.pkl"):
            file_size = file.stat().st_size
            print(f"  - {file.name} ({file_size} bytes)")
        
        response = input("\nDelete all cookies? (y/N): ").strip().lower()
        if response == 'y':
            import shutil
            shutil.rmtree(cookies_dir)
            print("✓ Cookies deleted!")
            return True
    else:
        print("\nℹ No cookies directory found")
    
    return False

if __name__ == "__main__":
    # Check for command line arguments
    if len(sys.argv) > 1:
        if sys.argv[1] == "--cleanup":
            cleanup_cookies()
            sys.exit(0)
    
    # Run the test
    success = test_cookie_login()
    sys.exit(0 if success else 1)
