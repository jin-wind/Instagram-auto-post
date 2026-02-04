# Email Notification on New Content - 新內容 EMAIL 通知

## 功能說明 (Feature Overview)

當 Google Sheet 中檢測到新內容時，系統會**自動發送 EMAIL 通知**，無需手動檢查。

When new content is detected in the Google Sheet, the system **automatically sends an email notification** without manual checking.

## 設置步驟 (Setup Steps)

### 1. 配置環境變量 (Configure Environment Variables)

編輯 `.env` 文件，添加以下設置：

```bash
# EMAIL 通知配置
NOTIFICATION_EMAIL=your_email@gmail.com           # 接收通知的 EMAIL 地址
SEND_EMAIL_ON_NEW_CONTENT=true                    # 啟用自動 EMAIL 通知 (true/false)

# EMAIL 發送者配置 (如果尚未設置)
SENDER_EMAIL=your_sender@gmail.com               # 用於發送 EMAIL 的地址
SENDER_PASSWORD=your_app_password                # 應用密碼 (不是 Google 密碼!)
```

### 2. 設置 Gmail 應用密碼 (Setup Gmail App Password)

如果使用 Gmail：

1. 進入 Google Account 設置: https://myaccount.google.com/
2. 點擊左側 **Security** (安全)
3. 啟用 **2-Step Verification** (兩步驗證)
4. 再次返回 Security，找 **App passwords** (應用密碼)
5. 選擇 **Mail** 和 **Windows Computer**
6. Google 會生成 16 字符密碼，複製到 `.env` 中的 `SENDER_PASSWORD`

### 3. 配置接收 EMAIL (Configure Recipient Email)

```bash
# 可以與發送者相同或不同，支持逗號分隔多個收件人
NOTIFICATION_EMAIL=michael.chan.2009s@gmail.com,emmmonoob@gmail.com
```

## 使用方法 (Usage)

### 正常運行 (Normal Operation)

```bash
python ig_autopost.py
```

輸出示例：
```
===================================================
Instagram Auto Post Script
===================================================
Continuously monitoring for new posts...
Press Ctrl+C to stop at any time

✅ Email notifications enabled: michael.chan.2009s@gmail.com

Initialize Google Forms client...

Check #1 - 2025-12-14 15:30:45
===================================================
Fetching responses from Google Form...
Fetching cell formatting data...
Found 3 new response(s)

📧 Sending email notification to michael.chan.2009s@gmail.com...
✅ Email notification sent successfully

--- Processing response 1/3 ---
[開始發布流程]
```

### 禁用 EMAIL 通知 (Disable Email Notifications)

在 `.env` 中設置：
```bash
SEND_EMAIL_ON_NEW_CONTENT=false
```

或簡單地不設置 `NOTIFICATION_EMAIL`。

## EMAIL 內容示例 (Email Content Example)

### 郵件主旨 (Subject)
```
🔔 New Instagram Posts Detected! (3 new)
```

### 郵件內容 (Body)
```
你好！

新發現 3 個 Instagram 帖子！

────────────────────────────────────
📝 帖子 1
時間戳記: 2025/12/14 15:30:45
級別*: 高
投稿內容: 這是第一個帖子的內容...

📝 帖子 2
時間戳記: 2025/12/14 15:35:22
級別*: 中
投稿內容: 這是第二個帖子的內容...

📝 帖子 3
時間戳記: 2025/12/14 15:40:10
級別*: 低
投稿內容: 這是第三個帖子的內容...

────────────────────────────────────

運行 'python ig_autopost.py' 來發布這些帖子

祝你有美好的一天！
```

## 配置選項 (Configuration Options)

### 環境變量說明 (Environment Variables)

| 變量 | 說明 | 預設值 | 示例 |
|------|------|--------|------|
| `NOTIFICATION_EMAIL` | 接收 EMAIL 通知的地址 | 無 (需設置) | `michael@gmail.com` |
| `SEND_EMAIL_ON_NEW_CONTENT` | 啟用自動 EMAIL 通知 | `true` | `true` 或 `false` |
| `SENDER_EMAIL` | 發送 EMAIL 的帳號 | 無 (需設置) | `sender@gmail.com` |
| `SENDER_PASSWORD` | EMAIL 帳號密碼或應用密碼 | 無 (需設置) | `16-char-password` |
| `SMTP_SERVER` | 自定義 SMTP 伺服器 | 自動檢測 | `smtp.gmail.com` |
| `SMTP_PORT` | 自定義 SMTP 端口 | 自動檢測 | `587` |

## 工作流程 (Workflow)

### 啟用 EMAIL 通知時

```
1. 腳本啟動
   ↓
2. 初始化 EMAIL 通知器
   ↓
3. 進入檢查循環 (每30秒檢查一次)
   ↓
4. 從 Google Sheet 獲取新回應
   ↓
5. 檢測到新內容?
   ├─ YES → 發送 EMAIL 通知 → 開始發布流程
   └─ NO  → 等待30秒 → 返回步驟3
```

### EMAIL 發送流程

```
檢測到新內容
   ↓
收集新回應信息
   ↓
準備 EMAIL 內容
   ├─ 純文本版本
   └─ HTML 格式版本
   ↓
連接到 SMTP 伺服器
   ↓
發送 EMAIL
   ↓
成功? ✅ 或 ❌
```

## 常見問題 (FAQ)

### Q1: 為什麼 EMAIL 沒有發送?

**可能原因：**
1. `NOTIFICATION_EMAIL` 未設置
2. `SENDER_EMAIL` 或 `SENDER_PASSWORD` 未正確配置
3. Gmail 2-Step 驗證未啟用
4. 使用了普通 Google 密碼而不是應用密碼
5. 網絡連接問題

