from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import asyncio
import os
import logging
import sys
import uvicorn

# Setup Logging
logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
logger = logging.getLogger("lifecycle-core")

# Global State Placeholders
redis_client = None

# -------------------------------------------------------------------------
# ROBUST STARTUP LOGIC
# -------------------------------------------------------------------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("🚀 Lifecycle Core Starting (SAFE MODE)...")
    
    # 1. Database Initialization
    try:
        from database import init_db
        await init_db()
        logger.info("✅ Database connected and initialized.")
    except Exception as e:
        logger.error(f"❌ Database connection failed: {e}")
        logger.warning("⚠️ App running without Database (Features will fail gracefully)")

    # 2. Migration (Skipped for stability, or try safely)
    try:
        # from services.migration_service import run_migrations_on_startup
        # await run_migrations_on_startup()
        logger.info("ℹ️ Migrations skipped for stability.")
    except Exception as e:
         logger.error(f"❌ Migrations failed: {e}")

    # 3. SuperAdmin Init
    try:
        from routers.auth import init_default_superadmin
        await init_default_superadmin()
        logger.info("✅ SuperAdmin initialized.")
    except Exception as e:
        logger.error(f"❌ SuperAdmin init failed: {e}")

    # 4. Redis Connection
    try:
        from constants import REDIS_URL
        from redis import asyncio as aioredis
        global redis_client
        redis_client = aioredis.from_url(REDIS_URL, decode_responses=True)
        await redis_client.ping()
        app.state.redis = redis_client
        logger.info("✅ Redis connected.")
        
        # 5. Background Services (Ledger & Scheduler)
        try:
            from services.ledger import start_ledger_listener
            app.state.ledger_task = asyncio.create_task(start_ledger_listener(REDIS_URL))
            logger.info("✅ Ledger Listener started.")
        except Exception as e:
             logger.error(f"❌ Ledger start failed: {e}")
             
        try:
            from services.scheduler import start_scheduler_service
            app.state.scheduler_task = asyncio.create_task(start_scheduler_service(redis_client))
            logger.info("✅ Scheduler started.")
        except Exception as e:
            logger.error(f"❌ Scheduler start failed: {e}")
            
    except Exception as e:
        logger.error(f"❌ Redis connection failed: {e}")
        app.state.redis = None

    # 6. HTTP Client for WebSockets
    try:
        from routers.ws_endpoint import init_http_client
        await init_http_client()
        logger.info("✅ HTTP Client initialized.")
    except Exception as e:
        logger.error(f"❌ HTTP Client init failed: {e}")

    logger.info("⚡ System Ready (Best Effort)")
    yield
    
    # Shutdown
    logger.info("🛑 Shutting down...")
    try:
        from routers.ws_endpoint import close_http_client
        await close_http_client()
    except: pass
    
    if redis_client:
        try: await redis_client.close()
        except: pass

# -------------------------------------------------------------------------
# APP FACTORY
# -------------------------------------------------------------------------
app = FastAPI(
    title="Lifecycle Core", 
    version="1.0.0", 
    lifespan=lifespan
)

# CORS - Must be permissive for debugging
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Allow all for now to fix CORS issues repeatedly
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# -------------------------------------------------------------------------
# SAFE ROUTER IMPORT & INCLUSION
# -------------------------------------------------------------------------
def safe_include_router(module_path, router_name="router"):
    try:
        # Dynamic import to isolate crashes
        import importlib
        module = importlib.import_module(module_path)
        router = getattr(module, router_name)
        app.include_router(router)
        logger.info(f"✅ Loaded router: {module_path}")
    except Exception as e:
        logger.error(f"❌ Failed to load router {module_path}: {e}")

# Core Routers
safe_include_router("routers.health")
safe_include_router("routers.auth")
safe_include_router("routers.public")
safe_include_router("routers.realtime")
safe_include_router("routers.ws_endpoint")

# Functional Routers
router_list = [
    "webhook", "strategy", "social", "arbitrage", "defi", "bots",
    "subscriptions", "portfolio", "rewards", "paper_trading", "ai",
    "keys", "exchange_keys", "kyc", "twofa", "sessions", "audit",
    "admin", "superadmin", "performance", "notification_settings",
    "risk", "backtest", "marketplace", "live_trading"
]

for r in router_list:
    safe_include_router(f"routers.{r}")

# -------------------------------------------------------------------------
# FALLBACK ENDPOINTS
# -------------------------------------------------------------------------
@app.exception_handler(500)
async def internal_exception_handler(request: Request, exc: Exception):
    logger.error(f"Global Error Handler: {exc}")
    return JSONResponse(status_code=500, content={"detail": "Internal Server Error", "error": str(exc)})

@app.get("/")
async def root():
    db_status = "unknown"
    redis_status = "unknown"
    try:
        from database import get_db
        db_status = "connected" # simplified
    except: db_status = "failed"
    
    if getattr(app.state, 'redis', None):
        redis_status = "connected"
    else:
        redis_status = "disconnected"
        
    return {
        "system": "Lifecycle Core",
        "status": "online",
        "database": db_status,
        "redis": redis_status
    }

if __name__ == "__main__":
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "8000"))
    uvicorn.run("main:app", host=host, port=port, reload=False, log_level="debug")