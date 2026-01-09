from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from dotenv import load_dotenv
import os
import sys

load_dotenv()

"""
LIFECYCLE EXECUTOR - High Performance Trade Execution Service
Port: 8080 or 50051 (gRPC) - Currently HTTP/8080
"""

# Standardize sys.path
sys.path.insert(0, os.path.dirname(__file__))

from internal.config.central_config import ALLOWED_ORIGINS
from internal.utils.logging_config import setup_logging
from routers import executor

logger = setup_logging("lifecycle-executor")

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("⚡ Lifecycle Executor Service Starting...")
    yield
    logger.info("🛑 Lifecycle Executor Service Stopping...")

app = FastAPI(title="Lifecycle Executor Service", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {"service": "lifecycle-executor", "version": "1.0.0", "status": "running"}

@app.get("/health")
async def health():
    return {"status": "healthy", "service": "executor"}

# Include Routers
app.include_router(executor.router)

if __name__ == "__main__":
    import uvicorn
    # Use environment variable for port or default to 8006
    port = int(os.environ.get("PORT", 8006))
    uvicorn.run(app, host="0.0.0.0", port=port)
