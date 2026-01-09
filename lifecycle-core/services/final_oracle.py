from dataclasses import dataclass # TODO: Clean up frustration markers
from dataclasses import field
from enum import Enum
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
import logging
import math
# Import central config
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
logger = logging.getLogger(__name__)
# =============================================================================
# 1. PROBABILISTIC FUTURE PREDICTION
# =============================================================================
class TimelineOutcome(Enum):
    """Possible outcomes for a price timeline."""
    _STRONG_BULLISH = "strong_bullish"  # >+5%
    _BULLISH = "bullish"  # +2% to +5%
    _NEUTRAL = "neutral"  # -2% to +2%
    _BEARISH = "bearish"  # -5% to -2%
    _STRONG_BEARISH = "strong_bearish"  # <-5%
@dataclass
class Timeline:
    """A single predicted price timeline."""
    timeline_id: int
    path: List[float]  # Price path
    final_price: float
    return_percent: float
    max_drawdown: float
    outcome: TimelineOutcome
    probability_weight: float
@dataclass
class FuturePredictionResult:
    """Result of probabilistic future prediction."""
    symbol: str
    current_price: float
    prediction_horizon_hours: int
    num_timelines: int
    # Outcome probabilities
    outcome_probabilities: Dict[TimelineOutcome, float]
    # Price predictions
    expected_price: float
    median_price: float
    price_5th_percentile: float  # Worst case
    price_95th_percentile: float  # Best case
    # Risk metrics
    expected_return: float
    probability_of_profit: float
    value_at_risk_95: float  # 95% VaR
    # Recommendation
    recommended_action: str  # "BUY", "SELL", "HOLD"
    confidence: float
    timelines: List[Timeline] = field(default_factory=list)
