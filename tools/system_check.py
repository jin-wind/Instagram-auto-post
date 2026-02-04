#!/usr/bin/env python3
"""
System Health Check - Validates all components are working
Runs comprehensive checks on the entire auto-posting system
"""

import os
import sys
from datetime import datetime


ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT_DIR)
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from dotenv import load_dotenv


def check_env_file():
    """Check if .env file exists and has required variables"""
    print("\n1. Checking .env Configuration")
    print("-" * 70)
    
    if not os.path.exists('.env'):
        print("✗ .env file not found")
        return False
    
    print("✓ .env file found")
    
    load_dotenv()
    
    required_vars = {
        'IG_USERNAME': 'Instagram Username',
        'IG_PASSWORD': 'Instagram Password',
        'GOOGLE_FORM_ID': 'Google Form ID',
        'GOOGLE_CREDENTIALS_FILE': 'Google Credentials File',
        'SENDER_EMAIL': 'Email Sender Address',
        'SENDER_PASSWORD': 'Email Sender Password',
        'NOTIFICATION_EMAIL': 'Notification Email',
    }
    
    missing = []
    for var, desc in required_vars.items():
        value = os.getenv(var)
        if not value:
            print(f"✗ Missing: {desc} ({var})")
            missing.append(var)
        else:
            # Show masked value for security
            masked = value[:3] + '*' * (len(value) - 6) + value[-3:] if len(value) > 6 else '*' * len(value)
            print(f"✓ {desc}: {masked}")
    
    return len(missing) == 0


def check_dependencies():
    """Check if required Python packages are installed"""
    print("\n2. Checking Python Dependencies")
    print("-" * 70)
    
    required_packages = [
        ('google-auth-oauthlib', 'google_auth_oauthlib'),
        ('google-auth-httplib2', 'google_auth_httplib2'),
        ('google-api-python-client', 'googleapiclient'),
        ('python-dotenv', 'dotenv'),
        ('Pillow', 'PIL'),
        ('selenium', 'selenium'),
    ]
    
    missing = []
    for package_name, import_name in required_packages:
        try:
            __import__(import_name)
            print(f"✓ {package_name}")
        except ImportError:
            print(f"✗ {package_name} (required)")
            missing.append(package_name)
    
    if missing:
        print(f"\nTo install missing packages:")
        print(f"  pip install {' '.join(missing)}")
    
    return len(missing) == 0


def check_files():
    """Check if required files exist"""
    print("\n3. Checking Required Files")
    print("-" * 70)
    
    required_files = [
        ('ig_autopost.py', 'Main script'),
        ('continuous_scanner.py', 'Scanner script'),
        ('google_forms_client.py', 'Google Forms client'),
        ('email_notifier.py', 'Email notifier'),
        ('instagram_poster.py', 'Instagram poster'),
        ('image_generator.py', 'Image generator'),
        (os.getenv('GOOGLE_CREDENTIALS_FILE', 'credentials.json'), 'Google credentials'),
    ]
    
    missing = []
    for file_path, description in required_files:
        if os.path.exists(file_path):
            size = os.path.getsize(file_path)
            print(f"✓ {description}: {file_path} ({size} bytes)")
        else:
            print(f"✗ {description}: {file_path} (missing)")
            missing.append(file_path)
    
    return len(missing) == 0


def check_directories():
    """Check if required directories exist"""
    print("\n4. Checking Directories")
    print("-" * 70)
    
    directories = [
        'generated_images',
        'background',
        'cookies',
    ]
    
    all_ok = True
    for dir_name in directories:
        if os.path.isdir(dir_name):
            file_count = len(os.listdir(dir_name))
            print(f"✓ {dir_name}/ ({file_count} items)")
        else:
            print(f"⚠ {dir_name}/ (missing - will be created if needed)")
            # This is a warning, not a failure
    
    return True


def check_processed_file():
    """Check the processed responses tracking file"""
    print("\n5. Checking Processed Responses File")
    print("-" * 70)
    
    processed_file = 'processed_responses.txt'
    
    if os.path.exists(processed_file):
        size = os.path.getsize(processed_file)
        with open(processed_file, 'r') as f:
            line_count = len(f.readlines())
        
        print(f"✓ {processed_file} found")
        print(f"  Size: {size} bytes")
        print(f"  Processed posts: {line_count}")
    else:
        print(f"⚠ {processed_file} not found (will be created on first run)")
    
    return True


def check_google_auth():
    """Test Google authentication"""
    print("\n6. Testing Google Authentication")
    print("-" * 70)
    
    try:
        from google_forms_client import GoogleFormsClient
        
        creds_file = os.getenv('GOOGLE_CREDENTIALS_FILE', 'credentials.json')
        
        if not os.path.exists(creds_file):
            print(f"✗ Google credentials file not found: {creds_file}")
            return False
        
        print(f"✓ Google credentials file found: {creds_file}")
        
        client = GoogleFormsClient(credentials_file=creds_file)
        if client.authenticate():
            print("✓ Successfully authenticated with Google API")
            return True
        else:
            print("✗ Failed to authenticate with Google API")
            return False
            
    except Exception as e:
        print(f"✗ Error testing Google auth: {e}")
        return False


def check_email():
    """Test email configuration"""
    print("\n7. Testing Email Configuration")
    print("-" * 70)
    
    try:
        from email_notifier import EmailNotifier
        
        sender_email = os.getenv('SENDER_EMAIL')
        sender_password = os.getenv('SENDER_PASSWORD')
        
        if not sender_email or not sender_password:
            print("✗ Email credentials not configured")
            return False
        
        print(f"✓ Email sender: {sender_email}")
        
        notifier = EmailNotifier()
        print(f"✓ Email notifier initialized")
        print(f"  SMTP Server: {notifier.smtp_server}:{notifier.smtp_port}")
        
        return True
            
    except Exception as e:
        print(f"✗ Error testing email: {e}")
        return False


def main():
    """Run all health checks"""
    print("=" * 70)
    print("SYSTEM HEALTH CHECK")
    print("=" * 70)
    print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    
    checks = [
        ("Configuration", check_env_file),
        ("Dependencies", check_dependencies),
        ("Required Files", check_files),
        ("Directories", check_directories),
        ("Processed File", check_processed_file),
        ("Google Authentication", check_google_auth),
        ("Email Configuration", check_email),
    ]
    
    results = []
    for check_name, check_func in checks:
        try:
            result = check_func()
            results.append((check_name, result))
        except Exception as e:
            print(f"\n✗ Error in {check_name}: {e}")
            results.append((check_name, False))
    
    # Summary
    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for check_name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"{status}: {check_name}")
    
    print(f"\nTotal: {passed}/{total} checks passed")
    
    if passed == total:
        print("\n✓ All checks passed! System is ready to run.")
        print("  Start with: python ig_autopost.py")
    else:
        print(f"\n✗ {total - passed} checks failed. Please fix the issues above.")
        print("  See docs/TOOLS_GUIDE.md for troubleshooting help.")
    
    return passed == total


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
