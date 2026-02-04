# Quick Reference - Instagram Auto-Post Commands

## Main Command
```bash
# Start the auto-posting system
python ig_autopost.py
```

---

## When Things Aren't Working

### Check What's Happening
```bash
python debug_detection.py
```
Shows: total posts, processed posts, unprocessed posts, and why detection might be failing

### Fix Detection (if stuck)
```bash
python reset_processed.py
# Choose option 2: Backup and clear
```
Safe reset - backs up the processed list before clearing it

### Watch Real-Time
```bash
python verbose_monitor.py
```
Shows every scan, what's detected, and detailed information

---

## Alternative Workflows

### Scan-Only Mode (no posting)
```bash
python continuous_scanner.py
```
Monitors Google Sheet and sends emails, but doesn't post to Instagram

### Just Check Once
```bash
python debug_detection.py
```
One-time check of what's new without running the continuous loop

---

## Configuration Quick Edits

**Slow detection?** Edit `.env`:
```env
SCAN_INTERVAL=5    # Change from 60 to 5 (scan every 5 seconds)
```

**Don't want auto-posting?** Edit `.env`:
```env
AUTO_POST_ENABLED=false    # Change from true to false
```

**Test emails first?** Use:
```bash
python continuous_scanner.py    # Emails only, no posting
```

---

## Recovery Steps

**If detection stops working:**
```bash
# 1. Stop the script (Ctrl+C)
# 2. Check status
python debug_detection.py

# 3. If stuck, backup and clear
python reset_processed.py

# 4. Restart
python ig_autopost.py
```

---

## Terminal Commands Cheatsheet

| Command | Purpose |
|---------|---------|
| `python ig_autopost.py` | Run auto-posting system |
| `python continuous_scanner.py` | Run scan & email only |
| `python debug_detection.py` | Diagnose detection issues |
| `python verbose_monitor.py` | Watch in real-time |
| `python reset_processed.py` | Clear or backup processed list |
| `Ctrl+C` | Stop current script |

---

## Detection Fixes (Order of Operations)

1. **Is detection broken?**
   ```bash
   python debug_detection.py
   ```

2. **All posts showing as processed?**
   ```bash
   python reset_processed.py  # Option 2: Backup & Clear
   ```

3. **Restart**
   ```bash
   python ig_autopost.py
   ```

4. **Monitor new detections**
   ```bash
   python verbose_monitor.py  # In another terminal
   ```

---

## Google Sheet Sync

- **Processed posts** are tracked in: `processed_responses.txt`
- **Each post** gets ID format: `timestamp_row_number`
- **Detection** reads fresh from file each scan
- **Safe to backup**: `processed_responses.txt.bak` created by reset script

---

## Two-Terminal Setup (Recommended)

```
Terminal 1:
python ig_autopost.py

Terminal 2:
python verbose_monitor.py
```

This lets you see the main system running and real-time detection happening.

---

## Minimal Troubleshooting

```bash
# If new posts aren't detected:
python reset_processed.py  # Option 2 (backup and clear)
python ig_autopost.py      # Restart
```

Done! System will now detect posts properly.

---

*For full documentation, see:*
- *`TOOLS_GUIDE.md` - Complete tool reference*
- *`POST_DETECTION_FIX.md` - Detection system details*
