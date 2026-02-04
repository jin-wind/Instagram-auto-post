# Project Summary — Instagram Auto Post (Concise)

This is a short, actionable summary of the project's current status, main features, and recommended next steps.

## Purpose
Automatically take Google Form responses, generate images from the text, and post to Instagram. Includes automation features: cookie-based login, email notifications, colored timestamp skipping, and basic emoji handling.

## Main Features
- Cookie-based login: saves per-user cookies in `cookies/{username}_cookies.pkl` to speed up subsequent runs and reduce login attempts.
- Colored timestamp detection: skip/mark posts that have a colored timestamp in the linked Google Sheet.
- Email notifications: send emails when new content is detected (config via `.env`). Includes tests and SMTP diagnostic tools.
- Image generation: PIL-based generator with solid/custom background and optional ImageMagick fallback for better emoji rendering.
- Emoji handling: captions support full color emoji via clipboard paste; images have limited emoji support (PIL limitation).
- Robustness: processed response tracking, retries for transient errors, and clear logging.

## Key Config (in `.env`)
- `IG_USERNAME`, `IG_PASSWORD` — Instagram credentials
- `GOOGLE_FORM_ID`, `GOOGLE_CREDENTIALS_FILE` — Google Sheets/Forms config
- `NOTIFICATION_EMAIL`, `SEND_EMAIL_ON_NEW_CONTENT`, `SENDER_EMAIL`, `SENDER_PASSWORD` — Email notifications
- `NOTIFICATION_EMAIL` (supports comma-separated multiple addresses), `SEND_EMAIL_ON_NEW_CONTENT`, `SENDER_EMAIL`, `SENDER_PASSWORD` — Email notifications
- Image options: `BACKGROUND_COLOR`, `IMAGE_WIDTH`, `FONT_PATH`, etc.

## Quick Start
1. Install dependencies: `pip install -r requirements.txt`
2. Copy example env: `cp .env.example .env` and set required fields
3. Place `credentials.json` (Google OAuth) in project folder
4. Run: `python ig_autopost.py`

## Troubleshooting Highlights
- Google API auth: delete `token.pickle` and re-authenticate
- Instagram login: delete `cookies/` to force fresh login
- SMTP issues: test with `diagnose_smtp.py` / use Gmail app passwords
- Emoji in images: install ImageMagick for better support

## Recommended Next Steps / Actions
- (Optional) Install ImageMagick if emoji in images is important: `brew install imagemagick`
- Review `.env` and verify `NOTIFICATION_EMAIL` and `SENDER_` vars for email notifications
- Add unit/integration tests to cover `google_forms_client.get_cell_formatting()` behavior in case of timeouts
- Consider adding a small CLI or config option to toggle `check_colored` at runtime

## Files of Note
- `ig_autopost.py` — Main orchestrator
- `image_generator.py` — Image creation
- `google_forms_client.py` — Google Sheets client (includes color detection)
- `instagram_poster.py` — Cookie login changes
- `email_notifier.py` — Email logic
- Docs: `EMOJI_SUPPORT.md`, `COLORED_TIMESTAMP_DETECTION.md`, `COOKIE_LOGIN.md`, `EMAIL_NOTIFICATION_NEW_CONTENT.md`

## Status
All major features implemented and documented. Basic runtime tests were run successfully. If you'd like, I can also:
- Produce a one-page PDF summary
- Add automated tests for the new features
- Create a small CLI to toggle review buffer and color checking

---

If you want me to combine the raw contents of all `.md` files into a single long document (concatenate them in full), or instead create a single `README_COMBINED.md` with full verbatim contents, I can do that — tell me which format you prefer and I will create it.