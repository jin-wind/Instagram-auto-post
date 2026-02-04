#!/usr/bin/env python3
"""
Instagram Auto Post Script - Enhanced Version
Continuously scans Google Forms, sends email notifications immediately,
then automatically posts to Instagram with configurable delays
"""

import hashlib
import os
import re
import sqlite3
import sys
import time
import threading
import webbrowser
from datetime import datetime
from http.server import HTTPServer
from dotenv import load_dotenv

from image_generator import ImageGenerator
from google_forms_client import GoogleFormsClient
from instagram_poster import InstagramPoster
from email_notifier import EmailNotifier

# AI Moderation
try:
    from ai.content_moderator import ContentModerator
    AI_MODERATION_AVAILABLE = True
except ImportError:
    AI_MODERATION_AVAILABLE = False
    print("⚠️  AI moderation not available (missing dependencies)")


STATE_DB_PATH = "state.db"

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS seen (
    row_id TEXT PRIMARY KEY,
    email TEXT,
    status TEXT NOT NULL,
    seen_at INTEGER NOT NULL,
    sheet_row INTEGER,
    raw_key TEXT,
    review_until INTEGER,
    content TEXT,
    quota_day TEXT
);

CREATE TABLE IF NOT EXISTS quota (
    email TEXT PRIMARY KEY,
    count_used INTEGER NOT NULL,
    first_seen_at INTEGER NOT NULL,
    last_used_at INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS published (
    row_id TEXT PRIMARY KEY,
    published_at INTEGER NOT NULL,
    sheet_row INTEGER
);
"""

PREFILTER_MIN_LEN = 5
PREFILTER_MAX_LEN = 1000
PREFILTER_BLOCKLIST = [
    "spam",
    "scam",
    "诈骗",
    "垃圾",
    "sex",
]

# 特权邮箱列表 - 不受冷却时间和每日限制
PRIVILEGED_EMAILS = set()


def load_privileged_emails():
    """从环境变量加载特权邮箱列表"""
    global PRIVILEGED_EMAILS
    privileged_str = os.getenv('PRIVILEGED_EMAILS', '')
    if privileged_str:
        # 支持逗号分隔的邮箱列表
        emails = [e.strip().lower() for e in privileged_str.split(',') if e.strip()]
        PRIVILEGED_EMAILS = set(emails)
        print(f"✓ 已加载 {len(PRIVILEGED_EMAILS)} 个特权邮箱")
    return PRIVILEGED_EMAILS


def is_privileged_email(email):
    """检查邮箱是否为特权邮箱（不受冷却和每日限制）"""
    if not email:
        return False
    return email.strip().lower() in PRIVILEGED_EMAILS


def load_config():
    """Load configuration from environment variables"""
    load_dotenv()
    
    # 加载特权邮箱列表
    load_privileged_emails()
    
    config = {
        'ig_username': os.getenv('IG_USERNAME'),
        'ig_password': os.getenv('IG_PASSWORD'),
        'google_form_id': os.getenv('GOOGLE_FORM_ID'),
        'google_credentials_file': os.getenv('GOOGLE_CREDENTIALS_FILE', 'credentials.json'),
        'google_sheet_name': os.getenv('GOOGLE_SHEET_NAME', 'Form Responses 1'),
        'image_width': int(os.getenv('IMAGE_WIDTH', '1080')),
        'image_height': int(os.getenv('IMAGE_HEIGHT', '1080')),
        'background_color': os.getenv('BACKGROUND_COLOR', '#ffffff'),
        'text_color': os.getenv('TEXT_COLOR', '#000000'),
        'font_size': int(os.getenv('FONT_SIZE', '48')),
        'font_path': os.getenv('FONT_PATH', ''),
        'background_image_path': os.getenv('BACKGROUND_IMAGE_PATH', ''),
        'notification_email': os.getenv('NOTIFICATION_EMAIL'),
        'send_email_on_new_content': os.getenv('SEND_EMAIL_ON_NEW_CONTENT', 'true').lower() == 'true',
        'scan_interval': int(os.getenv('SCAN_INTERVAL', '60')),  # Seconds between scans
        'email_to_post_delay': int(os.getenv('EMAIL_TO_POST_DELAY', '0')),  # Delay after email before posting
        'post_interval': int(os.getenv('POST_INTERVAL', '30')),  # Delay between posts
        'auto_post_enabled': os.getenv('AUTO_POST_ENABLED', 'true').lower() == 'true',
        'db_path': os.getenv('STATE_DB_PATH', STATE_DB_PATH),
        'publish_delay_seconds': int(os.getenv('PUBLISH_DELAY_SECONDS', '300')),
        'publish_retry_delay_seconds': int(os.getenv('PUBLISH_RETRY_DELAY_SECONDS', '60')),
        'no_limit_before': os.getenv('NO_LIMIT_BEFORE', ''),
        'enable_ai_moderation': os.getenv('ENABLE_AI_MODERATION', 'true').lower() == 'true',
    }
    
    # Validate required config
    if not config['ig_username'] or not config['ig_password']:
        print("Error: Instagram credentials not configured")
        print("Please set IG_USERNAME and IG_PASSWORD in .env file")
        return None
    
    if not config['google_form_id']:
        print("Error: Google Form ID not configured")
        print("Please set GOOGLE_FORM_ID in .env file")
        return None
    
    return config


def _ensure_column(conn, table, column, col_type):
    cur = conn.execute(f"PRAGMA table_info({table})")
    columns = {row[1] for row in cur.fetchall()}
    if column not in columns:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {col_type}")


def init_db(db_path=STATE_DB_PATH):
    """Initialize the SQLite state database and enable WAL."""
    conn = sqlite3.connect(db_path, timeout=30)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    with conn:
        conn.executescript(SCHEMA_SQL)
        _ensure_column(conn, "seen", "review_until", "INTEGER")
        _ensure_column(conn, "seen", "content", "TEXT")
        _ensure_column(conn, "seen", "quota_day", "TEXT")
    return conn


def check_seen(conn, row_id):
    """Return True if the row_id already exists in seen."""
    cur = conn.execute("SELECT 1 FROM seen WHERE row_id = ? LIMIT 1", (row_id,))
    return cur.fetchone() is not None


def record_seen(conn, row_id, email, status, seen_at, sheet_row=None, raw_key=None, review_until=None, content=None, quota_day=None):
    """Insert or update a seen row with final status."""
    with conn:
        conn.execute(
            """
            INSERT OR IGNORE INTO seen (row_id, email, status, seen_at, sheet_row, raw_key, review_until, content, quota_day)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (row_id, email, status, seen_at, sheet_row, raw_key, review_until, content, quota_day),
        )
        conn.execute(
            """
            UPDATE seen
            SET email = ?, status = ?, seen_at = ?, sheet_row = ?, raw_key = ?, review_until = ?, content = ?, quota_day = ?
            WHERE row_id = ?
            """,
            (email, status, seen_at, sheet_row, raw_key, review_until, content, quota_day, row_id),
        )