**解決方案：**
```bash
# 驗證配置
grep -E "NOTIFICATION_EMAIL|SENDER_EMAIL|SEND_EMAIL_ON_NEW_CONTENT" .env

# 檢查 Gmail 應用密碼設置
# https://myaccount.google.com/apppasswords
```

### Q2: 我想只接收 EMAIL，不自動發布帖子？

**方案 A:** 修改發布邏輯，只保留 EMAIL 通知
- 編輯 `ig_autopost.py`
- 注釋掉帖子發布部分
- 只保留 EMAIL 發送代碼

**方案 B:** 使用 `check_new_posts.py` 只檢查不發布
```bash
python check_new_posts.py
```

### Q3: 可以發送 EMAIL 到多個地址嗎?

目前：`NOTIFICATION_EMAIL` 支持 **多個地址**，使用逗號分隔。例如：
```bash
NOTIFICATION_EMAIL=email1@gmail.com,email2@gmail.com,email3@gmail.com
```

### Q4: 如何禁用 EMAIL 通知?

方法 1 - 在 `.env` 中：
```bash
SEND_EMAIL_ON_NEW_CONTENT=false
```

方法 2 - 刪除 `NOTIFICATION_EMAIL`：
```bash
# 注釋或刪除這一行
# NOTIFICATION_EMAIL=your_email@gmail.com
```

### Q5: EMAIL 發送失敗時會發生什麼?

- 系統會記錄錯誤信息
- 腳本會繼續運行（不會中止）
- 仍然會發布到 Instagram
- 下次檢查時會重試發送 EMAIL

輸出示例：
```
📧 Sending email notification to michael@gmail.com...
⚠️ Failed to send email: [error message]
[腳本繼續執行發布流程]
```

## 故障排除 (Troubleshooting)

### 檢查 SMTP 連接

```python
# 在 Python 中測試
from email_notifier import EmailNotifier

notifier = EmailNotifier()
# 如果初始化成功，SMTP 配置應該正確
print(f"SMTP Server: {notifier.smtp_server}")
print(f"SMTP Port: {notifier.smtp_port}")
```

### 測試 EMAIL 發送

```bash
# 運行測試腳本
python -c "
from email_notifier import EmailNotifier
notifier = EmailNotifier()
result = notifier.send_new_post_notification(
    recipient_email='your_email@gmail.com',
    post_count=1,
    posts_data=[{'投稿內容': 'Test message', '時間戳記': '2025-12-14 15:30:45'}]
)
print('Success!' if result else 'Failed!')
"
```

### 查看詳細日誌

```bash
# 執行時看到詳細的 EMAIL 發送過程
python ig_autopost.py 2>&1 | grep -i "email\|mail"
```

## 支援的 EMAIL 提供商 (Supported Email Providers)

### 自動配置

| 提供商 | EMAIL 域名 | SMTP 伺服器 | 端口 |
|-------|----------|----------|------|
| Gmail | @gmail.com | smtp.gmail.com | 587 |
| QQ 郵箱 | @qq.com | smtp.qq.com | 587 |
| Outlook | @outlook.com | smtp-mail.outlook.com | 587 |
| Hotmail | @hotmail.com | smtp-mail.outlook.com | 587 |

### 自定義配置

對於其他提供商，在 `.env` 中設置：
```bash
SMTP_SERVER=your.smtp.server.com
SMTP_PORT=587
```

## 代碼實現細節 (Implementation Details)

### ig_autopost.py 中的改動

```python
# 1. 導入 EMAIL 通知器
from email_notifier import EmailNotifier

# 2. 在配置中添加 EMAIL 設置
'notification_email': os.getenv('NOTIFICATION_EMAIL'),
'send_email_on_new_content': os.getenv('SEND_EMAIL_ON_NEW_CONTENT', 'true').lower() == 'true',

# 3. 初始化 EMAIL 通知器
if config['send_email_on_new_content'] and config['notification_email']:
    email_notifier = EmailNotifier()

# 4. 當檢測到新內容時發送 EMAIL
if email_notifier and config['notification_email']:
    email_notifier.send_new_post_notification(
        recipient_email=config['notification_email'],
        post_count=len(unprocessed),
        posts_data=unprocessed
    )
```

## 性能考慮 (Performance Considerations)

- ⚡ EMAIL 發送是**同步的**（發送完成後才繼續）
- ⏱️ 發送 EMAIL 通常需要 2-5 秒
- 💾 EMAIL 發送不會佔用太多資源
- 🔄 如果發送失敗，腳本會繼續（不會中斷流程）

## 安全建議 (Security Recommendations)

✅ **安全做法：**
- 使用 Gmail 應用密碼，不要使用真實密碼
- 將 `.env` 添加到 `.gitignore`（不要提交到 Git）
- 定期更換應用密碼
- 使用強密碼

❌ **不要做的事：**
- 不要在代碼中硬編碼密碼
- 不要在 Git 中提交 `.env` 文件
- 不要與他人共享 `.env` 文件
- 不要在公開場合分享 EMAIL 密碼

## 總結 (Summary)

| 功能 | 說明 |
|------|------|
| **自動檢測** | 每 30 秒檢查一次新內容 |
| **自動通知** | 發現新內容時自動發送 EMAIL |
| **彩色時間戳** | 支持跳過已標記為完成的帖子 |
| **錯誤恢復** | EMAIL 失敗不會中斷發布流程 |
| **易於配置** | 只需 2 個環境變量即可啟用 |

---

**現在您的腳本會在檢測到新內容時自動通知您！** 📧✨
