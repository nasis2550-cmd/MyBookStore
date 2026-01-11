#!/usr/bin/env python3
"""
สคริปต์สร้างฐานข้อมูล SQLite เบื้องต้น
รันครั้งแรกก่อน `app.py` เพื่อสร้างตารางและเพิ่มผู้ใช้ตัวอย่าง (admin, user)
"""
import sqlite3
from werkzeug.security import generate_password_hash
import os

HERE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(HERE, 'app.db')

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    # สร้างตาราง users, shops, comments ตามที่โจทย์กำหนด
    cur.executescript('''
    PRAGMA foreign_keys = ON;
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL UNIQUE,
        password TEXT NOT NULL,
        role TEXT NOT NULL -- 'user' หรือ 'admin'
    );

    CREATE TABLE IF NOT EXISTS shops (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        description TEXT,
        owner_id INTEGER,
        status TEXT NOT NULL DEFAULT 'pending', -- 'pending','approved','rejected'
        rejection_reason TEXT,
        approved_at TEXT,
        created_at TEXT DEFAULT (datetime('now')),
        FOREIGN KEY(owner_id) REFERENCES users(id) ON DELETE SET NULL
    );

    CREATE TABLE IF NOT EXISTS comments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        shop_id INTEGER NOT NULL,
        user_id INTEGER NOT NULL,
        comment TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'pending', -- 'pending','approved','rejected'
        created_at TEXT DEFAULT (datetime('now')),
        FOREIGN KEY(shop_id) REFERENCES shops(id) ON DELETE CASCADE,
        FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
    );
    ''')

    # เพิ่มผู้ใช้ตัวอย่าง (admin และ user ปกติ)
    try:
        admin_pw = generate_password_hash('adminpass')
        user_pw = generate_password_hash('userpass')
        cur.execute("INSERT OR IGNORE INTO users (username, password, role) VALUES (?,?,?)", ('admin', admin_pw, 'admin'))
        cur.execute("INSERT OR IGNORE INTO users (username, password, role) VALUES (?,?,?)", ('user1', user_pw, 'user'))
        conn.commit()
        print('Database initialized and sample users created.')
        print('Admin: username=admin password=adminpass')
        print('User:  username=user1 password=userpass')
    finally:
        conn.close()

if __name__ == '__main__':
    init_db()
