# Post Detection Fix - Troubleshooting Guide

## Problem
The continuous scanner sometimes doesn't detect new posts on the first scan, but detects them on restart.

## Root Cause
The issue is caused by how the `processed_responses.txt` file tracks which posts have been processed. When the timestamp values in the Google Sheet don't exactly match the saved response IDs (due to formatting differences or timing issues), the detection system gets out of sync.

## Solution Overview
I've implemented several improvements to make detection more reliable:

### 1. **Improved Detection Logic** (in `google_forms_client.py`)
- Now reads processed IDs fresh from file on each scan (no stale cache)
- Tracks both timestamp+row format and row-number-only format
- Better backward compatibility with old response IDs
- More robust parsing of response IDs

### 2. **Better State Tracking** (in `ig_autopost.py`)
- Improved unprocessed post counting logic
- Properly handles cases where posts arrive between scans
- Always processes unprocessed posts even if first detection missed them

### 3. **Diagnostic Tools**

#### `debug_detection.py` - Diagnose Detection Issues
Run this to check why posts aren't being detected:

```bash
python debug_detection.py
```

Shows:
- Total responses in sheet vs processed responses
- Which posts are unprocessed
- Whether color detection is working
- Detailed diagnosis if something is wrong

#### `reset_processed.py` - Clear Processing Cache
Use this if detection gets permanently stuck:

```bash
python reset_processed.py
```

Options:
- Clear file (all posts will be reprocessed)
- Backup and clear (safe, can restore)
- View last processed IDs

## When to Use Diagnostic Tools

### If new posts aren't being detected:
1. Run `python debug_detection.py`
2. Check the "SUMMARY" section
3. If all responses show as processed, run `python reset_processed.py` → option 2 (backup and clear)

### If you want to reprocess all posts:
```bash
python reset_processed.py  # Option 1 (clear all)
```

## Configuration

In your `.env` file, you can control detection behavior:

```env
SCAN_INTERVAL=5                # How often to scan (seconds)
EMAIL_TO_POST_DELAY=0          # Wait before posting after email
POST_INTERVAL=30               # Wait between posts
AUTO_POST_ENABLED=true         # Enable auto-posting
```

## How Detection Works

1. **Scan** → Fetch all responses from Google Sheet
2. **Load processed list** → Read `processed_responses.txt`
3. **Compare** → Find responses not in processed list
4. **Send email** → If new posts found, notify immediately
5. **Post** → If auto-posting enabled, post to Instagram
6. **Record** → Add response IDs to processed list
7. **Wait** → Sleep for SCAN_INTERVAL seconds
8. **Repeat** → Go back to step 1

## Timestamp Format

Response IDs are created from:
```
{timestamp}_{row_number}
```

Example: `2025-12-15 22:41:03_643`

This ensures each response is uniquely identified even if timestamps are identical.

## Tips for Reliable Detection

1. **Regular Scans**: Keep SCAN_INTERVAL low (5-60 seconds)
2. **Monitor Logs**: Watch for "FOUND X NEW POST(S)!" messages
3. **Use Debug Tool**: Run `debug_detection.py` weekly to verify sync
4. **Backup**: Keep backups of `processed_responses.txt` before resetting

## If Problems Persist

If detection still fails to work:

1. Stop the script (Ctrl+C)
2. Run `python debug_detection.py` and save output
3. Run `python reset_processed.py` → option 2 (backup and clear)
4. Restart the script
5. All previous posts will be reprocessed, but future detection should work

## Files Modified

- `google_forms_client.py` - Improved unprocessed response detection
- `ig_autopost.py` - Better state tracking and post counting
- `debug_detection.py` - NEW diagnostic tool
- `reset_processed.py` - NEW management tool

## Next Steps

1. Test the script for 24 hours
2. If new posts still aren't detected, run `debug_detection.py`
3. Share the output if you need help diagnosing
