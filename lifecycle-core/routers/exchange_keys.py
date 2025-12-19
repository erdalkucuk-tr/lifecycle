from fastapi import APIRouter

router = APIRouter(prefix="/api/v1/exchange-keys", tags=["Exchange Keys"])

# ALL ENDPOINTS MIGRATED TO WEBSOCKET
# See realtime.py for ADMIN_GET_EXCHANGE_KEYS, ADMIN_ADD_EXCHANGE_KEY, etc.
