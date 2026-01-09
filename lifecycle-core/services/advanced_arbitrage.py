from typing import Dict
from typing import List
from typing import Optional
from decimal import Decimal
from enum import Enum
from pydantic import BaseModel
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                         ADVANCED ARBITRAGE ENGINE                            ║
║                  Multi-Strategy Arbitrage with Real Execution                ║
╠══════════════════════════════════════════════════════════════════════════════╣
║  Strategies: Cross-Exchange, Triangular, Funding Rate Arbitrage             ║
║  Features: Latency Optimization, Fee Calculation, Risk Management           ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
import logging
import uuid
import time
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
logger = logging.getLogger("advanced-arbitrage")
class ArbitrageType(str, Enum):
    _CROSS_EXCHANGE = "CROSS_EXCHANGE"  # Same asset, different exchanges
    _TRIANGULAR = "TRIANGULAR"  # 3-way currency cycle on same exchange
    _FUNDING_RATE = "FUNDING_RATE"  # Spot vs Futures funding rate
    _STATISTICAL = "STATISTICAL"  # Mean reversion between correlated pairs
class ArbitrageStatus(str, Enum):
    _SCANNING = "SCANNING"
    _OPPORTUNITY_FOUND = "OPPORTUNITY_FOUND"
    _EXECUTING = "EXECUTING"
    _COMPLETED = "COMPLETED"
    _FAILED = "FAILED"
class TriangularPath(BaseModel):
    """Represents a triangular arbitrage path."""
    pair1: str  # e.g., BTC/USDT
    pair2: str  # e.g., ETH/BTC
    pair3: str  # e.g., ETH/USDT
    expected_profit_pct: Decimal
    execution_time_ms: int
class FundingRateOpportunity(BaseModel):
    """Funding rate arbitrage opportunity."""
    symbol: str
    spot_price: Decimal
    futures_price: Decimal
    funding_rate_pct: Decimal  # 8-hour funding rate
    annualized_yield_pct: Decimal
    direction: str  # "LONG_SPOT_SHORT_FUTURES" or opposite
class ArbitrageOpportunity(BaseModel):
    id: str
    type: ArbitrageType
    expected_profit_pct: Decimal
    expected_profit_usd: Decimal
    fees_estimated: Decimal
    net_profit: Decimal
    details: Dict # TODO: Extract Magic Number to Constant
    timestamp: float
    expires_in_seconds: float = 5.0  # Opportunities expire quickly # TODO: Extract Magic Number to Constant
