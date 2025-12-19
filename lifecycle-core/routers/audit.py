from fastapi import APIRouter

router = APIRouter(prefix="/api/v1/audit", tags=["Audit"])

# ALL ENDPOINTS MIGRATED TO WEBSOCKET
# See realtime.py for ADMIN_GET_AUDIT_LOGS and ADMIN_GET_AUDIT_STATS
