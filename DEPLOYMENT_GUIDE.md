# 🚀 Lifecycle Scalping AI - Kurulum ve Deployment Rehberi

## 📋 Ön Gereksinimler

### Sistem Gereksinimleri
- **OS:** Linux (Ubuntu 20.04+ önerilir) veya Windows
- **RAM:** Minimum 4GB, Önerilen 8GB+
- **Disk:** 50GB+ SSD
- **CPU:** 2+ cores

### Yazılım Gereksinimleri
- Docker & Docker Compose
- Python 3.11+
- Node.js 18+
- PostgreSQL 15+ (veya Docker ile)
- Redis 7+ (veya Docker ile)

---

## 🔧 Kurulum Adımları

### 1. Repository Clone
```bash
git clone https://github.com/your-org/lifecycle.git
cd lifecycle
```

### 2. Environment Variables
```bash
# .env dosyası oluştur
cp .env.example .env

# .env dosyasını düzenle
nano .env
```

**Kritik Ayarlar:**
- `JWT_SECRET_KEY`: Güçlü bir secret key oluştur
- `SMTP_*`: Email ayarlarını yapılandır
- `DATABASE_URL`: Veritabanı bağlantı string'i
- `FRONTEND_URL`: Frontend URL'i

### 3. Backend Kurulumu

```bash
cd lifecycle-core

# Virtual environment oluştur
python -m venv venv

# Activate
# Linux/Mac:
source venv/bin/activate
# Windows:
venv\Scripts\activate

# Dependencies
pip install -r requirements.txt

# Database migration
alembic upgrade head

# Veritabanı tablolarını oluştur
python -c "from database import init_db; import asyncio; asyncio.run(init_db())"
```

### 4. Frontend Kurulumu

```bash
cd lifecycle-web

# Dependencies
npm install

# Build
npm run build

# Development
npm run dev
```

### 5. Docker ile Kurulum (Önerilen)

```bash
# Tüm servisleri başlat
docker-compose up -d

# Logları izle
docker-compose logs -f

# Servisleri durdur
docker-compose down
```

---

## 📧 Email (SMTP) Konfigürasyonu

### Gmail ile Kurulum

1. **Google Hesabı Ayarları**
   - https://myaccount.google.com/security
   - "2-Step Verification" aktif et
   - "App Passwords" oluştur

2. **.env Ayarları**
```env
SMTP_ENABLED=true
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your_email@gmail.com
SMTP_PASSWORD=your_16_char_app_password
SMTP_FROM_EMAIL=noreply@lifecycle.tr
```

3. **Test Et**
```python
from services.email_service import email_service
email_service.send_welcome_email("test@example.com", "Test User")
```

---

## 🤖 Telegram Bot Kurulumu

### 1. Bot Oluştur
```
1. Telegram'da @BotFather'a mesaj at
2. /newbot komutunu kullan
3. Bot adı ve username belirle
4. Bot token'ı kopyala
```

### 2. Konfigürasyon
```env
TELEGRAM_BOT_TOKEN=123456789:ABCdefGHIjklMNOpqrsTUVwxyz
```

### 3. Chat ID Alma
```python
# Test mesajı gönder
from services.telegram_service import telegram_service
telegram_service.send_message("YOUR_CHAT_ID", "Test mesajı")
```

---

## 🔐 Super Admin Oluşturma

### Manuel Oluşturma
```python
# Python shell
from routers.auth import _users_db, get_password_hash
from datetime import datetime

_users_db["superadmin@lifecycle.tr"] = {
    "id": 1,
    "email": "superadmin@lifecycle.tr",
    "name": "Super Admin",
    "password_hash": get_password_hash("YourSecurePassword123!"),
    "role": "SUPER_ADMIN",
    "is_active": True,
    "is_approved": True,
    "approved_by": None,
    "approved_at": datetime.utcnow(),
    "created_at": datetime.utcnow(),
    "last_login": None,
    "binance_id": None,
    "profile": {}
}
```

### Database ile (Production)
```sql
INSERT INTO users (email, name, password_hash, role, is_active, is_approved, created_at)
VALUES (
    'superadmin@lifecycle.tr',
    'Super Admin',
    '$2b$12$...',  -- bcrypt hash
    'SUPER_ADMIN',
    true,
    true,
    NOW()
);
```

---

## 💾 Backup Kurulumu

### 1. Script İzinleri
```bash
chmod +x scripts/backup_database.sh
chmod +x scripts/restore_database.sh
```

### 2. Cron Job
```bash
# Crontab düzenle
crontab -e

# Günlük backup (her gün 02:00)
0 2 * * * /path/to/lifecycle/scripts/backup_database.sh

# Haftalık full backup (Pazar 03:00)
0 3 * * 0 /path/to/lifecycle/scripts/backup_database.sh
```

### 3. Test Backup
```bash
./scripts/backup_database.sh
```

### 4. Test Restore
```bash
./scripts/restore_database.sh /var/backups/lifecycle/lifecycle_20241216_120000.backup.gz
```