def quota_key(email, quota_day):
    return f"{email}|{quota_day}" if quota_day else email


def check_quota(conn, email, quota_day=None):
    """Return count_used for an email (or email+day), or 0 if not found."""
    key = quota_key(email, quota_day)
    cur = conn.execute(
        "SELECT count_used FROM quota WHERE email = ? LIMIT 1", (key,)
    )
    row = cur.fetchone()
    return int(row[0]) if row else 0


def increment_quota(conn, email, now_ts, quota_day=None):
    """Increment per-email (or per-email-day) quota usage with a transaction."""
    key = quota_key(email, quota_day)
    with conn:
        conn.execute(
            """
            INSERT INTO quota (email, count_used, first_seen_at, last_used_at)
            VALUES (?, 1, ?, ?)
            ON CONFLICT(email) DO UPDATE SET
                count_used = quota.count_used + 1,
                last_used_at = excluded.last_used_at
            """,
            (key, now_ts, now_ts),
        )


def record_published(conn, row_id, published_at, sheet_row=None):
    """Record a published row."""
    with conn:
        conn.execute(
            """
            INSERT INTO published (row_id, published_at, sheet_row)
            VALUES (?, ?, ?)
            ON CONFLICT(row_id) DO UPDATE SET
                published_at = excluded.published_at,
                sheet_row = excluded.sheet_row
            """,
            (row_id, published_at, sheet_row),
        )


def decrement_quota(conn, email, now_ts, quota_day=None):
    """Decrement per-email (or per-email-day) quota usage safely."""
    key = quota_key(email, quota_day)
    with conn:
        conn.execute(
            """
            UPDATE quota
            SET count_used = CASE WHEN count_used > 0 THEN count_used - 1 ELSE 0 END,
                last_used_at = ?
            WHERE email = ?
            """,
            (now_ts, key),
        )


def enqueue_pending(conn, row_id, email, now_ts, sheet_row, review_until, raw_key=None, content=None, quota_day=None):
    """Insert a pending row; return True if inserted."""
    with conn:
        cur = conn.execute(
            """
            INSERT OR IGNORE INTO seen
            (row_id, email, status, seen_at, sheet_row, raw_key, review_until, content, quota_day)
            VALUES (?, ?, 'pending', ?, ?, ?, ?, ?, ?)
            """,
            (row_id, email, now_ts, sheet_row, raw_key, review_until, content, quota_day),
        )
    return cur.rowcount == 1


