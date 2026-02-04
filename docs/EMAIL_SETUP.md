# Email Notifier Setup Guide

## ✅ Status
The email notifier module is **installed and working** at a code level. However, the SMTP connection to QQ email is currently having connection issues.

## 📋 What Was Added

1. **email_notifier.py** - Email notification module
   - Sends formatted email notifications when new posts are detected
   - Supports multiple email providers (Gmail, QQ, Outlook)
   - Auto-detects SMTP settings based on email domain
   - Sends both plain text and HTML formatted emails

2. **test_email_notifier.py** - Test script
   - Validates email configuration
   - Sends test emails to verify setup
   - Shows provider-specific instructions

3. **check_new_posts.py** (updated)
   - Now sends email notifications when new posts are detected
   - Uses michael.chan.2009s@gmail.com as notification recipient

## 🔧 Configuration

Add these to your `.env` file:

```
SENDER_EMAIL=your-email@qq.com
SENDER_PASSWORD=your-authorization-code
NOTIFICATION_EMAIL=michael.chan.2009s@gmail.com
```

## 📧 Email Provider Setup

### QQ Email (1905571865@qq.com)

#### 获取授权码步骤：
1. 进入 https://mail.qq.com
2. 点击 "设置" → "账户" → "授权码管理"
3. 点击 "生成新授权码"
4. 选择 "IMAP/SMTP服务" 或 "POP3/SMTP服务"
5. 复制生成的授权码（16位字符）
6. 在 `.env` 文件中设置：
   ```
   SENDER_EMAIL=1905571865@qq.com
   SENDER_PASSWORD=your-16-character-authorization-code
   NOTIFICATION_EMAIL=michael.chan.2009s@gmail.com
   ```

#### QQ邮箱SMTP配置（官方）：
- **接收邮件服务器**：imap.qq.com（端口993，使用SSL）
- **发送邮件服务器**：smtp.qq.com（端口465或587，使用SSL）
- **用户名**：你的QQ邮箱完整地址（例如：1905571865@qq.com）
- **密码**：授权码（**不是QQ密码**）

⚠️ **重要提醒**：
- 授权码与QQ密码不同，不要使用QQ的登录密码
- 更改QQ密码会使授权码过期，需要重新生成
- 出于安全考虑，不要将授权码告诉他人

### Alternative: Use Gmail Instead

If you want to use Gmail to send emails instead:

1. Go to https://myaccount.google.com
2. Enable 2-Step Verification
3. Go to https://myaccount.google.com/apppasswords
4. Select "Mail" and "macOS" (or your OS)
5. Generate App Password (16 characters)
6. Update .env:
   ```
   SENDER_EMAIL=your-gmail@gmail.com
   SENDER_PASSWORD=your-16-char-app-password
   NOTIFICATION_EMAIL=michael.chan.2009s@gmail.com
   ```

## 🧪 Testing

Run the test script:
```bash
python3 test_email_notifier.py
```

This will:
- Check your configuration
- Show provider-specific setup instructions
- Send a test email

## 📨 When It Works

Once configured correctly, emails will be automatically sent when:
- Running `python check_new_posts.py`
- New posts are detected from Google Forms
- Recipient: michael.chan.2009s@gmail.com

The email will contain:
- Number of new posts
- Details for each post (name, photo URL, caption, etc.)
- Timestamp
- Instructions to run `python ig_autopost.py`

## 🚀 Usage

### Check for new posts AND send notification:
```bash
python3 check_new_posts.py
```

### Test email configuration:
```bash
python3 test_email_notifier.py
```

## 📝 故障排除

### "SMTP error: Connection unexpectedly closed" 或 "Connection timeout"
这表示你的网络环境无法连接到QQ SMTP服务器，可能的原因：
- 防火墙/路由器阻止了SMTP端口（465或587）
- ISP阻止SMTP流量
- QQ SMTP服务器的地域限制
- VPN/代理配置问题

**解决方案：**

#### 方案1：使用Gmail发送（推荐）
最可靠的方式，Gmail SMTP服务器连接通常更稳定。

1. Go to https://myaccount.google.com
2. Enable 2-Step Verification
3. Go to https://myaccount.google.com/apppasswords
4. Select "Mail" and your OS
5. Generate App Password
6. Update .env:
   ```
   SENDER_EMAIL=your-gmail@gmail.com
   SENDER_PASSWORD=your-16-char-app-password
   NOTIFICATION_EMAIL=michael.chan.2009s@gmail.com
   ```

#### 方案2：使用VPN
如果你在中国大陆，某些ISP可能会限制SMTP。试试VPN：
```bash
# VPN连接后重新运行
python3 test_email_notifier.py
```

#### 方案3：使用代理SMTP服务
如果QQ SMTP直接连接不可用，可以使用中转服务。需要在.env中自定义SMTP：

```
SENDER_EMAIL=1905571865@qq.com
SENDER_PASSWORD=your-authorization-code
SMTP_SERVER=relay-server.example.com
SMTP_PORT=587
NOTIFICATION_EMAIL=michael.chan.2009s@gmail.com
```

#### 方案4：尝试不同的端口
虽然QQ官方建议端口465或587，某些网络环境可能需要其他配置。
可以尝试的备选端口设置（添加到.env）：
```
SMTP_SERVER=smtp.qq.com
SMTP_PORT=25
```

### "Email authentication failed"
- 确认使用的是**授权码**，不是QQ密码
- 确认授权码正确且未过期
- 更改QQ密码会使授权码失效，需要重新生成

### "No module named 'dotenv'"
```bash
pip3 install python-dotenv
```

### 检查网络连接到SMTP服务器
```bash
# 测试是否能连接到QQ SMTP
telnet smtp.qq.com 587

# 如果telnet不可用
python3 -c "import socket; s = socket.socket(); s.connect(('smtp.qq.com', 587)); print('Connected'); s.close()"
```

## 📧 Email Provider Setup
