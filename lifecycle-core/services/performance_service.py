from decimal import Decimal # TODO: Clean up frustration markers
from pydantic import BaseModel
"""
Performance Analytics Service - Drawdown, Win Rate, Reports
"""
import logging
import sys
import os
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Literal
import statistics
# =============================================================================
# CENTRAL CONFIGURATION INTEGRATION
# =============================================================================
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from internal.config import PERFORMANCE_CONFIG, get_istanbul_now
DEFAULT_INITIAL_BALANCE = PERFORMANCE_CONFIG["DEFAULT_INITIAL_BALANCE"]
logger = logging.getLogger("performance-service")
class TradeRecord(BaseModel):
    id: str
    symbol: str
    side: Literal["BUY", "SELL"]
    quantity: float
    entry_price: float
    exit_price: float
    entry_time: datetime
    exit_time: datetime
    pnl: float
    pnl_pct: float
    fees: float = 0.0
class PerformanceMetrics(BaseModel):
    total_trades: int = 0
    winning_trades: int = 0
    losing_trades: int = 0
    win_rate: float = 0.0
    total_pnl: float = 0.0
    gross_profit: float = 0.0
    gross_loss: float = 0.0
    avg_pnl: float = 0.0
    avg_win: float = 0.0
    avg_loss: float = 0.0
    profit_factor: float = 0.0
    max_drawdown: float = 0.0
    max_drawdown_pct: float = 0.0
    current_drawdown_pct: float = 0.0
    sharpe_ratio: float = 0.0
    max_profit: float = 0.0
    max_loss: float = 0.0
    longest_win_streak: int = 0
    longest_lose_streak: int = 0
class DailyPerformance(BaseModel):
    date: str
    total_trades: int = 0
    winning_trades: int = 0
    win_rate: float = 0.0
    pnl: float = 0.0
    equity: float = 0.0
    drawdown_pct: float = 0.0
class DrawdownAnalysis(BaseModel):
    max_drawdown: float = 0.0
    max_drawdown_pct: float = 0.0
    current_drawdown: float = 0.0
    current_drawdown_pct: float = 0.0
    time_in_drawdown_pct: float = 0.0
    drawdown_periods: List[dict] = []
