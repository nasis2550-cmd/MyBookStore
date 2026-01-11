#!/usr/bin/env python3
"""
แอปตัวอย่างด้วย Flask + SQLite

ฟีเจอร์ที่รวมไว้:
 - ระบบลงชื่อเข้าใช้ (session) แบบง่าย โดยใช้ werkzeug password hashing
 - ผู้ใช้ 2 แบบ: 'user' และ 'admin'
 - ผู้ใช้ทั่วไปสามารถเพิ่มร้าน (สถานะ 'pending')
 - คอมเมนต์มีสถานะ 'pending' จนกว่า admin จะอนุมัติ
 - หน้า admin สำหรับอนุมัติร้านและคอมเมนต์

วิธีใช้งานสั้น ๆ:
 1. สร้าง virtualenv และติดตั้ง Flask: pip install flask werkzeug
 2. รัน `python init_db.py` เพื่อสร้างฐานข้อมูลตัวอย่าง
 3. รัน `python app.py` แล้วเปิด http://localhost:5000
"""
import os
import sqlite3
from flask import Flask, g, render_template, request, redirect, url_for, session, abort
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps

HERE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(HERE, 'app.db')

app = Flask(__name__)
app.secret_key = os.environ.get('FLASK_SECRET', 'dev-secret-change-me')

def get_db():
    """เชื่อมต่อฐานข้อมูลและเก็บ object ใน g เพื่อใช้ซ้ำ"""
    if 'db' not in g:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        g.db = conn
    return g.db

@app.teardown_appcontext
def close_db(e=None):
    db = g.pop('db', None)
    if db is not None:
        db.close()

# ----------------- Helpers: decorators -----------------
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login', next=request.path))
        return f(*args, **kwargs)
    return decorated

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if session.get('role') != 'admin':
            abort(403)
        return f(*args, **kwargs)
    return decorated


@app.before_first_request
def ensure_schema_columns():
    """Ensure shops table has rejection_reason and approved_at columns (safe to run multiple times)."""
    db = get_db()
    cur = db.execute("PRAGMA table_info(shops)")
    cols = {r['name'] for r in cur.fetchall()}
    try:
        if 'rejection_reason' not in cols:
            db.execute("ALTER TABLE shops ADD COLUMN rejection_reason TEXT")
        if 'approved_at' not in cols:
            db.execute("ALTER TABLE shops ADD COLUMN approved_at TEXT")
        db.commit()
    except Exception:
        # migrations are best-effort in this simple example
        pass

# ----------------- Authentication routes -----------------
@app.route('/login', methods=['GET', 'POST'])
def login():
    """หน้าเข้าสู่ระบบ (login)
    POST: ตรวจสอบ username/password แล้วเซ็ต session['user_id'] และ session['role']
    """
    if request.method == 'POST':
        username = request.form.get('username','').strip()
        password = request.form.get('password','')
        db = get_db()
        cur = db.execute('SELECT id, username, password, role FROM users WHERE username=?', (username,))
        user = cur.fetchone()
        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['role'] = user['role']
            next_url = request.args.get('next') or url_for('index')
            return redirect(next_url)
        else:
            return render_template('login.html', error='ชื่อผู้ใช้หรือรหัสผ่านไม่ถูกต้อง')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

# ----------------- Public routes (user) -----------------
@app.route('/')
def index():
    """แสดงรายชื่อร้านที่ได้รับการอนุมัติแล้วเท่านั้น"""
    db = get_db()
    cur = db.execute("SELECT s.id,s.name,s.description,u.username as owner FROM shops s LEFT JOIN users u ON s.owner_id=u.id WHERE s.status='approved' ORDER BY s.created_at DESC")
    shops = cur.fetchall()
    return render_template('index.html', shops=shops)

@app.route('/shop/<int:shop_id>', methods=['GET','POST'])
def shop_detail(shop_id):
    """แสดงรายละเอียดร้านและฟอร์มคอมเมนต์
    POST: บันทึกคอมเมนต์ใหม่ในสถานะ 'pending' (ต้อง login)
    """
    db = get_db()
    cur = db.execute('SELECT id,name,description,status FROM shops WHERE id=?', (shop_id,))
    shop = cur.fetchone()
    if not shop:
        abort(404)
    # เฉพาะร้านที่อนุมัติแล้วเท่านั้นให้คนทั่วไปเห็น
    if shop['status'] != 'approved' and session.get('role') != 'admin':
        abort(403)

    if request.method == 'POST':
        if 'user_id' not in session:
            return redirect(url_for('login', next=request.path))
        comment_text = request.form.get('comment','').strip()
        if comment_text:
            db.execute('INSERT INTO comments (shop_id,user_id,comment,status) VALUES (?,?,?,?)', (shop_id, session['user_id'], comment_text, 'pending'))
            db.commit()
            return render_template('shop_detail.html', shop=shop, message='คอมเมนต์ถูกส่งเข้ารอการอนุมัติ')

    # ดึงเฉพาะคอมเมนต์ที่อนุมัติแล้ว
    cur = db.execute('SELECT c.id,c.comment,c.created_at,u.username FROM comments c JOIN users u ON c.user_id=u.id WHERE c.shop_id=? AND c.status=? ORDER BY c.created_at DESC', (shop_id, 'approved'))
    comments = cur.fetchall()
    return render_template('shop_detail.html', shop=shop, comments=comments)

