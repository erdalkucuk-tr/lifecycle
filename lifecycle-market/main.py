from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
"""

from dotenv import load_dotenv
load_dotenv()

LIFECYCLE MARKET - WebSocket & Realtime Data Service
Port: 8013
Handles: WebSocket connections, Market data streams, Price tickers
"""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from shared.config import ALLOWED_ORIGINS
from shared.utils.logging_config import setup_logging
logger = setup_logging("lifecycle-market")
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("📊 Lifecycle Market Service Starting...")
    yield
    logger.info("🛑 Lifecycle Market Service Stopping...")
app = FastAPI(title="Lifecycle Market Service", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
@app.get("/")
async def root():
    return {"service": "lifecycle-market", "version": "1.0.0", "status": "running"}
@app.get("/health")
async def health():
    return {"status": "healthy", "service": "market"}
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            data = await websocket.receive_text()
            await websocket.send_text(f"Echo: {data}")
    except WebSocketDisconnect:
        logger.info("WebSocket disconnected")
# TODO: Import routers from lifecycle-core
# from routers import market_data, tickers, klines
# app.include_router(market_data.router, prefix="/api/v1/market")
# app.include_router(tickers.router, prefix="/api/v1/tickers")
# app.include_router(klines.router, prefix="/api/v1/klines")
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8013)  # nosec B104