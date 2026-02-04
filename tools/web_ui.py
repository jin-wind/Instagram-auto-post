#!/usr/bin/env python3
"""
Combined Web UI for:
1. Post management (pending/ready/published/rejected)
2. AI Content Moderation review (blocked posts)
"""
import os
import sys
import sqlite3
import time
import io
import json
import threading
from dotenv import load_dotenv

# Flask imports
try:
    from flask import Flask, render_template, jsonify, request, send_file
except ImportError:
    print("Flask is not installed. Please run: pip install flask")
    sys.exit(1)

# App Setup
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT_DIR)
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from image_generator import ImageGenerator
from ig_autopost import load_config  # Reuse config loader

# AI Moderation imports
try:
    from ai.content_moderator import ContentModerator
    AI_MODERATION_AVAILABLE = True
    moderator = ContentModerator()
except ImportError:
    AI_MODERATION_AVAILABLE = False
    moderator = None
    print("⚠️  AI moderation not available (missing dependencies)")

app = Flask(__name__, template_folder=os.path.join(ROOT_DIR, 'tools', 'templates'))
app.config['DB_PATH'] = os.getenv('STATE_DB_PATH', 'state.db')
app.config['PUBLISH_DELAY'] = int(os.getenv('PUBLISH_DELAY_SECONDS', 300))

# Global config cache
APP_CONFIG = load_config()

def get_db():
    conn = sqlite3.connect(app.config['DB_PATH'], timeout=30)
    conn.row_factory = sqlite3.Row
    return conn

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/stats')
def api_stats():
    conn = get_db()
    stats = {
        'pending': conn.execute("SELECT COUNT(*) FROM seen WHERE status='pending'").fetchone()[0],
        'ready': 0, # Calculated below
        'rejected': conn.execute("SELECT COUNT(*) FROM seen WHERE status='rejected'").fetchone()[0],
        'published': conn.execute("SELECT COUNT(*) FROM seen WHERE status='published'").fetchone()[0],
    }
    
    # Calculate ready (pending + time passed)
    now_ts = int(time.time())
    stats['ready'] = conn.execute(
        "SELECT COUNT(*) FROM seen WHERE status='pending' AND review_until <= ?", 
        (now_ts,)
    ).fetchone()[0]
    
    # Adjust pending to exclude ready
    stats['pending'] = stats['pending'] - stats['ready']
    
    conn.close()
    return jsonify(stats)

@app.route('/api/posts')
def api_posts():
    status_filter = request.args.get('status', 'pending')
    sort_order = request.args.get('sort', 'desc').upper()
    if sort_order not in ('ASC', 'DESC'):
        sort_order = 'DESC'

    conn = get_db()
    now_ts = int(time.time())
    
    query = "SELECT * FROM seen"
    params = []
    
    if status_filter == 'pending':
        query += " WHERE status = 'pending' AND (review_until > ? OR review_until IS NULL)"
        params.append(now_ts)
    elif status_filter == 'ready': # Synthetic filter (technically pending in DB)
        query += " WHERE status = 'pending' AND review_until <= ?"
        params.append(now_ts)
    elif status_filter == 'rejected':
        query += " WHERE status = 'rejected'"
    elif status_filter == 'published':
        query += " WHERE status = 'published'"
    # 'all' - no filter
    
    query += f" ORDER BY seen_at {sort_order} LIMIT 100"
    
    rows = conn.execute(query, params).fetchall()
    conn.close()
    
    results = []
    for row in rows:
        d = dict(row)
        # Calculate remaining time
        if d['status'] == 'pending' and d['review_until']:
            d['remaining'] = max(0, d['review_until'] - now_ts)
            # Override status for UI if it's actually ready
            if d['remaining'] == 0:
                d['status'] = 'ready'
        else:
            d['remaining'] = 0
        results.append(d)
        
    return jsonify(results)

@app.route('/api/post/<row_id>')
def api_get_post(row_id):
    conn = get_db()
    row = conn.execute("SELECT * FROM seen WHERE row_id = ?", (row_id,)).fetchone()
    conn.close()
    if not row:
        return jsonify({'error': 'Not found'}), 404
    return jsonify(dict(row))

@app.route('/api/update_content', methods=['POST'])
def api_update_content():
    row_id = request.form.get('row_id')
    content = request.form.get('content')
    
    if not row_id or not content:
        return jsonify({'success': False, 'error': 'Missing data'})
        
    conn = get_db()
    conn.execute("UPDATE seen SET content = ? WHERE row_id = ?", (content, row_id))
    conn.commit()
    conn.close()
    return jsonify({'success': True})

@app.route('/api/action', methods=['POST'])
def api_action():
    row_id = request.form.get('row_id')
    action = request.form.get('action') # reject, restore, approve_now
    
    conn = get_db()
    now_ts = int(time.time())
    
    try:
        if action == 'reject':
            conn.execute("UPDATE seen SET status='rejected', review_until=NULL WHERE row_id=?", (row_id,))
            # Note: Quota refund logic is skipped for simplicity in MVP, add if needed
        elif action == 'restore':
            delay = app.config['PUBLISH_DELAY']
            conn.execute("UPDATE seen SET status='pending', review_until=? WHERE row_id=?", (now_ts + delay, row_id))
        elif action == 'approve_now':
            # Set review_until to now/past so check_ready picks it up immediately
            conn.execute("UPDATE seen SET status='pending', review_until=? WHERE row_id=?", (now_ts - 1, row_id))
            
        conn.commit()
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})
    finally:
        conn.close()