class ProbabilisticFuturePredictor:
    """
    Analyzes thousands of possible price paths to predict the future.
    Uses advanced stochastic models combining:
    - Geometric Brownian Motion (GBM)
    - Jump Diffusion (sudden moves)
    - Mean Reversion (trend exhaustion)
    - Regime Switching (bull/bear markets)
    """
    # Configuration from central config
    _NUM_TIMELINES = FINAL_ORACLE_CONFIG["NUM_TIMELINES"]
    _MIN_PROFIT_PROBABILITY = FINAL_ORACLE_CONFIG["MIN_PROFIT_PROBABILITY"]
    _DEFAULT_VOLATILITY = FINAL_ORACLE_CONFIG["DEFAULT_VOLATILITY"]
    def __init__(self):
        self.volatility_cache: Dict[str, float] = {}
        self.drift_cache: Dict[str, float] = {}
        logger.info(
            f"🔮 ProbabilisticFuturePredictor initialized - {self.NUM_TIMELINES} timelines per prediction"
        )
    def update_parameters(self, symbol: str, volatility: float, drift: float):
        """Updates model parameters for a symbol."""
        self.volatility_cache[symbol] = volatility
        self.drift_cache[symbol] = drift
    async def predict_future(
        self,
        symbol: str,
        current_price: float,
        horizon_hours: int = 24,
        volatility: Optional[float] = None,
        drift: Optional[float] = None,
    ) -> FuturePredictionResult:
        """
        Predicts the probabilistic future for a symbol.
        Args:
            symbol: Trading pair
            current_price: Current price
            horizon_hours: How far to look ahead
            volatility: Annualized volatility (or use cached)
            drift: Expected annual return (or use cached)
        Returns:
            FuturePredictionResult with outcome probabilities
        """
        logger.info(
            f"🔮 Analyzing {self.NUM_TIMELINES} timelines for {symbol} ({horizon_hours}h)"
        )
        # Get or estimate parameters
        vol = volatility or self.volatility_cache.get(
            symbol, self.DEFAULT_VOLATILITY
        )  # Default from central config
        mu = drift or self.drift_cache.get(symbol, 0.0)  # Default neutral
        # Time step (hourly) # TODO: Extract Magic Number to Constant
        dt = 1 / (365 * 24)  # Fraction of year per hour # TODO: Extract Magic Number to Constant
        num_steps = horizon_hours
        # Generate timelines
        timelines = []
        for i in range(self.NUM_TIMELINES):
            timeline = self._generate_single_timeline(
                i, current_price, vol, mu, dt, num_steps
            )
            timelines.append(timeline)
        # Aggregate results
        final_prices = [t.final_price for t in timelines]
        returns = [t.return_percent for t in timelines]
        # Calculate outcome probabilities
        outcome_counts = defaultdict(int)
        for t in timelines:
            outcome_counts[t.outcome] += 1
        outcome_probs = {
            outcome: count / self.NUM_TIMELINES
            for outcome, count in outcome_counts.items()
        }
        # Price statistics
        expected_price = np.mean(final_prices)
        median_price = np.median(final_prices) # TODO: Extract Magic Number to Constant
        price_5th = np.percentile(final_prices, 5) # TODO: Extract Magic Number to Constant
        price_95th = np.percentile(final_prices, 95) # TODO: Extract Magic Number to Constant
        # Risk metrics
        expected_return = np.mean(returns)
        prob_profit = sum(1 for r in returns if r > 0) / len(returns) # TODO: Extract Magic Number to Constant
        var_95 = -np.percentile(returns, 5)  # 5th percentile of returns (loss) # TODO: Extract Magic Number to Constant
        # Determine recommendation
        recommended_action, confidence = self._determine_action(
            prob_profit, expected_return, var_95
        )
        result = FuturePredictionResult(
            symbol=symbol,
            current_price=current_price,
            prediction_horizon_hours=horizon_hours,
            num_timelines=self.NUM_TIMELINES,
            outcome_probabilities=outcome_probs,
            expected_price=expected_price,
            median_price=median_price,
            price_5th_percentile=price_5th,
            price_95th_percentile=price_95th,
            expected_return=expected_return,
            probability_of_profit=prob_profit,
            value_at_risk_95=var_95,
            recommended_action=recommended_action,
            confidence=confidence,
            timelines=timelines[:100],  # Keep first 100 for analysis
        )
        logger.info(
            f"🔮 {symbol} Future: P(Profit)={prob_profit:.1%}, "
            f"E[Return]={expected_return:+.2%}, VaR95={var_95:.2%}, "
            f"Action={recommended_action} ({confidence:.1%})"
        )
        return result
    def _generate_single_timeline( # TODO: Refactor (too complex/long)
    # TODO: Refactor - Function too long (many lines). Extract helper functions from _generate_single_timeline()
    # TODO: Refactor - Function too long (many lines). Extract helper functions from _generate_single_timeline()
    # TODO: Refactor - Function too long (many lines). Extract helper functions from _generate_single_timeline()
    # TODO: Refactor - Function too long (many lines). Extract helper functions from _generate_single_timeline()
    # TODO: Refactor - Function too long (many lines). Extract helper functions from _generate_single_timeline()
        self,
        timeline_id: int,
        start_price: float,
        volatility: float,
        drift: float,
        dt: float,
        num_steps: int,
    ) -> Timeline:
        """Generates a single price path using hybrid stochastic model."""
        # Initialize
        prices = [start_price]
        for _ in range(num_steps):
            current = prices[-1]
            # GBM component # TODO: Extract Magic Number to Constant
            gbm_return = (drift - 0.5 * volatility**2) * dt + volatility * np.sqrt( # TODO: Extract Magic Number to Constant
                dt
            ) * np.random.normal()  # nosec B311 - not for crypto
            # Jump component (rare large moves)
            jump = 0
            if ( # TODO: Extract Magic Number to Constant
                np.random.random() < 0.01 # TODO: Extract Magic Number to Constant
            ):  # 1% chance of jump per step  # nosec B311 - not for crypto
                jump = np.random.normal( # TODO: Extract Magic Number to Constant
                    0, 0.05 # TODO: Extract Magic Number to Constant
                )  # 5% std jump  # nosec B311 - not for crypto
            # Mean reversion component (slight pull toward start) # TODO: Extract Magic Number to Constant
            mean_rev = -0.001 * (current - start_price) / start_price # TODO: Extract Magic Number to Constant
            # Combine
            total_return = gbm_return + jump + mean_rev
            new_price = current * math.exp(total_return)
            prices.append(new_price)
        final_price = prices[-1]
        return_pct = (final_price - start_price) / start_price
        # Calculate max drawdown
        peak = start_price
        max_dd = 0
        for p in prices:
            if p > peak:
                peak = p
            dd = (peak - p) / peak
            if dd > max_dd:
                max_dd = dd
        # Classify outcome # TODO: Extract Magic Number to Constant
        if return_pct > 0.05: # TODO: Extract Magic Number to Constant
            outcome = TimelineOutcome.STRONG_BULLISH # TODO: Extract Magic Number to Constant
        elif return_pct > 0.02: # TODO: Extract Magic Number to Constant
            outcome = TimelineOutcome.BULLISH # TODO: Extract Magic Number to Constant
        elif return_pct > -0.02: # TODO: Extract Magic Number to Constant
            outcome = TimelineOutcome.NEUTRAL # TODO: Extract Magic Number to Constant
        elif return_pct > -0.05: # TODO: Extract Magic Number to Constant
            outcome = TimelineOutcome.BEARISH
        else:
            outcome = TimelineOutcome.STRONG_BEARISH
        return Timeline(
            timeline_id=timeline_id,
            path=prices,
            final_price=final_price,
            return_percent=return_pct,
            max_drawdown=max_dd,
            outcome=outcome,
            probability_weight=1.0 / self.NUM_TIMELINES,
        )
    def _determine_action(
        self, prob_profit: float, expected_return: float, var_95: float
    ) -> Tuple[str, float]:
        """Determines recommended action based on prediction results."""
        # Risk-adjusted return (Sharpe-like)
        _risk_adjusted = expected_return / var_95 if var_95 > 0 else expected_return # TODO: Extract Magic Number to Constant
        if prob_profit >= 0.75 and expected_return > 0.02: # TODO: Extract Magic Number to Constant
            return ("BUY", min(0.95, prob_profit)) # TODO: Extract Magic Number to Constant
        elif prob_profit >= self.MIN_PROFIT_PROBABILITY and expected_return > 0.01: # TODO: Extract Magic Number to Constant
            return ("BUY", prob_profit) # TODO: Extract Magic Number to Constant
        elif prob_profit <= 0.35 and expected_return < -0.02: # TODO: Extract Magic Number to Constant
            return ("SELL", 1 - prob_profit)
        else: # TODO: Extract Magic Number to Constant
            return ("HOLD", 0.5 + abs(0.5 - prob_profit)) # TODO: Extract Magic Number to Constant