def get_ready_pending(conn, now_ts):
    cur = conn.execute(
        """
        SELECT row_id, sheet_row, email, review_until
        FROM seen
        WHERE status = 'pending' AND review_until IS NOT NULL AND review_until <= ?
        ORDER BY seen_at ASC
        """,
        (now_ts,),
    )
    return cur.fetchall()


def normalize_email(email):
    """Normalize an email address for quota tracking."""
    if not email:
        return None
    email = str(email).strip().lower()
    return email if email else None


def is_valid_email(email):
    """Basic email validation for quota enforcement."""
    if not email or "@" not in email:
        return False
    local, _, domain = email.partition("@")
    if not local or "." not in domain:
        return False
    return True


def extract_email(response):
    """Best-effort email extraction from common field names."""
    if not response:
        return None
    if "_row_values" in response and len(response["_row_values"]) > 1:
        return response["_row_values"][1]
    preferred_keys = [
        "email",
        "Email",
        "E-mail",
        "電子郵件",
        "邮箱",
        "郵箱",
    ]
    for key in preferred_keys:
        if key in response and response[key]:
            return response[key]
    for key, value in response.items():
        if "email" in str(key).lower() and value:
            return value
    return None


def extract_timestamp_str(response):
    """Best-effort timestamp extraction from common field names."""
    if not response:
        return ""
    for key in ("Timestamp", "時間戳記", "时间戳", "提交时间"):
        if key in response and response[key]:
            return str(response[key]).strip()
    return ""


def compute_row_id(response):
    """Compute a stable row_id, preferring sheet row number when available."""
    row_num = response.get("_row_num")
    if row_num is not None:
        return f"row:{row_num}", row_num
    timestamp_str = extract_timestamp_str(response)
    email = normalize_email(extract_email(response)) or ""
    content = extract_post_content(response) or ""
    raw = f"{timestamp_str}|{email}|{content}"
    digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    return f"hash:{digest}", None


def parse_sheet_timestamp(ts_str):
    """
    Parse Google Sheets timestamp strings including Chinese 上午/下午.
    Returns epoch seconds or None on failure.
    """
    if not ts_str:
        return None
    ts_str = str(ts_str).strip()
    # Pattern: 2026年1月15日 下午9:27:00
    match = re.search(
        r"(?P<year>\d{4})[年/.-](?P<month>\d{1,2})[月/.-](?P<day>\d{1,2})\s*"
        r"(?:(?P<ampm>上午|下午)\s*)?"
        r"(?P<hour>\d{1,2}):(?P<minute>\d{2})(?::(?P<second>\d{2}))?",
        ts_str,
    )
    if not match:
        # Pattern: 1/15/2026 9:27:00 PM
        for fmt in ("%m/%d/%Y %I:%M:%S %p", "%Y/%m/%d %H:%M:%S", "%Y-%m-%d %H:%M:%S"):
            try:
                return int(time.mktime(datetime.strptime(ts_str, fmt).timetuple()))
            except ValueError:
                continue
        return None
    parts = match.groupdict()
    hour = int(parts["hour"])
    if parts.get("ampm") == "上午":
        hour = 0 if hour == 12 else hour
    elif parts.get("ampm") == "下午":
        hour = hour if hour == 12 else hour + 12
    second = int(parts["second"] or 0)
    dt = datetime(
        int(parts["year"]),
        int(parts["month"]),
        int(parts["day"]),
        hour,
        int(parts["minute"]),
        second,
    )
    return int(time.mktime(dt.timetuple()))


def parse_no_limit_before(ts_str):
    if not ts_str:
        return None
    try:
        return int(time.mktime(datetime.strptime(ts_str, "%Y-%m-%d %H:%M:%S").timetuple()))
    except ValueError:
        return None


def day_key(ts):
    return datetime.fromtimestamp(ts).strftime("%Y-%m-%d")


def day_start(ts):
    dt = datetime.fromtimestamp(ts)
    return int(time.mktime(datetime(dt.year, dt.month, dt.day).timetuple()))


def find_next_available_day(conn, email, start_ts, max_per_day=2):
    day_ts = day_start(start_ts)
    while True:
        key = day_key(day_ts)
        if check_quota(conn, email, key) < max_per_day:
            return day_ts, key
        day_ts += 86400


def get_quota_day(conn, row_id):
    cur = conn.execute("SELECT quota_day FROM seen WHERE row_id = ? LIMIT 1", (row_id,))
    row = cur.fetchone()
    return row[0] if row else None


