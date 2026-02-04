#!/usr/bin/env python3
"""Simple local review page to approve/reject pending posts."""

import argparse
import html
import os
import sqlite3
import sys
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse


ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT_DIR)
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)


HTML_TEMPLATE = """<!doctype html>
<html lang=\"en\">
<head>
  <meta charset=\"utf-8\" />
  <title>Pending Review</title>
  <style>
    body {{ font-family: -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif; margin: 24px; }}
    table {{ border-collapse: collapse; width: 100%; }}
    th, td {{ border: 1px solid #ddd; padding: 8px; vertical-align: top; }}
    th {{ background: #f5f5f5; text-align: left; }}
    .muted {{ color: #666; font-size: 12px; }}
    .actions form {{ display: inline-block; margin-right: 6px; }}
    button {{ padding: 4px 8px; }}
  </style>
</head>
<body>
  <h2>{title}</h2>
  <p class=\"muted\">{subtitle}</p>
  <p class=\"muted\"><a href=\"/\">Pending</a> | <a href=\"/ready\">Ready</a> | <a href=\"/restore\">Restore</a> | <a href=\"/quota\">Quota Exceeded</a></p>
  <table>
    <thead>
      <tr>
        <th>row_id</th>
        <th>email</th>
        <th>status</th>
        <th>sheet_row</th>
        <th>seen_at</th>
        <th>review_until</th>
        <th>remaining</th>
        <th>content</th>
        <th>raw_key</th>
        <th>actions</th>
      </tr>
    </thead>
    <tbody>
      {rows}
    </tbody>
  </table>
</body>
</html>
"""


def _ensure_column(conn, table, column, col_type):
    cur = conn.execute(f"PRAGMA table_info({table})")
    columns = {row[1] for row in cur.fetchall()}
    if column not in columns:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {col_type}")


def connect_db(db_path):
    conn = sqlite3.connect(db_path, timeout=30)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    with conn:
        _ensure_column(conn, "seen", "review_until", "INTEGER")
        _ensure_column(conn, "seen", "content", "TEXT")
        _ensure_column(conn, "seen", "quota_day", "TEXT")
    return conn


def format_ts(ts):
    if ts is None:
        return ""
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(ts))


def render_pending_rows(conn):
    cur = conn.execute(
        """
        SELECT row_id, email, status, seen_at, sheet_row, raw_key, review_until, content
        FROM seen
        WHERE status = 'pending'
        ORDER BY review_until ASC
        """
    )
    rows = []
    now_ts = int(time.time())
    for row_id, email, status, seen_at, sheet_row, raw_key, review_until, content in cur.fetchall():
        remaining = ""
        if review_until:
            remaining_sec = review_until - now_ts
            remaining = f"{remaining_sec}s"
        if not content:
            content = "(content unavailable)"
        rows.append(
            "<tr>"
            f"<td>{html.escape(str(row_id))}</td>"
            f"<td>{html.escape(str(email or ''))}</td>"
            f"<td>{html.escape(str(status or ''))}</td>"
            f"<td>{html.escape(str(sheet_row or ''))}</td>"
            f"<td>{html.escape(format_ts(seen_at))}</td>"
            f"<td>{html.escape(format_ts(review_until))}</td>"
            f"<td>{html.escape(remaining)}</td>"
            f"<td>{html.escape(str(content or ''))}</td>"
            f"<td>{html.escape(str(raw_key or ''))}</td>"
            "<td class=\"actions\">"
            "<form method=\"POST\" action=\"/reject\">"
            f"<input type=\"hidden\" name=\"row_id\" value=\"{html.escape(str(row_id))}\"/>"
            "<input type=\"hidden\" name=\"consume_quota\" value=\"0\"/>"
            "<button type=\"submit\">Reject (refund quota)</button>"
            "</form>"
            "<form method=\"POST\" action=\"/reject\">"
            f"<input type=\"hidden\" name=\"row_id\" value=\"{html.escape(str(row_id))}\"/>"
            "<input type=\"hidden\" name=\"consume_quota\" value=\"1\"/>"
            "<button type=\"submit\">Reject (consume quota)</button>"
            "</form>"
            "</td>"
            "</tr>"
        )
    return "\n".join(rows) if rows else "<tr><td colspan=\"10\">No pending rows</td></tr>"


