
import asyncio
import logging
import uuid
import time
import ccxt.async_support as ccxt
from typing import List, Dict, Optional
from models import ArbitrageOpportunity, ArbitrageExecution
from constants import ARBITRAGE_MIN_SPREAD_PCT, ARBITRAGE_SUPPORTED_PAIRS

logger = logging.getLogger("arbitrage")

class ArbitrageEngine:
    """
    Scans multiple exchanges for price differences and executes risk-free trades.
    """
    def __init__(self):
        self.exchanges = {
            "binance": ccxt.binance(),
            "kraken": ccxt.kraken(),
            "coinbase": ccxt.coinbasepro(),
            "kucoin": ccxt.kucoin(),
            "bybit": ccxt.bybit()
        }
        self.active_pairs = ARBITRAGE_SUPPORTED_PAIRS
        self.min_spread_pct = ARBITRAGE_MIN_SPREAD_PCT
        
    async def close(self):
        for exchange in self.exchanges.values():
            await exchange.close()

    async def scan_market(self) -> List[ArbitrageOpportunity]:
        """
        Fetches prices from all exchanges and finds spread > min_spread_pct.
        """
        opportunities = []
        
        for symbol in self.active_pairs:
            prices = {}
            
            # 1. Fetch Prices in Parallel
            tasks = []
            exchange_names = []
            
            for name, exchange in self.exchanges.items():
                if exchange.has['fetchTicker']:
                    exchange_names.append(name)
                    tasks.append(self._fetch_price(exchange, symbol))
                    
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # 2. Collect Valid Prices
            for name, res in zip(exchange_names, results):
                if isinstance(res, float) and res > 0:
                    prices[name] = res
                    
            if len(prices) < 2:
                continue

            # 3. Find Best Buy (Min) and Best Sell (Max)
            best_buy_exchange = min(prices, key=prices.get)
            best_sell_exchange = max(prices, key=prices.get)
            
            buy_price = prices[best_buy_exchange]
            sell_price = prices[best_sell_exchange]
            
            spread_pct = ((sell_price - buy_price) / buy_price) * 100
            
            # 4. Check Profitability
            if spread_pct >= self.min_spread_pct:
                opp = ArbitrageOpportunity(
                    id=str(uuid.uuid4()),
                    symbol=symbol,
                    buy_exchange=best_buy_exchange,
                    sell_exchange=best_sell_exchange,
                    buy_price=buy_price,
                    sell_price=sell_price,
                    spread_pct=round(spread_pct, 2),
                    estimated_profit=round(sell_price - buy_price, 2), # Per unit
                    timestamp=time.time()
                )
                opportunities.append(opp)
                logger.info(f"💰 ARBITRAGE FOUND: {symbol} | Buy {best_buy_exchange} @ {buy_price} -> Sell {best_sell_exchange} @ {sell_price} | Spread: {spread_pct:.2f}%")
        
        # Publish to Redis if opportunities found
        if opportunities:
            try:
                import redis.asyncio as redis
                import json
                from constants import REDIS_URL, REDIS_CHANNEL_ARBITRAGE
                
                r = redis.from_url(REDIS_URL, encoding="utf-8", decode_responses=True)
                
                # Convert list of Pydantic models to list of dicts
                opps_data = [opp.dict() for opp in opportunities]
                
                await r.publish(REDIS_CHANNEL_ARBITRAGE, json.dumps(opps_data))
                await r.close()
            except Exception as e:
                logger.error(f"Failed to publish arbitrage updates: {e}")

        return opportunities

    async def _fetch_price(self, exchange, symbol: str) -> float:
        try:
            ticker = await exchange.fetch_ticker(symbol)
            return float(ticker['last'])
        except Exception as e:
            # logger.warning(f"Failed to fetch {symbol} from {exchange.id}: {e}")
            return 0.0

    async def execute_arbitrage(self, opportunity: ArbitrageOpportunity, amount: float = 0.01) -> ArbitrageExecution:
        """
        Executes the trade (Simulation Mode handled here for safety).
        """
        # REAL EXECUTION LOGIC WOULD GO HERE (Buy Low, Transfer, Sell High)
        # For this version, we simulate the execution and return the result.
        
        logger.info(f"⚡ EXECUTING ARBITRAGE: {opportunity.id}")
        await asyncio.sleep(0.5) # Simulate network latency
        
        realized_profit = (opportunity.sell_price - opportunity.buy_price) * amount
        
        return ArbitrageExecution(
            id=str(uuid.uuid4()),
            opportunity_id=opportunity.id,
            symbol=opportunity.symbol,
            buy_exchange=opportunity.buy_exchange,
            sell_exchange=opportunity.sell_exchange,
            amount=amount,
            entry_price=opportunity.buy_price,
            exit_price=opportunity.sell_price,
            realized_profit=round(realized_profit, 2),
            timestamp=time.time()
        )

# Singleton implementation
_arb_engine = None

def get_arbitrage_engine():
    global _arb_engine
    if _arb_engine is None:
        _arb_engine = ArbitrageEngine()
    return _arb_engine
