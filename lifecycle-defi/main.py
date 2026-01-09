from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
"""

from dotenv import load_dotenv
load_dotenv()

LIFECYCLE DEFI - DeFi & Web3 Service
Port: 8015
Handles: DeFi protocols, Yield farming, Liquidity pools, Web3 integrations
"""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from shared.config import ALLOWED_ORIGINS
from shared.utils.logging_config import setup_logging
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
# TODO: Import routers from lifecycle-core
# from routers import defi_protocols, yield_farming, liquidity, web3
# app.include_router(defi_protocols.router, prefix="/api/v1/defi/protocols")
# app.include_router(yield_farming.router, prefix="/api/v1/defi/yield")
# app.include_router(liquidity.router, prefix="/api/v1/defi/liquidity")
# app.include_router(web3.router, prefix="/api/v1/defi/web3")
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8015)  # nosec B104