def local_prefilter(content):
    """Lightweight prefilter to avoid expensive moderation calls."""
    if content is None:
        return False, "empty"
    text = str(content).strip()
    if len(text) < PREFILTER_MIN_LEN:
        return False, "too_short"
    if len(text) > PREFILTER_MAX_LEN:
        return False, "too_long"
    lowered = text.lower()
    for keyword in PREFILTER_BLOCKLIST:
        if keyword in lowered:
            return False, "blocked_keyword"
    return True, "ok"


# Global AI moderator instance (lazy init)
_ai_moderator = None

def get_ai_moderator():
    """Get or create AI moderator instance."""
    global _ai_moderator
    if _ai_moderator is None and AI_MODERATION_AVAILABLE:
        try:
            _ai_moderator = ContentModerator()
            print("✓ AI Content Moderator initialized")
        except Exception as e:
            print(f"⚠️  Failed to initialize AI moderator: {e}")
    return _ai_moderator


def call_ai_moderation(content, post_data=None):
    """
    AI moderation call using NVIDIA API.
    Returns tuple: (risk_level: "low"|"high", moderation_result: dict|None)
    
    - "low" = ALLOW (safe to post)
    - "high" = BLOCK (needs human review)
    """
    moderator = get_ai_moderator()
    if not moderator:
        # If AI not available, default to allow (let human review via web UI)
        return "low", None
    
    try:
        result = moderator.moderate(content, post_data=post_data, log_to_db=True)
        decision = result.get("decision", "ALLOW").upper()
        
        if decision == "BLOCK":
            print(f"  🤖 AI: BLOCKED - {result.get('reasons', [])}")
            print(f"     Risk tags: {result.get('risk_tags', [])}")
            return "high", result
        else:
            print(f"  🤖 AI: ALLOWED")
            return "low", result
    except Exception as e:
        print(f"  ⚠️  AI moderation error: {e}")
        # On error, default to allow
        return "low", None


def migrate_legacy_file(path, db_path=STATE_DB_PATH):
    """
    Import legacy processed lines into SQLite.
    Each line: "2026年1月13日 下午11:12:40_1319"
    """
    if not os.path.exists(path):
        print(f"Legacy file not found: {path}")
        return
    conn = init_db(db_path)
    line_re = re.compile(
        r"(?P<year>\d{4})年(?P<month>\d{1,2})月(?P<day>\d{1,2})日\s*"
        r"(?P<ampm>上午|下午)\s*(?P<hour>\d{1,2}):(?P<minute>\d{2}):(?P<second>\d{2})"
        r"\s*_(?P<suffix>\d+)"
    )
    total = 0
    inserted = 0
    skipped = 0
    with open(path, "r") as f:
        for raw_line in f:
            line = raw_line.strip()
            if not line:
                continue
            total += 1
            match = line_re.search(line)
            if not match:
                skipped += 1
                continue
            parts = match.groupdict()
            hour = int(parts["hour"])
            if parts["ampm"] == "上午":
                hour = 0 if hour == 12 else hour
            else:
                hour = hour if hour == 12 else hour + 12
            dt = datetime(
                int(parts["year"]),
                int(parts["month"]),
                int(parts["day"]),
                hour,
                int(parts["minute"]),
                int(parts["second"]),
            )
            ts = int(time.mktime(dt.timetuple()))
            suffix = int(parts["suffix"])
            row_id = f"legacy:{suffix}"
            with conn:
                cur = conn.execute(
                    """
                    INSERT OR IGNORE INTO seen
                    (row_id, email, status, seen_at, sheet_row, raw_key, review_until)
                    VALUES (?, NULL, 'published', ?, ?, ?, NULL)
                    """,
                    (row_id, ts, suffix, line),
                )
                conn.execute(
                    """
                    INSERT OR IGNORE INTO published
                    (row_id, published_at, sheet_row)
                    VALUES (?, ?, ?)
                    """,
                    (row_id, ts, suffix),
                )
            if cur.rowcount == 1:
                inserted += 1
            else:
                skipped += 1
    print(f"Legacy migration: read={total} inserted={inserted} skipped={skipped}")


def extract_post_content(response, text_field_name=None):
    """
    Extract content to post from form response
    
    Args:
        response: Form response dictionary
        text_field_name: Specific field name to use (if None, tries to auto-detect)
        
    Returns:
        Text content to post
    """
    if not response:
        return None
    
    # Skip timestamp and ID fields
    excluded_fields = ['Timestamp', '_id', '時間戳記', '級別*']
    
    # If specific field name provided, use it
    if text_field_name and text_field_name in response:
        return response[text_field_name]
    
    # Try to find the post content field (投稿内容)
    if '投稿内容' in response and response['投稿内容'].strip():
        return response['投稿内容'].strip()
    
    # Auto-detect: find the first non-timestamp field with substantial content
    for key, value in response.items():
        if key not in excluded_fields and value and len(str(value).strip()) > 0:
            return str(value).strip()
    
    return None