---

## 🌐 Production Deployment

### Nginx Konfigürasyonu

```nginx
# /etc/nginx/sites-available/lifecycle
server {
    listen 80;
    server_name api.lifecycle.tr;

    location / {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}

server {
    listen 80;
    server_name lifecycle.tr www.lifecycle.tr;

    location / {
        proxy_pass http://localhost:3000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

### SSL/HTTPS (Let's Encrypt)
```bash
sudo apt install certbot python3-certbot-nginx
sudo certbot --nginx -d lifecycle.tr -d www.lifecycle.tr -d api.lifecycle.tr
```

### Systemd Service

**Backend Service:**
```ini
# /etc/systemd/system/lifecycle-core.service
[Unit]
Description=Lifecycle Core API
After=network.target postgresql.service redis.service

[Service]
Type=simple
User=lifecycle
WorkingDirectory=/opt/lifecycle/lifecycle-core
Environment="PATH=/opt/lifecycle/lifecycle-core/venv/bin"
ExecStart=/opt/lifecycle/lifecycle-core/venv/bin/uvicorn main:app --host 0.0.0.0 --port 8000
Restart=always

[Install]
WantedBy=multi-user.target
```

**Frontend Service:**
```ini
# /etc/systemd/system/lifecycle-web.service
[Unit]
Description=Lifecycle Web Frontend
After=network.target

[Service]
Type=simple
User=lifecycle
WorkingDirectory=/opt/lifecycle/lifecycle-web
Environment="PATH=/usr/bin:/usr/local/bin"
Environment="NODE_ENV=production"
ExecStart=/usr/bin/npm start
Restart=always

[Install]
WantedBy=multi-user.target
```

**Servisleri Başlat:**
```bash
sudo systemctl daemon-reload
sudo systemctl enable lifecycle-core lifecycle-web
sudo systemctl start lifecycle-core lifecycle-web
sudo systemctl status lifecycle-core lifecycle-web
```

---

## 🔍 Monitoring & Logging

### Log Dosyaları
```bash
# Backend logs
tail -f /var/log/lifecycle/core.log

# Frontend logs
tail -f /var/log/lifecycle/web.log

# Nginx logs
tail -f /var/log/nginx/access.log
tail -f /var/log/nginx/error.log
```

### Health Checks
```bash
# Backend health
curl http://localhost:8000/health

# Database health
curl http://localhost:8000/health/db

# Redis health
curl http://localhost:8000/health/redis
```

---

## 🐛 Troubleshooting

### Backend Başlamıyor
```bash
# Logları kontrol et
docker-compose logs lifecycle-core

# Port kullanımda mı?
sudo lsof -i :8000

# Database bağlantısı
psql -h localhost -U admin -d lifecycle
```

### Frontend Başlamıyor
```bash
# Dependencies eksik mi?
npm install

# Port kullanımda mı?
sudo lsof -i :3000

# Build hatası
rm -rf .next node_modules
npm install
npm run build
```

### Email Gönderilmiyor
```bash
# SMTP ayarlarını test et
python -c "from services.email_service import email_service; print(email_service.send_welcome_email('test@example.com', 'Test'))"

# Firewall kontrolü
sudo ufw status
sudo ufw allow 587/tcp
```

---

## 📊 Performance Tuning

### PostgreSQL
```sql
-- postgresql.conf
shared_buffers = 256MB
effective_cache_size = 1GB
maintenance_work_mem = 64MB
checkpoint_completion_target = 0.9
wal_buffers = 16MB
default_statistics_target = 100
random_page_cost = 1.1
effective_io_concurrency = 200
work_mem = 4MB
min_wal_size = 1GB
max_wal_size = 4GB
```

### Redis
```conf
# redis.conf
maxmemory 512mb
maxmemory-policy allkeys-lru
```

---

## ✅ Deployment Checklist

- [ ] `.env` dosyası yapılandırıldı
- [ ] JWT secret key değiştirildi
- [ ] SMTP ayarları yapıldı
- [ ] Super Admin oluşturuldu
- [ ] Database migration yapıldı
- [ ] Backup cron job kuruldu
- [ ] SSL sertifikası kuruldu
- [ ] Firewall kuralları ayarlandı
- [ ] Monitoring kuruldu
- [ ] Log rotation yapılandırıldı
- [ ] Health check'ler test edildi

---

## 🎉 Başarılı Deployment!

Sistem artık production'da çalışıyor:
- **Frontend:** https://lifecycle.tr
- **API:** https://api.lifecycle.tr
- **Docs:** https://api.lifecycle.tr/docs
- **Admin:** https://lifecycle.tr/admin

**İlk Adımlar:**
1. Super Admin ile giriş yap
2. Sistem ayarlarını kontrol et
3. İlk kullanıcı başvurusunu onayla
4. Bot'ları başlat
5. Monitoring'i izle

🚀 **Başarılar!**
