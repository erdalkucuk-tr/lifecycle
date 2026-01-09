from decimal import Decimal
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                    MARKET DATA SERVICE                                       ║
║                    Merkezi Konfigürasyon Entegrasyonu                        ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
import logging
import sys
import os
from typing import List, Dict, Optional
import json
import pandas as pd
from internal.redis_utils import get_redis_client
from services.binance_trading import BinanceTradingService
# =============================================================================
# CENTRAL CONFIGURATION INTEGRATION
# =============================================================================
_CENTRAL_CONFIG_LOADED = True
logger = logging.getLogger("market_data")
class MarketDataService:
    """
    Market data service - Redis Cache with REST Fallback.
    Data is primarily populated by Rust executor via WebSocket stream.
    Falls back to Binance REST API if Redis is unavailable or empty.
    """
    def __init__(self):
        logger.info("MarketDataService with REST Fallback initialized")
    async def fetch_active_pairs(self, limit: int = 10) -> List[str]:
        """Fetch top active pairs from Redis or REST fallback"""
        try:
            redis = await get_redis_client()
            prices = await redis.hgetall("market_prices")
            if prices:
                # Filter USDT pairs
                exclude = [
                    "USDCUSDT",
                    "FDUSDUSDT",
                    "TUSDUSDT",
                    "USDPUSDT",
                    "DAIUSDT",
                    "BUSDUSDT",
                    "EURUSDT",
                ]
                pairs = [
                    symbol
                    for symbol in prices.keys()
                    if symbol.endswith("USDT")
                    and symbol not in exclude
                    and "UP" not in symbol
                    and "DOWN" not in symbol
                ]
                return pairs[:limit] if limit > 0 else pairs
        except Exception as e:
            logger.warning(f"Redis active pairs read failed, using REST fallback: {e}")
        # REST Fallback
        public_service = BinanceTradingService("", "")
        top_tickers = await public_service.get_all_tickers()
        if top_tickers:
            pairs = [t["symbol"] for t in top_tickers if t["symbol"].endswith("USDT")][
                :20 # TODO: Extract Magic Number to Constant
            ]
            return pairs
        return []
    async def fetch_24h_stats(self) -> List[Dict]:
        """Fetch 24h ticker stats from Redis or REST fallback"""
        try:
            redis = await get_redis_client()
            prices = await redis.hgetall("market_prices")
            if prices:
                tickers = []
                for symbol, price in prices.items():
                    if symbol.endswith("USDT"):
                        tickers.append(
                            {
                                "symbol": symbol,
                                "lastPrice": price,
                                "priceChange": "0",
                                "priceChangePercent": "0",
                                "quoteVolume": "1000000",  # Default for fallback
                                "highPrice": price,
                                "lowPrice": price,
                            }
                        )
                return tickers
        except Exception as e:
            logger.warning(f"Redis stats read failed, using REST fallback: {e}")
        # REST Fallback
        public_service = BinanceTradingService("", "")
        top_tickers = await public_service.get_all_tickers()
        if top_tickers:
            return [
                {
                    "symbol": t["symbol"],
                    "lastPrice": t["price"],
                    "priceChange": "0",
                    "priceChangePercent": "0",
                    "quoteVolume": "1000000",
                    "highPrice": t["price"],
                    "lowPrice": t["price"],
                }
                for t in top_tickers
                if t["symbol"].endswith("USDT")
            ]
        return []
    async def fetch_candles(
        self, symbol: str, interval: str = "1h", limit: int = 100
    ) -> pd.DataFrame:
        """Fetch OHLCV candles from Redis or REST fallback"""
        try:
            redis = await get_redis_client()
            redis_key = f"klines:{symbol.upper()}:{interval}:history"
            klines_json = await redis.lrange(redis_key, -limit, -1)
            if klines_json and len(klines_json) >= 10:
                klines = [json.loads(k) for k in klines_json]
                df = pd.DataFrame(
                    [
                        {
                            "time": int(k["open_time"] / 1000),
                            "open": Decimal(str(k["open"])),
                            "high": Decimal(str(k["high"])),
                            "low": Decimal(str(k["low"])),
                            "close": Decimal(str(k["close"])),
                            "volume": Decimal(str(k["volume"])),
                            "close_time": int(k["close_time"] / 1000),
                            "q_vol": k.get("quote_volume", 0),
                            "trades": k.get("trades", 0),
                            "tb_base": 0,
                            "tb_quote": 0,
                            "ignore": 0,
                        }
                        for k in klines
                    ]
                )
                return df
        except Exception as e:
            logger.warning(f"Redis candles read failed for {symbol}: {e}")
        # REST Fallback
        public_service = BinanceTradingService("", "")
        klines_raw = await public_service.get_klines(symbol, interval, limit)
        if klines_raw:
            df = pd.DataFrame(
                [
                    {
                        "time": int(k[0] / 1000),
                        "open": Decimal(str(k[1])),
                        "high": Decimal(str(k[2])), # TODO: Extract Magic Number to Constant
                        "low": Decimal(str(k[3])), # TODO: Extract Magic Number to Constant
                        "close": Decimal(str(k[4])), # TODO: Extract Magic Number to Constant
                        "volume": Decimal(str(k[5])), # TODO: Extract Magic Number to Constant
                        "close_time": int(k[6] / 1000), # TODO: Extract Magic Number to Constant
                        "q_vol": Decimal(str(k[7])), # TODO: Extract Magic Number to Constant
                        "trades": int(k[8]), # TODO: Extract Magic Number to Constant
                        "tb_base": Decimal(str(k[9])), # TODO: Extract Magic Number to Constant
                        "tb_quote": Decimal(str(k[10])),
                        "ignore": 0,
                    }
                    for k in klines_raw
                ]
            )
            return df
        return pd.DataFrame()
    async def get_price(self, symbol: str) -> Optional[float]:
        try:
            redis = await get_redis_client()
            price = await redis.hget("market_prices", symbol)
            if price:
                return Decimal(str(price))
        except Exception as e:  # nosec B110
            logger.debug(f"Handled exception: {e}")
        # REST Fallback for single symbol
        public_service = BinanceTradingService("", "")
        # Use get_all_tickers but filter (not efficient but reuse existing)
        # Or add get_price to BinanceTradingService
        tickers = await public_service.get_all_tickers()
        for t in tickers:
            if t["symbol"] == symbol:
                return Decimal(str(t["price"]))
        return None
    async def get_all_prices(self) -> Dict[str, float]:
        try:
            redis = await get_redis_client()
            prices = await redis.hgetall("market_prices")
            if prices:
                return {k: Decimal(str(v)) for k, v in prices.items()}
        except Exception as e:  # nosec B110
            logger.debug(f"Handled exception: {e}")
        public_service = BinanceTradingService("", "")
        tickers = await public_service.get_all_tickers()
        return {
            t["symbol"]: Decimal(str(t["price"]))
            for t in tickers
            if t["symbol"].endswith("USDT")
        }
# Singleton instance
_market_data_service = MarketDataService()