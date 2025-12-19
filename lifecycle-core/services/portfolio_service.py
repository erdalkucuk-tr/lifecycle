"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                    PORTFOLIO MANAGEMENT SERVICE                              ║
║              Complete Portfolio Tracking with P&L Analysis                   ║
╠══════════════════════════════════════════════════════════════════════════════╣
║  Features: Balance Tracking, P&L Calculation, Performance Metrics           ║
║  Real-time: Current valuations, Historical tracking                          ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
import logging
import time
from decimal import Decimal
from typing import Dict, List, Optional
from datetime import datetime, timedelta
from pydantic import BaseModel
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger("portfolio")

class AssetBalance(BaseModel):
    """Single asset balance with valuation."""
    asset: str
    quantity: Decimal
    avg_cost: Decimal
    current_price: Decimal
    current_value: Decimal
    unrealized_pnl: Decimal
    unrealized_pnl_pct: Decimal
    allocation_pct: Decimal

class PortfolioSummary(BaseModel):
    """Complete portfolio overview."""
    total_value_usd: Decimal
    total_cost_basis: Decimal
    total_unrealized_pnl: Decimal
    total_realized_pnl: Decimal
    total_pnl_pct: Decimal
    assets: List[AssetBalance]
    last_updated: datetime

class TradeRecord(BaseModel):
    """Individual trade for P&L tracking."""
    id: str
    symbol: str
    side: str
    quantity: Decimal
    price: Decimal
    total: Decimal
    commission: Decimal
    realized_pnl: Optional[Decimal] = None
    timestamp: datetime

