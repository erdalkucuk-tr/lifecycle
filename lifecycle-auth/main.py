from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from dotenv import load_dotenv
import os
import sys

load_dotenv()

"""
🔐 LIFECYCLE AUTH - Authentication & Identity Service
Port: 8010
Handles: Login, Register, KYC, 2FA, Session Management
"""

# Local Internal Imports
# Trigger redeploy
sys.path.insert(0, os.path.dirname(__file__))
from internal.config import ALLOWED_ORIGINS, SERVICE_REGISTRY
from internal.utils.logging_config import setup_logging

SERVICE_NAME = "lifecycle-auth"
PORT = SERVICE_REGISTRY["auth"]["port"] # 8010

# Setup logging
logger = setup_logging(SERVICE_NAME)

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(f"🔐 {SERVICE_NAME} Service Starting... (Port: {PORT})")
    yield
    logger.info(f"🛑 {SERVICE_NAME} Service Stopping...")

app = FastAPI(title="Lifecycle Auth Service", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include Routers
from routers import auth, kyc, twofa, sessions

app.include_router(auth.router, prefix="/api/v1/auth")
app.include_router(kyc.router, prefix="/api/v1/kyc")
app.include_router(twofa.router, prefix="/api/v1/auth/2fa")
app.include_router(sessions.router, prefix="/api/v1/sessions")

@app.get("/")
async def root():
    return {"service": SERVICE_NAME, "version": "1.0.0", "status": "running"}

@app.get("/health")
async def health():
    return {"status": "healthy", "service": SERVICE_NAME}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=PORT)