def build_response_from_row(headers, row_values, row_num):
    response_dict = {}
    for j, header in enumerate(headers):
        value = row_values[j] if j < len(row_values) else ''
        response_dict[header] = value
    response_dict['_row_num'] = row_num
    response_dict['_row_values'] = row_values
    response_dict['_id'] = f"{response_dict.get('Timestamp', '')}_{row_num}"
    return response_dict


def process_single_response(response, config, db_conn, ig_poster=None, output_dir='generated_images'):
    """
    Publish a single response: AI moderation, generate image, post to Instagram.
    
    Args:
        response: Form response dictionary
        config: Configuration dictionary
        ig_poster: Existing Instagram poster instance (reuses session if provided)
        output_dir: Directory to save generated images
        db_conn: SQLite connection for state tracking
        
    Returns:
        Tuple of (success: bool, ig_poster: InstagramPoster or None)
    """
    row_id, sheet_row = compute_row_id(response)
    email_raw = extract_email(response)
    email = normalize_email(email_raw)
    quota_day = get_quota_day(db_conn, row_id)
    no_limit_ts = parse_no_limit_before(config.get("no_limit_before", ""))
    submission_ts = parse_sheet_timestamp(extract_timestamp_str(response)) or int(time.time())
    # 检查是否为特权邮箱或在 no_limit_before 之前提交
    quota_exempt = bool(no_limit_ts and submission_ts <= no_limit_ts) or is_privileged_email(email)

    # Extract content to post
    content = extract_post_content(response)
    response_id = response.get('_id', row_id)

    if not content:
        print("No content found in response")
        record_seen(
            db_conn,
            row_id,
            email,
            "rejected",
            int(time.time()),
            sheet_row=sheet_row,
            raw_key="missing_content",
            content=content,
            quota_day=quota_day,
        )
        if email and not quota_exempt:
            decrement_quota(db_conn, email, int(time.time()), quota_day=quota_day)
        return False, ig_poster
    
    now_ts = int(time.time())

    risk, mod_result = call_ai_moderation(content, post_data=response)
    if risk != "low":
        record_seen(
            db_conn,
            row_id,
            email,
            "rejected",
            int(time.time()),
            sheet_row=sheet_row,
            raw_key="ai_reject",
            content=content,
            quota_day=quota_day,
        )
        print(f"Row {row_id} rejected by AI moderation (blocked for review)")
        print(f"   Review at: http://localhost:8088/moderation")
        if email and not quota_exempt:
            decrement_quota(db_conn, email, int(time.time()), quota_day=quota_day)
        return True, ig_poster

    print(f"\nProcessing content: {content[:100]}...")
    
    # Initialize image generator
    img_gen = ImageGenerator(
        width=config['image_width'],
        height=config['image_height'],
        bg_color=config['background_color'],
        text_color=config['text_color'],
        font_size=config['font_size'],
        font_path=config['font_path'] if config['font_path'] else None
    )
    
    # Generate filename
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f"post_{timestamp}.jpg"
    output_path = os.path.join(output_dir, filename)
    
    # Ensure output directory exists
    os.makedirs(output_dir, exist_ok=True)
    
    # Generate image
    try:
        # Get form number from response
        form_number = response.get('_row_num', None)
        
        # Get form level (級別) from response
        form_level = response.get('級別*', None) or response.get('級別', None)
        
        # Check if there's a custom background image
        background_image = config.get('background_image_path', '')
        if background_image and os.path.exists(background_image):
            print(f"Using background image: {background_image}")
            img_gen.generate_image_with_background(content, background_image, output_path, form_number=form_number, form_level=form_level)
        else:
            img_gen.generate_image(content, output_path, form_number=form_number, form_level=form_level)
    except Exception as e:
        print(f"Error generating image: {e}")
        return False, ig_poster
    
    # Post to Instagram (create or reuse poster instance)
    try:
        # Create poster instance if not provided
        if ig_poster is None:
            print("Creating new Instagram poster session...")
            ig_poster = InstagramPoster(
                username=config['ig_username'],
                password=config['ig_password'],
                headless=False,  # Show browser window for interaction
            )
            
            if not ig_poster.login():
                print("Failed to login to Instagram")
                ig_poster.close(force_quit=True)
                return False, None
        else:
            print("Reusing existing Instagram session...")
        
        # Use first 100 chars of content as caption
        caption = content[:100] + "..." if len(content) > 100 else content
        
        if ig_poster.post_with_retry(output_path, caption, max_retries=1):
            print("Successfully posted to Instagram!")
            published_at = int(time.time())
            record_published(db_conn, row_id, published_at, sheet_row=sheet_row)
            record_seen(
                db_conn,
                row_id,
                email,
                "published",
                published_at,
                sheet_row=sheet_row,
                content=content,
                quota_day=quota_day,
            )
            # Keep browser open for next post to avoid re-login
            return True, ig_poster
        else:
            print("Failed to post to Instagram (already recorded as processed)")
            forced_at = int(time.time())
            record_published(db_conn, row_id, forced_at, sheet_row=sheet_row)
            record_seen(
                db_conn,
                row_id,
                email,
                "published",
                forced_at,
                sheet_row=sheet_row,
                raw_key="quota_exempt|post_failed_forced" if quota_exempt else "post_failed_forced",
                content=content,
                quota_day=quota_day,
            )
            # Return the poster instance even on failure for potential retry
            return False, ig_poster
            
    except Exception as e:
        print(f"Error posting to Instagram: {e}")
        return False, ig_poster


