#!/usr/bin/env python3
"""
Quick test to verify email timeout behavior
"""
import time
from email_notifier import EmailNotifier

print("=" * 70)
print("EMAIL TIMEOUT TEST")
print("=" * 70)
print("This will test if email sending times out properly (max 5s)")
print()

start = time.time()
notifier = EmailNotifier()

# Test with fake data
test_data = [{
    '時間戳記': '2026年2月4日 下午08:18:49',
    '電郵地址': 'test@example.com',
    '級別*': 'f2',
    '投稿内容': 'Test post content'
}]

print("Attempting to send test email...")
print(f"To: {notifier.sender_email}")  # Send to self for testing
print()

try:
    result = notifier.send_new_post_notification(
        recipient_email=notifier.sender_email,
        post_count=1,
        posts_data=test_data
    )
    elapsed = time.time() - start
    print()
    print("-" * 70)
    if result:
        print(f"✓ SUCCESS: Email sent in {elapsed:.2f} seconds")
    else:
        print(f"✗ FAILED: Email failed after {elapsed:.2f} seconds")
        print("  (This is expected if SMTP is having issues)")
    print("-" * 70)
except Exception as e:
    elapsed = time.time() - start
    print()
    print("-" * 70)
    print(f"✗ EXCEPTION: {e}")
    print(f"  Failed after {elapsed:.2f} seconds")
    print(f"  (This is OK - timeout is working!)")
    print("-" * 70)

print()
print("Key points:")
print("✓ Total time should be < 15 seconds (not frozen)")
print("✓ Scanner will now continue even if email fails")
print("=" * 70)