def render_restore_rows(conn):
    cur = conn.execute(
        """
        SELECT row_id, email, status, seen_at, sheet_row, raw_key, review_until, content
        FROM seen
        WHERE status = 'rejected'
        ORDER BY seen_at DESC
        LIMIT 200
        """
    )
    rows = []
    for row_id, email, status, seen_at, sheet_row, raw_key, review_until, content in cur.fetchall():
        if not content:
            content = "(content unavailable)"
        rows.append(
            "<tr>"
            f"<td>{html.escape(str(row_id))}</td>"
            f"<td>{html.escape(str(email or ''))}</td>"
            f"<td>{html.escape(str(status or ''))}</td>"
            f"<td>{html.escape(str(sheet_row or ''))}</td>"
            f"<td>{html.escape(format_ts(seen_at))}</td>"
            f"<td>{html.escape(format_ts(review_until))}</td>"
            f"<td></td>"
            f"<td>{html.escape(str(content or ''))}</td>"
            f"<td>{html.escape(str(raw_key or ''))}</td>"
            "<td class=\"actions\">"
            "<form method=\"POST\" action=\"/restore\">"
            f"<input type=\"hidden\" name=\"row_id\" value=\"{html.escape(str(row_id))}\"/>"
            "<button type=\"submit\">Restore</button>"
            "</form>"
            "</td>"
            "</tr>"
        )
    return "\n".join(rows) if rows else "<tr><td colspan=\"10\">No rejected rows</td></tr>"


def render_ready_rows(conn):
    now_ts = int(time.time())
    cur = conn.execute(
        """
        SELECT row_id, email, status, seen_at, sheet_row, raw_key, review_until, content
        FROM seen
        WHERE status = 'pending' AND review_until IS NOT NULL AND review_until <= ?
        ORDER BY review_until ASC
        """,
        (now_ts,),
    )
    rows = []
    for row_id, email, status, seen_at, sheet_row, raw_key, review_until, content in cur.fetchall():
        if not content:
            content = "(content unavailable)"
        rows.append(
            "<tr>"
            f"<td>{html.escape(str(row_id))}</td>"
            f"<td>{html.escape(str(email or ''))}</td>"
            f"<td>{html.escape(str(status or ''))}</td>"
            f"<td>{html.escape(str(sheet_row or ''))}</td>"
            f"<td>{html.escape(format_ts(seen_at))}</td>"
            f"<td>{html.escape(format_ts(review_until))}</td>"
            f"<td>ready</td>"
            f"<td>{html.escape(str(content or ''))}</td>"
            f"<td>{html.escape(str(raw_key or ''))}</td>"
            "<td class=\"actions\">"
            "<form method=\"POST\" action=\"/reject\">"
            f"<input type=\"hidden\" name=\"row_id\" value=\"{html.escape(str(row_id))}\"/>"
            "<input type=\"hidden\" name=\"consume_quota\" value=\"0\"/>"
            "<button type=\"submit\">Reject (refund quota)</button>"
            "</form>"
            "<form method=\"POST\" action=\"/reject\">"
            f"<input type=\"hidden\" name=\"row_id\" value=\"{html.escape(str(row_id))}\"/>"
            "<input type=\"hidden\" name=\"consume_quota\" value=\"1\"/>"
            "<button type=\"submit\">Reject (consume quota)</button>"
            "</form>"
            "</td>"
            "</tr>"
        )
    return "\n".join(rows) if rows else "<tr><td colspan=\"10\">No ready rows</td></tr>"


