# Quick Start Guide

Get started with Instagram Auto Post in 5 minutes!

## Step 1: Install Dependencies

```bash
pip install -r requirements.txt
```

## Step 2: Set Up Google Form

1. Create a Google Form at [forms.google.com](https://forms.google.com)
2. Add your questions (at least one text field for the content)
3. Click "Responses" → "View in Sheets" to create a linked Google Sheet
4. Copy the Spreadsheet ID from the URL:
   ```
   https://docs.google.com/spreadsheets/d/[SPREADSHEET_ID]/edit
   ```

## Step 3: Get Google API Credentials

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project
3. Enable the **Google Sheets API**
4. Go to "Credentials" → "Create Credentials" → "OAuth 2.0 Client ID"
5. Choose "Desktop app" as application type
6. Download the JSON file and save it as `credentials.json` in the project folder

## Step 4: Configure Environment

```bash
cp .env.example .env
```

Edit `.env` and fill in:

```ini
IG_USERNAME=your_instagram_username
IG_PASSWORD=your_instagram_password
GOOGLE_FORM_ID=your_spreadsheet_id_from_step_2
```

## Step 5: Run Setup Helper (Optional)

```bash
python setup_helper.py
```

This interactive tool will help you configure everything step by step.

## Step 6: Test Image Generation

```bash
python example_usage.py
```

This will generate sample images in the `generated_images/` folder so you can see what your posts will look like.

## Step 7: Run the Auto Post Script

```bash
python ig_autopost.py
```

On first run, a browser will open asking you to authorize Google Sheets access. Sign in and grant permissions.

The script will:
- ✓ Fetch new responses from your Google Form
- ✓ Generate an image for each response
- ✓ Post to Instagram with the text as caption
- ✓ Mark responses as processed to avoid duplicates

## Customizing Images

### Change Colors

Edit `.env`:
```ini
BACKGROUND_COLOR=#FF5733  # Any hex color
TEXT_COLOR=#FFFFFF        # White text
FONT_SIZE=60              # Larger text
```

### Use Custom Background Image

1. Add your background image (1080x1080 recommended)
2. Edit `.env`:
```ini
BACKGROUND_IMAGE_PATH=backgrounds/my_image.jpg
```

### Use Custom Font

1. Add a `.ttf` font file to your project
2. Edit `.env`:
```ini
FONT_PATH=fonts/MyFont.ttf
```

## Automating with Cron

To run automatically every hour:

```bash
crontab -e
```

Add this line:
```
0 * * * * cd /path/to/ig_autopost && python3 ig_autopost.py >> autopost.log 2>&1
```

## Troubleshooting

### "No module named 'PIL'"
```bash
pip install Pillow
```

### "Failed to authenticate with Google API"
- Make sure `credentials.json` is in the project folder
- Delete `token.pickle` and run again to re-authorize

### "Failed to login to Instagram"
- Verify your credentials in `.env`
- Instagram may block automated access - use at your own risk

### "No data found" from Google Forms
- Check the Spreadsheet ID in `.env`
- Make sure your form has at least one response
- Verify the sheet is named "Form Responses 1"

## Example Workflow

1. User fills out your Google Form
2. Response is automatically added to linked Google Sheet
3. Script runs (manually or via cron)
4. Script generates beautiful image from text response
5. Image is posted to Instagram
6. Response is marked as processed
7. Next form response triggers the same flow

## Generated Image Examples

The script can generate images in various styles:

- **Blue theme**: Modern and professional
- **Dark theme**: Sleek and elegant  
- **Pastel pink**: Soft and friendly
- **Custom backgrounds**: Use your own branded images

See the `generated_images/` folder after running `example_usage.py` for samples!

## Need Help?

Check the full [README.md](README.md) for detailed documentation.
