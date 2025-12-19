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

# Global Startup Log Buffer
startup_logs = []

def log_event(level, message, exc=None):
    import traceback
    entry = {"level": level, "message": message}
    if exc:
        entry["error"] = str(exc)
        entry["traceback"] = traceback.format_exc()
    startup_logs.append(entry)
    
    # Also log to standard output
    if level == "ERROR":
        logger.error(f"{message} | {exc}" if exc else message)
    elif level == "WARNING":
        logger.warning(message)
    else:
        logger.info(message)

# -------------------------------------------------------------------------
# ROBUST STARTUP LOGIC
# -------------------------------------------------------------------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    log_event("INFO", "🚀 Lifecycle Core Starting...")
    
    # 1. Database Initialization
    try:
        from database import init_db
        await init_db()
        log_event("INFO", "✅ Database connected and initialized.")
    except Exception as e:
        log_event("ERROR", "❌ Database connection failed", e)
        log_event("WARNING", "⚠️ App running without Database")

    # 2. Migration
    try:
        from services.migration_service import run_migrations_on_startup
        await run_migrations_on_startup()
        log_event("INFO", "✅ Migrations completed.")
    except Exception as e:
        log_event("WARNING", f"⚠️ Migrations skipped: {e}")

    # 3. SuperAdmin Init
    try:
        from routers.auth import init_default_superadmin
        await init_default_superadmin()
        log_event("INFO", "✅ SuperAdmin initialized.")
    except Exception as e:
        log_event("ERROR", "❌ SuperAdmin init failed", e)

    # 4. Redis Connection
    try:
        from constants import REDIS_URL
        from redis import asyncio as aioredis
        global redis_client
        redis_client = aioredis.from_url(REDIS_URL, decode_responses=True)
        await redis_client.ping()
        app.state.redis = redis_client
        log_event("INFO", "✅ Redis connected.")
        
        # 5. Background Services
        try:
            from services.ledger import start_ledger_listener
            app.state.ledger_task = asyncio.create_task(start_ledger_listener(REDIS_URL))
            log_event("INFO", "✅ Ledger Listener started.")
        except Exception as e:
             log_event("ERROR", "❌ Ledger start failed", e)
             
        try:
            from services.scheduler import start_scheduler_service
            app.state.scheduler_task = asyncio.create_task(start_scheduler_service(redis_client))
            log_event("INFO", "✅ Scheduler started.")
        except Exception as e:
            log_event("ERROR", "❌ Scheduler start failed", e)
            
    except Exception as e:
        log_event("ERROR", "❌ Redis connection failed", e)
        app.state.redis = None

    # 6. HTTP Client for WebSockets
    try:
        from routers.ws_endpoint import init_http_client
        await init_http_client()
        log_event("INFO", "✅ HTTP Client initialized.")
    except Exception as e:
        log_event("ERROR", "❌ HTTP Client init failed", e)

    # 7. Executor Client Check (optional - may not be deployed)
    try:
        from services.executor_client import get_executor_client
        executor = get_executor_client()
        if await executor.is_available():
            log_event("INFO", "✅ Rust Executor connected.")
        else:
            log_event("WARNING", "⚠️ Rust Executor not available (optional).")
    except Exception as e:
        log_event("WARNING", f"⚠️ Executor check skipped: {e}")

    log_event("INFO", "⚡ System Ready")
    yield
    
    # Shutdown logic
    log_event("INFO", "🛑 Shutting down...")
    
    # Close executor client
    try:
        from services.executor_client import close_executor_client
        await close_executor_client()
    except Exception:
        pass
    
    if redis_client:
        await redis_client.close()

# -------------------------------------------------------------------------
# APPLICATION SETUP
# -------------------------------------------------------------------------
app = FastAPI(
    title="Lifecycle Scalping AI",
    version="1.0.0",
    description="Enterprise-grade cryptocurrency trading platform",
    lifespan=lifespan
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# -------------------------------------------------------------------------
# SAFE ROUTER IMPORT & INCLUSION
# -------------------------------------------------------------------------
def safe_include_router(module_path, router_name="router"):
    try:
        import importlib
        module = importlib.import_module(module_path)
        router = getattr(module, router_name)
        app.include_router(router)
        log_event("INFO", f"✅ Loaded router: {module_path}")
    except Exception as e:
        log_event("ERROR", f"❌ Failed to load router {module_path}", e)

# Include all routers
safe_include_router("routers.public")
safe_include_router("routers.auth")
safe_include_router("routers.health")
safe_include_router("routers.ws_endpoint")
safe_include_router("routers.admin")
safe_include_router("routers.superadmin")
safe_include_router("routers.kyc")
safe_include_router("routers.paper_trading")
safe_include_router("routers.bots")
safe_include_router("routers.billing")
safe_include_router("routers.backtest")
safe_include_router("routers.realtime")
safe_include_router("routers.social")
safe_include_router("routers.marketplace")
safe_include_router("routers.referral")

# -------------------------------------------------------------------------
# ROOT ENDPOINT
# -------------------------------------------------------------------------
@app.get("/")
async def root():
    return {
        "system": "Lifecycle Core",
        "status": "running",
        "version": "1.0.0",
        "env": os.getenv("ENVIRONMENT", "development"),
        "startup_logs": startup_logs[-10:]  # Last 10 logs
    }

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

# -------------------------------------------------------------------------
# ERROR HANDLERS
# -------------------------------------------------------------------------
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error", "error": str(exc)}
    )

# -------------------------------------------------------------------------
# MAIN ENTRY POINT
# -------------------------------------------------------------------------
if __name__ == "__main__":
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "8000"))
    uvicorn.run("main:app", host=host, port=port, reload=False, log_level="debug")