@app.route('/api/preview_generate', methods=['POST'])
def api_preview():
    content = request.form.get('content')
    if not content:
        return "No content", 400
        
    # Generate image to memory
    try:
        img_buffer = io.BytesIO()
        
        # Instantiate generator using loaded config
        img_gen = ImageGenerator(
            width=APP_CONFIG['image_width'],
            height=APP_CONFIG['image_height'],
            bg_color=APP_CONFIG['background_color'],
            text_color=APP_CONFIG['text_color'],
            font_size=APP_CONFIG['font_size'],
            font_path=APP_CONFIG['font_path']
        )
        
        # Use config background if available
        bg_path = APP_CONFIG.get('background_image_path')
        
        if bg_path and os.path.exists(bg_path):
             img_gen.generate_image_with_background(content, bg_path, img_buffer)
        else:
             img_gen.generate_image(content, img_buffer)
             
        img_buffer.seek(0)
        return send_file(img_buffer, mimetype='image/jpeg')
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return f"Error: {e}", 500

def run_server(host='0.0.0.0', port=8088):
    app.run(host=host, port=port, debug=False, use_reloader=False)


# ============================================================
# AI MODERATION REVIEW ROUTES
# ============================================================

@app.route('/api/moderation/stats')
def api_moderation_stats():
    """Get AI moderation statistics"""
    if not AI_MODERATION_AVAILABLE:
        return jsonify({'error': 'AI Moderation not available'}), 503
    return jsonify(moderator.get_stats())


@app.route('/api/moderation/pending')
def api_moderation_pending():
    """Get pending blocked posts from AI moderation"""
    if not AI_MODERATION_AVAILABLE:
        return jsonify({'error': 'AI Moderation not available'}), 503
    pending = moderator.get_pending_reviews()
    # Parse JSON fields
    for post in pending:
        post['reasons'] = json.loads(post['reasons']) if post['reasons'] else []
        post['risk_tags'] = json.loads(post['risk_tags']) if post['risk_tags'] else []
        post['redactions'] = json.loads(post['redactions']) if post['redactions'] else []
    return jsonify(pending)


@app.route('/api/moderation/allowed')
def api_moderation_allowed():
    """Get allowed posts from AI moderation"""
    if not AI_MODERATION_AVAILABLE:
        return jsonify({'error': 'AI Moderation not available'}), 503
    allowed = moderator.db.get_allowed_posts(limit=100)
    for post in allowed:
        post['reasons'] = json.loads(post['reasons']) if post['reasons'] else []
        post['risk_tags'] = json.loads(post['risk_tags']) if post['risk_tags'] else []
    return jsonify(allowed)


@app.route('/api/moderation/blocked')
def api_moderation_blocked():
    """Get all blocked posts from AI moderation"""
    if not AI_MODERATION_AVAILABLE:
        return jsonify({'error': 'AI Moderation not available'}), 503
    blocked = moderator.db.get_blocked_posts(pending_only=False)
    for post in blocked:
        post['reasons'] = json.loads(post['reasons']) if post['reasons'] else []
        post['risk_tags'] = json.loads(post['risk_tags']) if post['risk_tags'] else []
    return jsonify(blocked)


@app.route('/api/moderation/review/<int:post_id>', methods=['POST'])
def api_moderation_review(post_id):
    """Submit human review for a blocked post"""
    if not AI_MODERATION_AVAILABLE:
        return jsonify({'error': 'AI Moderation not available'}), 503
    
    data = request.json
    decision = data.get('decision', '').upper()
    notes = data.get('notes', '')
    
    if decision not in ['APPROVE', 'REJECT']:
        return jsonify({'error': 'Invalid decision'}), 400
    
    if decision == 'APPROVE':
        moderator.approve_post(post_id, notes)
    else:
        moderator.reject_post(post_id, notes)
    
    return jsonify({'success': True, 'decision': decision})


@app.route('/api/moderation/moderate', methods=['POST'])
def api_moderation_moderate():
    """Moderate new text (for testing)"""
    if not AI_MODERATION_AVAILABLE:
        return jsonify({'error': 'AI Moderation not available'}), 503
    
    data = request.json
    text = data.get('text', '')
    
    if not text:
        return jsonify({'error': 'No text provided'}), 400
    
    result = moderator.moderate(text, log_to_db=data.get('log', True))
    return jsonify(result)


if __name__ == '__main__':
    print("=" * 60)
    print("🌐 Combined Web UI Server")
    print("=" * 60)
    print("Dashboard:           http://localhost:8088/")
    print("AI Status:           " + ("✅ Active" if AI_MODERATION_AVAILABLE else "❌ Not available"))
    print("=" * 60)
    run_server()