def start_review_server(db_path, host="127.0.0.1", port=8088, publish_delay_seconds=300):
    """
    Start the review web UI server in a background thread.
    """
    try:
        # Use the new Flask-based Web UI
        from tools.web_ui import run_server
        
        # We pass port, host is default 0.0.0.0 in run_server but we can control it if we modified run_server
        # The new run_server function signature is run_server(host, port)
        
        thread = threading.Thread(target=run_server, args=(host, port), daemon=True)
        thread.start()
        
        url = f"http://{host}:{port}"
        print(f"✓ Review Web UI (v2.0) started at {url}")
        
        # Auto open in browser
        try:
            webbrowser.open(url)
        except:
            pass
        
        return thread
    except Exception as e:
        print(f"⚠️  Could not start review server: {e}")
        return None


def wait_with_countdown(seconds, description="Waiting"):
    """
    Wait for a specified duration with a countdown display
    
    Args:
        seconds: Number of seconds to wait
        description: Description of what we're waiting for
    """
    if seconds <= 0:
        return
    
    print(f"\n⏳ {description} ({seconds // 60}m {seconds % 60}s)...")
    for remaining in range(seconds, 0, -1):
        if remaining % 10 == 0 or remaining <= 5:
            mins = remaining // 60
            secs = remaining % 60
            print(f"   ⏱️  {mins}m {secs}s remaining...", end='\r')
        time.sleep(1)
    print(f"✅ {description} completed.                    \n")