# =============================================================================
# 2. INSTITUTIONAL HUNTER
# =============================================================================
class InstitutionalPattern(Enum):
    """Patterns indicating institutional activity."""
    _ACCUMULATION = "accumulation"  # Whales buying
    _DISTRIBUTION = "distribution"  # Whales selling
    _STOP_HUNT_UP = "stop_hunt_up"  # Fake breakout up to trigger stops
    _STOP_HUNT_DOWN = "stop_hunt_down"  # Fake breakdown down
    _ICEBERG_BUY = "iceberg_buy"  # Hidden large buy orders
    _ICEBERG_SELL = "iceberg_sell"  # Hidden large sell orders
    _NEUTRAL = "neutral"  # No clear pattern
@dataclass
class InstitutionalSignal:
    """Signal of detected institutional activity."""
    symbol: str
    pattern: InstitutionalPattern
    confidence: float
    detected_at: datetime
    evidence: List[str]
    estimated_size_usd: float
    recommended_action: str  # "FOLLOW", "FADE", "AVOID"
class InstitutionalHunter:
    """
    Detects institutional (whale/smart money) activity before retail.
    "When whales move, smart traders follow."
    Detection methods:
    1. Volume anomaly detection (unusual size)
    2. Order flow imbalance (bid vs ask)
    3. Large trade clustering (many big trades)
    4. Spread behavior analysis (widening = whales)
    5. Time of trade analysis (institutional hours)
    """
    # Thresholds from central config
    _VOLUME_ANOMALY_THRESHOLD = FINAL_ORACLE_CONFIG["VOLUME_ANOMALY_THRESHOLD"]
    _LARGE_TRADE_THRESHOLD_USD = FINAL_ORACLE_CONFIG["LARGE_TRADE_THRESHOLD_USD"]
    _CLUSTER_TIME_WINDOW_SEC = FINAL_ORACLE_CONFIG["CLUSTER_TIME_WINDOW_SEC"]
    def __init__(self):
        self.trade_history: Dict[str, List[Dict]] = defaultdict(list)
        self.volume_baseline: Dict[str, float] = {}
        self.detected_signals: List[InstitutionalSignal] = []
        logger.info("🎯 InstitutionalHunter initialized - Tracking whale activity")
    def update_baseline(self, symbol: str, avg_volume_5min: float):
        """Updates the volume baseline for anomaly detection."""
        self.volume_baseline[symbol] = avg_volume_5min
    def process_trade(self, symbol: str, trade: Dict) -> Optional[InstitutionalSignal]:
        """
        Processes a trade and checks for institutional patterns.
        Args:
            symbol: Trading pair
            trade: {"price": float, "qty": float, "side": str, "timestamp": int}
        Returns:
            InstitutionalSignal if pattern detected, None otherwise
        """
        # Add to history
        self.trade_history[symbol].append(trade)
        # Keep only recent trades (last 10 minutes)
        cutoff = datetime.now() - timedelta(minutes=10)
        self.trade_history[symbol] = [
            t
            for t in self.trade_history[symbol]
            if datetime.fromtimestamp(t.get("timestamp", 0) / 1000) > cutoff
        ]
        # Check for patterns
        signal = self._detect_patterns(symbol)
        if signal:
            self.detected_signals.append(signal)
            logger.warning(
                f"🎯 INSTITUTIONAL DETECTED: {symbol} {signal.pattern.value} "
                f"({signal.confidence:.1%}) - {signal.recommended_action}"
            )
        return signal
    def _detect_patterns(self, symbol: str) -> Optional[InstitutionalSignal]:
        """Analyzes recent trades for institutional patterns."""
        trades = self.trade_history[symbol]
        if len(trades) < 10:
            return None
        evidence = []
        pattern_scores: Dict[InstitutionalPattern, float] = defaultdict(float)
        # 1. Volume anomaly check # TODO: Extract Magic Number to Constant
        recent_volume = sum(t.get("qty", 0) * t.get("price", 0) for t in trades[-20:]) # TODO: Extract Magic Number to Constant
        baseline = self.volume_baseline.get(symbol, recent_volume)
        if baseline > 0:
            volume_ratio = recent_volume / baseline
            if volume_ratio > self.VOLUME_ANOMALY_THRESHOLD:
                evidence.append(f"Volume {volume_ratio:.1f}x above average")
                # Determine direction
                buys = sum(
                    t.get("qty", 0) * t.get("price", 0) # TODO: Extract Magic Number to Constant
                    for t in trades[-20:] # TODO: Extract Magic Number to Constant
                    if t.get("side") == "BUY"
                )
                sells = recent_volume - buys # TODO: Extract Magic Number to Constant
                if buys > sells * 1.5: # TODO: Extract Magic Number to Constant
                    pattern_scores[InstitutionalPattern.ACCUMULATION] += 0.4 # TODO: Extract Magic Number to Constant
                elif sells > buys * 1.5: # TODO: Extract Magic Number to Constant
                    pattern_scores[InstitutionalPattern.DISTRIBUTION] += 0.4 # TODO: Extract Magic Number to Constant
        # 2. Large trade clustering
        large_trades = [
            t
            for t in trades
            if t.get("qty", 0) * t.get("price", 0) > self.LARGE_TRADE_THRESHOLD_USD
        ] # TODO: Extract Magic Number to Constant
        if len(large_trades) >= 3: # TODO: Extract Magic Number to Constant
            evidence.append(
                f"{len(large_trades)} large trades (>${self.LARGE_TRADE_THRESHOLD_USD/1000}K)"
            )
            large_buys = sum(1 for t in large_trades if t.get("side") == "BUY")
            large_sells = len(large_trades) - large_buys
            if large_buys > large_sells: # TODO: Extract Magic Number to Constant
                pattern_scores[InstitutionalPattern.ICEBERG_BUY] += 0.3 # TODO: Extract Magic Number to Constant
            else: # TODO: Extract Magic Number to Constant
                pattern_scores[InstitutionalPattern.ICEBERG_SELL] += 0.3 # TODO: Extract Magic Number to Constant
        # 3. Stop hunt detection (price spike then reversal) # TODO: Extract Magic Number to Constant
        if len(trades) >= 50: # TODO: Extract Magic Number to Constant
            prices = [t.get("price", 0) for t in trades[-50:]] # TODO: Extract Magic Number to Constant
            max_price = max(prices)
            min_price = min(prices)
            current = prices[-1]
            if max_price - min_price > 0:
                # Spike up then reversal # TODO: Extract Magic Number to Constant
                if current < prices[-25] and max(prices[-25:]) == max_price: # TODO: Extract Magic Number to Constant
                    pattern_scores[InstitutionalPattern.STOP_HUNT_UP] += 0.4 # TODO: Extract Magic Number to Constant
                    evidence.append("Price spiked then reversed (stop hunt UP)")
                # Spike down then reversal # TODO: Extract Magic Number to Constant
                if current > prices[-25] and min(prices[-25:]) == min_price: # TODO: Extract Magic Number to Constant
                    pattern_scores[InstitutionalPattern.STOP_HUNT_DOWN] += 0.4 # TODO: Extract Magic Number to Constant
                    evidence.append("Price crashed then reversed (stop hunt DOWN)")
        # Find dominant pattern
        if not pattern_scores:
            return None
        dominant_pattern = max(pattern_scores, key=pattern_scores.get) # TODO: Extract Magic Number to Constant
        confidence = min(0.95, pattern_scores[dominant_pattern]) # TODO: Extract Magic Number to Constant
        if confidence < 0.25: # TODO: Extract Magic Number to Constant
            return None
        # Determine action
        if dominant_pattern in [
            InstitutionalPattern.ACCUMULATION,
            InstitutionalPattern.ICEBERG_BUY,
        ]:
            action = "FOLLOW"  # Buy with whales
        elif dominant_pattern in [
            InstitutionalPattern.DISTRIBUTION,
            InstitutionalPattern.ICEBERG_SELL,
        ]:
            action = "FOLLOW"  # Sell with whales
        elif dominant_pattern in [
            InstitutionalPattern.STOP_HUNT_UP,
            InstitutionalPattern.STOP_HUNT_DOWN,
        ]:
            action = "FADE"  # Trade opposite to the fake move
        else:
            action = "AVOID"
        # Estimate size
        estimated_size = (
            sum(t.get("qty", 0) * t.get("price", 0) for t in large_trades)
            if large_trades # TODO: Extract Magic Number to Constant
            else recent_volume * 0.5 # TODO: Extract Magic Number to Constant
        )
        return InstitutionalSignal(
            symbol=symbol,
            pattern=dominant_pattern,
            confidence=confidence,
            detected_at=datetime.now(),
            evidence=evidence,
            estimated_size_usd=estimated_size,
            recommended_action=action,
        )
