import logging
import httpx
import asyncio
from typing import List, Dict, Any, Optional
from decimal import Decimal
import time

logger = logging.getLogger("market-data-service")

class MarketDataService:
    """
    Service for fetching market data (Tickers, Klines, OrderBook).
    Uses Binance Public API.
    """
    BASE_URL = "https://api.binance.com/api/v3"

    def __init__(self):
        self.client = httpx.AsyncClient(timeout=10.0)

    async def get_ticker(self, symbol: str) -> Dict[str, Any]:
        """Get 24hr ticker price change statistics."""
        try:
            resp = await self.client.get(f"{self.BASE_URL}/ticker/24hr", params={"symbol": symbol})
            resp.raise_for_status()
            return resp.json()
        except Exception as e:
            logger.error(f"Failed to fetch ticker for {symbol}: {e}")
            return {}

    async def get_price(self, symbol: str) -> float:
        """Get current price."""
        try:
            resp = await self.client.get(f"{self.BASE_URL}/ticker/price", params={"symbol": symbol})
            resp.raise_for_status()
            data = resp.json()
            return float(data["price"])
        except Exception as e:
            logger.error(f"Failed to fetch price for {symbol}: {e}")
            return 0.0

    async def get_klines(self, symbol: str, interval: str, limit: int = 100) -> List[List[Any]]:
        """
        Get kline/candlestick data.
        [
            [
                1499040000000,      // Open time
                "0.01634790",       // Open
                "0.80000000",       // High
                "0.01575800",       // Low
                "0.01577100",       // Close
                "148976.11500000",  // Volume
                1499644799999,      // Close time
                "2434.19055334",    // Quote asset volume
                308,                // Number of trades
                "1756.87402397",    // Taker buy base asset volume
                "28.46694368",      // Taker buy quote asset volume
                "0"                 // Ignore.
            ]
        ]
        """
        try:
            params = {"symbol": symbol, "interval": interval, "limit": limit}
            resp = await self.client.get(f"{self.BASE_URL}/klines", params=params)
            resp.raise_for_status()
            return resp.json()
        except Exception as e:
            logger.error(f"Failed to fetch klines for {symbol}: {e}")
            return []

    async def get_order_book(self, symbol: str, limit: int = 10) -> Dict[str, Any]:
        """Get order book depth."""
        try:
            params = {"symbol": symbol, "limit": limit}
            resp = await self.client.get(f"{self.BASE_URL}/depth", params=params)
            resp.raise_for_status()
            return resp.json()
        except Exception as e:
            logger.error(f"Failed to fetch depth for {symbol}: {e}")
            return {}

    async def close(self):
        await self.client.aclose()

# Singleton
_market_service = None

def get_market_data_service():
    global _market_service
    if _market_service is None:
        _market_service = MarketDataService()
    return _market_service
