# Instagram Auto Post Script

Automatically post content from Google Forms to Instagram with generated images. This script fetches responses from a Google Form, converts the text content into attractive images with custom backgrounds, and posts them to Instagram.

## Features

- 📝 Fetch responses from Google Forms automatically
- 🎨 Convert text content into images with customizable backgrounds
- 📸 Support for custom background images
- 🤖 Automatic posting to Instagram
- 🔄 Track processed responses to avoid duplicates
- ⚙️ Highly configurable via environment variables

## Prerequisites

- Python 3.7 or higher
- Instagram account
- Google Cloud Project with Sheets API enabled
- Google Form with linked Google Sheet

## Installation

1. Clone the repository:
```bash
git clone https://github.com/jin-wind/ig_autopost.git
cd ig_autopost
```

2. Install required dependencies:
```bash
pip install -r requirements.txt
```

## Setup

### 1. Google Forms Setup

1. Create a Google Form
2. Link it to a Google Sheet (Responses → View in Sheets)
3. Note the Spreadsheet ID from the URL (the long string between `/d/` and `/edit`)

### 2. Google API Credentials

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select an existing one
3. Enable the Google Sheets API
4. Create credentials (OAuth 2.0 Client ID) for Desktop application
5. Download the credentials JSON file and save it as `credentials.json` in the project directory

### 3. Instagram Credentials

You'll need your Instagram username and password.

### 4. Configuration

1. Copy the example environment file:
```bash
cp .env.example .env
```

2. Edit `.env` and fill in your credentials:
```ini
# Instagram Credentials
IG_USERNAME=your_instagram_username
IG_PASSWORD=your_instagram_password

# Google Forms Settings
GOOGLE_FORM_ID=your_spreadsheet_id
GOOGLE_CREDENTIALS_FILE=credentials.json

# Image Generation Settings (optional)
IMAGE_WIDTH=1080
IMAGE_HEIGHT=1080
BACKGROUND_COLOR=#ffffff
TEXT_COLOR=#000000
FONT_SIZE=48
FONT_PATH=
```

### 5. Optional: Custom Background Image

To use a custom background image instead of a solid color:

1. Place your background image in the project directory
2. Add to `.env`:
```ini
BACKGROUND_IMAGE_PATH=path/to/your/background.jpg
```

## Usage

### First Run

On the first run, you'll be prompted to authorize the application to access your Google Sheets:

```bash
python ig_autopost.py
```

A browser window will open for authorization. Sign in with your Google account and grant permissions.

### Regular Usage

After initial authorization, simply run:

```bash
python ig_autopost.py
```

The script will:
1. Fetch new responses from your Google Form
2. Generate an image for each response with the text overlaid
3. Post each image to Instagram
4. Mark responses as processed to avoid duplicates

### Automated Scheduling

You can set up the script to run automatically using cron (Linux/Mac) or Task Scheduler (Windows).

#### Example cron job (runs every hour):
```bash
0 * * * * cd /path/to/ig_autopost && /usr/bin/python3 ig_autopost.py >> /var/log/ig_autopost.log 2>&1
```

## Image Customization

### Solid Color Background

Configure in `.env`:
```ini
BACKGROUND_COLOR=#4A90E2  # Hex color code
TEXT_COLOR=#FFFFFF        # White text
FONT_SIZE=52              # Font size in pixels
IMAGE_WIDTH=1080          # Instagram square format
IMAGE_HEIGHT=1080
```

### Custom Background Image

1. Prepare a high-quality image (recommended: 1080x1080 pixels)
2. Add to `.env`:
```ini
BACKGROUND_IMAGE_PATH=backgrounds/my_background.jpg
```

The script will:
- Resize the image to fit the specified dimensions
- Add a semi-transparent dark overlay for text readability
- Center and wrap the text on the image

### Custom Font

To use a custom font:
1. Place a `.ttf` font file in the project directory
2. Add to `.env`:
```ini
FONT_PATH=fonts/MyFont.ttf
```

## Project Structure

```
ig_autopost/
├── ig_autopost.py           # Main script
├── image_generator.py       # Image generation module
├── google_forms_client.py   # Google Forms/Sheets API client
├── instagram_poster.py      # Instagram posting module
├── requirements.txt         # Python dependencies
├── .env.example            # Example configuration file
├── .gitignore              # Git ignore file
└── README.md               # This file
```

## Emoji Support

### Emoji in Captions (Instagram Description)
✅ **Fully supported** - Emoji in captions are added via clipboard paste, which works reliably across all platforms.

### Emoji in Generated Images
⚠️ **Limited support** - Due to PIL/Pillow limitations:
- Emoji characters will render as monochrome glyphs or boxes
- This is because PIL cannot load color emoji fonts (like Apple Color Emoji) or render COLR/CBDT color font tables

**Workarounds:**
1. **Use ImageMagick** (recommended):
   ```bash
   brew install imagemagick  # macOS
   # or apt-get install imagemagick  # Linux
   ```
   The script will automatically use ImageMagick if available for better emoji rendering.

2. **Strip emoji from images**: Remove emoji characters before sending to image generation

3. **Post-process images**: Use external tools to add emoji as overlays after image generation

4. **Upgrade Pillow**: Try using `pillow-simd` for improved performance and potentially better emoji support:
   ```bash
   pip install pillow-simd
   ```

## Troubleshooting

### "Failed to authenticate with Google API"
- Ensure `credentials.json` is in the project directory
- Delete `token.pickle` and re-authorize

### "Failed to login to Instagram"
- Verify your Instagram credentials in `.env`
- Instagram may require 2FA - consider using an app-specific password
- Try logging out from all devices and then run the script

### "No data found" from Google Forms
- Verify the Spreadsheet ID in `.env`
- Ensure the sheet name is "Form Responses 1" (default) or update in code
- Check that your form has at least one response

### Images not generating properly
- Ensure PIL/Pillow is installed correctly
- Check file permissions in the `generated_images` directory
- Verify background image path if using custom backgrounds

## Security Notes

- Never commit `.env`, `credentials.json`, or `token.pickle` to version control
- Keep your Instagram credentials secure
- Regularly rotate API credentials
- Use environment-specific configurations for different environments

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## License

This project is open source and available under the MIT License.

## Disclaimer

This script is for educational purposes. Make sure to comply with Instagram's Terms of Service and API usage policies. Automated posting may violate Instagram's terms, so use at your own risk.