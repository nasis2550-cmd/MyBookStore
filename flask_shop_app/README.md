โปรเจกต์ตัวอย่าง Flask + SQLite

คำอธิบายสั้น ๆ:
- โฟลเดอร์นี้ประกอบด้วยแอปตัวอย่างที่ใช้ Flask ร่วมกับ SQLite เพื่อแสดงระบบยืนยันตัวตน, การเพิ่มร้าน (สถานะ pending), และระบบคอมเมนต์ที่ต้องอนุมัติโดย admin

วิธีใช้งาน (Windows / PowerShell):
1. สร้าง virtualenv และติดตั้ง dependency
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   pip install flask werkzeug

2. สร้างฐานข้อมูลตัวอย่าง
   python init_db.py

3. รันแอป
   python app.py

4. เปิดเบราว์เซอร์ที่ http://localhost:5000

ผู้ใช้ตัวอย่าง:
- admin / adminpass  (role=admin)
- user1 / userpass  (role=user)

หมายเหตุ:
- ตัวอย่างนี้ออกแบบเพื่อการเรียนรู้ ไม่ได้ใส่ระบบความปลอดภัยขั้นสูง (เช่น CSRF protection, rate limiting)
- สามารถปรับปรุงเพิ่มเติมตามความต้องการ
