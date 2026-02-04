# Email Notification Setup Guide

## Current Status

The email notification system is **installed and running**, but authentication is failing because QQ Mail requires a special **Authorization Code** instead of a regular password.

## The Issue

- **Error**: "Server disconnected during login"
- **Cause**: QQ Mail SMTP requires an Authorization Code, not your regular password
- **Solution**: Get the Authorization Code from QQ Mail settings

## How to Get QQ Authorization Code

1. **Go to QQ Mail**: https://mail.qq.com
2. **Login** with your account
3. **Go to Settings** (设置):
   - Click gear icon → **Settings** (设置)
4. **Navigate to Account** (帐户):
   - Find **POP3/IMAP/SMTP/Exchange/CardDAV/CalDAV服务** section
5. **Enable IMAP/SMTP Service**:
   - Look for "IMAP/SMTP服务" and click **Enable** (开启)
6. **Get Authorization Code**:
   - After enabling, you'll see a **Generated Code** (生成新密码)
   - Copy this code (it's usually a 16-character alphanumeric string)
7. **Update .env file**:
   ```
   SENDER_PASSWORD=YOUR_16_CHAR_CODE_HERE
   ```

## Testing Your Configuration

After updating the password, run the diagnostic tool:

```bash
python3 diagnose_email.py
```

You should see:
```
✓ SUCCESS: SMTP_SSL on port 465 works!
```

## Alternative: Use Gmail Instead

If QQ Mail continues to have issues, you can use Gmail:

1. **Enable 2-Factor Authentication** on your Google Account
2. **Get App Password**:
   - Go to: https://myaccount.google.com/apppasswords
   - Select "Mail" and "macOS" (or your device)
   - Copy the 16-character app password
3. **Update .env**:
   ```
   SENDER_EMAIL=your-email@gmail.com
   SENDER_PASSWORD=your_16_char_app_password
   ```

## Manual Email Notification (If SMTP Fails)

If email notifications fail despite correct setup, you can still:
1. Monitor new posts by checking `generated_images/` folder
2. Check `processed_responses.txt` for all processed posts
3. Manually review Instagram posts through the app

## Troubleshooting

### Issue: "Server disconnected during login"
- **Check**: Are you using Authorization Code (not regular password)?
- **Fix**: Re-get the code from mail.qq.com Settings

### Issue: "Connection timeout"  
- **Check**: Firewall/VPN blocking SMTP ports (465, 587)
- **Fix**: Try disabling VPN or contact your ISP

### Issue: "Authentication failed"
- **Check**: Is the Authorization Code correct?
- **Fix**: Copy-paste the full code from QQ Mail settings (no spaces)

## Email Notification Features

When email notifications work, you'll receive:
- 📧 Immediate notification when new posts are submitted
- 📊 Post details in the email
- 🔔 Summary of the number of new posts
- 🚀 Ready for Instagram posting

## Files Modified

- `.env` - Email configuration (SENDER_PASSWORD should be updated)
- `email_notifier.py` - Email notification handler with improved error diagnostics
- `diagnose_email.py` - Email configuration diagnostic tool

---

**Last Updated**: 2025-12-16
**Status**: Functional (awaiting Authorization Code update)
