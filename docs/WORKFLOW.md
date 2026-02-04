# Instagram Auto Post Workflow

This document explains how the Instagram Auto Post system works from end to end.

## Overview

```
Google Form → Google Sheets → Script → Image Generation → Instagram Post
```

## Detailed Workflow

### 1. User Submits Form
- A user fills out your Google Form with text content
- The response is automatically saved to the linked Google Sheet
- Each new row in the sheet represents a new response

### 2. Script Execution
The script can be run manually or automatically via cron/scheduler:
```bash
python ig_autopost.py
```

### 3. Fetch Responses
```python
# google_forms_client.py
- Authenticates with Google Sheets API using OAuth2
- Fetches all responses from the linked sheet
- Identifies unprocessed responses by checking against processed_responses.txt
- Returns list of new responses to process
```

### 4. Extract Content
```python
# ig_autopost.py - extract_post_content()
- Takes the form response dictionary
- Extracts the main text content (skips timestamp field)
- Returns the text to be converted into an image
```

### 5. Generate Image
```python
# image_generator.py - ImageGenerator
- Creates a new image with specified dimensions (default: 1080x1080)
- Applies background (solid color or custom image)
- Wraps text to fit within image boundaries
- Centers text both horizontally and vertically
- Saves as high-quality JPEG
```

**Image Generation Options:**

**Option A: Solid Color Background**
```python
generator.generate_image(text, output_path)
# Uses configured background_color and text_color
```

**Option B: Custom Background Image**
```python
generator.generate_image_with_background(text, bg_image, output_path)
# Resizes background image to fit
# Adds semi-transparent overlay for text readability
# Overlays white text on top
```

### 6. Post to Instagram
```python
# instagram_poster.py - InstagramPoster
- Logs into Instagram using credentials
- Uploads the generated image
- Adds caption (first 100 chars of content)
- Posts to Instagram feed
```

**Instagram Posting Process:**
1. Load existing session if available (avoids repeated logins)
2. If no session, perform fresh login
3. Save session for future use
4. Upload photo with caption
5. Return success/failure status

### 7. Mark as Processed
```python
# google_forms_client.py - mark_as_processed()
- Writes response ID to processed_responses.txt
- Prevents duplicate posts on subsequent runs
```

### 8. Rate Limiting
```python
# ig_autopost.py - main()
- Adds 30-second delay between posts
- Prevents Instagram rate limiting
- Allows time for Instagram to process each post
```

## Configuration Flow

```
.env file → load_config() → Configuration Dictionary → Individual Modules
```

All configuration is centralized in the `.env` file and loaded once at startup.

## Error Handling

The script includes error handling at each stage:

### Google Authentication Errors
- Invalid credentials → Prompt for new authorization
- Expired token → Automatic refresh
- Missing credentials.json → Clear error message

### Image Generation Errors
- Invalid color codes → Use defaults
- Missing font file → Fallback to system default
- Background image not found → Use solid color instead

### Instagram Posting Errors
- Login failure → Clear error message
- Upload failure → Retry logic (up to 3 attempts)
- Rate limiting → Delay between posts

### Form Response Errors
- No new responses → Exit gracefully
- Invalid data → Skip and continue to next
- Spreadsheet not found → Clear error message

## File Structure

```
ig_autopost/
├── ig_autopost.py              # Main orchestrator
├── image_generator.py          # Image creation logic
├── google_forms_client.py      # Google Sheets API client
├── instagram_poster.py         # Instagram posting logic
├── .env                        # Configuration (not in repo)
├── credentials.json            # Google API creds (not in repo)
├── processed_responses.txt     # Tracking file (auto-generated)
├── instagram_session.json      # IG session cache (auto-generated)
└── generated_images/           # Output directory (auto-generated)
```

## Data Flow Diagram

```
┌─────────────────┐
│  Google Form    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Google Sheets   │◄─── Google Sheets API
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Form Response   │
│   (Dictionary)  │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Text Content   │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Image Generator │◄─── PIL/Pillow
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Generated JPG  │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Instagram Post  │◄─── Instagrapi
└─────────────────┘
```

## Scheduling Options

### Manual Execution
```bash
python ig_autopost.py
```
Run whenever you want to process new responses.

### Cron (Linux/Mac)
```bash
# Every hour
0 * * * * cd /path/to/ig_autopost && python3 ig_autopost.py >> log.txt 2>&1

# Every 6 hours
0 */6 * * * cd /path/to/ig_autopost && python3 ig_autopost.py >> log.txt 2>&1

# Daily at 9 AM
0 9 * * * cd /path/to/ig_autopost && python3 ig_autopost.py >> log.txt 2>&1
```

### Task Scheduler (Windows)
1. Open Task Scheduler
2. Create Basic Task
3. Set trigger (hourly, daily, etc.)
4. Action: Start a program
5. Program: `python`
6. Arguments: `C:\path\to\ig_autopost.py`
7. Start in: `C:\path\to\`

### Systemd Timer (Linux)
Create `/etc/systemd/system/ig-autopost.service`:
```ini
[Unit]
Description=Instagram Auto Post

[Service]
Type=oneshot
WorkingDirectory=/path/to/ig_autopost
ExecStart=/usr/bin/python3 ig_autopost.py
User=yourusername
```

Create `/etc/systemd/system/ig-autopost.timer`:
```ini
[Unit]
Description=Run IG Auto Post hourly

[Timer]
OnCalendar=hourly
Persistent=true

[Install]
WantedBy=timers.target
```

Enable:
```bash
sudo systemctl enable ig-autopost.timer
sudo systemctl start ig-autopost.timer
```

## Monitoring and Logs

### Check Processing Status
```bash
# View processed responses
cat processed_responses.txt

# Count processed responses
wc -l processed_responses.txt
```

### View Generated Images
```bash
ls -lh generated_images/
```

### Check Logs (when running via cron)
```bash
tail -f autopost.log
```

## Performance Considerations

- **Rate Limits**: Instagram may rate limit if posting too frequently
- **Image Size**: Generated images are typically 50-150KB (optimized)
- **Processing Time**: ~5-10 seconds per response (including Instagram upload)
- **Memory Usage**: Minimal (~50MB RAM)

## Security Best Practices

1. **Never commit credentials** - Use `.gitignore` for `.env`, `credentials.json`, etc.
2. **Rotate passwords** - Change Instagram password periodically
3. **Use OAuth2** - Google API uses secure OAuth2 flow
4. **Session files** - Protect `instagram_session.json` and `token.pickle`
5. **File permissions** - Restrict access to config files (chmod 600)

## Troubleshooting Guide

### No images generated
- Check if `generated_images/` directory exists
- Verify Pillow is installed: `pip install Pillow`
- Check color codes in `.env` are valid hex colors

### Instagram login fails
- Verify credentials in `.env`
- Delete `instagram_session.json` and try again
- Check if Instagram requires 2FA (may need app password)

### Google API errors
- Verify `credentials.json` exists and is valid
- Delete `token.pickle` and re-authorize
- Check Spreadsheet ID is correct in `.env`

### Duplicate posts
- Check if `processed_responses.txt` is being created
- Verify file permissions allow writing
- Ensure script completes successfully (no crashes mid-run)

## Extending the System

### Custom Text Processing
Edit `extract_post_content()` in `ig_autopost.py` to customize which form fields to use.

### Multiple Image Styles
Modify `process_single_response()` to generate different styles based on content or form fields.

### Hashtag Generation
Add hashtag logic to caption generation based on content keywords.

### Multi-Account Support
Create multiple `.env` files and run script with different configs.

### Analytics Integration
Add logging to track post performance and engagement.
