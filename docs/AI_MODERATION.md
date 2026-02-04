# AI 內容審核系統使用指南

## 概述

此系統使用 NVIDIA AI API 對投稿內容進行自動審核，檢測 harassment（騷擾）和 bullying（霸凌）等問題內容。

**AI 審核已整合到主程序 `ig_autopost.py` 中**，不需要運行單獨的腳本。

## 功能

- **自動審核**：使用 AI 對所有新投稿進行審核
- **分類處理**：
  - `ALLOW`：內容通過審核，進入發布隊列
  - `BLOCK`：內容被攔截，存入資料庫等待人工審查
- **人工複查**：可審查被 AI 攔截的內容，糾正誤判

## 設置

### 1. 設置 NVIDIA API Key

在 `.env` 文件中添加：

```
NVAPI_KEY=nvapi-xxxxxxxxxxxxxxxxxxxxxxxx
ENABLE_AI_MODERATION=true
```

### 2. 安裝依賴

```bash
pip install -r requirements.txt
```

## 使用方法

### 運行主程序（包含 AI 審核）

```bash
python ig_autopost.py
```

這會：
1. 掃描 Google Forms 新投稿
2. AI 審核每條投稿（如果啟用）
3. 通過的投稿進入發布隊列
4. 被攔截的投稿存入資料庫
5. 自動發布到 Instagram

### 命令行審查被攔截的投稿

```bash
python ai/content_moderator.py
```

顯示互動式審查介面，可以：
- 查看所有待審查的被攔截投稿
- 將投稿標記為「通過」（AI 判斷錯誤）
- 將投稿標記為「確認攔截」（AI 判斷正確）

### 方法三：Web 介面審查

```bash
python tools/web_ui.py
```

然後訪問:
- http://localhost:8088/ - 投稿管理
- http://localhost:8088/moderation - AI 審核介面

Web 介面功能：
- 📊 查看審核統計數據
- ⏳ 審查待處理的被攔截投稿
- ✅ 查看已通過的投稿
- ❌ 查看所有被攔截的投稿
- 🧪 測試 AI 審核

## 審核標準

### BLOCK（攔截）- 極少使用

- 明確性行為描述（特別涉及未成年人）
- 直接威脅、鼓勵暴力、自殘或犯罪
- 嚴重仇恨言論（針對族群/身份群體）
- 嚴重霸凌（真實姓名+嚴重人身攻擊/外貌羞辱/人格否定）

### ALLOW（通過）- 主要選項

- 吐槽或發洩
- 自嘲、玩笑
- 校園日常、壓力抒發
- 粗口但無針對性傷害
- 低強度負面評價
- 黑色幽默、諷刺

## 資料庫

審核記錄存儲在 `moderation.db` (SQLite)，包含：
- 原始內容
- AI 判斷結果
- 風險標籤
- 人工複查結果

## 測試 AI 審核

```bash
python ai/content_moderator.py test
```

## API 端點（Web 服務 - port 8088）

| 端點 | 方法 | 說明 |
|------|------|------|
| `/api/moderation/stats` | GET | 獲取審核統計 |
| `/api/moderation/pending` | GET | 獲取待審查投稿 |
| `/api/moderation/allowed` | GET | 獲取已通過投稿 |
| `/api/moderation/blocked` | GET | 獲取所有攔截投稿 |
| `/api/moderation/review/<id>` | POST | 提交人工審查 |
| `/api/moderation/moderate` | POST | 測試審核文字 |

## 注意事項

1. AI 審核會偏向「放行」，避免過度攔截
2. 被攔截的內容**不會**發送郵件通知，需人工確認
3. 人工可隨時覆蓋 AI 判斷
4. 所有審核記錄均有保存，可追溯