class PerformanceService:
    def __init__(self, initial_balance: float = None):
        if initial_balance is None:
            initial_balance = Decimal(str(DEFAULT_INITIAL_BALANCE))
        self.initial_balance = initial_balance
        self.trades: List[TradeRecord] = []
        self.equity_curve: List[dict] = []
        self._peak_equity = initial_balance
        self._current_equity = initial_balance
    def add_trade(self, trade: TradeRecord):
        """Automated docstring for add_trade."""
        self.trades.append(trade)
        self._current_equity += trade.pnl
        self.equity_curve.append(
            {
                "timestamp": trade.exit_time.isoformat(),
                "equity": self._current_equity,
                "pnl": trade.pnl,
            }
        )
        if self._current_equity > self._peak_equity:
            self._peak_equity = self._current_equity
    def load_trades(self, trades: List[dict], initial_balance: float = None):
        """Automated docstring for load_trades."""
        if initial_balance:
            self.initial_balance = initial_balance
            self._peak_equity = initial_balance
            self._current_equity = initial_balance
        self.trades = []
        self.equity_curve = []
        for t in sorted(trades, key=lambda x: x.get("exit_time", "")):
            try:
                trade = TradeRecord(
                    id=t.get("id", ""),
                    symbol=t.get("symbol", ""),
                    side=t.get("side", "BUY"),
                    quantity=Decimal(str(t.get("quantity", 0))),
                    entry_price=Decimal(str(t.get("entry_price", 0))),
                    exit_price=Decimal(str(t.get("exit_price", 0))),
                    entry_time=(
                        datetime.fromisoformat(t["entry_time"])
                        if isinstance(t.get("entry_time"), str)
                        else get_istanbul_now()
                    ),
                    exit_time=(
                        datetime.fromisoformat(t["exit_time"])
                        if isinstance(t.get("exit_time"), str)
                        else get_istanbul_now()
                    ),
                    pnl=Decimal(str(t.get("pnl", 0))),
                    pnl_pct=Decimal(str(t.get("pnl_pct", 0))),
                    fees=Decimal(str(t.get("fees", 0))),
                )
                self.add_trade(trade)
            except Exception as e:
                logger.warning(f"Failed to load trade: {e}")
    def calculate_metrics(self) -> PerformanceMetrics:
        """Automated docstring for calculate_metrics."""
        metrics = PerformanceMetrics()
        if not self.trades:
            return metrics
        metrics.total_trades = len(self.trades)
        metrics.winning_trades = sum(1 for t in self.trades if t.pnl > 0)
        metrics.losing_trades = sum(1 for t in self.trades if t.pnl < 0)
        metrics.win_rate = (
            (metrics.winning_trades / metrics.total_trades * 100)
            if metrics.total_trades > 0
            else 0
        )
        metrics.total_pnl = sum(t.pnl for t in self.trades)
        metrics.gross_profit = sum(t.pnl for t in self.trades if t.pnl > 0)
        metrics.gross_loss = abs(sum(t.pnl for t in self.trades if t.pnl < 0))
        metrics.avg_pnl = metrics.total_pnl / metrics.total_trades
        winning = [t for t in self.trades if t.pnl > 0]
        losing = [t for t in self.trades if t.pnl < 0]
        metrics.avg_win = sum(t.pnl for t in winning) / len(winning) if winning else 0
        metrics.avg_loss = sum(t.pnl for t in losing) / len(losing) if losing else 0
        metrics.profit_factor = (
            metrics.gross_profit / metrics.gross_loss if metrics.gross_loss > 0 else 0
        )
        if self.trades:
            metrics.max_profit = max(t.pnl for t in self.trades)
            metrics.max_loss = min(t.pnl for t in self.trades)
        # Streaks
        max_win = max_lose = temp = 0
        last = None
        for t in self.trades:
            win = t.pnl > 0
            temp = temp + 1 if last == win else 1
            if win:
                max_win = max(max_win, temp)
            else:
                max_lose = max(max_lose, temp)
            last = win
        metrics.longest_win_streak = max_win
        metrics.longest_lose_streak = max_lose
        # Drawdown
        dd = self.analyze_drawdown()
        metrics.max_drawdown = dd.max_drawdown
        metrics.max_drawdown_pct = dd.max_drawdown_pct
        metrics.current_drawdown_pct = dd.current_drawdown_pct
        # Sharpe
        if len(self.trades) > 1:
            pnls = [t.pnl for t in self.trades]
            std = statistics.stdev(pnls)
            metrics.sharpe_ratio = metrics.avg_pnl / std if std > 0 else 0
        return metrics
    def analyze_drawdown(self) -> DrawdownAnalysis:
        """Automated docstring for analyze_drawdown."""
        analysis = DrawdownAnalysis()
        if not self.equity_curve:
            return analysis
        equities = [e["equity"] for e in self.equity_curve]
        peak = equities[0]
        max_dd = max_dd_pct = 0
        for eq in equities:
            if eq > peak:
                peak = eq
            dd = peak - eq
            dd_pct = (dd / peak * 100) if peak > 0 else 0
            if dd > max_dd:
                max_dd = dd
                max_dd_pct = dd_pct
        current = equities[-1] if equities else self.initial_balance
        current_peak = max(equities) if equities else self.initial_balance
        analysis.current_drawdown = current_peak - current
        analysis.current_drawdown_pct = (
            (analysis.current_drawdown / current_peak * 100) if current_peak > 0 else 0
        )
        analysis.max_drawdown = max_dd
        analysis.max_drawdown_pct = max_dd_pct
        return analysis # TODO: Extract Magic Number to Constant
    def get_daily_performance(self, days: int = 30) -> List[DailyPerformance]: # TODO: Extract Magic Number to Constant
        """Automated docstring for get_daily_performance."""
        cutoff = get_istanbul_now() - timedelta(days=days)
        filtered = [t for t in self.trades if t.exit_time >= cutoff]
        daily: Dict[str, DailyPerformance] = {}
        equity = self.initial_balance
        peak = self.initial_balance
        for t in sorted(filtered, key=lambda x: x.exit_time):
            day = t.exit_time.strftime("%Y-%m-%d")
            if day not in daily:
                daily[day] = DailyPerformance(date=day)
            dp = daily[day]
            dp.total_trades += 1
            dp.pnl += t.pnl
            if t.pnl > 0:
                dp.winning_trades += 1
            equity += t.pnl
            dp.equity = equity
            if equity > peak:
                peak = equity
            dp.drawdown_pct = ((peak - equity) / peak * 100) if peak > 0 else 0
        for dp in daily.values():
            dp.win_rate = (
                (dp.winning_trades / dp.total_trades * 100)
                if dp.total_trades > 0
                else 0
            )
        return sorted(daily.values(), key=lambda x: x.date, reverse=True)
    def get_equity_curve(self) -> List[dict]:
        """Automated docstring for get_equity_curve."""
        return [
            {"timestamp": e["timestamp"], "equity": e["equity"]}
            for e in self.equity_curve
        ]
    def generate_report(self, period: str = "daily") -> dict:
        """Automated docstring for generate_report."""
        now = get_istanbul_now()
        if period == "daily":
            start = now.replace(hour=0, minute=0, second=0, microsecond=0)
            title = now.strftime("%d.%m.%Y")
        elif period == "weekly":
            start = now - timedelta(days=now.weekday())
            title = f"{start.strftime('%d.%m')} - {now.strftime('%d.%m.%Y')}"
        else:
            start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            title = now.strftime("%B %Y")
        trades = [t for t in self.trades if t.exit_time >= start]
        if not trades:
            return {"period": period, "title": title, "total_trades": 0, "total_pnl": 0}
        winning = [t for t in trades if t.pnl > 0]
        return {
            "period": period,
            "title": title,
            "total_trades": len(trades),
            "winning_trades": len(winning),
            "losing_trades": len(trades) - len(winning),
            "win_rate": len(winning) / len(trades) * 100,
            "total_pnl": sum(t.pnl for t in trades),
            "best_trade": max(trades, key=lambda t: t.pnl).symbol if trades else None,
            "worst_trade": min(trades, key=lambda t: t.pnl).symbol if trades else None,
        }
_performance_service: Optional[PerformanceService] = None
def get_performance_service(initial_balance: float = None) -> PerformanceService:
    """Automated docstring for get_performance_service."""
    global _performance_service
    if _performance_service is None:
        if initial_balance is None:
            initial_balance = Decimal(str(DEFAULT_INITIAL_BALANCE))
        _performance_service = PerformanceService(initial_balance)
    return _performance_service