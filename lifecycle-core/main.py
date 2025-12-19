from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import asyncio
import os
import logging
import sys

# Minimal setup for debugging
from constants import LOG_LEVEL, LOG_FORMAT, REDIS_URL

logging.basicConfig(level="DEBUG")
logger = logging.getLogger("lifecycle-core")

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("🚀 Lifecycle Core (MINIMAL DEBUG MODE) Starting...")
    logger.info(f"   -> Environment: {os.getenv('ENVIRONMENT', 'development')}")
    
    # SKIP ALL EXTERNAL CONNECTIONS
    # logger.info("Skipping DB, Redis, Scheduler for startup verification")
    
    logger.info("⚡ Core Ready - Minimal Mode")
    yield
    logger.info("🛑 Shutting down...")

app = FastAPI(title="Lifecycle Core", version="1.0.0", lifespan=lifespan)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Allow ALL manually for debug
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {
        "system": "Lifecycle Autonomous Hedge Fund",
        "status": "online_minimal",
        "debug": True
    }

@app.get("/health")
async def health():
    return {"status": "ok"}

# Simple Login Mock for connectivity check
@app.post("/api/v1/auth/login")
async def login_mock():
    # Return 401 to prove connectivity
    from fastapi import HTTPException
    raise HTTPException(status_code=401, detail="Backend is Online but DB Disabled")

if __name__ == "__main__":
    import uvicorn
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "8000"))
    uvicorn.run("main:app", host=host, port=port, reload=False, log_level="debug")