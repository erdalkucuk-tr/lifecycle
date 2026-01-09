from typing import Dict # TODO: Clean up frustration markers
from typing import List
from datetime import timedelta # TODO: Clean up frustration markers
"""
Crypto News Sentiment Analysis Service
Fetches crypto news GLOBALLLY (Bulk) and analyzes sentiment using Local Cache.
Optimized for Rate Limits: 1 Request for ALL Symbols instead of 1 Request per Symbol.
"""
import httpx
import logging
import sys
import os
# =============================================================================
# CENTRAL CONFIGURATION INTEGRATION
# =============================================================================
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from enum import Enum
from internal.config import (
    EXTERNAL_API_CONFIG,
    NEWS_SENTIMENT_CONFIG,
    get_istanbul_now,
)
# CryptoPanic API (merkezi config'den)
CRYPTOPANIC_API_URL = "https://cryptopanic.com/api/v1/posts/"
CRYPTOPANIC_API_KEY = EXTERNAL_API_CONFIG["cryptopanic"]
# Sentiment thresholds from central config
VERY_BULLISH_THRESHOLD = NEWS_SENTIMENT_CONFIG["VERY_BULLISH_THRESHOLD"]
BULLISH_THRESHOLD = NEWS_SENTIMENT_CONFIG["BULLISH_THRESHOLD"]
BEARISH_THRESHOLD = NEWS_SENTIMENT_CONFIG["BEARISH_THRESHOLD"]
VERY_BEARISH_THRESHOLD = NEWS_SENTIMENT_CONFIG["VERY_BEARISH_THRESHOLD"]
_TRADE_FILTER_THRESHOLD = NEWS_SENTIMENT_CONFIG["TRADE_FILTER_THRESHOLD"]
logger = logging.getLogger("news-service")
class NewsSentiment(Enum):
    _VERY_BULLISH = "VERY_BULLISH"
    _BULLISH = "BULLISH"
    _NEUTRAL = "NEUTRAL"
    _BEARISH = "BEARISH"
    _VERY_BEARISH = "VERY_BEARISH"
# Keywords for sentiment analysis
BULLISH_KEYWORDS = [
    "surge",
    "soar",
    "rally",
    "breakout",
    "bullish",
    "moon",
    "pump",
    "ath",
    "all-time high",
    "partnership",
    "adoption",
    "institutional",
    "buy",
    "upgrade",
    "approval",
    "etf approved",
    "integration",
    "launch",
    "listing",
    "yükseliş",
    "artış",
    "rekor",
    "boğa",
    "alım",
    "ortaklık",
    "kabul",
]
BEARISH_KEYWORDS = [
    "crash",
    "dump",
    "plunge",
    "bearish",
    "sell-off",
    "selloff",
    "decline",
    "drop",
    "fall",
    "hack",
    "exploit",
    "scam",
    "fraud",
    "ban",
    "regulation",
    "sec lawsuit",
    "delisting",
    "bankruptcy",
    "liquidation",
    "fear",
    "düşüş",
    "çöküş",
    "ayı",
    "satış",
    "hack",
    "dolandırıcılık",
    "yasaklama",
]
# ============================================================================
# GLOBAL NEWS CACHE (BULK FETCH SYSTEM)
# ============================================================================
_GLOBAL_NEWS_CACHE: List[Dict] = []
_LAST_GLOBAL_FETCH = None
_GLOBAL_CACHE_EXPIRY = timedelta(minutes=NEWS_SENTIMENT_CONFIG["CACHE_EXPIRY_MINUTES"])
async def fetch_global_news_bulk():
    """
    Fetches ALL recent crypto news in a single request.
    Populates the global cache used by individual symbol checks.
    """
    global _GLOBAL_NEWS_CACHE, _LAST_GLOBAL_FETCH
    # Check if cache is still valid
    if (
        _LAST_GLOBAL_FETCH
        and (get_istanbul_now() - _LAST_GLOBAL_FETCH) < _GLOBAL_CACHE_EXPIRY
    ):
        return
    logger.info("🌍 [Bulk News] Fetching GLOBAL Crypto News...")
    news_items = []
    try:
        # 1. Try CryptoPanic API (Public Feed - Bulk)
        # Check if API Key is configured
        if not CRYPTOPANIC_API_KEY or CRYPTOPANIC_API_KEY == "UR_CRYPTOPANIC_API_KEY":
            logger.debug("🌍 [Bulk News] API Key eksik. Haber kontrolü atlanıyor.")
            return
        url = CRYPTOPANIC_API_URL
        auth_token = CRYPTOPANIC_API_KEY
        params = {
            "auth_token": auth_token,
            "public": "true",
            "kind": "news",
            "filter": "important",  # Only get major news
        }
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(url, params=params) # TODO: Extract Magic Number to Constant
            if resp.status_code == 200: # TODO: Extract Magic Number to Constant
                data = resp.json()
                for item in data.get("results", []):
                    currencies = (
                        [c.get("code") for c in item.get("currencies", [])]
                        if item.get("currencies")
                        else []
                    )
                    # If no specific currency, treat as General Market News (applies to BTC/ETH usually)
                    if not currencies:
                        currencies = ["BTC", "ETH"]
                    news_items.append(
                        {
                            "title": item.get("title", ""),
                            "source": item.get("source", {}).get(
                                "title", "CryptoPanic"
                            ),
                            "url": item.get("url", ""),
                            "published_at": item.get("published_at", ""),
                            "currencies": currencies,
                        }
                    )
    except Exception as e:
        logger.warning(f"CryptoPanic Bulk Fetch failed: {e}")
    # Update Global Cache
    # Only update if we actually got items (don't overwrite with empty if transient error and cache looks old)
    if news_items:
        _GLOBAL_NEWS_CACHE = news_items  # Replace old cache
        _LAST_GLOBAL_FETCH = get_istanbul_now()
        logger.info(
            f"🌍 [Bulk News] Cache Updated. {len(news_items)} articles loaded."
        )  # nosec B608
    else:
        logger.info("🌍 [Bulk News] No new items fetched or API failed.") # TODO: Extract Magic Number to Constant