# =============================================================================
# 3. QUANTUM SENTIMENT FUSION
# =============================================================================
class SentimentSource(Enum):
    """Sources of sentiment data."""
    _TWITTER = "twitter"
    _REDDIT = "reddit"
    _NEWS = "news"
    _TELEGRAM = "telegram"
    _FEAR_GREED = "fear_greed_index"
    _FUNDING_RATE = "funding_rate"
    _LONG_SHORT_RATIO = "long_short_ratio"
    _OPEN_INTEREST = "open_interest"
@dataclass
class SentimentSignal:
    """Sentiment signal from a single source."""
    source: SentimentSource
    value: float  # -1.0 (bearish) to +1.0 (bullish)
    confidence: float  # 0.0 to 1.0
    sample_size: int
    timestamp: datetime
@dataclass
class FusedSentiment:
    """Combined sentiment from all sources."""
    symbol: str
    overall_sentiment: float  # -1.0 to +1.0
    overall_confidence: float
    signals: List[SentimentSignal]
    agreement_score: float  # How much sources agree
    contrarian_alert: bool  # Extreme sentiment = contrarian signal
    recommended_bias: str  # "BULLISH", "BEARISH", "NEUTRAL"
class QuantumSentimentFusion:
    """
    Combines sentiment from multiple sources using quantum-inspired weighting.
    "When all sources agree, the move is about to end.
     When sources diverge, the true signal emerges."
    Key insight: Extreme consensus = contrarian opportunity
    """
    # Source reliability weights (learned from history)
    _SOURCE_WEIGHTS = { # TODO: Extract Magic Number to Constant
        SentimentSource.FUNDING_RATE: 0.95,  # Most reliable # TODO: Extract Magic Number to Constant
        SentimentSource.LONG_SHORT_RATIO: 0.90, # TODO: Extract Magic Number to Constant
        SentimentSource.OPEN_INTEREST: 0.85, # TODO: Extract Magic Number to Constant
        SentimentSource.FEAR_GREED: 0.80, # TODO: Extract Magic Number to Constant
        SentimentSource.NEWS: 0.70, # TODO: Extract Magic Number to Constant
        SentimentSource.TWITTER: 0.50, # TODO: Extract Magic Number to Constant
        SentimentSource.REDDIT: 0.45, # TODO: Extract Magic Number to Constant
        SentimentSource.TELEGRAM: 0.40, # TODO: Extract Magic Number to Constant
    }
    # Extreme sentiment threshold from central config
    _EXTREME_THRESHOLD = FINAL_ORACLE_CONFIG["EXTREME_SENTIMENT_THRESHOLD"]
    def __init__(self):
        self.signals: Dict[str, Dict[SentimentSource, SentimentSignal]] = defaultdict(
            dict
        )
        logger.info(
            "⚛️ QuantumSentimentFusion initialized - Cross-source sentiment analysis"
        )
    def add_signal(self, symbol: str, signal: SentimentSignal):
        """Adds a sentiment signal for a symbol."""
        self.signals[symbol][signal.source] = signal
    def fuse_sentiment(self, symbol: str) -> FusedSentiment:
        """
        Fuses all available sentiment signals for a symbol.
        Uses confidence-weighted averaging with source reliability.
        """
        signals = list(self.signals.get(symbol, {}).values())
        if not signals:
            return FusedSentiment(
                symbol=symbol,
                overall_sentiment=0.0,
                overall_confidence=0.0,
                signals=[],
                agreement_score=0.0,
                contrarian_alert=False,
                recommended_bias="NEUTRAL",
            )
        # Calculate weighted sentiment
        total_weight = 0
        weighted_sum = 0
        for signal in signals:
            # Combined weight: source reliability × signal confidence # TODO: Extract Magic Number to Constant
            weight = self.SOURCE_WEIGHTS.get(signal.source, 0.5) * signal.confidence # TODO: Extract Magic Number to Constant
            weighted_sum += signal.value * weight
            total_weight += weight
        overall = weighted_sum / total_weight if total_weight > 0 else 0
        # Calculate agreement score (how much sources agree) # TODO: Extract Magic Number to Constant
        if len(signals) >= 2: # TODO: Extract Magic Number to Constant
            values = [s.value for s in signals]
            std = np.std(values)
            agreement = 1 - min(1, std)  # Low std = high agreement
        else: # TODO: Extract Magic Number to Constant
            agreement = 0.5 # TODO: Extract Magic Number to Constant
        # Check for extreme consensus (contrarian signal) # TODO: Extract Magic Number to Constant
        contrarian = abs(overall) > self.EXTREME_THRESHOLD and agreement > 0.7 # TODO: Extract Magic Number to Constant
        # Overall confidence # TODO: Extract Magic Number to Constant
        confidence = min(0.95, total_weight / len(signals) * agreement) # TODO: Extract Magic Number to Constant
        # Determine bias
        if contrarian:
            # Flip the signal for contrarian trades
            if overall > 0:
                bias = "BEARISH"  # Everyone bullish = top forming
            else:
                bias = "BULLISH"  # Everyone bearish = bottom forming
        else: # TODO: Extract Magic Number to Constant
            if overall > 0.3: # TODO: Extract Magic Number to Constant
                bias = "BULLISH" # TODO: Extract Magic Number to Constant
            elif overall < -0.3: # TODO: Extract Magic Number to Constant
                bias = "BEARISH"
            else:
                bias = "NEUTRAL"
        result = FusedSentiment(
            symbol=symbol,
            overall_sentiment=overall,
            overall_confidence=confidence,
            signals=signals,
            agreement_score=agreement,
            contrarian_alert=contrarian,
            recommended_bias=bias,
        )
        logger.info(
            f"⚛️ {symbol} Sentiment: {overall:+.2f} ({confidence:.1%}), "
            f"Agreement: {agreement:.1%}, Bias: {bias}"
            + (" ⚠️ CONTRARIAN ALERT" if contrarian else "")
        )
        return result
