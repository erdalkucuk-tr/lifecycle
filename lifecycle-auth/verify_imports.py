
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

print("Testing imports...")
try:
    from internal.config import get_redis_url
    print("get_redis_url imported")
    from internal.orm import AuditLogTable
    print("AuditLogTable imported")
    from services.audit_service import audit_service
    print("audit_service imported")
    from routers import auth
    print("routers.auth imported")
    print("SUCCESS")
except Exception as e:
    print(f"FAILED: {e}")
