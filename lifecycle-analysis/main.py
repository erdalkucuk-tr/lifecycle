from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from dotenv import load_dotenv
import asyncio
import json
import math
import os
import sys
from datetime import datetime
import pandas as pd

load_dotenv()

"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                    🧠 LIFECYCLE ANALYSIS MICROSERVICE                        ║
║                    AI-Powered Market Analysis Engine                         ║
╠══════════════════════════════════════════════════════════════════════════════╣
║  Responsibilities:                                                           ║
║  1. Technical Indicator Calculations (RSI, MACD, Bollinger, etc.)            ║
║  2. Market Condition Detection (Trend, Volatility)                           ║
║  3. AI Signal Generation                                                     ║
║  4. Publish signals to Redis for web consumption                             ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""

# =============================================================================
# CENTRAL CONFIGURATION & OBSERVABILITY INTEGRATION
# =============================================================================
sys.path.insert(0, os.path.dirname(__file__))
from internal.config import (
    ALLOWED_ORIGINS,
    ANALYSIS_CONFIG,
    SYSTEM_VERSION,
    get_redis_url,
    setup_logging
)

# Local imports
from models import HealthResponse, AnalysisResponse, AnalysisRequest

TOP_PAIRS_LIMIT = ANALYSIS_CONFIG.get("TOP_PAIRS_LIMIT", 200)

# Setup Logging
logger = setup_logging("lifecycle-analysis")

# Service imports
from services import market_data, binance_stream, analysis_engine
from services.indicators import INDICATOR_REGISTRY
from services.scheduler import start_scheduler
import redis.asyncio as aioredis

REDIS_URL = get_redis_url()
redis_client = None

async def get_redis_client():
    global redis_client
    if redis_client is None:
        redis_client = await aioredis.from_url(REDIS_URL, decode_responses=True)
    return redis_client

async def close_redis():
    global redis_client
    if redis_client:
        await redis_client.close()
        redis_client = None

# =============================================================================
# LIFESPAN
# =============================================================================
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan Manager"""
    logger.info("🚀 Starting Lifecycle Analysis Service...")
    
    global redis_client
    
    # Redis connection
    redis_client = await get_redis_client()
    
    # USDT pairs fetch
    logger.info("📡 Fetching USDT pairs for WebSocket stream...")
    try:
        pairs = await market_data.fetch_top_pairs(limit=TOP_PAIRS_LIMIT)
        logger.info(f"📊 Found {len(pairs)} USDT pairs")
        
        # Binance WebSocket stream
        await binance_stream.start(pairs)
        await asyncio.sleep(1)
        
        # Scheduler (autonomous analysis loop)
        start_scheduler()
        
        logger.info("✅ Analysis Service Ready")
    except Exception as e:
        logger.error(f"Failed to initialize service components: {e}")
    
    yield
    
    # Shutdown
    logger.info("🛑 Shutting down Analysis Service...")
    try:
        await binance_stream.stop()
        await close_redis()
    except Exception as e:
        logger.error(f"Error during shutdown: {e}")

# =============================================================================
# APPLICATION
# =============================================================================
app = FastAPI(
    title="Lifecycle Analysis Service",
    description="AI Analysis Microservice",
    version=SYSTEM_VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# =============================================================================
# ENDPOINTS
# =============================================================================
@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health Check"""
    return HealthResponse(
        status="healthy",
        service="lifecycle-analysis",
        timestamp=datetime.utcnow().isoformat(),
    )

@app.post("/analyze", response_model=AnalysisResponse)
async def analyze_symbol(request: AnalysisRequest):
    """Analyze a symbol with OHLCV data."""
    try:
        df = pd.DataFrame(request.candles)
        if len(df) < 50:
            raise HTTPException(
                status_code=400, detail=f"Need at least 50 candles, got {len(df)}"
            )
        
        result = await analysis_engine.analyze(
            request.symbol,
            df,
            custom_indicators=request.indicators,
            quick_mode=request.quick_mode,
        )
        
        return AnalysisResponse(
            symbol=request.symbol,
            signal=result.signal.value,
            confidence=result.confidence,
            score=result.score,
            market_condition=result.market_condition.value,
            recommended_action=result.recommended_action,
            indicators=[
                {
                    "id": r.indicator_id,
                    "signal": r.signal.value,
                    "value": r.value,
                    "confidence": r.confidence,
                }
                for r in result.indicator_results
            ],
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Analysis error for {request.symbol}: {e}")
        raise HTTPException(status_code=500, detail="Analysis failed")

@app.get("/indicators")
async def list_indicators():
    """List all available indicators"""
    return {
        "indicators": [
            {
                "id": ind.id,
                "name": ind.name,
                "category": ind.category.value,
                "weight": ind.weight,
                "params": [
                    {
                        "name": p.name,
                        "value": p.value,
                        "min": p.min_value,
                        "max": p.max_value,
                    }
                    for p in ind.params
                ],
            }
            for ind in INDICATOR_REGISTRY.values()
        ]
    }

@app.get("/signals/latest")
async def get_latest_signals():
    """Get latest analysis signals for all symbols"""
    def sanitize_floats(obj):
        """Replace NaN/Inf with None for JSON compatibility"""
        if isinstance(obj, dict):
            return {k: sanitize_floats(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [sanitize_floats(v) for v in obj]
        elif isinstance(obj, float):
            if math.isnan(obj) or math.isinf(obj):
                return None
            return obj
        return obj
    
    try:
        client = await get_redis_client()
        signals = await client.hgetall("analysis:latest")
        parsed_signals = []
        for v in signals.values():
            try:
                sig = json.loads(v)
                sig = sanitize_floats(sig)
                parsed_signals.append(sig)
            except Exception:
                continue
        return {"signals": parsed_signals}
    except Exception as e:
        logger.error(f"Failed to get latest signals: {e}")
        return {"signals": []}

@app.get("/stats")
async def get_stats():
    """Get analysis cycle statistics"""
    try:
        client = await get_redis_client()
        stats = await client.get("analysis:stats")
        return json.loads(stats) if stats else {}
    except Exception:
        return {}

# =============================================================================
# MAIN
# =============================================================================
if __name__ == "__main__":
    import uvicorn
    # Use port 8005 to match Dockerfile
    uvicorn.run(app, host="0.0.0.0", port=8005)