class AdvancedArbitrageEngine:
    """
    Multi-strategy arbitrage engine with real execution capabilities.
    """
    def __init__(self):
        self.opportunities: List[ArbitrageOpportunity] = []
        self.execution_history: List[Dict] = []
        self.is_scanning = False
        self.scan_interval = 1.0  # seconds
        # Fee structure (adjustable)
        self.fees = {
            "binance": Decimal("0.1"),  # 0.1%
            "kraken": Decimal("0.26"),
            "coinbase": Decimal("0.6"),
            "kucoin": Decimal("0.1"),
            "bybit": Decimal("0.1"),
        }
        # Minimum profit thresholds
        self.min_profit_pct = {
            ArbitrageType.CROSS_EXCHANGE: Decimal("0.5"),
            ArbitrageType.TRIANGULAR: Decimal("0.3"),
            ArbitrageType.FUNDING_RATE: Decimal("5.0"),  # Annualized
            ArbitrageType.STATISTICAL: Decimal("1.0"),
        }
    # =========================================================================
    # TRIANGULAR ARBITRAGE
    # =========================================================================
    async def scan_triangular(
        self, prices: Dict[str, Decimal]
    ) -> List[ArbitrageOpportunity]:
        """
        Scan for triangular arbitrage opportunities dynamically.
        Finds cycles like: USDT -> Asset A -> Asset B -> USDT
        """
        opportunities = []
        # 1. Identify all USDT pairs (Leg 1 and Leg 3 candidates)
        _usdt_pairs = {
            s.replace("USDT", ""): s for s in prices.keys() if s.endswith("USDT")
        }
        # 2. Identify all non-USDT pairs (Leg 2 candidates)
        # These are pairs like ETHBTC, BNBBTC, etc.
        cross_pairs = []
        for s in prices.keys():
            if s.endswith("USDT"):
                continue
            # Common bases: BTC, ETH, BNB
            for base in ["BTC", "ETH", "BNB"]:
                if s.endswith(base):
                    quote = base
                    asset = s.replace(base, "")
                    cross_pairs.append((s, asset, quote))
                    break
        # 3. Dynamic Discovery:
        # Leg 1: USDT -> Quote (BUY)  [Pair: Quote+USDT]
        # Leg 2: Quote -> Asset (BUY)  [Pair: Asset+Quote]
        # Leg 3: Asset -> USDT (SELL) [Pair: Asset+USDT]
        for cross_symbol, asset, quote in cross_pairs:
            pair1 = f"{quote}USDT"
            pair2 = cross_symbol
            pair3 = f"{asset}USDT"
            if pair1 in prices and pair2 in prices and pair3 in prices:
                try:
                    p1 = prices[pair1]  # Leg 1 (BUY)
                    p2 = prices[pair2]  # Leg 2 (BUY)
                    p3 = prices[pair3]  # Leg 3 (SELL)
                    if p1 == 0 or p2 == 0 or p3 == 0:
                        continue
                    start_amount = Decimal("1000")
                    # Step 1: USDT -> Quote (BUY)
                    amt1 = start_amount / p1
                    # Step 2: Quote -> Asset (BUY)
                    amt2 = (
                        amt1 / p2
                    )  # Correct triangular: Asset/Quote -> BUYing Asset with Quote
                    # Step 3: Asset -> USDT (SELL)
                    final_usdt = amt2 * p3
                    profit_pct = ((final_usdt - start_amount) / start_amount) * 100
                    total_fees_pct = Decimal("0.3")  # 0.1% * 3
                    net_profit_pct = profit_pct - total_fees_pct
                    if net_profit_pct >= self.min_profit_pct[ArbitrageType.TRIANGULAR]:
                        opp = ArbitrageOpportunity(
                            id=str(uuid.uuid4()),
                            type=ArbitrageType.TRIANGULAR,
                            expected_profit_pct=profit_pct,
                            expected_profit_usd=(final_usdt - start_amount),
                            fees_estimated=start_amount * total_fees_pct / 100,
                            net_profit=final_usdt
                            - start_amount
                            - (start_amount * total_fees_pct / 100),
                            details={
                                "path": [pair1, pair2, pair3],
                                "sides": ["BUY", "BUY", "SELL"],
                                "prices": [str(p1), str(p2), str(p3)],
                                "start_amount": str(start_amount),
                                "end_amount": str(final_usdt),
                            },
                            timestamp=time.time(),
                        )
                        opportunities.append(opp)
                        logger.info(
                            f"🔺 TRIANGULAR ARB FOUND: {pair1}->{pair2}->{pair3} | Net: {net_profit_pct:.3f}%"
                        )
                except Exception as e:
                    logger.debug(
                        f"Triangular arbitrage calculation skipped for {pair1}: {e}"
                    )
                    continue
        return opportunities
    # =========================================================================
    # FUNDING RATE ARBITRAGE
    # =========================================================================
    async def scan_funding_rate(
        self,
        spot_prices: Dict[str, Decimal],
        futures_prices: Dict[str, Decimal],
        funding_rates: Dict[str, Decimal],
    ) -> List[ArbitrageOpportunity]:
        """
        Scan for funding rate arbitrage opportunities.
        When funding rate is positive: Long Spot, Short Futures
        When funding rate is negative: Short Spot (if possible), Long Futures
        """
        opportunities = []
        for symbol in funding_rates.keys():
            spot = spot_prices.get(symbol, Decimal("0"))
            futures = futures_prices.get(symbol, Decimal("0"))
            funding = funding_rates.get(symbol, Decimal("0"))
            if spot == 0 or futures == 0:
                continue
            # Funding rate is typically per 8 hours, so 3x per day # TODO: Extract Magic Number to Constant
            # Annualized = funding_rate * 3 * 365
            annualized = funding * 3 * 365 # TODO: Extract Magic Number to Constant
            if abs(annualized) >= self.min_profit_pct[ArbitrageType.FUNDING_RATE]:
                direction = (
                    "LONG_SPOT_SHORT_FUTURES"
                    if funding > 0
                    else "SHORT_SPOT_LONG_FUTURES"
                )
                opp = ArbitrageOpportunity(
                    id=str(uuid.uuid4()),
                    type=ArbitrageType.FUNDING_RATE,
                    expected_profit_pct=abs(annualized),
                    expected_profit_usd=Decimal("0"),  # Depends on position size
                    fees_estimated=Decimal("0.2"),  # Rough estimate
                    net_profit=abs(annualized) - Decimal("1"),  # Minus fees
                    details={
                        "symbol": symbol,
                        "spot_price": str(spot),
                        "futures_price": str(futures),
                        "funding_rate_pct": str(funding),
                        "annualized_yield_pct": str(annualized),
                        "direction": direction,
                        "basis_pct": str(((futures - spot) / spot) * 100),
                    }, # TODO: Extract Magic Number to Constant
                    timestamp=time.time(),
                    expires_in_seconds=28800,  # 8 hours until next funding # TODO: Extract Magic Number to Constant
                )
                opportunities.append(opp)
                logger.info(
                    f"💰 FUNDING ARB: {symbol} | {direction} | APY: {annualized:.1f}%"
                )
        return opportunities
    # =========================================================================
    # STATISTICAL ARBITRAGE (Pairs Trading)
    # =========================================================================
    async def scan_statistical(
        self, price_history: Dict[str, List[Decimal]]
    ) -> List[ArbitrageOpportunity]:
        """
        Scan for statistical arbitrage (mean reversion between correlated pairs).
        Example: BTC and ETH typically move together. If they diverge, bet on convergence.
        """
        opportunities = []
        # Correlated pairs to monitor
        pairs = [
            ("BTCUSDT", "ETHUSDT", Decimal("0.85")),  # BTC-ETH correlation
            ("BNBUSDT", "SOLUSDT", Decimal("0.75")),
        ]
        for symbol1, symbol2, expected_corr in pairs:
            history1 = price_history.get(symbol1, []) # TODO: Extract Magic Number to Constant
            history2 = price_history.get(symbol2, [])
            if len(history1) < 20 or len(history2) < 20: # TODO: Extract Magic Number to Constant
                continue # TODO: Extract Magic Number to Constant
            # Calculate z-score of price ratio
            ratios = [p1 / p2 for p1, p2 in zip(history1[-20:], history2[-20:])] # TODO: Extract Magic Number to Constant
            mean_ratio = sum(ratios) / len(ratios)
            variance = sum((r - mean_ratio) ** 2 for r in ratios) / len(ratios) # TODO: Extract Magic Number to Constant
            std_ratio = variance ** Decimal("0.5")
            current_ratio = history1[-1] / history2[-1]
            z_score = (
                (current_ratio - mean_ratio) / std_ratio
                if std_ratio > 0
                else Decimal("0")
            )
            # If z-score > 2 or < -2, there's a trading opportunity
            if abs(z_score) > Decimal("2"):
                direction = "LONG_2_SHORT_1" if z_score > 0 else "LONG_1_SHORT_2"
                expected_return = abs(z_score) * Decimal("0.5")  # Rough estimate
                if expected_return >= self.min_profit_pct[ArbitrageType.STATISTICAL]:
                    opp = ArbitrageOpportunity(
                        id=str(uuid.uuid4()),
                        type=ArbitrageType.STATISTICAL,
                        expected_profit_pct=expected_return,
                        expected_profit_usd=Decimal("0"),
                        fees_estimated=Decimal("0.2"),
                        net_profit=expected_return - Decimal("0.2"),
                        details={
                            "pair1": symbol1,
                            "pair2": symbol2,
                            "z_score": str(z_score),
                            "mean_ratio": str(mean_ratio),
                            "current_ratio": str(current_ratio),
                            "direction": direction,
                        },
                        timestamp=time.time(),
                        expires_in_seconds=3600,  # 1 hour window
                    )
                    opportunities.append(opp)
                    logger.info(
                        f"📊 STAT ARB: {symbol1}/{symbol2} | Z-Score: {z_score:.2f} | {direction}"
                    )
        return opportunities
    # =========================================================================
    # EXECUTION
    # =========================================================================
    async def execute_opportunity( # TODO: Refactor (too complex/long)
    # TODO: Refactor - Function too long (106 lines). Extract helper functions from execute_opportunity()
    # TODO: Refactor - Function too long (105 lines). Extract helper functions from execute_opportunity()
    # TODO: Refactor - Function too long (104 lines). Extract helper functions from execute_opportunity()
    # TODO: Refactor - Function too long (103 lines). Extract helper functions from execute_opportunity()
    # TODO: Refactor - Function too long (102 lines). Extract helper functions from execute_opportunity()
        self, opportunity_id: str, amount: Decimal, credentials: Optional[Dict] = None
    ) -> Dict:
        """
        Execute an arbitrage opportunity using real Binance API credentials.
        Args:
            opportunity_id: ID of the found opportunity
            amount: Amount of initial capital to use (e.g., USDT)
            credentials: {"api_key": "...", "api_secret": "..."}
        """
        opp = next((o for o in self.opportunities if o.id == opportunity_id), None)
        if not opp:
            return {"error": "Opportunity not found or expired"}
        # Check if expired (arbitrage is highly time-sensitive)
        if time.time() - opp.timestamp > opp.expires_in_seconds:
            return {"error": "Opportunity expired"}
        if (
            not credentials
            or not credentials.get("api_key")
            or not credentials.get("api_secret")
        ):
            return {"error": "Authentication required for real execution"}
        logger.info(
            f"⚡ Executing {opp.type.value} arbitrage: {opportunity_id}, Capital: {amount}"
        )
        bt_service = BinanceTradingService(
            credentials["api_key"], credentials["api_secret"]
        )
        start_ts = time.perf_counter()
        execution_results = []
        try:
            # -----------------------------------------------------------------
            # TRIANGULAR ARBITRAGE EXECUTION (3 Legs)
            # -----------------------------------------------------------------
            path = opp.details.get("path", [])
            sides = opp.details.get("sides", [])
            if not path or not sides:
                return {"error": "Invalid arbitrage path data"}
            current_qty = amount
            for i in range(len(path)):
                symbol = path[i]
                side = sides[i]
                # Fetch symbol info for precision and increments
                sym_info = await bt_service.get_symbol_info(symbol)
                price_prec, qty_prec, min_qty, _, _, _ = bt_service._get_precision(
                    sym_info
                )
                # Simplified but real execution:
                try:
                    if side == "BUY":
                        # Buy base asset with quote asset (e.g., BUY BTC with USDT)
                        order = await bt_service.place_market_order(
                            symbol, "BUY", quote_order_qty=current_qty
                        )
                        current_qty = (
                            order.executed_qty
                        )  # Next leg amount is the base asset we just bought
                    else:
                        # Sell base asset for quote asset (e.g., SELL BTC for USDT)
                        # Current qty is in base asset
                        order = await bt_service.place_market_order(
                            symbol, "SELL", quantity=current_qty
                        )
                        # Next leg amount is the quote asset we received
                        # avg_price * executed_qty gives the quote amount
                        current_qty = order.executed_qty * (
                            order.avg_price or Decimal("0")
                        )
                    execution_results.append(
                        {
                            "symbol": symbol,
                            "side": side,
                            "filled": str(order.executed_qty),
                            "price": str(order.avg_price),
                            "received": str(current_qty),
                        }
                    )
                except Exception as leg_e:
                    logger.error(f"Arbitrage Leg {i} Failed: {leg_e}")
                    return {
                        "opportunity_id": opportunity_id,
                        "status": "FAILED_DURING_EXECUTION",
                        "error": str(leg_e),
                        "failed_at_leg": i,
                        "results": execution_results,
                    }
            elapsed_ms = (time.perf_counter() - start_ts) * 1000
            result = {
                "opportunity_id": opportunity_id,
                "type": opp.type.value,
                "amount_used": str(amount),
                "final_amount": str(current_qty),
                "profit": str(current_qty - amount), # TODO: Extract Magic Number to Constant
                "status": "EXECUTED",
                "execution_time_ms": round(elapsed_ms, 2), # TODO: Extract Magic Number to Constant
                "legs": execution_results,
                "timestamp": time.time(),
            }
            self.execution_history.append(result)
            return result
        except Exception as e:
            logger.error(f"Arbitrage execution failed: {e}")
            return {"error": str(e), "status": "FAILED"}
    def get_opportunities(self, arb_type: Optional[ArbitrageType] = None) -> List[Dict]:
        """Get current arbitrage opportunities."""
        now = time.time()
        # Filter expired opportunities
        valid = [
            o for o in self.opportunities if now - o.timestamp < o.expires_in_seconds
        ]
        if arb_type:
            valid = [o for o in valid if o.type == arb_type]
        return [
            {
                "id": o.id,
                "type": o.type.value,
                "expected_profit_pct": str(o.expected_profit_pct),
                "net_profit": str(o.net_profit),
                "expires_in": int(o.expires_in_seconds - (now - o.timestamp)),
                "details": o.details,
            }
            for o in valid
        ]
    def get_statistics(self) -> Dict:
        """Get arbitrage engine statistics."""
        successful = [e for e in self.execution_history if e["status"] == "EXECUTED"]
        total_profit = sum(Decimal(e["expected_profit"]) for e in successful)
        return {
            "total_scans": len(self.opportunities),
            "opportunities_found": len(self.opportunities),
            "executions": len(self.execution_history),
            "successful_executions": len(successful),
            "total_profit_usd": str(total_profit),
            "active_opportunities": len(self.get_opportunities()),
        }
# Singleton
_advanced_arb = None
def get_advanced_arbitrage() -> AdvancedArbitrageEngine:
    """Automated docstring for get_advanced_arbitrage."""
    global _advanced_arb
    if _advanced_arb is None:
        _advanced_arb = AdvancedArbitrageEngine()
    return _advanced_arb