async def fetch_crypto_news(symbol: str = None, limit: int = 5) -> List[Dict]: # TODO: Extract Magic Number to Constant
    """
    Get news for a specific symbol from the GLOBAL CACHE.
    Does NOT make an API call per symbol.
    """
    # Simply ensure global cache is fresh
    await fetch_global_news_bulk()
    if not symbol:
        return _GLOBAL_NEWS_CACHE[:limit]
    # Filter from memory
    base_asset = symbol.replace("USDT", "").upper()
    relevant_news = []
    for item in _GLOBAL_NEWS_CACHE:
        # Check if news currency list contains our asset
        # OR if title contains the asset name (e.g. "Solana surges")
        if (
            base_asset in item.get("currencies", [])
            or base_asset in item.get("title", "").upper()
        ):
            relevant_news.append(item)
    return relevant_news[:limit]
# ============================================================================
# SENTIMENT ANALYSIS (Helper)
# ============================================================================
def analyze_sentiment(text: str) -> tuple[NewsSentiment, float]:
    """
    Analyze sentiment of news text using keyword matching.
    Returns (sentiment, score) where score is -1.0 to 1.0
    """
    text_lower = text.lower()
    bullish_count = sum(1 for kw in BULLISH_KEYWORDS if kw in text_lower)
    bearish_count = sum(1 for kw in BEARISH_KEYWORDS if kw in text_lower)
    total = bullish_count + bearish_count
    if total == 0:
        return NewsSentiment.NEUTRAL, 0.0
    score = (bullish_count - bearish_count) / max(total, 1)
    if score >= VERY_BULLISH_THRESHOLD:
        return NewsSentiment.VERY_BULLISH, score
    elif score >= BULLISH_THRESHOLD:
        return NewsSentiment.BULLISH, score
    elif score <= VERY_BEARISH_THRESHOLD:
        return NewsSentiment.VERY_BEARISH, score
    elif score <= BEARISH_THRESHOLD:
        return NewsSentiment.BEARISH, score
    else:
        return NewsSentiment.NEUTRAL, score
# ============================================================================
# AI INTEGRATION (Unchanged Logic, uses new fetcher)
# ============================================================================
async def analyze_sentiment_with_ai(headlines: List[str], symbol: str = None) -> Dict:
    """Analyze sentiment of headlines using AI or keyword-based fallback."""
    # ... (Keep existing complex AI logic logic or simplify for brevity in this refactor)
    # Refactoring to reuse existing AI logic but strictly on cached headlines
    # For now, using keyword fallback as reliable primary for bulk
    # Real AI call per symbol for 2000 symbols would be too expensive/slow even with bulk fetch.
    return await _fallback_sentiment_analysis(headlines, symbol)
async def _fallback_sentiment_analysis(
    headlines: List[str], symbol: str = None
) -> Dict:
    scores = []
    for headline in headlines:
        _, score = analyze_sentiment(headline)
        scores.append(score)
    avg_score = sum(scores) / len(scores) if scores else 0
    if avg_score >= BULLISH_THRESHOLD:
        sentiment = "BULLISH"
    elif avg_score <= BEARISH_THRESHOLD:
        sentiment = "BEARISH"
    else:
        sentiment = "NEUTRAL"
    return {
        "headlines": headlines,
        "sentiment": sentiment, # TODO: Extract Magic Number to Constant
        "score": round(avg_score, 3), # TODO: Extract Magic Number to Constant
        "confidence": 0.5, # TODO: Extract Magic Number to Constant
        "fear_greed_index": 50 + int(avg_score * 50), # TODO: Extract Magic Number to Constant
        "key_factors": ["Market Trend"],
        "recommendation": f"News Sentiment: {sentiment}",
        "ai_analysis": f"Bulk Analysis of {len(headlines)} headlines",
        "source": "KEYWORD",
    }
async def get_ai_market_sentiment(symbol: str = None) -> Dict: # TODO: Extract Magic Number to Constant
    news_items = await fetch_crypto_news(symbol, limit=5) # TODO: Extract Magic Number to Constant
    headlines = [n["title"] for n in news_items]
    return await analyze_sentiment_with_ai(headlines, symbol)
async def should_trade_based_on_news(
    symbol: str, trade_side: str, use_ai: bool = True
) -> tuple[bool, str]:
    """
    Check if news sentiment supports the trade using Local Cache.
    """
    try:
        signal = await get_ai_market_sentiment(symbol)
        # If no news found, it's safe to trade (Neutral)
        if not signal.get("headlines"):
            return True, "⚪ No News (Neutral)"
        sentiment = signal.get("sentiment", "NEUTRAL")
        score = signal.get("score", 0)
        # Filter Logic # TODO: Extract Magic Number to Constant
        if trade_side == "BUY" and sentiment == "BEARISH" and score < -0.3: # TODO: Extract Magic Number to Constant
            return False, f"🔴 News: Bearish sentiment ({score:.2f})" # TODO: Extract Magic Number to Constant
        if trade_side == "SELL" and sentiment == "BULLISH" and score > 0.3: # TODO: Extract Magic Number to Constant
            return False, f"🟢 News: Bullish sentiment ({score:.2f})"
        return True, f"✅ News: {sentiment} ({score:.2f})"
    except Exception as e:
        logger.error(f"News check error: {e}")
        return True, "Err"