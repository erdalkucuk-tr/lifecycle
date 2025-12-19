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
    log_event("INFO", "🚀 Lifecycle Core Starting (DIAGNOSTIC MODE)...")
    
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
        # from services.migration_service import run_migrations_on_startup
        # await run_migrations_on_startup()
        log_event("INFO", "ℹ️ Migrations skipped for stability.")
    except Exception as e:
         log_event("ERROR", "❌ Migrations failed", e)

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

    log_event("INFO", "⚡ System Ready")
    yield
    
    # Shutdown logic...
    log_event("INFO", "🛑 Shutting down...")
    
# ... (App definition and middleware remain same) ...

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

# ... (Router includes remain same but use function above) ...

from fastapi.responses import HTMLResponse
import traceback
import sys

@app.get("/", response_class=HTMLResponse)
async def root():
    # Dynamic check of routers to catch persistent errors
    router_status = []
    
    # Check Public Router
    try:
        import routers.public
        router_status.append({"name": "routers.public", "status": "OK", "error": None})
    except Exception:
        router_status.append({"name": "routers.public", "status": "FAIL", "error": traceback.format_exc()})
        
    # Check Auth Router
    try:
        import routers.auth
        router_status.append({"name": "routers.auth", "status": "OK", "error": None})
    except Exception:
        router_status.append({"name": "routers.auth", "status": "FAIL", "error": traceback.format_exc()})

    # Check WS Router
    try:
        import routers.ws_endpoint
        router_status.append({"name": "routers.ws_endpoint", "status": "OK", "error": None})
    except Exception:
        router_status.append({"name": "routers.ws_endpoint", "status": "FAIL", "error": traceback.format_exc()})

    # Check Database Import
    try:
        import database
        router_status.append({"name": "database_module", "status": "OK", "error": None})
    except Exception:
        router_status.append({"name": "database_module", "status": "FAIL", "error": traceback.format_exc()})

    html_content = f"""
    <html>
        <head>
            <title>Lifecycle Core Debugger</title>
            <style>
                body {{ font-family: monospace; background: #1a1a1a; color: #e0e0e0; padding: 20px; }}
                table {{ width: 100%; border-collapse: collapse; margin-top: 20px; }}
                th, td {{ border: 1px solid #333; padding: 10px; text-align: left; vertical-align: top; }}
                th {{ background: #333; }}
                .status-ok {{ color: #4caf50; font-weight: bold; }}
                .status-fail {{ color: #f44336; font-weight: bold; }}
                pre {{ white-space: pre-wrap; word-wrap: break-word; background: #000; padding: 10px; border: 1px solid #444; }}
                h1 {{ color: #2196f3; }}
            </style>
        </head>
        <body>
            <h1>🚀 Lifecycle Core Diagnostic Dashboard</h1>
            <p>Environment: {os.getenv('ENVIRONMENT', 'unknown')}</p>
            <p>Python Version: {sys.version}</p>
            
            <h2>Startup Logs</h2>
            <table>
                <tr><th>Level</th><th>Message</th><th>Error Detail</th></tr>
                {''.join(f"<tr><td style='color: {'red' if l['level']=='ERROR' else 'white'}'>{l['level']}</td><td>{l['message']}</td><td><pre>{l.get('error', '')}</pre></td></tr>" for l in startup_logs)}
            </table>
            
            <h2>Module Import Checks (Real-time)</h2>
             <table>
                <tr><th>Module</th><th>Status</th><th>Traceback</th></tr>
                {''.join(f"<tr><td>{r['name']}</td><td class='{'status-ok' if r['status']=='OK' else 'status-fail'}'>{r['status']}</td><td><pre>{r['error'] or ''}</pre></td></tr>" for r in router_status)}
            </table>
        </body>
    </html>
    """
    return html_content

if __name__ == "__main__":
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "8000"))
    uvicorn.run("main:app", host=host, port=port, reload=False, log_level="debug")