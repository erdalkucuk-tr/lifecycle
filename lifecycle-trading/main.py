from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
"""

from dotenv import load_dotenv
load_dotenv()

LIFECYCLE TRADING - Trading Engine Service
Port: 8011
Handles: Orders, Positions, Strategies, Bots, Copy Trading
"""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from shared.config import ALLOWED_ORIGINS
from shared.utils.logging_config import setup_logging
logger = setup_logging("lifecycle-trading")
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("📈 Lifecycle Trading Service Starting...")
    yield
    logger.info("🛑 Lifecycle Trading Service Stopping...")
app = FastAPI(title="Lifecycle Trading Service", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
@app.get("/")
async def root():
    return {"service": "lifecycle-trading", "version": "1.0.0", "status": "running"}
@app.get("/health")
async def health():
    return {"status": "healthy", "service": "trading"}
# TODO: Import routers from lifecycle-core
# from routers import orders, positions, strategies, bots, copy_trading
# app.include_router(orders.router, prefix="/api/v1/orders")
# app.include_router(positions.router, prefix="/api/v1/positions")
# app.include_router(strategies.router, prefix="/api/v1/strategies")
# app.include_router(bots.router, prefix="/api/v1/bots")
# app.include_router(copy_trading.router, prefix="/api/v1/copy-trading")
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8011)  # nosec B104