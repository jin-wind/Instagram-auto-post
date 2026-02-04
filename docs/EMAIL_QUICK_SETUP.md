# EMAIL 新內容通知 - 快速設置 (Quick Setup)

## 3 步快速啟用

### 1️⃣ 編輯 `.env` 文件

```bash
# 添加這兩行（支持逗號分隔的多個收件人）
NOTIFICATION_EMAIL=your_email@gmail.com,emmmonoob@gmail.com
SEND_EMAIL_ON_NEW_CONTENT=true
```

### 2️⃣ 設置 Gmail 應用密碼 (如果使用 Gmail)

https://myaccount.google.com/apppasswords

1. 選擇 **Mail** 和 **Windows Computer**
2. 複製 16 字符密碼
3. 在 `.env` 中設置：
```bash
SENDER_EMAIL=your_gmail@gmail.com
SENDER_PASSWORD=16-character-password
```

### 3️⃣ 運行腳本

```bash
python ig_autopost.py
```

看到這行說明成功：
```
✅ Email notifications enabled: your_email@gmail.com
```

---

## 工作流程

```
新內容 → 自動檢測 → 發送 EMAIL → 自動發布到 Instagram
```

---

## 配置選項

| 設置 | 說明 | 例子 |
|------|------|------|
| `NOTIFICATION_EMAIL` | 接收 EMAIL 的地址 | `michael@gmail.com` |
| `SEND_EMAIL_ON_NEW_CONTENT` | 啟用/禁用 | `true` 或 `false` |
| `SENDER_EMAIL` | 發送 EMAIL 的地址 | `sender@gmail.com` |
| `SENDER_PASSWORD` | 應用密碼 (不是真實密碼!) | `xxxx xxxx xxxx xxxx` |

---

## 禁用通知

```bash
# 在 .env 中改為：
SEND_EMAIL_ON_NEW_CONTENT=false
```

---

## 常見問題

❓ **EMAIL 沒有發送?**
- 檢查 `NOTIFICATION_EMAIL` 是否設置
- 檢查 `SENDER_PASSWORD` 是否是應用密碼 (不是真實密碼!)
- 檢查 Gmail 2-Step 驗證是否啟用

❓ **可以禁用 EMAIL 但保留自動發布嗎?**
```bash
SEND_EMAIL_ON_NEW_CONTENT=false
```
腳本會照常發布，但不發送 EMAIL

---

## 輸出示例

```
Check #1 - 2025-12-14 15:30:45
===================================================
Fetching responses from Google Form...
Found 3 new response(s)

📧 Sending email notification to michael@gmail.com...
✅ Email notification sent successfully

--- Processing response 1/3 ---
[開始發布]
```

---

✨ **就這麼簡單!** 現在您會在發現新內容時自動收到 EMAIL！
