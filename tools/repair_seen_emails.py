#!/usr/bin/env python3
"""
Repair missing emails in the seen table by re-fetching sheet rows.
"""

import argparse
import os
import sqlite3
import sys
import time


ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT_DIR)
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from google_forms_client import GoogleFormsClient


def normalize_email(email):
    if not email:
        return None
    email = str(email).strip().lower()
    return email if email else None


def is_valid_email(email):
    if not email or "@" not in email:
        return False
    local, _, domain = email.partition("@")
    if not local or "." not in domain:
        return False
    return True


def load_sheet_rows(client, spreadsheet_id, range_name):
    rows = client.get_form_responses(spreadsheet_id=spreadsheet_id, range_name=range_name)
    if not rows:
        return []
    return rows


def repair_seen_emails(db_path, spreadsheet_id, range_name, credentials_file):
    conn = sqlite3.connect(db_path, timeout=30)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=NORMAL;")

    client = GoogleFormsClient(credentials_file=credentials_file)
    if not client.authenticate():
        print("Failed to authenticate with Google API")
        return 1

    rows = load_sheet_rows(client, spreadsheet_id, range_name)
    if len(rows) < 2:
        print("No sheet data found")
        return 1

    cur = conn.execute(
        """
        SELECT row_id, sheet_row FROM seen
        WHERE (email IS NULL OR email = '')
        ORDER BY seen_at ASC
        """
    )
    targets = cur.fetchall()
    if not targets:
        print("No missing emails to repair")
        return 0

    updated = 0
    skipped = 0

    with conn:
        for row_id, sheet_row in targets:
            if not sheet_row or sheet_row < 2 or sheet_row > len(rows):
                skipped += 1
                continue
            row_values = rows[sheet_row - 1]
            email_raw = row_values[1] if len(row_values) > 1 else ""
            email = normalize_email(email_raw)
            if not is_valid_email(email):
                skipped += 1
                continue
            conn.execute(
                """
                UPDATE seen
                SET email = ?
                WHERE row_id = ? AND (email IS NULL OR email = '')
                """,
                (email, row_id),
            )
            updated += 1

    print(f"Repair complete: updated={updated} skipped={skipped} total={len(targets)}")
    return 0


def main():
    parser = argparse.ArgumentParser(description="Repair missing seen.email values")
    parser.add_argument("--db-path", default=os.getenv("STATE_DB_PATH", "state.db"))
    parser.add_argument("--spreadsheet-id", default=os.getenv("GOOGLE_FORM_ID"))
    parser.add_argument("--range-name", default=os.getenv("GOOGLE_SHEET_NAME", "Form Responses 1"))
    parser.add_argument("--credentials-file", default=os.getenv("GOOGLE_CREDENTIALS_FILE", "credentials.json"))
    args = parser.parse_args()

    if not args.spreadsheet_id:
        print("Missing spreadsheet ID. Set GOOGLE_FORM_ID or pass --spreadsheet-id")
        return 1

    return repair_seen_emails(
        db_path=args.db_path,
        spreadsheet_id=args.spreadsheet_id,
        range_name=args.range_name,
        credentials_file=args.credentials_file,
    )


if __name__ == "__main__":
    raise SystemExit(main())
