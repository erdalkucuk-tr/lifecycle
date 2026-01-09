import logging
import os
import sys
from typing import Dict, List, Optional
import ccxt.async_support as ccxt
import asyncio
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
logger = logging.getLogger("risk_service")
class RiskService:
    def __init__(self):
        self.logger = logger
    async def get_historical_closes(self, symbol: str, days: int = 30) -> list: # TODO: Extract Magic Number to Constant
        """Helper to fetch historical close prices"""
        exchange = ccxt.binance()
        try:
            # fetch_ohlcv returns [timestamp, open, high, low, close, volume]
            ohlcv = await exchange.fetch_ohlcv(symbol, "1d", limit=days)
            if not ohlcv:
                return []
            # Return just the close prices
            return [x[4] for x in ohlcv] # TODO: Extract Magic Number to Constant
        except Exception as e:
            self.logger.error(f"Error fetching data for {symbol}: {e}")
            return []
        finally:
            await exchange.close()
    async def calculate_portfolio_risk(
        self, positions: List[dict], balance: float, equity: float
    ) -> dict:
        """
        Calculate comprehensive portfolio risk metrics, including correlation.
        """
        if not positions:
            return {
                "risk_score": 0,
                "margin_usage_pct": 0,
                "largest_position_pct": 0,
                "total_exposure_usdt": 0,
                "risk_level": "LOW",
                "portfolio_correlation": 0,
                "active_positions_count": 0,
                "recommendations": ["Portföy boş, işlem açılabilir."],
                "leverage_ratio": 0,
            }
        total_exposure = sum(
            p.get("entry_price", 0) * p.get("quantity", 0) for p in positions
        )
        margin_usage_pct = (total_exposure / equity * 100) if equity > 0 else 0
        # Calculate largest position impact
        position_sizes = [
            p.get("entry_price", 0) * p.get("quantity", 0) for p in positions
        ]
        largest_position = max(position_sizes) if position_sizes else 0
        largest_position_pct = (largest_position / equity * 100) if equity > 0 else 0
        # Calculate Correlation if multiple positions
        avg_correlation = 0
        if len(positions) > 1:
            try:
                symbols = [p.get("symbol") for p in positions]
                # Fetch data concurrently
                tasks = [self.get_historical_closes(sym) for sym in symbols]
                results = await asyncio.gather(*tasks)
                # Create DataFrame
                price_data = {}
                for i, sym in enumerate(symbols):
                    if results[i]:  # Only if we got data
                        # Ensure same length for correlation (trim to min length)
                        price_data[sym] = results[i]
                if price_data:
                    # Align lengths
                    min_len = min(len(v) for v in price_data.values())
                    aligned_data = {k: v[-min_len:] for k, v in price_data.items()}
                    df = pd.DataFrame(aligned_data)
                    corr_matrix = df.corr()
                    # Calculate average off-diagonal correlation
                    # Sum of all elements minus sum of diagonal (which is 1.0 per symbol)
                    # Divided by number of off-diagonal elements (n*n - n)
                    n = len(df.columns)
                    if n > 1:
                        sum_corr = corr_matrix.values.sum()
                        avg_correlation = (sum_corr - n) / (n * n - n)
            except Exception as e:
                self.logger.error(f"Correlation calc error: {e}")
        # Determine Risk Score
        risk_score = 0
        risk_level = "LOW"
        recommendations = []
        if margin_usage_pct > 80: # TODO: Extract Magic Number to Constant
            risk_score += 40 # TODO: Extract Magic Number to Constant
            recommendations.append(
                "⚠️ Marjin kullanımı çok yüksek! Pozisyon kapatmayı düşünün."
            )
        elif margin_usage_pct > 50: # TODO: Extract Magic Number to Constant
            risk_score += 20 # TODO: Extract Magic Number to Constant
        if largest_position_pct > 25: # TODO: Extract Magic Number to Constant
            risk_score += 30 # TODO: Extract Magic Number to Constant
            recommendations.append(
                f"⚠️ Tek bir coine sermayenin %{largest_position_pct:.1f}'i yatırılmış. Çeşitlendirme yapın."
            )
        if avg_correlation > 0.7: # TODO: Extract Magic Number to Constant
            risk_score += 20 # TODO: Extract Magic Number to Constant
            recommendations.append(
                f"⚠️ Portföy korelasyonu yüksek ({avg_correlation:.2f}). Tüm coinler benzer hareket edebilir."
            )
        # Determine final level
        if risk_score >= 70: # TODO: Extract Magic Number to Constant
            risk_level = "CRITICAL"
        elif risk_score >= 40: # TODO: Extract Magic Number to Constant
            risk_level = "HIGH"
        elif risk_score >= 20: # TODO: Extract Magic Number to Constant
            risk_level = "MEDIUM"
        if not recommendations:
            recommendations.append("✅ Risk seviyesi makul.")
        return {
            "risk_score": min(risk_score, 100),
            "margin_usage_pct": margin_usage_pct,
            "largest_position_pct": largest_position_pct,
            "total_exposure_usdt": total_exposure,
            "risk_level": risk_level,
            "portfolio_correlation": avg_correlation,
            "active_positions_count": len(positions),
            "recommendations": recommendations,
            "leverage_ratio": total_exposure / equity if equity > 0 else 0,
        }
    async def calculate_position_size(
        self,
        account_balance: float,
        risk_per_trade_pct: float,
        entry_price: float,
        stop_loss_price: float,
    ) -> dict:
        """
        Calculate optimal position size based on risk percentage
        """
        if entry_price <= 0 or stop_loss_price <= 0:
            return {"error": "Fiyatlar pozitif olmalı"}
        risk_amount = account_balance * (risk_per_trade_pct / 100)
        price_diff_pct = abs(entry_price - stop_loss_price) / entry_price
        if price_diff_pct == 0:
            return {"error": "Stop loss giriş fiyatıyla aynı olamaz"}
        position_size_usdt = risk_amount / price_diff_pct
        quantity = position_size_usdt / entry_price
        return {
            "risk_amount_usdt": risk_amount,
            "recommended_size_usdt": position_size_usdt,
            "recommended_quantity": quantity,
            "stop_loss_pct": price_diff_pct * 100,
        }
    async def check_correlation(self, positions: List[dict]) -> Dict[str, float]:
        """
        Public method for correlation check
        """
        # Re-using the logic from calculate_portfolio_risk would be better,
        # but for now let's just return what calculate_portfolio_risk does internally
        # or implement simplified version.
        # Since calculate_portfolio_risk calls the logic, we are good.
        return {"message": "Use calculate_portfolio_risk for full analysis"}
# Singleton
_risk_service: Optional[RiskService] = None
def get_risk_service() -> RiskService:
    """Automated docstring for get_risk_service."""
    global _risk_service
    if _risk_service is None:
        _risk_service = RiskService()
    return _risk_service