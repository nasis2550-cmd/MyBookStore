#!/usr/bin/env python3
import os
import sqlite3
from typing import Optional, Dict, Any
from flask import Flask, g, render_template, request, jsonify, session, redirect, url_for
from werkzeug.security import generate_password_hash, check_password_hash

APP_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(APP_DIR, 'website.db')
SCHEMA_PATH = os.path.join(APP_DIR, 'schema.sql')

app = Flask(__name__, template_folder=os.path.join(APP_DIR, 'templates'), static_folder=os.path.join(APP_DIR, 'static'))
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-change-me')

# ------------------ DB helpers ------------------

def get_db() -> sqlite3.Connection:
    if 'db' not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
        # Ensure foreign keys are enforced
        g.db.execute('PRAGMA foreign_keys = ON;')
    return g.db

@app.teardown_appcontext
def close_db(exception=None):
    db = g.pop('db', None)
    if db is not None:
        db.close()


def init_db() -> None:
    db = get_db()
    with open(SCHEMA_PATH, 'r', encoding='utf-8') as f:
        db.executescript(f.read())
    # Seed a default post if empty
    cur = db.execute('SELECT COUNT(*) AS c FROM posts')
    if cur.fetchone()['c'] == 0:
        db.execute('INSERT INTO posts (slug, title) VALUES (?, ?)', ('welcome', 'Welcome Post'))
    db.commit()


def query_one(sql: str, params: tuple = ()) -> Optional[sqlite3.Row]:
    cur = get_db().execute(sql, params)
    row = cur.fetchone()
    cur.close()
    return row


def query_all(sql: str, params: tuple = ()):
    cur = get_db().execute(sql, params)
    rows = cur.fetchall()
    cur.close()
    return rows

# ------------------ Routes: pages ------------------

@app.route('/')
def index():
    # Render comments page for the default post 'welcome'
    post = query_one('SELECT id, slug, title FROM posts WHERE slug = ?', ('welcome',))
    if not post:
        init_db()
        post = query_one('SELECT id, slug, title FROM posts WHERE slug = ?', ('welcome',))
    return render_template('comments.html', post_slug=post['slug'], post_title=post['title'])

@app.route('/login')
def login_page():
    return render_template('auth.html', mode='login')

@app.route('/register')
def register_page():
    return render_template('auth.html', mode='register')

# ------------------ API: auth ------------------

@app.post('/api/register')
def api_register():
    data = request.get_json(silent=True) or request.form or {}
    username = (data.get('username') or '').strip()
    email = (data.get('email') or '').strip().lower()
    password = (data.get('password') or '').strip()
    if not username or not email or not password:
        return jsonify({'ok': False, 'error': 'missing_fields'}), 400
    # uniqueness check
    if query_one('SELECT id FROM users WHERE username = ? OR email = ?', (username, email)):
        return jsonify({'ok': False, 'error': 'user_exists'}), 409
    pwd_hash = generate_password_hash(password)
    db = get_db()
    db.execute('INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)', (username, email, pwd_hash))
    db.commit()
    return jsonify({'ok': True, 'message': 'registered'})

@app.post('/api/login')
def api_login():
    data = request.get_json(silent=True) or request.form or {}
    username = (data.get('username') or '').strip()
    password = (data.get('password') or '').strip()
    if not username or not password:
        return jsonify({'ok': False, 'error': 'missing_fields'}), 400
    user = query_one('SELECT id, username, password_hash FROM users WHERE username = ?', (username,))
    if not user or not check_password_hash(user['password_hash'], password):
        return jsonify({'ok': False, 'error': 'invalid_credentials'}), 401
    session['user_id'] = user['id']
    session['username'] = user['username']
    return jsonify({'ok': True, 'user': {'id': user['id'], 'username': user['username']}})

@app.post('/api/logout')
def api_logout():
    session.clear()
    return jsonify({'ok': True})

@app.get('/api/me')
def api_me():
    if 'user_id' not in session:
        return jsonify({'ok': True, 'user': None})
    return jsonify({'ok': True, 'user': {'id': session['user_id'], 'username': session['username']}})

# ------------------ API: posts & comments ------------------

@app.get('/api/posts')
def api_posts():
    rows = query_all('SELECT id, slug, title, created_at FROM posts ORDER BY created_at DESC')
    return jsonify({'ok': True, 'posts': [dict(r) for r in rows]})

@app.post('/api/posts')
def api_create_post():
    data = request.get_json(silent=True) or {}
    slug = (data.get('slug') or '').strip()
    title = (data.get('title') or '').strip()
    if not slug or not title:
        return jsonify({'ok': False, 'error': 'missing_fields'}), 400
    try:
        db = get_db()
        db.execute('INSERT INTO posts (slug, title) VALUES (?, ?)', (slug, title))
        db.commit()
        return jsonify({'ok': True, 'post': {'slug': slug, 'title': title}}), 201
    except sqlite3.IntegrityError:
        return jsonify({'ok': False, 'error': 'slug_exists'}), 409

@app.get('/api/comments')
def api_list_comments():
    post_slug = request.args.get('post_slug')
    if not post_slug:
        return jsonify({'ok': False, 'error': 'post_slug_required'}), 400
    post = query_one('SELECT id FROM posts WHERE slug = ?', (post_slug,))
    if not post:
        return jsonify({'ok': True, 'comments': []})
    rows = query_all(
        'SELECT c.id, c.content, c.created_at, u.username, u.id AS user_id '\
        'FROM comments c JOIN users u ON c.user_id = u.id '\
        'WHERE c.post_id = ? ORDER BY c.created_at ASC',
        (post['id'],)
    )
    return jsonify({'ok': True, 'comments': [dict(r) for r in rows]})

@app.post('/api/comments')
def api_add_comment():
    if 'user_id' not in session:
        return jsonify({'ok': False, 'error': 'auth_required'}), 401
    data = request.get_json(silent=True) or {}
    post_slug = (data.get('post_slug') or '').strip()
    content = (data.get('content') or '').strip()
    if not post_slug or not content:
        return jsonify({'ok': False, 'error': 'missing_fields'}), 400
    post = query_one('SELECT id FROM posts WHERE slug = ?', (post_slug,))
    if not post:
        return jsonify({'ok': False, 'error': 'post_not_found'}), 404
    db = get_db()
    db.execute('INSERT INTO comments (user_id, post_id, content) VALUES (?, ?, ?)', (session['user_id'], post['id'], content))
    db.commit()
    return jsonify({'ok': True, 'message': 'comment_added'})

# ------------------ Utilities ------------------

@app.route('/init-db')
def init_db_route():
    # For local development convenience only
    if not os.path.exists(DB_PATH):
        os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    init_db()
    return 'Database initialized', 200

# ------------------ Entry ------------------

if __name__ == '__main__':
    # Auto-create DB on first run
    if not os.path.exists(DB_PATH):
        print('Initializing database...')
        init_db()
    app.run(host='127.0.0.1', port=5001, debug=True)
