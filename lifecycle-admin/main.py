from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from dotenv import load_dotenv
import os
import sys

load_dotenv()

"""
LIFECYCLE ADMIN - Admin Panel Service
Port: 8012
Handles: Admin dashboard, User management, System settings, Audit logs
"""
sys.path.insert(0, os.path.dirname(__file__))
from internal.config import ALLOWED_ORIGINS
from internal.utils.logging_config import setup_logging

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

from routers import parameters
app.include_router(parameters.router, prefix="/api/v1/admin")

@app.get("/")
async def root():
    return {"service": "lifecycle-admin", "version": "1.0.0", "status": "running"}

@app.get("/health")
async def health():
    return {"status": "healthy", "service": "admin"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8012)
