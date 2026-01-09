
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import os
import sys

# Standardize sys.path
sys.path.insert(0, os.path.dirname(__file__))

from internal.config.central_config import ALLOWED_ORIGINS
from internal.utils.logging_config import setup_logging
from routers import trading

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

# Include Routers
app.include_router(trading.router)

if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8011))
    uvicorn.run(app, host="0.0.0.0", port=port)