
from fastapi import FastAPI, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import asyncio
import os
from redis import asyncio as aioredis
import logging
import sys

# Local Imports
from routers import webhook, strategy, realtime, auth, social, arbitrage, defi, bots, subscriptions, portfolio, rewards, paper_trading, ai, keys, exchange_keys, kyc, twofa, sessions, audit, admin, superadmin
from routers import performance, notification_settings, risk, backtest, marketplace, public
from routers.health import router as health_router
from database import init_db
from services.ledger import start_ledger_listener
from middleware.rate_limit import RateLimitMiddleware
from constants import LOG_LEVEL, LOG_FORMAT, REDIS_URL

if LOG_FORMAT == "json":
    import json
    
    class JsonFormatter(logging.Formatter):
        def format(self, record):
            log_data = {
                "timestamp": self.formatTime(record),
                "level": record.levelname,
                "logger": record.name,
                "message": record.getMessage(),
            }
            if record.exc_info:
                log_data["exception"] = self.formatException(record.exc_info)
            return json.dumps(log_data)
    
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    logging.root.handlers = [handler]
    logging.root.setLevel(LOG_LEVEL)
else:
    logging.basicConfig(
        level=LOG_LEVEL,
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )

logger = logging.getLogger("lifecycle-core")

# Global Redis
redis_client = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("🚀 Lifecycle Core (Python) Starting...")
    logger.info(f"   -> Environment: {os.getenv('ENVIRONMENT', 'development')}")
    logger.info(f"   -> Log Level: {LOG_LEVEL}")
    
    # Run database migrations first (Requirement 9.1)
    from services.migration_service import run_migrations_on_startup
    try:
        await run_migrations_on_startup()
        logger.info("✅ Database migrations completed")
    except Exception as e:
        logger.error(f"❌ Migration failed: {e}")
        # Continue with init_db as fallback for development
        logger.warning("⚠️ Falling back to init_db for table creation")
        await init_db()
        logger.info("✅ Database initialized (fallback)")
    
    # Initialize database (creates tables if they don't exist - development fallback)
    try:
        await init_db()
        logger.info("✅ Database initialized")
    except Exception as e:
        logger.error(f"❌ Database initialization failed: {e}")

    # Initialize/Repair SuperAdmin
    from routers.auth import init_default_superadmin
    try:
        await init_default_superadmin()
    except Exception as e:
        logger.error(f"Failed to init SuperAdmin: {e}")
    
    logger.info("📋 Keeping existing analysis logs (startup clear disabled)")

    try:
        global redis_client
        redis_client = aioredis.from_url(REDIS_URL, decode_responses=True)
        app.state.redis = redis_client
        # Verify Redis connection
        await redis_client.ping()
        logger.info("✅ Redis connected")
    except Exception as e:
        logger.error(f"❌ Redis connection failed: {e}")
        app.state.redis = None
    
    # Start Ledger Listener (Background Task)
    try:
        app.state.ledger_task = asyncio.create_task(start_ledger_listener(REDIS_URL))
        logger.info("✅ Ledger listener started")
    except Exception as e:
        logger.error(f"❌ Failed to start Ledger Listener: {e}")
    
    # Start Central Scheduler (Background Task)
    try:
        from services.scheduler import start_scheduler_service
        # Only start scheduler if Redis is available
        if app.state.redis:
            app.state.scheduler_task = asyncio.create_task(start_scheduler_service(redis_client))
            logger.info("✅ Central Scheduler started")
        else:
            logger.warning("⚠️ Scheduler skipped due to missing Redis connection")
    except Exception as e:
        logger.error(f"❌ Failed to start Scheduler: {e}")
    
    # Initialize Global HTTP Client for WebSockets
    from routers.ws_endpoint import init_http_client
    await init_http_client()
    
    logger.info("⚡ Core Ready - All systems operational")
    yield
    
    # Shutdown - Cancel background tasks gracefully
    logger.info("🛑 Shutting down background tasks...")
    
    if hasattr(app.state, 'scheduler_task'):
        from services.scheduler import get_scheduler
        if get_scheduler():
            get_scheduler().stop()
            
        app.state.scheduler_task.cancel()
        try:
            await app.state.scheduler_task
        except asyncio.CancelledError:
            pass
    
    if hasattr(app.state, 'ledger_task'):
        app.state.ledger_task.cancel()
        try:
            await app.state.ledger_task
        except asyncio.CancelledError:
            pass
            
    # Close Global HTTP Client
    from routers.ws_endpoint import close_http_client
    await close_http_client()
    
    if redis_client:
        await redis_client.close()
    logger.info("✅ Core Shutdown complete")

