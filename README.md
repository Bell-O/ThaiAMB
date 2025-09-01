# ThaiAMB - Hotel Hideaway Thailand

เว็บไซต์ชุมชนสำหรับทีมทูตไทยของ Hotel Hideaway ที่สร้างด้วย Flask และใช้ธีมสีฟ้าสวยงาม

## ฟีเจอร์หลัก

### หน้าสาธารณะ
- **หน้าแรก (Home)**: Hero section, ไฮไลต์, ประกาศล่าสุด
- **เกี่ยวกับเรา (About)**: ข้อมูลทีมทูตไทย, ค่านิยม, สิ่งที่เราทำ
- **ทีมของเรา (Our Team)**: รายชื่อทีมทูตไทยและผู้ช่วยชุมชน
- **ข่าว & กิจกรรม (News & Events)**: ข่าวสาร, กิจกรรมที่จะจัด, สรุปกิจกรรมที่ผ่านมา
- **ติดต่อ (Contact)**: แบบฟอร์มติดต่อ, Discord, อีเมล

### ระบบ Admin
- **Dashboard**: ภาพรวมสถิติและกิจกรรมล่าสุด
- **Posts Management**: จัดการข่าวสารและประกาศ
- **Events Management**: จัดการกิจกรรมและอีเวนต์
- **Ambassadors Management**: จัดการทีมทูตไทย
- **Messages Management**: จัดการข้อความติดต่อ

## การติดตั้ง

### 1. Clone Repository
```bash
git clone <repository-url>
cd ThaiAMB
```

### 2. สร้าง Virtual Environment
```bash
python3 -m venv venv
source venv/bin/activate  # Linux/Mac
# หรือ
venv\Scripts\activate     # Windows
```

**หมายเหตุ**: ใช้ Python 3.8+ สำหรับความเข้ากันได้ที่ดีที่สุด

### 3. ติดตั้ง Dependencies
```bash
pip install -r requirements.txt
```

### 4. รันแอปพลิเคชัน
```bash
python app.py
```

เว็บไซต์จะเปิดที่ `http://localhost:5000`

## การใช้งาน

### เข้าสู่ระบบ Admin
1. ไปที่ `/admin/login`
2. ใช้ข้อมูลเข้าสู่ระบบเริ่มต้น:
   - **Username**: admin
   - **Password**: admin123
3. จัดการคอนเทนต์ผ่าน Admin Panel

**คำแนะนำ**: เปลี่ยนรหัสผ่านหลังจากเข้าสู่ระบบครั้งแรก

### การจัดการคอนเทนต์
- **Posts**: สร้าง/แก้ไข/ลบข่าวสารและประกาศ
- **Events**: จัดการกิจกรรมและอีเวนต์
- **Ambassadors**: จัดการข้อมูลทีมทูตไทย
- **Messages**: ดูและตอบกลับข้อความติดต่อ

## โครงสร้างไฟล์

```
ThaiAMB/
├── app.py                 # แอปพลิเคชันหลัก
├── requirements.txt       # Dependencies
├── README.md             # เอกสารนี้
├── static/
│   └── css/
│       └── main.css      # CSS หลัก
├── templates/
│   ├── base.html         # Template หลัก
│   ├── index.html        # หน้าแรก
│   ├── about.html        # เกี่ยวกับเรา
│   ├── team.html         # ทีมของเรา
│   ├── news.html         # ข่าว & กิจกรรม
│   ├── contact.html      # ติดต่อ
│   └── admin/            # Admin templates
│       ├── login.html
│       ├── dashboard.html
│       ├── posts.html
│       ├── events.html
│       ├── ambassadors.html
│       └── messages.html
└── thaiamb.db           # ฐานข้อมูล SQLite
```

## ฐานข้อมูล

แอปพลิเคชันใช้ SQLite และมีโมเดลหลักดังนี้:

- **Post**: ข่าวสารและประกาศ (news, activity, article)
- **Event**: กิจกรรมและอีเวนต์ (fashion_show, contest, community)
- **Ambassador**: ข้อมูลทีมทูตไทย (IGN, server, specialties)
- **ContactMessage**: ข้อความติดต่อจากผู้ใช้
- **Admin**: ข้อมูลผู้ดูแลระบบ

### การเริ่มต้นฐานข้อมูล
ฐานข้อมูลจะถูกสร้างอัตโนมัติเมื่อรันแอปครั้งแรก พร้อมข้อมูลตัวอย่างสำหรับการทดสอบ

## การปรับแต่ง

### เปลี่ยนสีธีม
แก้ไข CSS variables ใน `static/css/main.css`:
```css
:root {
    --primary-color: #6366f1;
    --secondary-color: #ec4899;
    --accent-color: #f59e0b;
}
```

### เพิ่มหน้าใหม่
1. เพิ่ม route ใน `app.py`
2. สร้าง template ใน `templates/`
3. อัปเดต navigation ใน `base.html`

## การ Deploy

### Heroku
1. สร้างไฟล์ `Procfile`:
```
web: gunicorn app:app
```

2. Deploy:
```bash
git add .
git commit -m "Initial commit"
git push heroku main
```

### VPS/Server
1. ติดตั้ง dependencies
2. ตั้งค่า web server (Nginx + Gunicorn)
3. ตั้งค่า SSL certificate
4. รันแอปพลิเคชัน

## หมายเหตุ

- เว็บไซต์นี้เป็นแฟนไซต์ที่ดูแลโดยชุมชนไทย
- ไม่ใช่เว็บไซต์อย่างเป็นทางการของ Hotel Hideaway
- ชื่อ/โลโก้/สื่อจากเกมเป็นทรัพย์สินของผู้พัฒนา

## License

MIT License - ดูไฟล์ LICENSE สำหรับรายละเอียด

## ติดต่อ

- Discord: [ลิงก์ Discord ชุมชนไทย]
- Email: contact@thaiamb.com
- Website: [URL เว็บไซต์]