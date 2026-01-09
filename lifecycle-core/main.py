"""LIFECYCLE CORE - Main Backend API - Port: 8000"""
from fastapi import FastAPI, APIRouter
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import os
import sys

from dotenv import load_dotenv
load_dotenv()

# Local Internal Imports (Microservice mode)
from internal.config import CORE_CONFIG
from internal.utils.logging_config import setup_logging
# Router imports
from routers import auth, live_trading, portfolio, bots, settings, health as health_router, public, ai_logs, ws_endpoint, realtime, system_control
from services.binance_keepalive import get_binance_keepalive
HOST = CORE_CONFIG["host"]
PORT = CORE_CONFIG["port"]
logger = setup_logging("lifecycle-core")
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Lifecycle Core Service Starting...")
    
    # Initialize Binance Keepalive Service
    try:
        keepalive = get_binance_keepalive()
        await keepalive.check_connection()
        keepalive.start()
        logger.info("✅ Binance Keepalive Service initialized")
    except Exception as e:
        logger.warning(f"⚠️ Binance Keepalive init failed: {e}")
    
    # Initialize Scheduler Service (Autonomous Trading)
    try:
        from services.scheduler import start_scheduler_service
        from services.redis_service import get_redis_client
        redis = await get_redis_client()
        await start_scheduler_service(redis)
        logger.info("🏛️ Autonomous Scheduler Service initialized")
    except Exception as e:
        logger.error(f"❌ Scheduler init failed: {e}")
        import traceback
        traceback.print_exc()
    
    yield
    logger.info("Lifecycle Core Service Stopping...")
app = FastAPI(
    title="Lifecycle Core API",
    description="Main Backend API for Lifecycle Sovereign OS",
    version="5.3.0",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
@app.get("/")
async def root():
    return {"service": "lifecycle-core", "version": "5.3.0", "status": "running"}
@app.get("/health")
async def health():
    return {"status": "healthy", "service": "core"}
@app.get("/api/v1/health")
async def api_health():
    return {"status": "healthy", "service": "core", "version": "5.3.0"}
# Import and include routers
try:
    app.include_router(auth.router, prefix="/api/v1/auth", tags=["auth"])
    logger.info("Auth router loaded")
except Exception as e:
    import traceback
    error_msg = f"Auth router failed to load: {str(e)}\n{traceback.format_exc()}"
    logger.error(error_msg)
    
    # Emergency Fallback Router to expose error to frontend
    fallback_router = APIRouter()
    
    @fallback_router.api_route("/{path:path}", methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"])
    async def auth_fallback(path: str):
        return {"error": "Auth Service Unavailable", "detail": error_msg}
    app.include_router(fallback_router, prefix="/api/v1/auth", tags=["auth"])
try:
    app.include_router(live_trading.router, tags=["trading"])
    logger.info("Live Trading router loaded")
except Exception as e:
    logger.warning(f"Live Trading router not loaded: {e}")
try:
    app.include_router(portfolio.router, prefix="/api/v1/portfolio", tags=["portfolio"])
    logger.info("Portfolio router loaded")
except Exception as e:
    logger.warning(f"Portfolio router not loaded: {e}")
try:
    app.include_router(bots.router, tags=["bots"])
    logger.info("Bots router loaded")
except Exception as e:
    logger.warning(f"Bots router not loaded: {e}")
try:
    app.include_router(settings.router, prefix="/api/v1/settings", tags=["settings"])
    logger.info("Settings router loaded")
except Exception as e:
    logger.warning(f"Settings router not loaded: {e}")
try:
    app.include_router(health_router.router, prefix="/api/v1", tags=["health"])
    logger.info("Health router loaded")
except Exception as e:
    logger.warning(f"Health router not loaded: {e}")
try:
    app.include_router(public.router, tags=["public"])
    logger.info("Public router loaded")
except Exception as e:
    logger.warning(f"Public router not loaded: {e}")
try:
    app.include_router(ai_logs.router, tags=["ai-logs"])
    logger.info("AI Logs router loaded")
except Exception as e:
    logger.warning(f"AI Logs router not loaded: {e}")
try:
    app.include_router(ws_endpoint.router, tags=["websocket"])
    logger.info("WS Endpoint router loaded")
except Exception as e:
    logger.warning(f"WS Endpoint router not loaded: {e}")
try:
    app.include_router(realtime.router, tags=["realtime"])
    logger.info("Realtime router loaded")
except Exception as e:
    logger.warning(f"Realtime router not loaded: {e}")

try:
    app.include_router(system_control.router, tags=["system-control"])
    logger.info("System Control router loaded")
except Exception as e:
    logger.warning(f"System Control router not loaded: {e}")
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=HOST, port=PORT)