app = FastAPI(
    title="Lifecycle Core", 
    version="1.0.0", 
    description="High-Frequency Trading System API",
    lifespan=lifespan
)

# -------------------------------------------------------------------------
# MIDDLEWARE (Order matters! - CORS must be FIRST to handle preflight)
# -------------------------------------------------------------------------

# 1. CORS (first to handle preflight requests properly)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "https://lifecycle.tr", "https://app.lifecycle.tr", "http://localhost", "http://127.0.0.1:3000", "http://localhost:8000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-RateLimit-Limit", "X-RateLimit-Remaining", "X-RateLimit-Reset"]
)

# 2. Rate Limiting (after CORS so preflight requests work)
app.add_middleware(
    RateLimitMiddleware,
    requests_per_minute=60,
    redis_url=REDIS_URL
)

# -------------------------------------------------------------------------
# ROUTERS
# -------------------------------------------------------------------------
app.include_router(health_router)  # Health checks (no prefix, /health, /metrics)
app.include_router(auth.router)     # Auth endpoints
app.include_router(admin.router)    # Admin endpoints
app.include_router(superadmin.router) # SuperAdmin endpoints
app.include_router(webhook.router)  # AI webhooks
app.include_router(strategy.router) # Strategy APIs
app.include_router(realtime.router) # WebSocket & realtime

# Clean WebSocket v2 endpoint with proper concurrency handling
from routers import ws_endpoint
app.include_router(ws_endpoint.router)

app.include_router(social.router)   # Unicorn Social APIs
app.include_router(arbitrage.router)# Cross-Exchange Arbitrage
app.include_router(defi.router)     # DeFi & Yield Farming
app.include_router(bots.router)     # All Trading Bots (Grid, DCA, Rebalance, etc.)
app.include_router(subscriptions.router)  # Subscription & Billing
app.include_router(portfolio.router)      # Portfolio Management & P&L
app.include_router(rewards.router)         # Rewards & Referrals
app.include_router(paper_trading.router)   # Paper Trading (Demo Mode)
app.include_router(ai.router)              # AI Assistant Chat
app.include_router(keys.router)            # User API Keys
app.include_router(exchange_keys.router)   # Exchange API Keys (Super Admin)
app.include_router(performance.router)      # Performance Analytics
app.include_router(notification_settings.router)  # Notification Settings
app.include_router(risk.router)  # Risk Management
app.include_router(kyc.router)  # KYC (Know Your Customer)
app.include_router(twofa.router)  # Two-Factor Authentication
app.include_router(sessions.router)  # Session Management
app.include_router(audit.router)  # Audit Logs & Reports

app.include_router(backtest.router)  # Backtesting Engine
app.include_router(marketplace.router)  # Strategy Marketplace
app.include_router(public.router)  # Public endpoints (no auth - for landing page)

# Live Trading (Real Binance Orders)
from routers import live_trading
app.include_router(live_trading.router)

@app.get("/")
async def root():
    return {
        "system": "Lifecycle Autonomous Hedge Fund",
        "status": "online",
        "docs": "/docs",
        "redoc": "/redoc"
    }

# Optional: Billing router (standalone module - fails gracefully if not configured)
try:
    from routers import billing
    app.include_router(billing.router)
    logger.info("✅ Billing module loaded")
except ImportError as e:
    logger.warning(f"⚠️ Billing module not loaded: {e}")

i f   _ _ n a m e _ _   = =   " _ _ m a i n _ _ " :  
         i m p o r t   u v i c o r n  
         #   U s e   e n v i r o n m e n t   v a r i a b l e s   f o r   h o s t / p o r t   i f   a v a i l a b l e  
         h o s t   =   o s . g e t e n v ( " H O S T " ,   " 0 . 0 . 0 . 0 " )  
         p o r t   =   i n t ( o s . g e t e n v ( " P O R T " ,   " 8 0 0 0 " ) )  
         u v i c o r n . r u n ( " m a i n : a p p " ,   h o s t = h o s t ,   p o r t = p o r t ,   r e l o a d = F a l s e ,   l o g _ l e v e l = " d e b u g " )  
 