def main():
    """
    Main function - continuously scans, emails, and posts
    """
    print("=" * 70)
    print("INSTAGRAM AUTO POST SCRIPT - ENHANCED VERSION")
    print("=" * 70)
    print("Features:")
    print("  ✓ Continuous Google Forms scanning")
    print("  ✓ Immediate email notifications on new posts")
    print("  ✓ Automatic Instagram posting")
    print("=" * 70)
    print("Press Ctrl+C to stop at any time\n")
    
    forms_client = None
    ig_poster = None
    email_notifier = None
    db_conn = None
    
    # Load configuration
    config = load_config()
    if not config:
        sys.exit(1)
    
    print("\n📋 Configuration Loaded:")
    print(f"  Scan Interval: {config['scan_interval']}s")
    print(f"  Email to Post Delay: {config['email_to_post_delay']}s")
    print(f"  Post Interval: {config['post_interval']}s")
    print(f"  Auto-Post Enabled: {'✓ Yes' if config['auto_post_enabled'] else '✗ No'}")
    print(f"  Email Notifications: {'✓ Yes' if config['send_email_on_new_content'] else '✗ No'}")
    
    # AI Moderation status
    ai_enabled = config.get('enable_ai_moderation', True) and AI_MODERATION_AVAILABLE
    if ai_enabled:
        print(f"  AI Moderation: ✓ Enabled")
    elif not AI_MODERATION_AVAILABLE:
        print(f"  AI Moderation: ✗ Not available (missing dependencies)")
    else:
        print(f"  AI Moderation: ✗ Disabled (set ENABLE_AI_MODERATION=true to enable)")
    
    print(f"\n  State DB: {config['db_path']}")
    print(f"  Publish Delay: {config['publish_delay_seconds']}s")
    no_limit_ts = parse_no_limit_before(config.get("no_limit_before", ""))
    if no_limit_ts:
        print(f"  No Limit Before: {config['no_limit_before']}")
    else:
        print("  No Limit Before: (disabled)")
    print(f"  Publish Retry Delay: {config['publish_retry_delay_seconds']}s\n")
    
    try:
        # Initialize state database
        db_conn = init_db(config["db_path"])

        # Start review web UI in background
        review_server = start_review_server(
            db_path=config["db_path"],
            publish_delay_seconds=config['publish_delay_seconds']
        )

        # Initialize AI moderator if enabled
        if ai_enabled:
            get_ai_moderator()

        # Initialize email notifier if configured
        if config['send_email_on_new_content'] and config['notification_email']:
            email_notifier = EmailNotifier()
            recipients = [r.strip() for r in config['notification_email'].split(',') if r.strip()]
            print(f"✓ Email notifications enabled: {', '.join(recipients)}\n")
        else:
            print("ℹ️  Email notifications disabled\n")
        
        # Initialize Google Forms client
        print("Initializing Google Forms client...")
        forms_client = GoogleFormsClient(
            credentials_file=config['google_credentials_file']
        )
        
        if not forms_client.authenticate():
            print("✗ Failed to authenticate with Google API")
            sys.exit(1)
        
        print("✓ Successfully authenticated with Google API\n")
        
        # Continuous loop to scan and post
        scan_count = 0
        
        print("=" * 70)
        print("STARTING CONTINUOUS SCAN")
        print("=" * 70)
        print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        
        while True:
            scan_count += 1
            scan_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            
            print(f"\n{'─' * 70}")
            print(f"[Scan #{scan_count}] {scan_time}")
            print(f"{'─' * 70}")
            
            try:
                # Get unprocessed responses (check for colored timestamps)
                print("📊 Fetching responses from Google Sheet...")
                all_responses = forms_client.get_form_responses(
                    spreadsheet_id=config['google_form_id'],
                    range_name=config['google_sheet_name']
                )
                
                if not all_responses:
                    print("⚠️  No responses found in sheet yet")
                    print(f"⏳ Timer: Next scan in {config['scan_interval']}s...")
                    time.sleep(config['scan_interval'])
                    continue
                
                total_responses = len(all_responses) - 1
                print(f"✓ Total responses in sheet: {total_responses}")
                
                headers = all_responses[0]
                no_limit_ts = parse_no_limit_before(config.get("no_limit_before", ""))
                row_map = {
                    row_num: response_values
                    for row_num, response_values in enumerate(all_responses[1:], start=2)
                }

                # Get unprocessed responses for ingest
                print("🔍 Checking for unprocessed (new) posts...")
                unprocessed = forms_client.get_unprocessed_responses(
                    spreadsheet_id=config['google_form_id'],
                    range_name=config['google_sheet_name'],
                    check_colored=True
                )

                new_pending = []
                if unprocessed:
                    print(f"\n🎉 FOUND {len(unprocessed)} NEW POST(S)!")
                    print("=" * 70)

                    for i, response in enumerate(unprocessed, start=1):
                        print(f"\n[New Post #{i}]")
                        print("-" * 70)
                        for key, value in response.items():
                            if key != '_id':
                                display_value = value if len(str(value)) <= 60 else str(value)[:57] + "..."
                                print(f"  {key}: {display_value}")

                        row_id, sheet_row = compute_row_id(response)
                        if check_seen(db_conn, row_id):
                            continue

                        content = extract_post_content(response)
                        now_ts = int(time.time())
                        if not content:
                            record_seen(
                                db_conn,
                                row_id,
                                None,
                                "rejected",
                                now_ts,
                                sheet_row=sheet_row,
                                raw_key="missing_content",
                                content=content,
                            )
                            continue

                        email_raw = extract_email(response)
                        email = normalize_email(email_raw)
                        if not is_valid_email(email):
                            record_seen(
                                db_conn,
                                row_id,
                                None,
                                "rejected",
                                now_ts,
                                sheet_row=sheet_row,
                                raw_key="missing_or_invalid_email",
                                content=content,
                            )
                            print(f"Row {row_id} rejected: missing/invalid email")
                            continue

                        passed, reason = local_prefilter(content)
                        if not passed:
                            record_seen(
                                db_conn,
                                row_id,
                                email,
                                "rejected",
                                now_ts,
                                sheet_row=sheet_row,
                                raw_key=reason,
                                content=content,
                            )
                            continue

                        # AI Moderation - check content during ingest
                        if config.get('enable_ai_moderation') and AI_MODERATION_AVAILABLE:
                            risk, mod_result = call_ai_moderation(content, post_data=response)
                            if risk == "high":
                                record_seen(
                                    db_conn,
                                    row_id,
                                    email,
                                    "rejected",
                                    now_ts,
                                    sheet_row=sheet_row,
                                    raw_key="ai_blocked",
                                    content=content,
                                )
                                print(f"  ❌ Row {row_id} blocked by AI - review at /moderation")
                                continue

                        submission_ts = parse_sheet_timestamp(extract_timestamp_str(response)) or now_ts
                        # 检查是否为特权邮箱或在 no_limit_before 之前提交
                        quota_exempt = bool(no_limit_ts and submission_ts <= no_limit_ts) or is_privileged_email(email)
                        quota_day = None
                        deferred = False
                        if not quota_exempt:
                            target_day_ts, quota_day = find_next_available_day(
                                db_conn, email, submission_ts, max_per_day=2
                            )
                            deferred = target_day_ts > day_start(submission_ts)
                            review_until = max(
                                now_ts + config['publish_delay_seconds'],
                                target_day_ts + config['publish_delay_seconds'],
                            )
                        else:
                            review_until = now_ts + config['publish_delay_seconds']

                        raw_key = None
                        if quota_exempt:
                            raw_key = "quota_exempt"
                        elif deferred:
                            raw_key = "quota_deferred"

                        if enqueue_pending(
                            db_conn,
                            row_id,
                            email,
                            now_ts,
                            sheet_row,
                            review_until,
                            raw_key=raw_key,
                            content=content,
                            quota_day=quota_day,
                        ):
                            if not quota_exempt:
                                increment_quota(db_conn, email, now_ts, quota_day=quota_day)
                            new_pending.append(response)

                    print("\n" + "=" * 70)

                if new_pending:
                    # Send email notification only for newly queued rows
                    if email_notifier and config['send_email_on_new_content']:
                        print("\n📧 SENDING EMAIL NOTIFICATION...")
                        email_sent = email_notifier.send_new_post_notification(
                            recipient_email=config['notification_email'],
                            post_count=len(new_pending),
                            posts_data=new_pending
                        )

                        if email_sent:
                            print("✅ EMAIL SENT SUCCESSFULLY!")
                        else:
                            print("⚠️  EMAIL NOTIFICATION FAILED")

                # Publish rows whose review window has elapsed
                ready_rows = get_ready_pending(db_conn, int(time.time()))
                if ready_rows:
                    if config['auto_post_enabled']:
                        print(f"\n🚀 AUTO-POSTING {len(ready_rows)} READY POST(S) TO INSTAGRAM...")
                        print("=" * 70)

                        for i, (row_id, sheet_row, email, review_until) in enumerate(ready_rows, start=1):
                            print(f"\n--- Processing ready post {i}/{len(ready_rows)} ({row_id}) ---")
                            row_values = row_map.get(sheet_row)
                            if not row_values:
                                quota_day = get_quota_day(db_conn, row_id)
                                record_seen(
                                    db_conn,
                                    row_id,
                                    email,
                                    "rejected",
                                    int(time.time()),
                                    sheet_row=sheet_row,
                                    raw_key="missing_sheet_row",
                                    quota_day=quota_day,
                                )
                                if email:
                                    decrement_quota(db_conn, email, int(time.time()), quota_day=quota_day)
                                continue

                            response = build_response_from_row(headers, row_values, sheet_row)
                            try:
                                success, ig_poster = process_single_response(
                                    response, config, db_conn, ig_poster=ig_poster
                                )
                                if success:
                                    print(f"✓ Post {row_id} sent to Instagram")
                                else:
                                    print(f"✗ Failed to post {row_id}")
                            except KeyboardInterrupt:
                                print(f"\nPosting interrupted by user")
                                raise
                            except Exception as e:
                                print(f"✗ Error processing post: {e}")

                            if i < len(ready_rows) and config['post_interval'] > 0:
                                wait_with_countdown(config['post_interval'], "Waiting before next post")

                        print("\n" + "=" * 70)
                        print("✓ All ready posts processed!")
                    else:
                        print("\nℹ️  Auto-posting disabled. Ready posts are waiting.")
                        print("   Set AUTO_POST_ENABLED=true in .env to enable auto-posting")
                
                # Wait before next scan
                print(f"\n⏳ Timer: Next scan in {config['scan_interval']}s...")
                print(f"   [Will resume scanning at {(datetime.fromtimestamp(time.time() + config['scan_interval'])).strftime('%H:%M:%S')}]")
                time.sleep(config['scan_interval'])
                
            except KeyboardInterrupt:
                raise
            except Exception as e:
                print(f"\n✗ Error during scan: {e}")
                import traceback
                traceback.print_exc()
                print(f"\n⏳ Retrying in {config['scan_interval']}s...")
                time.sleep(config['scan_interval'])
        
    except KeyboardInterrupt:
        print(f"\n\n{'═' * 70}")
        print("SCRIPT STOPPED BY USER")
        print(f"{'═' * 70}")
        print(f"Total scans completed: {scan_count}")
        print(f"Stopped at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    except Exception as e:
        print(f"\n✗ Error in main: {e}")
        import traceback
        traceback.print_exc()
    finally:
        # Cleanup
        print("\nCleaning up...")
        if ig_poster:
            try:
                ig_poster.close(force_quit=True)
            except:
                pass
        if db_conn:
            try:
                db_conn.close()
            except:
                pass
        print("Done!")


if __name__ == "__main__":
    main()
