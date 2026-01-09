from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from dotenv import load_dotenv

load_dotenv()

"""
LIFECYCLE DEFI - DeFi & Web3 Service
Port: 8015
Handles: DeFi protocols, Yield farming, Liquidity pools, Web3 integrations
"""
import os
import sys

# Standardize sys.path
sys.path.insert(0, os.path.dirname(__file__))

from internal.config.central_config import ALLOWED_ORIGINS
from internal.utils.logging_config import setup_logging
from routers import defi

logger = setup_logging("lifecycle-defi")

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("🌐 Lifecycle DeFi Service Starting...")
    yield
    logger.info("🛑 Lifecycle DeFi Service Stopping...")

app = FastAPI(title="Lifecycle DeFi Service", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {"service": "lifecycle-defi", "version": "1.0.0", "status": "running"}

@app.get("/health")
async def health():
    return {"status": "healthy", "service": "defi"}

# Include Routers
app.include_router(defi.router)

if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8015))
    uvicorn.run(app, host="0.0.0.0", port=port)