def render_quota_rows(conn):
    cur = conn.execute(
        """
        SELECT row_id, email, status, seen_at, sheet_row, raw_key, review_until, content
        FROM seen
        WHERE status = 'rejected' AND raw_key LIKE '%quota_exceeded%'
        ORDER BY seen_at DESC
        LIMIT 200
        """
    )
    rows = []
    for row_id, email, status, seen_at, sheet_row, raw_key, review_until, content in cur.fetchall():
        if not content:
            content = "(content unavailable)"
        rows.append(
            "<tr>"
            f"<td>{html.escape(str(row_id))}</td>"
            f"<td>{html.escape(str(email or ''))}</td>"
            f"<td>{html.escape(str(status or ''))}</td>"
            f"<td>{html.escape(str(sheet_row or ''))}</td>"
            f"<td>{html.escape(format_ts(seen_at))}</td>"
            f"<td>{html.escape(format_ts(review_until))}</td>"
            f"<td></td>"
            f"<td>{html.escape(str(content or ''))}</td>"
            f"<td>{html.escape(str(raw_key or ''))}</td>"
            "<td class=\"actions\">"
            "<form method=\"POST\" action=\"/recheck\">"
            f"<input type=\"hidden\" name=\"row_id\" value=\"{html.escape(str(row_id))}\"/>"
            "<input type=\"hidden\" name=\"consume_quota\" value=\"1\"/>"
            "<button type=\"submit\">Recheck (consume quota)</button>"
            "</form>"
            "<form method=\"POST\" action=\"/recheck\">"
            f"<input type=\"hidden\" name=\"row_id\" value=\"{html.escape(str(row_id))}\"/>"
            "<input type=\"hidden\" name=\"consume_quota\" value=\"0\"/>"
            "<button type=\"submit\">Recheck (no quota)</button>"
            "</form>"
            "</td>"
            "</tr>"
        )
    return "\n".join(rows) if rows else "<tr><td colspan=\"10\">No quota-exceeded rows</td></tr>"


def quota_key(email, quota_day):
    return f"{email}|{quota_day}" if quota_day else email


def increment_quota(conn, email, now_ts, quota_day=None):
    key = quota_key(email, quota_day)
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


def reject_status(conn, row_id, consume_quota):
    cur = conn.execute(
        "SELECT email, status, raw_key, quota_day FROM seen WHERE row_id = ?",
        (row_id,),
    )
    row = cur.fetchone()
    if not row:
        return False
    email, status, raw_key, quota_day = row
    quota_exempt = bool(raw_key and "quota_exempt" in raw_key)
    now_ts = int(time.time())
    with conn:
        if (
            email
            and status in ("pending", "accepted")
            and not quota_exempt
            and not consume_quota
        ):
            conn.execute(
                """
                UPDATE quota
                SET count_used = CASE WHEN count_used > 0 THEN count_used - 1 ELSE 0 END,
                    last_used_at = ?
                WHERE email = ?
                """,
                (now_ts, quota_key(email, quota_day)),
            )
        manual_key = "manual_reject_consume" if consume_quota else "manual_reject_refund"
        if quota_exempt:
            manual_key = f"quota_exempt|{manual_key}"
        conn.execute(
            """
            UPDATE seen
            SET status = 'rejected', seen_at = ?, raw_key = ?, review_until = NULL
            WHERE row_id = ?
            """,
            (now_ts, manual_key, row_id),
        )
    return True


def restore_status(conn, row_id, delay_seconds):
    cur = conn.execute(
        "SELECT email, status, raw_key, quota_day FROM seen WHERE row_id = ?",
        (row_id,),
    )
    row = cur.fetchone()
    if not row:
        return False
    email, status, raw_key, quota_day = row
    quota_exempt = bool(raw_key and "quota_exempt" in raw_key)
    now_ts = int(time.time())
    today_key = time.strftime("%Y-%m-%d", time.localtime(now_ts))
    with conn:
        if email and not quota_exempt and raw_key and "manual_reject_refund" in raw_key:
            increment_quota(conn, email, now_ts, quota_day=today_key)
        review_until = now_ts + delay_seconds
        new_raw_key = "manual_restore"
        if quota_exempt:
            new_raw_key = "quota_exempt|manual_restore"
        conn.execute(
            """
            UPDATE seen
            SET status = 'pending', seen_at = ?, raw_key = ?, review_until = ?, quota_day = ?
            WHERE row_id = ?
            """,
            (now_ts, new_raw_key, review_until, today_key if not quota_exempt else None, row_id),
        )
    return True


