# Lifecycle Shared Monorepo

Enterprise-grade shared library for Lifecycle Sovereign OS microservices.

## Installation

### Development (Editable Mode)
```bash
pip install -e ./shared
```

### Production
```bash
pip install ./shared
```

### With Optional Dependencies
```bash
pip install -e "./shared[full]"  # All dependencies
pip install -e "./shared[dev]"   # Development tools
```

## Modules

| Module | Description |
|--------|-------------|
| `shared.config` | Central configuration, environment management |
| `shared.redis` | Redis connection pooling, pub/sub |
| `shared.database` | Database utilities, optimization |
| `shared.security` | Zero-trust, OWASP compliance, encryption |
| `shared.middleware` | FastAPI middleware (security, audit, validation) |
| `shared.observability` | Metrics, tracing (Prometheus, Jaeger) |
| `shared.alerting` | Enterprise alerting system |
| `shared.compliance` | GDPR, SOC2, governance |
| `shared.chaos` | Chaos engineering |
| `shared.ai` | Adaptive intelligence engine |
| `shared.utils` | Logging, circuit breaker, error handling |

## Usage

```python
# Import central configuration
from shared.config import (
    ENVIRONMENT, DATABASE_CONFIG, REDIS_CONFIG,
    get_database_url, get_redis_url, SERVICE_REGISTRY
)

# Import Redis client
from shared.redis import get_redis_client, close_redis

# Import logging
from shared.utils.logging_config import setup_logging

# Import middleware
from shared.middleware.security import (
    SecurityHeadersMiddleware, 
    RequestValidationMiddleware,
    AuditMiddleware
)

# Import security
from shared.security.zero_trust import ZeroTrustMiddleware

# Import observability
from shared.observability.metrics import MetricsMiddleware
from shared.observability.tracing import tracer, traced
```

## Environment Variables

The shared package reads configuration from environment variables. See `.env.example` for full list.

### Required Variables
- `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`
- `REDIS_HOST`, `REDIS_PORT`
- `JWT_SECRET_KEY`
- `ENCRYPTION_KEY`

### Optional Variables
- `ENVIRONMENT` (default: production)
- `LOG_LEVEL` (default: INFO)
- `DEBUG` (default: false)

## Docker Integration

Mount shared as read-only volume:
```yaml
volumes:
  - ./shared:/app/shared:ro
```

Or install as package in Dockerfile:
```dockerfile
COPY shared /app/shared
RUN pip install /app/shared
```

## Version
5.3.0
