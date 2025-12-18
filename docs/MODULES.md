# 🚀 Lifecycle Modular Architecture

## Module Overview

This document describes the **5 modular components** added to Lifecycle. Each module is designed to be:

- ✅ **Standalone** - Works independently
- ✅ **Fault-tolerant** - Graceful degradation if dependencies missing
- ✅ **Pluggable** - Can be enabled/disabled without affecting other modules

---

## 1. 🔐 API Key Encryption (AES-256-GCM)

**Location:** `lifecycle-core/services/crypto.py`

### Features
- AES-256-GCM authenticated encryption
- PBKDF2-SHA256 key derivation (100,000 iterations)
- Secure random salt and nonce per encryption
- Password or key-based initialization

### Usage
```python
from services.crypto import encrypt_api_key, decrypt_api_key

# Encrypt API key for storage
encrypted = encrypt_api_key("my_binance_api_key")

# Decrypt for use
decrypted = decrypt_api_key(encrypted)
```

### Configuration
```bash
# .env
ENCRYPTION_KEY=<base64-encoded-32-byte-key>

# Generate a key:
python -c "import secrets, base64; print(base64.b64encode(secrets.token_bytes(32)).decode())"
```

### API Endpoints
- `GET /api/v1/admin/crypto/status` - Check encryption service status
- `POST /api/v1/admin/crypto/encrypt-test` - Test encryption/decryption
- `POST /api/v1/admin/crypto/generate-key` - Generate new encryption key

---

## 2. 📊 Indicator Widget Integration

**Location:** `lifecycle-core/services/widget_service.py`

### Features
- 14 widget types (price chart, indicators, portfolio, etc.)
- Drag-and-drop layout system
- Per-user dashboard persistence
- Turkish localization

### Widget Types
| Type | Name | Description |
|------|------|-------------|
| `price_chart` | Fiyat Grafiği | Candlestick/line chart |
| `indicator_panel` | Gösterge Paneli | RSI, MACD, BB, etc. |
| `portfolio_summary` | Portföy Özeti | Asset allocation |
| `signal_feed` | Sinyal Akışı | Live AI signals |
| `trailing_stops` | Trailing Stop | Active positions |
| `risk_metrics` | Risk Metrikleri | Daily loss, exposure |
| `heatmap` | Isı Haritası | Market performance |

### API Endpoints
- `GET /api/v1/admin/widgets/types` - Available widget types
- `GET /api/v1/admin/widgets/layout` - User's dashboard layout
- `POST /api/v1/admin/widgets/add` - Add widget to dashboard
- `PATCH /api/v1/admin/widgets/{id}/position` - Update widget position
- `DELETE /api/v1/admin/widgets/{id}` - Remove widget

---

## 3. 🔄 Multi-Symbol WebSocket (Rust)

**Location:** `lifecycle-engine/src/multi_stream.rs`

### Features
- Dynamic symbol subscription at runtime
- Multiple concurrent WebSocket connections
- Automatic reconnection with exponential backoff
- Health monitoring and stale connection detection
- Up to 200 streams per connection (Binance limit: 1024)

### Stream Types
- `trade` - Real-time trades
- `kline` - Candlestick data
- `ticker` - 24h ticker
- `depth` - Order book updates
- `bookTicker` - Best bid/ask

### Usage
```rust
use multi_stream::{MultiSymbolStreamManager, SubscriptionRequest, StreamType};

let (manager, mut tick_rx) = MultiSymbolStreamManager::new(redis_url, 10000);

// Subscribe to symbols
manager.subscribe(SubscriptionRequest {
    symbol: "BTCUSDT".to_string(),
    stream_type: StreamType::Trade,
    interval: None,
}).await?;

// Receive ticks
while let Some(tick) = tick_rx.recv().await {
    println!("{}: ${}", tick.symbol, tick.price);
}
```

### Configuration
```bash
# .env
TRADING_SYMBOLS=BTCUSDT,ETHUSDT,SOLUSDT,BNBUSDT
```

---

## 4. 💳 SaaS Billing System

**Location:** `lifecycle-core/services/billing.py`, `lifecycle-core/routers/billing.py`