def recheck_status(conn, row_id, delay_seconds, consume_quota):
    cur = conn.execute(
        "SELECT email, status, raw_key, quota_day FROM seen WHERE row_id = ?",
        (row_id,),
    )
    row = cur.fetchone()
    if not row:
        return False
    email, status, raw_key, quota_day = row
    quota_exempt = bool(raw_key and "quota_exempt" in raw_key)
    now_ts = int(time.time())
    today_key = time.strftime("%Y-%m-%d", time.localtime(now_ts))
    with conn:
        if email and not quota_exempt and consume_quota:
            increment_quota(conn, email, now_ts, quota_day=today_key)
        review_until = now_ts + delay_seconds
        new_raw_key = "manual_recheck_consume" if consume_quota else "manual_recheck_free"
        if quota_exempt:
            new_raw_key = f"quota_exempt|{new_raw_key}"
        conn.execute(
            """
            UPDATE seen
            SET status = 'pending', seen_at = ?, raw_key = ?, review_until = ?, quota_day = ?
            WHERE row_id = ?
            """,
            (now_ts, new_raw_key, review_until, today_key if consume_quota and not quota_exempt else None, row_id),
        )
    return True


class ReviewHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path not in ("/", "/index.html", "/ready", "/restore", "/quota"):
            self.send_response(404)
            self.end_headers()
            return
        conn = connect_db(self.server.db_path)
        if self.path == "/ready":
            rows_html = render_ready_rows(conn)
            title = "Ready to Publish"
            subtitle = "Pending rows with expired review_until. Publish loop should pick these up."
        elif self.path == "/restore":
            rows_html = render_restore_rows(conn)
            title = "Restore Items"
            subtitle = "Showing rows in status=rejected. Restore will re-queue the item."
        elif self.path == "/quota":
            rows_html = render_quota_rows(conn)
            title = "Quota Exceeded"
            subtitle = "Showing rows rejected due to quota_exceeded. You can manually recheck."
        else:
            rows_html = render_pending_rows(conn)
            title = "Pending Review"
            subtitle = "Showing rows in status=pending. Refresh the page to see updates."
        conn.close()
        body = HTML_TEMPLATE.format(rows=rows_html, title=title, subtitle=subtitle).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path not in ("/reject", "/restore", "/recheck"):
            self.send_response(404)
            self.end_headers()
            return
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length).decode("utf-8")
        params = parse_qs(body)
        row_id = params.get("row_id", [None])[0]
        if not row_id:
            self.send_response(400)
            self.end_headers()
            return
        conn = connect_db(self.server.db_path)
        if parsed.path == "/reject":
            consume_quota = params.get("consume_quota", ["0"])[0] == "1"
            reject_status(conn, row_id, consume_quota)
        elif parsed.path == "/restore":
            restore_status(conn, row_id, self.server.publish_delay_seconds)
        else:
            consume_quota = params.get("consume_quota", ["1"])[0] == "1"
            recheck_status(conn, row_id, self.server.publish_delay_seconds, consume_quota)
        conn.close()
        self.send_response(303)
        if parsed.path == "/restore":
            location = "/restore"
        elif parsed.path == "/recheck":
            location = "/quota"
        else:
            location = "/"
        self.send_header("Location", location)
        self.end_headers()


def main():
    parser = argparse.ArgumentParser(description="Local review page for pending posts")
    parser.add_argument("--db-path", default=os.getenv("STATE_DB_PATH", "state.db"))
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8088)
    parser.add_argument("--publish-delay-seconds", type=int, default=int(os.getenv("PUBLISH_DELAY_SECONDS", "300")))
    args = parser.parse_args()

    server = HTTPServer((args.host, args.port), ReviewHandler)
    server.db_path = args.db_path
    server.publish_delay_seconds = args.publish_delay_seconds
    print(f"Review page running at http://{args.host}:{args.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
