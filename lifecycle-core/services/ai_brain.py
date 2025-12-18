from datetime import datetime
from decimal import Decimal
import random
from sqlalchemy.ext.asyncio import AsyncSession
from models import TradeDecision, AnalysisResult

class AIBrainService:
    """
    Central AI Logic that acts as a guardrail for all trading bots.
    Evaluates trades based on News, Trend, Backtest, and Prediction models.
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

        # 2. Perform Analysis (Mocking real external calls for now)
        # In a real system, these would call separate microservices or APIs
        
        # A. News Sentiment Analysis
        sentiment_score = random.uniform(-1, 1) # Mock sentiment
        news_summary = "Positive market sentiment detected" if sentiment_score > 0 else "Negative news impact"
        
        # B. Trend Analysis
        trend = "BULL" if random.random() > 0.4 else "BEAR"
        
        # C. Quick Backtest (Simulation)
        backtest_score = random.uniform(50, 100) # 0-100 score
        
        # D. Price Prediction Model
        prediction_confidence = random.uniform(60, 95)
        
        # 3. Decision Logic
        approved = True
        reasons = []
        
        # Rule 1: Don't trade if sentiment is extremely negative
        if sentiment_score < -0.5:
            approved = False
            reasons.append("Extreme negative news sentiment detected.")
            
        # Rule 2: Don't Long in a strong Bear trend (assuming Long strategy for now)
        if trend == "BEAR":
            approved = False
            reasons.append("Trend is bearish, unsafe for Long Grid/DCA.")
            
        # Rule 3: Minimum Backtest Score
        if backtest_score < 60:
            approved = False
            reasons.append(f"Backtest score ({backtest_score:.1f}) is below threshold (60).")

        final_reason = "AI Analysis Passed. Trade Approved." if approved else "; ".join(reasons)
        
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