@app.route('/add_shop', methods=['GET','POST'])
@login_required
def add_shop():
    """หน้าให้ user เพิ่มร้านใหม่: สถานะเริ่มต้นเป็น 'pending'"""
    if request.method == 'POST':
        name = request.form.get('name','').strip()
        description = request.form.get('description','').strip()
        if not name:
            return render_template('add_shop.html', error='กรุณากรอกชื่อร้าน')
        db = get_db()
        db.execute('INSERT INTO shops (name,description,owner_id,status) VALUES (?,?,?,?)', (name, description, session['user_id'], 'pending'))
        db.commit()
        return render_template('add_shop.html', message='เพิ่มร้านเรียบร้อย รอการอนุมัติจากผู้ดูแล')
    return render_template('add_shop.html')

# ----------------- Admin routes -----------------
@app.route('/admin')
@admin_required
def admin():
    """หน้าจอผู้ดูแลสำหรับอนุมัติร้านและคอมเมนต์"""
    db = get_db()
    pending_shops = db.execute("SELECT s.id,s.name,s.description,u.username as owner,s.created_at FROM shops s LEFT JOIN users u ON s.owner_id=u.id WHERE s.status='pending' ORDER BY s.created_at DESC").fetchall()
    pending_comments = db.execute("SELECT c.id,c.comment,c.created_at,u.username as user,s.name as shop_name FROM comments c JOIN users u ON c.user_id=u.id JOIN shops s ON c.shop_id=s.id WHERE c.status='pending' ORDER BY c.created_at DESC").fetchall()
    return render_template('admin.html', shops=pending_shops, comments=pending_comments)

@app.route('/admin/approve_shop/<int:shop_id>', methods=['POST'])
@admin_required
def approve_shop(shop_id):
    db = get_db()
    # set approved status and record approval time
    db.execute("UPDATE shops SET status='approved', approved_at=datetime('now'), rejection_reason=NULL WHERE id=?", (shop_id,))
    db.commit()
    return redirect(url_for('admin'))

@app.route('/admin/reject_shop/<int:shop_id>', methods=['POST'])
@admin_required
def reject_shop(shop_id):
    reason = request.form.get('reason','').strip()
    db = get_db()
    db.execute("UPDATE shops SET status='rejected', rejection_reason=? WHERE id=?", (reason or None, shop_id))
    db.commit()
    return redirect(url_for('admin'))

@app.route('/admin/approve_comment/<int:comment_id>', methods=['POST'])
@admin_required
def approve_comment(comment_id):
    db = get_db()
    db.execute("UPDATE comments SET status='approved' WHERE id=?", (comment_id,))
    db.commit()
    return redirect(url_for('admin'))

@app.route('/admin/reject_comment/<int:comment_id>', methods=['POST'])
@admin_required
def reject_comment(comment_id):
    db = get_db()
    db.execute("UPDATE comments SET status='rejected' WHERE id=?", (comment_id,))
    db.commit()
    return redirect(url_for('admin'))

# ----------------- User management (simple register) -----------------
@app.route('/register', methods=['GET','POST'])
def register():
    """ลงทะเบียนผู้ใช้ใหม่ (role= user)
    ตัวอย่างนี้เก็บรหัสผ่านด้วย hashing และไม่เปิดให้ตั้ง role เป็น admin ผ่านหน้าเว็บ
    """
    if request.method == 'POST':
        username = request.form.get('username','').strip()
        password = request.form.get('password','')
        if not username or not password:
            return render_template('login.html', error='กรุณากรอกชื่อผู้ใช้และรหัสผ่าน')
        db = get_db()
        pw_hash = generate_password_hash(password)
        try:
            db.execute('INSERT INTO users (username,password,role) VALUES (?,?,?)', (username, pw_hash, 'user'))
            db.commit()
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            return render_template('login.html', error='ชื่อผู้ใช้นี้มีอยู่แล้ว')
    return render_template('login.html')

if __name__ == '__main__':
    # รันเซิร์ฟเวอร์สำหรับพัฒนา (debug=True สำหรับการพัฒนาเท่านั้น)
    app.run(host='127.0.0.1', port=5000, debug=True)
