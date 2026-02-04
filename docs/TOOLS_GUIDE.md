# Instagram Auto-Post System - Complete Toolset

## Main Scripts

### 1. `ig_autopost.py` - Main Auto-Posting Script
The primary script that continuously scans, emails, and posts.

**Usage:**
```bash
python ig_autopost.py
```

**Features:**
- ✓ Continuous Google Sheet scanning
- ✓ Immediate email notifications on new posts
- ✓ Automatic Instagram posting
- ✓ Configurable delays and intervals
- ✓ Detailed logging and progress tracking

**Configuration (.env):**
```env
SCAN_INTERVAL=5                   # Seconds between scans
EMAIL_TO_POST_DELAY=0             # Delay after email before posting
POST_INTERVAL=30                  # Delay between posts
AUTO_POST_ENABLED=true            # Enable auto-posting
```

---

## Diagnostic & Debugging Tools

### 2. `debug_detection.py` - Diagnose Detection Issues
Troubleshoots why new posts aren't being detected.

**Usage:**
```bash
python tools/debug_detection.py
```

**Outputs:**
- Total responses in Google Sheet
- Count of processed responses
- List of unprocessed (new) posts
- Detailed response content
- Diagnostic messages if issues found
- Comparison with/without color detection

**When to Use:**
- New posts aren't being detected
- Want to verify system is synced
- Need to understand what's in the processed queue
- Troubleshooting detection failures

---

### 3. `verbose_monitor.py` - Real-Time Monitoring
Continuously monitors for new posts with detailed output.

**Usage:**
```bash
python tools/verbose_monitor.py
```

**Displays:**
- Each scan with timestamp
- Total responses count
- Processed vs unprocessed count
- Details of each unprocessed post
- Recently marked as processed
- Real-time progress updates

**When to Use:**
- Monitor for new posts in real-time
- Watch the detection system working
- Verify posts are being detected when they arrive
- Debug by watching console output

---

## Management Tools

### 4. `reset_processed.py` - Clear Processing Cache
Manages the processed responses tracking file.

**Usage:**
```bash
python tools/reset_processed.py
```

**Options:**
1. **Clear all** - Delete processed file (reprocess all posts)
2. **Backup and clear** - Backup to .bak file, then clear
3. **View last 10** - See last 10 processed response IDs
4. **Cancel** - Exit without changes

**When to Use:**
- Detection gets stuck (all posts marked as processed)
- Want to reprocess old posts
- Need to start fresh
- Safe backup before clearing

**Example Usage:**
```bash
# View what's processed
python tools/reset_processed.py  # Choose option 3

# Safely clear with backup
python tools/reset_processed.py  # Choose option 2

# Restore from backup
mv processed_responses.txt.bak processed_responses.txt
```

---

### 5. `continuous_scanner.py` - Scan-Only Mode
Monitors and sends emails, but doesn't post to Instagram.

**Usage:**
```bash
python continuous_scanner.py
```

**Features:**
- ✓ Continuous Google Sheet scanning
- ✓ Immediate email notifications
- ✗ No Instagram posting
- ✓ Lightweight and fast

**When to Use:**
- Test email notifications before enabling auto-posting
- Monitor Google Form responses without posting
- Manual post handling (check emails, then post manually)

---

## Workflow Examples

### Workflow 1: Full Auto-Posting
```bash
# Terminal 1: Auto-post with monitoring
python ig_autopost.py

# Terminal 2: Watch real-time detection (optional)
python tools/verbose_monitor.py
```

### Workflow 2: Monitor Only (Manual Posting)
```bash
# Terminal 1: Scan and email only
python continuous_scanner.py

# When ready to post:
python ig_autopost.py
```

### Workflow 3: Troubleshooting
```bash
# 1. Check what's happening
python tools/debug_detection.py

# 2. If stuck, backup and reset
python tools/reset_processed.py  # Option 2

# 3. Restart main script
python ig_autopost.py

# 4. Monitor progress
python tools/verbose_monitor.py
```

---

## Quick Diagnostics

### Q: New posts aren't being detected
**A:** Run `python tools/debug_detection.py` to see if all posts are marked as processed

### Q: Want to reprocess all posts
**A:** Run `python tools/reset_processed.py` → Option 1 (clear all)

### Q: Want to safely clear but keep backup
**A:** Run `python tools/reset_processed.py` → Option 2 (backup and clear)

### Q: Want to monitor in real-time
**A:** Run `python tools/verbose_monitor.py` in another terminal

### Q: Want to test emails without posting
**A:** Run `python continuous_scanner.py`

---

## Configuration Reference

**In `.env` file:**

```env
# Scanning & Detection
SCAN_INTERVAL=5                   # Seconds between scans (5-60 recommended)
                                  # Lower = faster detection, higher = less API calls

# Posting Delays
EMAIL_TO_POST_DELAY=0             # Seconds to wait after email before posting
                                  # 0 = immediate, 300 = 5 minutes

POST_INTERVAL=30                  # Seconds to wait between individual posts
                                  # Avoids Instagram rate limiting

# Behavior
AUTO_POST_ENABLED=true            # Set to false to scan/email only
SEND_EMAIL_ON_NEW_CONTENT=true    # Set to false to disable email notifications
```

---

## Recommended Setup

### For Reliability:
```env
SCAN_INTERVAL=30           # Check every 30 seconds
EMAIL_TO_POST_DELAY=0      # Post immediately after email
POST_INTERVAL=30           # 30 second gap between posts
AUTO_POST_ENABLED=true     # Auto-post enabled
```

### For Safety (Manual Approval):
```env
SCAN_INTERVAL=60           # Check every minute
EMAIL_TO_POST_DELAY=300    # Wait 5 minutes for review
POST_INTERVAL=60           # Longer gap between posts
AUTO_POST_ENABLED=false    # Require manual posting
```

### For Testing:
```env
SCAN_INTERVAL=5            # Very frequent checks
EMAIL_TO_POST_DELAY=0      # Immediate posting
POST_INTERVAL=10           # Quick posting
AUTO_POST_ENABLED=true     # Full automation
```

---

## File Organization

```
ig_autopost/
├── ig_autopost.py                 # Main auto-posting script
├── continuous_scanner.py          # Scan-only mode
├── debug_detection.py             # Diagnostic tool
├── verbose_monitor.py             # Real-time monitor
├── reset_processed.py             # Clear cache manager
├── processed_responses.txt        # Processed post IDs (generated)
├── POST_DETECTION_FIX.md          # This guide
├── requirements.txt               # Python dependencies
├── .env                           # Configuration
└── generated_images/              # Output directory
```

---

## Troubleshooting Summary

| Issue | Check | Fix |
|-------|-------|-----|
| Posts not detected | `debug_detection.py` | `reset_processed.py` option 2 |
| Emails not sending | Check `.env` SENDER_EMAIL/PASSWORD | Verify credentials |
| Posts posting too slow | SCAN_INTERVAL too high | Decrease in `.env` |
| Instagram rate limited | POST_INTERVAL too low | Increase in `.env` |
| Want to restart fresh | Backup? | `reset_processed.py` option 2, then option 1 |

---

## Support

For detailed diagnostics:
1. Run `python tools/debug_detection.py` and save output
2. Run `python tools/verbose_monitor.py` for 5-10 minutes and watch for detection
3. Check `.env` configuration matches your setup
4. Share outputs if you need help troubleshooting