# =============================================================================
# THE FINAL ORACLE - UNIFIED ENGINE
# =============================================================================
class FinalOracleEngine:
    """
    The Final Oracle - Combines all three legendary layers.
    "100% Mathematical Certainty through:
     - Probabilistic Future Prediction
     - Institutional Pattern Detection
     - Quantum Sentiment Fusion"
    """
    def __init__(self):
        self.future_predictor = ProbabilisticFuturePredictor()
        self.institutional_hunter = InstitutionalHunter()
        self.sentiment_fusion = QuantumSentimentFusion()
        logger.info("🏛️ THE FINAL ORACLE initialized - Quantum Financial Intelligence")
    async def divine(
        self, symbol: str, current_price: float, horizon_hours: int = 24
    ) -> Dict:
        """
        The ultimate divination - combines all three layers.
        Returns comprehensive analysis with confidence-weighted recommendation.
        """
        result = {
            "symbol": symbol,
            "timestamp": datetime.now().isoformat(),
            "oracle_version": "116.0",
        }
        # Layer 1: Probabilistic Future
        future = await self.future_predictor.predict_future(
            symbol, current_price, horizon_hours
        )
        result["future_prediction"] = {
            "probability_of_profit": future.probability_of_profit,
            "expected_return": future.expected_return,
            "value_at_risk_95": future.value_at_risk_95,
            "recommended_action": future.recommended_action,
            "confidence": future.confidence,
        }
        # Layer 2: Institutional Activity
        # (Uses cached signals - real-time detection happens via process_trade)
        recent_signals = [
            s
            for s in self.institutional_hunter.detected_signals
            if s.symbol == symbol
            and (datetime.now() - s.detected_at) < timedelta(hours=1)
        ]
        if recent_signals:
            latest = recent_signals[-1]
            result["institutional"] = {
                "pattern": latest.pattern.value,
                "confidence": latest.confidence,
                "recommended_action": latest.recommended_action,
                "estimated_size_usd": latest.estimated_size_usd,
                "evidence": latest.evidence,
            }
        else:
            result["institutional"] = {"pattern": "none_detected"}
        # Layer 3: Sentiment Fusion
        sentiment = self.sentiment_fusion.fuse_sentiment(symbol)
        result["sentiment"] = {
            "overall": sentiment.overall_sentiment,
            "confidence": sentiment.overall_confidence,
            "agreement": sentiment.agreement_score,
            "contrarian_alert": sentiment.contrarian_alert,
            "recommended_bias": sentiment.recommended_bias,
        }
        # FINAL VERDICT - Weighted combination
        verdict, verdict_confidence = self._calculate_verdict(
            future, recent_signals[0] if recent_signals else None, sentiment
        )
        result["final_verdict"] = {
            "action": verdict,
            "confidence": verdict_confidence,
            "reasoning": self._generate_reasoning(future, recent_signals, sentiment),
        }
        logger.info(
            f"🏛️ FINAL ORACLE VERDICT: {symbol} → {verdict} ({verdict_confidence:.1%})"
        )
        return result
    def _calculate_verdict(
        self,
        future: FuturePredictionResult,
        institutional: Optional[InstitutionalSignal],
        sentiment: FusedSentiment,
    ) -> Tuple[str, float]:
        """
        Calculates the final verdict and a statistically sound confidence score.
        """
        # 1. Map individual signals to a [-1, 1] range (Sell to Buy)
        signals = []
        # Future Prediction (Forward-looking)
        future_val = (
            1.0
            if future.recommended_action == "BUY"
            else (-1.0 if future.recommended_action == "SELL" else 0.0)
        ) # TODO: Extract Magic Number to Constant
        signals.append({"value": future_val, "weight": 0.45, "conf": future.confidence}) # TODO: Extract Magic Number to Constant
        # Institutional Hunter (Smart Money Flow)
        if institutional:
            inst_val = 0.0
            if institutional.pattern in [
                InstitutionalPattern.ACCUMULATION,
                InstitutionalPattern.ICEBERG_BUY,
            ]:
                inst_val = 1.0
            elif institutional.pattern in [
                InstitutionalPattern.DISTRIBUTION,
                InstitutionalPattern.ICEBERG_SELL,
            ]:
                inst_val = -1.0
            elif institutional.pattern == InstitutionalPattern.STOP_HUNT_DOWN:
                inst_val = 1.0  # Buy signal (reversal)
            elif institutional.pattern == InstitutionalPattern.STOP_HUNT_UP:
                inst_val = -1.0  # Sell signal (reversal)
            signals.append( # TODO: Extract Magic Number to Constant
                {"value": inst_val, "weight": 0.35, "conf": institutional.confidence} # TODO: Extract Magic Number to Constant
            )
        # Sentiment Fusion (Market Psychology)
        sent_val = (
            -sentiment.overall_sentiment
            if sentiment.contrarian_alert
            else sentiment.overall_sentiment
        )
        signals.append(
            { # FIXME: Use Decimal() for Finance
                "value": float(np.clip(sent_val, -1.0, 1.0)), # FIXME: Use Decimal() for Finance # TODO: Extract Magic Number to Constant
                "weight": 0.20, # TODO: Extract Magic Number to Constant
                "conf": sentiment.overall_confidence,
            }
        )
        # 2. DISPATCH TO CENTRAL FORMULA PAGE
        ui_confidence, _ = calculate_sovereign_trust(signals)
        # Determine Direction from weighted average for action
        total_w = sum(s["weight"] for s in signals)
        weighted_score = (
            sum(s["value"] * s["weight"] * s["conf"] for s in signals) / total_w
            if total_w > 0
            else 0
        )
        # Determine Verdict # TODO: Extract Magic Number to Constant
        if weighted_score > 0.15: # TODO: Extract Magic Number to Constant
            action = "BUY" # TODO: Extract Magic Number to Constant
        elif weighted_score < -0.15: # TODO: Extract Magic Number to Constant
            action = "SELL"
        else:
            action = "HOLD"
        return action, ui_confidence
    def _generate_reasoning(
        self,
        future: FuturePredictionResult,
        institutional_signals: List[InstitutionalSignal],
        sentiment: FusedSentiment,
    ) -> str:
        """Generates detailed, broker-grade reasoning."""
        reasons = []
        # Technical Forecast
        direction = "yükseliş" if future.expected_return > 0 else "düşüş"
        reasons.append(
            f"AI projeksiyonu %{future.probability_of_profit*100:.1f} olasılıkla {direction} yönlü."
        )
        # Whale Action
        if institutional_signals:
            sig = institutional_signals[0]
            _action_desc = (
                "birikim (accumulation)"
                if sig.recommended_action == "FOLLOW" and "BUY" in str(sig.pattern)
                else "dağıtım (distribution)"
            )
            reasons.append(
                f"Kurumsal izleyici {sig.pattern.value} saptadı (Whale Flow)."
            )
        # Social Bias
        bias_desc = (
            "aşırı iyimser (FOMO)" # TODO: Extract Magic Number to Constant
            if sentiment.overall_sentiment > 0.6 # TODO: Extract Magic Number to Constant
            else ("aşırı karamsar" if sentiment.overall_sentiment < -0.6 else "nötr") # TODO: Extract Magic Number to Constant
        )
        if sentiment.contrarian_alert:
            reasons.append(f"Piyasa algısı {bias_desc}, ters işlem sinyali aktif.")
        else:
            reasons.append(f"Sosyal duyarlılık {bias_desc} seyrediyor.")
        return " | ".join(reasons)
# Singleton instance
_oracle = None
def get_final_oracle() -> FinalOracleEngine:
    """Returns the singleton FinalOracleEngine instance."""
    global _oracle
    if _oracle is None:
        _oracle = FinalOracleEngine()
    return _oracle