class PortfolioService:
    """
    Advanced Portfolio Management with P&L tracking.
    """
    
    def __init__(self):
        # In-memory tracking (Production: Use DB)
        self.positions: Dict[int, Dict[str, Dict]] = {}  # user_id -> asset -> position
        self.trades: Dict[int, List[TradeRecord]] = {}   # user_id -> trades
        self.realized_pnl: Dict[int, Decimal] = {}       # user_id -> total realized P&L
        
        # Initialize demo data
        self._init_demo_data()
    
    def _init_demo_data(self):
        """Initialize with demo portfolio data."""
        demo_user_id = 1
        
        self.positions[demo_user_id] = {
            "BTC": {
                "quantity": Decimal("0.5"),
                "avg_cost": Decimal("42000"),
                "total_cost": Decimal("21000")
            },
            "ETH": {
                "quantity": Decimal("3.0"),
                "avg_cost": Decimal("2200"),
                "total_cost": Decimal("6600")
            },
            "SOL": {
                "quantity": Decimal("50.0"),
                "avg_cost": Decimal("95"),
                "total_cost": Decimal("4750")
            },
            "USDT": {
                "quantity": Decimal("5000"),
                "avg_cost": Decimal("1"),
                "total_cost": Decimal("5000")
            }
        }
        
        self.realized_pnl[demo_user_id] = Decimal("1250.50")
        
        # Demo trades
        self.trades[demo_user_id] = [
            TradeRecord(
                id="TRADE001",
                symbol="BTCUSDT",
                side="BUY",
                quantity=Decimal("0.3"),
                price=Decimal("41500"),
                total=Decimal("12450"),
                commission=Decimal("12.45"),
                timestamp=datetime.utcnow() - timedelta(days=5)
            ),
            TradeRecord(
                id="TRADE002",
                symbol="BTCUSDT",
                side="BUY",
                quantity=Decimal("0.2"),
                price=Decimal("42750"),
                total=Decimal("8550"),
                commission=Decimal("8.55"),
                timestamp=datetime.utcnow() - timedelta(days=3)
            ),
            TradeRecord(
                id="TRADE003",
                symbol="ETHUSDT",
                side="BUY",
                quantity=Decimal("3.0"),
                price=Decimal("2200"),
                total=Decimal("6600"),
                commission=Decimal("6.60"),
                timestamp=datetime.utcnow() - timedelta(days=2)
            ),
            TradeRecord(
                id="TRADE004",
                symbol="SOLUSDT",
                side="BUY",
                quantity=Decimal("50"),
                price=Decimal("95"),
                total=Decimal("4750"),
                commission=Decimal("4.75"),
                timestamp=datetime.utcnow() - timedelta(days=1)
            ),
        ]
        
        logger.info("Portfolio demo data initialized")
    
    async def get_portfolio_summary(
        self, 
        user_id: int, 
        current_prices: Dict[str, Decimal]
    ) -> PortfolioSummary:
        """Get complete portfolio summary with P&L."""
        positions = self.positions.get(user_id, {})
        
        if not positions:
            return PortfolioSummary(
                total_value_usd=Decimal("0"),
                total_cost_basis=Decimal("0"),
                total_unrealized_pnl=Decimal("0"),
                total_realized_pnl=Decimal("0"),
                total_pnl_pct=Decimal("0"),
                assets=[],
                last_updated=datetime.utcnow()
            )
        
        assets = []
        total_value = Decimal("0")
        total_cost = Decimal("0")
        
        for asset, pos in positions.items():
            # Get current price (USDT = 1)
            if asset == "USDT":
                price = Decimal("1")
            else:
                price = current_prices.get(asset, Decimal("0"))
            
            quantity = pos["quantity"]
            avg_cost = pos["avg_cost"]
            cost_basis = pos["total_cost"]
            
            current_value = quantity * price
            unrealized_pnl = current_value - cost_basis
            unrealized_pnl_pct = (unrealized_pnl / cost_basis * 100) if cost_basis > 0 else Decimal("0")
            
            total_value += current_value
            total_cost += cost_basis
            
            assets.append(AssetBalance(
                asset=asset,
                quantity=quantity,
                avg_cost=avg_cost,
                current_price=price,
                current_value=current_value,
                unrealized_pnl=unrealized_pnl,
                unrealized_pnl_pct=unrealized_pnl_pct,
                allocation_pct=Decimal("0")  # Calculated after
            ))
        
        # Calculate allocation percentages
        for asset in assets:
            asset.allocation_pct = (asset.current_value / total_value * 100) if total_value > 0 else Decimal("0")
        
        # Sort by value (highest first)
        assets.sort(key=lambda x: x.current_value, reverse=True)
        
        total_unrealized = total_value - total_cost
        total_realized = self.realized_pnl.get(user_id, Decimal("0"))
        total_pnl = total_unrealized + total_realized
        total_pnl_pct = (total_pnl / total_cost * 100) if total_cost > 0 else Decimal("0")
        
        return PortfolioSummary(
            total_value_usd=total_value,
            total_cost_basis=total_cost,
            total_unrealized_pnl=total_unrealized,
            total_realized_pnl=total_realized,
            total_pnl_pct=total_pnl_pct,
            assets=assets,
            last_updated=datetime.utcnow()
        )
    
    async def record_trade(
        self,
        user_id: int,
        symbol: str,
        side: str,
        quantity: Decimal,
        price: Decimal,
        commission: Decimal = Decimal("0")
    ) -> TradeRecord:
        """Record a trade and update positions."""
        trade_id = f"TRADE{int(time.time())}"
        total = quantity * price
        
        # Extract asset from symbol
        asset = symbol.replace("USDT", "")
        
        # Initialize user positions if needed
        if user_id not in self.positions:
            self.positions[user_id] = {}
        if user_id not in self.trades:
            self.trades[user_id] = []
        if user_id not in self.realized_pnl:
            self.realized_pnl[user_id] = Decimal("0")
        
        positions = self.positions[user_id]
        realized_pnl = None
        
        if side == "BUY":
            # Update or create position
            if asset in positions:
                old_qty = positions[asset]["quantity"]
                old_cost = positions[asset]["total_cost"]
                new_qty = old_qty + quantity
                new_cost = old_cost + total
                positions[asset] = {
                    "quantity": new_qty,
                    "avg_cost": new_cost / new_qty,
                    "total_cost": new_cost
                }
            else:
                positions[asset] = {
                    "quantity": quantity,
                    "avg_cost": price,
                    "total_cost": total
                }
                
        elif side == "SELL":
            if asset in positions:
                pos = positions[asset]
                # Calculate realized P&L
                cost_per_unit = pos["avg_cost"]
                realized_pnl = (price - cost_per_unit) * quantity
                self.realized_pnl[user_id] += realized_pnl
                
                # Reduce position
                new_qty = pos["quantity"] - quantity
                if new_qty <= 0:
                    del positions[asset]
                else:
                    new_cost = new_qty * pos["avg_cost"]
                    positions[asset] = {
                        "quantity": new_qty,
                        "avg_cost": pos["avg_cost"],
                        "total_cost": new_cost
                    }
        
        # Create trade record
        trade = TradeRecord(
            id=trade_id,
            symbol=symbol,
            side=side,
            quantity=quantity,
            price=price,
            total=total,
            commission=commission,
            realized_pnl=realized_pnl,
            timestamp=datetime.utcnow()
        )
        
        self.trades[user_id].append(trade)
        logger.info(f"Trade recorded: {side} {quantity} {symbol} @ {price}")
        
        return trade
    
    def get_trade_history(self, user_id: int, limit: int = 50) -> List[TradeRecord]:
        """Get recent trade history."""
        trades = self.trades.get(user_id, [])
        return sorted(trades, key=lambda x: x.timestamp, reverse=True)[:limit]
    
    def get_realized_pnl(self, user_id: int) -> Decimal:
        """Get total realized P&L for user."""
        return self.realized_pnl.get(user_id, Decimal("0"))
    
    async def get_performance_metrics(
        self,
        user_id: int,
        current_prices: Dict[str, Decimal]
    ) -> Dict:
        """Get performance metrics."""
        summary = await self.get_portfolio_summary(user_id, current_prices)
        trades = self.get_trade_history(user_id, limit=1000)
        
        if not trades:
            return {
                "total_trades": 0,
                "win_rate": 0,
                "total_volume": "0",
                "avg_trade_size": "0",
                "best_trade": None,
                "worst_trade": None
            }
        
        # Calculate metrics
        winning_trades = [t for t in trades if t.realized_pnl and t.realized_pnl > 0]
        losing_trades = [t for t in trades if t.realized_pnl and t.realized_pnl < 0]
        
        win_rate = len(winning_trades) / len(trades) * 100 if trades else 0
        total_volume = sum(t.total for t in trades)
        avg_trade_size = total_volume / len(trades) if trades else Decimal("0")
        
        best_trade = max(trades, key=lambda t: t.realized_pnl or Decimal("0"))
        worst_trade = min(trades, key=lambda t: t.realized_pnl or Decimal("0"))
        
        return {
            "total_trades": len(trades),
            "winning_trades": len(winning_trades),
            "losing_trades": len(losing_trades),
            "win_rate": f"{win_rate:.1f}%",
            "total_volume": str(total_volume),
            "avg_trade_size": str(avg_trade_size),
            "total_realized_pnl": str(summary.total_realized_pnl),
            "total_unrealized_pnl": str(summary.total_unrealized_pnl),
            "total_pnl": str(summary.total_realized_pnl + summary.total_unrealized_pnl),
            "best_trade": {
                "symbol": best_trade.symbol,
                "pnl": str(best_trade.realized_pnl) if best_trade.realized_pnl else "N/A"
            } if best_trade else None,
            "worst_trade": {
                "symbol": worst_trade.symbol,
                "pnl": str(worst_trade.realized_pnl) if worst_trade.realized_pnl else "N/A"
            } if worst_trade else None
        }

# Singleton
_portfolio_service = None

def get_portfolio_service() -> PortfolioService:
    global _portfolio_service
    if _portfolio_service is None:
        _portfolio_service = PortfolioService()
    return _portfolio_service