### Subscription Tiers

| Tier | Price/Month | Symbols | Trades/Day | Features |
|------|-------------|---------|------------|----------|
| Free | $0 | 3 | 10 | Basic indicators |
| Starter | $29 | 10 | 50 | Trailing stops, Telegram |
| Pro | $99 | 50 | 500 | Custom indicators, 1yr data |
| Enterprise | $499+ | ∞ | ∞ | Dedicated support, SLA |

### Features
- Stripe integration (optional)
- Usage tracking and limit enforcement
- Invoice generation
- Multiple payment methods

### API Endpoints
- `GET /api/v1/billing/tiers` - All tier info
- `GET /api/v1/billing/subscription` - Current subscription
- `POST /api/v1/billing/subscription` - Create subscription
- `POST /api/v1/billing/subscription/upgrade` - Upgrade tier
- `GET /api/v1/billing/usage` - Usage vs limits
- `GET /api/v1/billing/invoices` - Invoice history

### Configuration
```bash
# .env
STRIPE_SECRET_KEY=sk_live_xxx
STRIPE_WEBHOOK_SECRET=whsec_xxx
```

---

## 5. ☁️ GCP Deployment

**Location:** `deploy/kubernetes/`, `deploy/cloudrun/`

### Kubernetes (GKE) Files
| File | Description |
|------|-------------|
| `namespace.yaml` | Namespace + Resource quotes |
| `configmap.yaml` | Non-sensitive configuration |
| `secrets.yaml` | Secret template (use GCP Secret Manager!) |
| `core-deployment.yaml` | Python API with HPA |
| `engine-deployment.yaml` | Rust engine |
| `redis.yaml` | Redis for pub/sub |
| `postgres.yaml` | TimescaleDB (dev only) |
| `ingress.yaml` | GCE Ingress with SSL |

### Cloud Run Files
| File | Description |
|------|-------------|
| `core-service.yaml` | Knative service spec |

### Deployment
```bash
# Deploy to GKE
./deploy/deploy.sh gke

# Deploy to Cloud Run
./deploy/deploy.sh run

# Build images only
./deploy/deploy.sh build
```

### Architecture
```
                    ┌─────────────┐
                    │   Ingress   │
                    │  (Cloud LB) │
                    └──────┬──────┘
                           │
          ┌────────────────┼────────────────┐
          │                │                │
          ▼                ▼                ▼
    ┌──────────┐    ┌──────────┐    ┌──────────┐
    │   Core   │    │  Engine  │    │   Web    │
    │ (Python) │    │  (Rust)  │    │ (Next.js)│
    └────┬─────┘    └────┬─────┘    └──────────┘
         │               │
         └───────┬───────┘
                 │
         ┌───────┴───────┐
         │               │
         ▼               ▼
    ┌─────────┐    ┌───────────┐
    │  Redis  │    │  Postgres │
    │ (Pub/Sub)│   │(TimescaleDB)
    └─────────┘    └───────────┘
```

---

## Module Dependencies

Each module handles its dependencies gracefully:

```python
# Example: Billing service checks for Stripe
try:
    import stripe
    _STRIPE_AVAILABLE = True
except ImportError:
    _STRIPE_AVAILABLE = False
    # Continue with limited functionality
```

---

## Health Checks

All modules expose status endpoints:

```bash
# Crypto service
curl http://localhost:8000/api/v1/admin/crypto/status

# Widget service
curl http://localhost:8000/api/v1/admin/widgets/status

# Billing service
curl http://localhost:8000/api/v1/billing/status

# Overall system
curl http://localhost:8000/health
```

---

## Quick Start

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt  # Python
   cargo build --release            # Rust
   ```

2. **Configure environment:**
   ```bash
   cp .env.example .env
   # Edit .env with your values
   ```

3. **Generate encryption key:**
   ```bash
   python -c "import secrets, base64; print(base64.b64encode(secrets.token_bytes(32)).decode())"
   ```

4. **Start services:**
   ```bash
   docker-compose up
   ```

5. **Verify modules:**
   ```bash
   curl http://localhost:8000/api/v1/admin/status
   ```
