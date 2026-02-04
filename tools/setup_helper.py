#!/usr/bin/env python3
"""
Setup Helper Script
Interactive setup wizard for configuring the Instagram Auto Post script
"""

import os
import sys


ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT_DIR)
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)


def check_file_exists(filepath, description):
    """Check if a file exists and provide feedback"""
    if os.path.exists(filepath):
        print(f"✓ {description} found: {filepath}")
        return True
    else:
        print(f"✗ {description} not found: {filepath}")
        return False


def check_dependencies():
    """Check if required Python packages are installed"""
    print("\n" + "=" * 60)
    print("Checking Dependencies")
    print("=" * 60)
    
    required_packages = [
        'google.oauth2',
        'googleapiclient',
        'PIL',
        'instagrapi',
        'dotenv'
    ]
    
    missing = []
    for package in required_packages:
        try:
            __import__(package)
            print(f"✓ {package}")
        except ImportError:
            print(f"✗ {package}")
            missing.append(package)
    
    if missing:
        print(f"\nMissing packages detected!")
        print(f"Run: pip install -r requirements.txt")
        return False
    else:
        print("\nAll dependencies installed!")
        return True


def check_configuration():
    """Check if configuration files exist"""
    print("\n" + "=" * 60)
    print("Checking Configuration Files")
    print("=" * 60)
    
    config_ok = True
    
    # Check .env file
    if not check_file_exists('.env', '.env file'):
        print("  → Copy .env.example to .env and fill in your credentials")
        config_ok = False
    
    # Check credentials.json
    if not check_file_exists('credentials.json', 'Google API credentials'):
        print("  → Download from Google Cloud Console")
        config_ok = False
    
    return config_ok


def create_env_interactive():
    """Interactive .env file creation"""
    print("\n" + "=" * 60)
    print("Interactive Configuration Setup")
    print("=" * 60)
    
    if os.path.exists('.env'):
        response = input("\n.env file already exists. Overwrite? (y/N): ")
        if response.lower() != 'y':
            print("Skipping .env creation")
            return
    
    print("\nPlease provide the following information:")
    print("(Press Enter to use default values shown in brackets)\n")
    
    ig_username = input("Instagram username: ").strip()
    ig_password = input("Instagram password: ").strip()
    google_form_id = input("Google Form Spreadsheet ID: ").strip()
    google_creds = input("Google credentials file [credentials.json]: ").strip() or "credentials.json"
    
    print("\nImage Settings (optional):")
    image_width = input("Image width [1080]: ").strip() or "1080"
    image_height = input("Image height [1080]: ").strip() or "1080"
    bg_color = input("Background color [#ffffff]: ").strip() or "#ffffff"
    text_color = input("Text color [#000000]: ").strip() or "#000000"
    font_size = input("Font size [48]: ").strip() or "48"
    font_path = input("Font path (optional): ").strip()
    
    # Create .env file
    env_content = f"""# Instagram Credentials
IG_USERNAME={ig_username}
IG_PASSWORD={ig_password}

# Google Forms Settings
GOOGLE_FORM_ID={google_form_id}
GOOGLE_CREDENTIALS_FILE={google_creds}

# Image Generation Settings
IMAGE_WIDTH={image_width}
IMAGE_HEIGHT={image_height}
BACKGROUND_COLOR={bg_color}
TEXT_COLOR={text_color}
FONT_SIZE={font_size}
FONT_PATH={font_path}
"""
    
    with open('.env', 'w') as f:
        f.write(env_content)
    
    print("\n✓ .env file created successfully!")


def create_directories():
    """Create necessary directories"""
    print("\n" + "=" * 60)
    print("Creating Directories")
    print("=" * 60)
    
    directories = ['generated_images', 'backgrounds']
    
    for directory in directories:
        if not os.path.exists(directory):
            os.makedirs(directory)
            print(f"✓ Created: {directory}/")
        else:
            print(f"✓ Exists: {directory}/")


def show_next_steps():
    """Show next steps to user"""
    print("\n" + "=" * 60)
    print("Next Steps")
    print("=" * 60)
    
    print("""
1. Ensure your Google Form is linked to a Google Sheet

2. Get the Spreadsheet ID:
   - Open the linked Google Sheet
   - Copy the ID from the URL: 
     https://docs.google.com/spreadsheets/d/[SPREADSHEET_ID]/edit
   - Add it to your .env file as GOOGLE_FORM_ID

3. Set up Google Cloud credentials:
   - Go to: https://console.cloud.google.com/
   - Create a project
   - Enable Google Sheets API
   - Create OAuth 2.0 credentials (Desktop app)
   - Download credentials.json to this directory

4. Test the setup:
   python example_usage.py

5. Run the auto-post script:
   python ig_autopost.py

For detailed instructions, see README.md
""")


def main():
    """Main setup function"""
    print("=" * 60)
    print("Instagram Auto Post - Setup Helper")
    print("=" * 60)
    
    # Check dependencies
    if not check_dependencies():
        print("\nPlease install dependencies first:")
        print("  pip install -r requirements.txt")
        sys.exit(1)
    
    # Check configuration
    check_configuration()
    
    # Create directories
    create_directories()
    
    # Ask if user wants interactive setup
    print("\n" + "=" * 60)
    response = input("\nWould you like to create .env interactively? (y/N): ")
    if response.lower() == 'y':
        create_env_interactive()
    
    # Show next steps
    show_next_steps()
    
    print("=" * 60)
    print("Setup helper complete!")
    print("=" * 60)


if __name__ == "__main__":
    main()
