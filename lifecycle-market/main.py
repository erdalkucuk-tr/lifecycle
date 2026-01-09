from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import os
import sys
import logging
import asyncio
from typing import List

# Standardize sys.path
sys.path.insert(0, os.path.dirname(__file__))

from internal.config.central_config import ALLOWED_ORIGINS
from internal.utils.logging_config import setup_logging
from routers import market

logger = setup_logging("lifecycle-market")

class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        logger.info(f"WebSocket Client connected. Total: {len(self.active_connections)}")

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
            logger.info(f"WebSocket Client disconnected. Total: {len(self.active_connections)}")

    async def broadcast(self, message: str):
        for connection in self.active_connections:
            try:
                await connection.send_text(message)
            except Exception as e:
                logger.error(f"Failed to send message: {e}")
                # We might remove dead connections here, but disconnect usually handles it

manager = ConnectionManager()

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("📊 Lifecycle Market Service Starting...")
    yield
    # Clean up
    if hasattr(app.state, "market_service"):
        await app.state.market_service.close()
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
    await manager.connect(websocket)
    try:
        while True:
            # We just listen for pings or subscription requests
            data = await websocket.receive_text()
            # Simple echo or command handling
            if data == "ping":
                await websocket.send_text("pong")
            else:
                await websocket.send_text(f"Echo: {data}")
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as e:
        logger.error(f"WebSocket Error: {e}")
        manager.disconnect(websocket)

# Include Routers
app.include_router(market.router)

if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8013))
    uvicorn.run(app, host="0.0.0.0", port=port)