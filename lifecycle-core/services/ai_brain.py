"""
AI Brain Service - Central AI Logic for Trading Decisions
Uses real analysis from news, trend, and market services.
"""
from datetime import datetime
from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession
from models import TradeDecision, AnalysisResult
import logging

logger = logging.getLogger("ai-brain")


class AIBrainService:
    """
    Central AI Logic that acts as a guardrail for all trading bots.
    Evaluates trades based on News, Trend, Backtest, and Prediction models.
    NOW USES REAL DATA instead of mocks.
    """
    
    @staticmethod
    async def analyze_trade(
        symbol: str, 
        user_config: dict, 
        skip_ai: bool = False
    ) -> TradeDecision:
        
        # 1. If user explicitly skips AI, approve immediately
        if skip_ai:
            return TradeDecision(
                symbol=symbol,
                approved=True,
                reason="User initiated manual override. AI Check skipped.",
                confidence=100.0,
                analysis={
                    "news": {"sentiment": 0, "summary": "Skipped"},
                    "trend": "UNKNOWN",
                    "backtest": 0,
                    "prediction": 0
                }
            )

        # 2. Perform REAL Analysis
        try:
            # A. News Sentiment Analysis (REAL)
            from services.news_service import get_ai_market_sentiment
            news_result = await get_ai_market_sentiment(symbol)
            sentiment_score = news_result.get("score", 0)  # -1 to 1
            news_summary = news_result.get("recommendation", "No news data")
            
        except Exception as e:
            logger.warning(f"News analysis failed for {symbol}: {e}")
            sentiment_score = 0
            news_summary = "News analysis unavailable"
        
        try:
            # B. Trend Analysis (REAL)
            from services.trend_service import should_trade_based_on_trend
            trend_result = await should_trade_based_on_trend(symbol)
            trend = trend_result.get("trend", "NEUTRAL")
            trend_score = trend_result.get("score", 0.5)
            
        except Exception as e:
            logger.warning(f"Trend analysis failed for {symbol}: {e}")
            trend = "NEUTRAL"
            trend_score = 0.5
        
        try:
            # C. Quick Backtest Score (from strategy)
            from services.strategy_ema import run_vectorized_strategy
            # Convert symbol to CCXT format if needed
            ccxt_symbol = symbol.replace("USDT", "/USDT")
            backtest_score = await run_vectorized_strategy(ccxt_symbol, use_mtf=False)
            backtest_score = float(backtest_score) * 100  # Convert 0-1 to 0-100
            
        except Exception as e:
            logger.warning(f"Backtest failed for {symbol}: {e}")
            backtest_score = 50  # Neutral
        
        try:
            # D. Market Condition Analysis
            from services.analysis_engine import analysis_engine
            # Fetch candles for analysis
            import httpx
            import pandas as pd
            
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get(
                    f"https://api.binance.com/api/v3/klines",
                    params={"symbol": symbol, "interval": "1h", "limit": 100}
                )
                data = resp.json()
            
            df = pd.DataFrame(data, columns=[
                'time', 'open', 'high', 'low', 'close', 'volume',
                'close_time', 'q_vol', 'trades', 'tb_base', 'tb_quote', 'ignore'
            ])
            for c in ['open', 'high', 'low', 'close', 'volume']:
                df[c] = pd.to_numeric(df[c])
            
            analysis = await analysis_engine.analyze(symbol, df)
            prediction_confidence = abs(analysis.score) * 50 + 50  # Convert -2,2 to 0-100
            
        except Exception as e:
            logger.warning(f"Market analysis failed for {symbol}: {e}")
            prediction_confidence = 50
        
        # 3. Decision Logic
        approved = True
        reasons = []
        
        # Rule 1: Don't trade if sentiment is extremely negative
        if sentiment_score < -0.5:
            approved = False
            reasons.append("Extreme negative news sentiment detected.")
            
        # Rule 2: Don't Long in a strong Bear trend
        if trend in ["BEARISH", "VERY_BEARISH", "BEAR"]:
            approved = False
            reasons.append("Trend is bearish, unsafe for Long positions.")
            
        # Rule 3: Minimum Backtest Score
        if backtest_score < 45:
            approved = False
            reasons.append(f"Backtest score ({backtest_score:.1f}) is below threshold (45).")
        
        # Rule 4: Minimum prediction confidence
        if prediction_confidence < 40:
            approved = False
            reasons.append(f"Market confidence ({prediction_confidence:.1f}) is too low.")

        final_reason = "AI Analysis Passed. Trade Approved." if approved else "; ".join(reasons)
        
        logger.info(f"🧠 AI Brain [{symbol}]: News={sentiment_score:.2f}, Trend={trend}, "
                   f"Backtest={backtest_score:.1f}, Confidence={prediction_confidence:.1f} → "
                   f"{'✅ APPROVED' if approved else '❌ REJECTED'}")
        
        return TradeDecision(
            symbol=symbol,
            approved=approved,
            reason=final_reason,
            confidence=prediction_confidence,
            analysis={
                "news": {"sentiment": sentiment_score, "summary": news_summary},
                "trend": trend,
                "backtest": backtest_score,
                "prediction": prediction_confidence
            }
        )

    @staticmethod
    async def log_decision(db: AsyncSession, user_id: int, bot_type: str, decision: TradeDecision):
        from orm import BotDecisionLogTable
        
        log_entry = BotDecisionLogTable(
            user_id=user_id,
            symbol=decision.symbol,
            bot_type=bot_type,
            news_sentiment_score=Decimal(str(decision.analysis["news"]["sentiment"])),
            trend_analysis=decision.analysis["trend"],
            backtest_score=Decimal(str(decision.analysis["backtest"])),
            prediction_confidence=Decimal(str(decision.analysis["prediction"])),
            decision="APPROVED" if decision.approved else "REJECTED",
            rejection_reason=decision.reason if not decision.approved else None
        )
        db.add(log_entry)
        await db.commit()


# Singleton
ai_brain = AIBrainService()
