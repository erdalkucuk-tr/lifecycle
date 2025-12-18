# 🚀 VPS Deployment Kılavuzu - Lifecycle.TR

Bu kılavuz, Lifecycle Trading System'i bir VPS sunucusuna deploy etmek için gerekli adımları içerir.

## 📋 Gereksinimler

### Minimum VPS Özellikleri
- **CPU:** 2 vCPU
- **RAM:** 4 GB
- **Disk:** 20 GB SSD
- **OS:** Ubuntu 22.04 LTS
- **Network:** 100 Mbps

### Önerilen VPS Sağlayıcıları
- Hetzner (CX21 - €4.15/ay)
- DigitalOcean (Basic $12/ay)
- Vultr (Cloud Compute $12/ay)
- AWS Lightsail ($12/ay)

---

## 🔧 Kurulum Adımları

### 1. Sunucuya Bağlanın

```bash
ssh root@YOUR_VPS_IP
```

### 2. Sistem Güncellemesi

```bash
apt update && apt upgrade -y
apt install -y git curl wget
```

### 3. Docker Kurulumu

```bash
# Docker Engine
curl -fsSL https://get.docker.com -o get-docker.sh
sh get-docker.sh

# Docker Compose Plugin
apt install -y docker-compose-plugin

# Çalıştığını doğrula
docker --version
docker compose version
```

### 4. Proje Klonlama

```bash
cd /opt
git clone https://github.com/your-username/lifecycle.git
cd lifecycle
```

### 5. Environment Dosyası Oluşturma

```bash
cp .env.example .env
nano .env
```

Aşağıdaki değerleri doldurun:
```env
# ZORUNLU - Binance API
BINANCE_API_KEY=your_actual_api_key
BINANCE_SECRET_KEY=your_actual_secret_key

# ZORUNLU - Production Ayarı
MOCK_MODE=false  # ⚠️ Gerçek trade'ler için false yapın

# Database
POSTGRES_PASSWORD=super_secure_password_here

# OPSIYONEL - Telegram
TELEGRAM_BOT_TOKEN=your_bot_token
TELEGRAM_CHAT_ID=your_chat_id

# OPSIYONEL - Google AI
GOOGLE_AI_SECRET=your_google_ai_key
```

### 6. Servisleri Başlatma

```bash
# Tüm servisleri başlat
docker compose up -d

# Logları kontrol et
docker compose logs -f

# Tüm container'ların çalıştığını doğrula
docker compose ps
```

---

## 🔒 Güvenlik Ayarları

### Firewall (UFW)

```bash
# UFW'yi aktifleştir
ufw enable

# SSH izni
ufw allow 22/tcp

# Web Dashboard (opsiyonel - reverse proxy önerilir)
ufw allow 3000/tcp

# Diğer portları KAPAT
ufw deny 8000/tcp  # API sadece internal
ufw deny 5432/tcp  # Postgres
ufw deny 6379/tcp  # Redis

# Durumu kontrol et
ufw status
```

### SSH Güvenliği

```bash
# Root login'i kapat
nano /etc/ssh/sshd_config
# PermitRootLogin no

# SSH key-only authentication
# PasswordAuthentication no

systemctl restart sshd
```

### Fail2Ban (SSH Brute-force koruması)

```bash
apt install -y fail2ban
systemctl enable fail2ban
systemctl start fail2ban
```

---

## 🌐 Reverse Proxy (Nginx)

Dashboard'u dışarıya güvenli açmak için:

```bash
apt install -y nginx certbot python3-certbot-nginx
```

Nginx config oluştur:
```bash
nano /etc/nginx/sites-available/lifecycle
```

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://localhost:3000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_cache_bypass $http_upgrade;
    }

    location /api/ {
        proxy_pass http://localhost:8000/api/;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
    }

    location /ws/ {
        proxy_pass http://localhost:8000/ws/;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }
}
```

Aktifleştir ve SSL ekle:
```bash
ln -s /etc/nginx/sites-available/lifecycle /etc/nginx/sites-enabled/
nginx -t
systemctl reload nginx

# SSL sertifikası (ücretsiz)
certbot --nginx -d your-domain.com
```

---

## 📊 Monitoring

### Log İzleme

```bash
# Tüm loglar
docker compose logs -f

# Belirli servis
docker compose logs -f core
docker compose logs -f engine
```

### Disk / Memory / CPU

```bash
# Anlık durum
htop

# Disk kullanımı
df -h

# Docker container kullanımı
docker stats
```

### Otomatik Yeniden Başlatma

Docker Compose'da `restart: unless-stopped` zaten var, servisler otomatik yeniden başlayacak.

---

## 🔄 Güncelleme

```bash
cd /opt/lifecycle

# Son değişiklikleri çek
git pull origin main

# Servisleri yeniden build et
docker compose up -d --build

# Eski image'ları temizle
docker system prune -f
```

---

## ⚠️ Önemli Uyarılar

1. **MOCK_MODE=false** yapmadan önce:
   - Binance Testnet'te test edin
   - Küçük miktarlarla başlayın
   - Stop-loss/Take-profit ayarlarını kontrol edin

2. **API Key Güvenliği:**
   - Sadece Trade izni verin
   - Withdraw iznini KAPATIK tutun
   - IP whitelist kullanın

3. **Yedekleme:**
   - PostgreSQL verilerini düzenli yedekleyin
   - `.env` dosyasını güvenli bir yerde saklayın

---

## 🆘 Sorun Giderme

### Container Başlamıyor
```bash
docker compose logs core
docker compose down && docker compose up -d
```

### Binance Bağlantı Hatası
- API key doğru mu kontrol edin
- IP whitelist'te sunucu IP'si var mı?
- Binance API status: https://www.binance.com/en/system-status

### Database Hatası
```bash
docker compose down
docker volume rm lifecycle_postgres_data
docker compose up -d
```

---

**Production'a geçmeden önce testnet'te test etmeyi unutmayın!** 🚨
