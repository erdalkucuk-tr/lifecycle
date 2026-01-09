from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from dotenv import load_dotenv
import os
import sys

load_dotenv()

"""
LIFECYCLE ADMIN - Admin Panel Service
Port: 8014
Handles: Admin dashboard, User management, System settings, Audit logs
"""
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from shared.config import ALLOWED_ORIGINS
from shared.utils.logging_config import setup_logging
logger = setup_logging("lifecycle-admin")
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("🔧 Lifecycle Admin Service Starting...")
    yield
    logger.info("🛑 Lifecycle Admin Service Stopping...")
app = FastAPI(title="Lifecycle Admin Service", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
@app.get("/")
async def root():
    return {"service": "lifecycle-admin", "version": "1.0.0", "status": "running"}
@app.get("/health")
async def health():
    return {"status": "healthy", "service": "admin"}
# TODO: Import routers from lifecycle-core
# from routers import admin_users, admin_settings, audit_logs, system_health
# app.include_router(admin_users.router, prefix="/api/v1/admin/users")
# app.include_router(admin_settings.router, prefix="/api/v1/admin/settings")
# app.include_router(audit_logs.router, prefix="/api/v1/admin/audit")
# app.include_router(system_health.router, prefix="/api/v1/admin/health")
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8014)  # nosec B104