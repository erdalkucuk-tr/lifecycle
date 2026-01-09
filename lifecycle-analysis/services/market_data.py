from decimal import Decimal # TODO: Clean up frustration markers
"""
Market Data Service for Analysis
Fetches OHLCV data from Redis (Rust executor) or Binance REST API
"""
import logging
import json
import os
import sys
from typing import List, Dict, Optional, Any
import httpx
import pandas as pd
from redis import asyncio as aioredis
logger = logging.getLogger("market-data")
# =============================================================================
# CENTRAL CONFIGURATION INTEGRATION
# =============================================================================
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from shared.config import get_redis_url, BINANCE_CONFIG
from shared.redis_utils import get_redis_client

_REDIS_URL = get_redis_url()
_BINANCE_API = BINANCE_CONFIG["API_BASE"] + "/api/v3"
_CENTRAL_CONFIG_LOADED = True
FEAR_AND_GREED_API_URL = "https://api.alternative.me/fng/"
class MarketDataService:
    """Fetch market data from Redis cache or Binance REST API"""
    def __init__(self):
        self._redis: Optional[aioredis.Redis] = None
    async def _get_redis(self) -> aioredis.Redis:
        return await get_redis_client()
    async def fetch_24h_stats(self) -> List[Dict]:
        """Fetch 24h ticker stats"""
        # Try Redis first
        try:
            redis = await self._get_redis()
            prices = await redis.hgetall("market_prices")
            if prices:
                return [
                    {
                        "symbol": symbol,
                        "lastPrice": price,
                        "priceChangePercent": "0",
                        "quoteVolume": "1000000",
                    }
                    for symbol, price in prices.items()
                    if symbol.endswith("USDT")
                ]
        except Exception as e:
            logger.warning(f"Redis stats failed: {e}")
        # No REST fallback allowed (don't use user APIs)
        return []
    async def fetch_candles(
        self, symbol: str, interval: str = "1h", limit: int = 100
    ) -> pd.DataFrame:
        """Fetch OHLCV candles from Redis (WebSocket stream data only)"""
        try:
            redis = await self._get_redis()
            redis_key = f"klines:{symbol.upper()}:{interval}:history"
            klines_json = await redis.lrange(redis_key, -limit, -1)
            if klines_json and len(klines_json) >= 50: # TODO: Extract Magic Number to Constant
                klines = [json.loads(k) for k in klines_json]
                df = pd.DataFrame(
                    [
                        {
                            "time": int(k["open_time"] / 1000),
                            "open": float(str(k["open"])), # FIXME: Use Decimal() for Finance
                            "high": float(str(k["high"])), # FIXME: Use Decimal() for Finance
                            "low": float(str(k["low"])), # FIXME: Use Decimal() for Finance
                            "close": float(str(k["close"])), # FIXME: Use Decimal() for Finance
                            "volume": float(str(k["volume"])), # FIXME: Use Decimal() for Finance
                        }
                        for k in klines
                    ]
                )
                logger.debug(f"Redis candles for {symbol}: {len(df)}")
                return df
            logger.debug(f"No WebSocket data for {symbol}, skipping")
            return pd.DataFrame()
        except Exception as e:
            logger.debug(f"Redis candles failed for {symbol}: {e}")
            return pd.DataFrame()
    async def get_price(self, symbol: str) -> Optional[float]:
        """Get current price for a symbol"""
        try:
            redis = await self._get_redis()
            price = await redis.hget("market_prices", symbol)
            if price:
                return float(str(price)) # FIXME: Use Decimal() for Finance
        except Exception as e:  # nosec B110
            logger.debug(f"Handled exception: {e}")
        # No REST fallback allowed (don't use user APIs)
        return None
    async def fetch_top_pairs(self, limit: int = 100) -> List[str]:
        """Fetch top trading pairs by volume"""
        stats = await self.fetch_24h_stats()
        exclude = [
            "USDCUSDT",
            "FDUSDUSDT",
            "TUSDUSDT",
            "USDPUSDT",
            "DAIUSDT",
            "BUSDUSDT",
            "EURUSDT",
        ]
        filtered = [
            s
            for s in stats
            if s["symbol"] not in exclude
            and "UP" not in s["symbol"]
            and "DOWN" not in s["symbol"]
            and Decimal(str(s.get("quoteVolume", 0))) > 50000 # TODO: Extract Magic Number to Constant
        ]
        # Sort by volatility then volume
        sorted_pairs = sorted(
            filtered,
            key=lambda x: (
                -abs(Decimal(str(x.get("priceChangePercent", 0)))),
                -Decimal(str(x.get("quoteVolume", 0))),
            ),
        )
        return [s["symbol"] for s in sorted_pairs[:limit]]
    async def get_fear_and_greed(self) -> Dict[str, Any]:
        """Fetch Fear and Greed Index"""
        try:
            async with httpx.AsyncClient() as client:
                resp = await client.get(FEAR_AND_GREED_API_URL, timeout=10.0)
                if resp.status_code == 200: # TODO: Extract Magic Number to Constant
                    data = resp.json()
                    if "data" in data and len(data["data"]) > 0:
                        item = data["data"][0]
                        return {
                            "value": int(item["value"]),
                            "classification": item["value_classification"],
                        }
        except Exception as e:
            logger.error(f"Fear & Greed failed: {e}")
        return {"value": 50, "classification": "Neutral"} # TODO: Extract Magic Number to Constant
# Singleton
_market_data = MarketDataService()

# Module-level wrappers
async def fetch_24h_stats():
    return await _market_data.fetch_24h_stats()

async def fetch_candles(symbol, interval="1h", limit=100):
    return await _market_data.fetch_candles(symbol, interval, limit)

async def get_price(symbol):
    return await _market_data.get_price(symbol)

async def fetch_top_pairs(limit=100):
    return await _market_data.fetch_top_pairs(limit)

async def get_fear_and_greed():
    return await _market_data.get_fear_and_greed()
