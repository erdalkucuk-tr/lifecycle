"""
Crypto News Sentiment Analysis Service
Fetches crypto news and analyzes sentiment for trading signals.
"""
import httpx
import logging
from typing import Dict, List, Optional
from datetime import datetime, timedelta
from enum import Enum

logger = logging.getLogger("news-service")


class NewsSentiment(Enum):
    VERY_BULLISH = "VERY_BULLISH"
    BULLISH = "BULLISH"
    NEUTRAL = "NEUTRAL"
    BEARISH = "BEARISH"
    VERY_BEARISH = "VERY_BEARISH"


# Keywords for sentiment analysis
BULLISH_KEYWORDS = [
    "surge", "soar", "rally", "breakout", "bullish", "moon", "pump", "ath", 
    "all-time high", "partnership", "adoption", "institutional", "buy", 
    "upgrade", "approval", "etf approved", "integration", "launch", "listing",
    "yükseliş", "artış", "rekor", "boğa", "alım", "ortaklık", "kabul"
]

BEARISH_KEYWORDS = [
    "crash", "dump", "plunge", "bearish", "sell-off", "selloff", "decline",
    "drop", "fall", "hack", "exploit", "scam", "fraud", "ban", "regulation",
    "sec lawsuit", "delisting", "bankruptcy", "liquidation", "fear",
    "düşüş", "çöküş", "ayı", "satış", "hack", "dolandırıcılık", "yasaklama"
]

# News cache to avoid redundant API calls
_news_cache: Dict[str, Dict] = {}
_cache_expiry = timedelta(minutes=15)


async def fetch_crypto_news(symbol: str = None, limit: int = 20) -> List[Dict]:
    """
    Fetch crypto news from CryptoPanic API (free tier).
    Falls back to CoinGecko news if CryptoPanic fails.
    """
    news_items = []
    
    # Extract base currency (e.g., BTC from BTCUSDT)
    currency = symbol.replace("USDT", "").lower() if symbol else None
    
    # Check cache first
    cache_key = currency or "general"
    if cache_key in _news_cache:
        cached = _news_cache[cache_key]
        if datetime.now() - cached["timestamp"] < _cache_expiry:
            return cached["news"]
    
    try:
        # Try CryptoPanic API (free, no auth required for public feed)
        url = "https://cryptopanic.com/api/v1/posts/"
        params = {
            "auth_token": "free",  # Public feed
            "public": "true",
            "kind": "news",
        }
        if currency:
            params["currencies"] = currency.upper()
        
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(url, params=params)
            if resp.status_code == 200:
                data = resp.json()
                for item in data.get("results", [])[:limit]:
                    news_items.append({
                        "title": item.get("title", ""),
                        "source": item.get("source", {}).get("title", "Unknown"),
                        "url": item.get("url", ""),
                        "published_at": item.get("published_at", ""),
                        "votes": item.get("votes", {}),
                        "currencies": [c.get("code") for c in item.get("currencies", [])]
                    })
    except Exception as e:
        logger.warning(f"CryptoPanic API failed: {e}")
    
    # Fallback: Use Binance announcements
    if not news_items:
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                url = "https://www.binance.com/bapi/composite/v1/public/cms/article/list/query"
                params = {"type": 1, "pageNo": 1, "pageSize": limit}
                resp = await client.get(url, params=params)
                if resp.status_code == 200:
                    data = resp.json()
                    for item in data.get("data", {}).get("catalogs", [{}])[0].get("articles", []):
                        news_items.append({
                            "title": item.get("title", ""),
                            "source": "Binance",
                            "url": f"https://www.binance.com/en/support/announcement/{item.get('code', '')}",
                            "published_at": item.get("releaseDate", ""),
                            "currencies": []
                        })
        except Exception as e:
            logger.warning(f"Binance announcements failed: {e}")
    
    # Cache the results
    _news_cache[cache_key] = {
        "timestamp": datetime.now(),
        "news": news_items
    }
    
    return news_items


def analyze_sentiment(text: str) -> tuple[NewsSentiment, float]:
    """
    Analyze sentiment of news text using keyword matching.
    Returns (sentiment, score) where score is -1.0 to 1.0
    This is the fast fallback method.
    """
    text_lower = text.lower()
    
    bullish_count = sum(1 for kw in BULLISH_KEYWORDS if kw in text_lower)
    bearish_count = sum(1 for kw in BEARISH_KEYWORDS if kw in text_lower)
    
    # Calculate score
    total = bullish_count + bearish_count
    if total == 0:
        return NewsSentiment.NEUTRAL, 0.0
    
    score = (bullish_count - bearish_count) / max(total, 1)
    
    # Determine sentiment
    if score >= 0.6:
        return NewsSentiment.VERY_BULLISH, score
    elif score >= 0.2:
        return NewsSentiment.BULLISH, score
    elif score <= -0.6:
        return NewsSentiment.VERY_BEARISH, score
    elif score <= -0.2:
        return NewsSentiment.BEARISH, score
    else:
        return NewsSentiment.NEUTRAL, score


# ============================================================================
# AI-POWERED SENTIMENT ANALYSIS (Google Gemini)
# ============================================================================

async def analyze_sentiment_with_ai(headlines: List[str], symbol: str = None) -> Dict:
    """
    Advanced AI-powered sentiment analysis using Google Gemini.
    Analyzes multiple headlines and returns detailed sentiment breakdown.
    
    Returns:
        {
            "sentiment": "BULLISH" | "BEARISH" | "NEUTRAL",
            "score": -1.0 to 1.0,
            "confidence": 0.0 to 1.0,
            "fear_greed_index": 0-100,
            "key_factors": ["factor1", "factor2"],
            "recommendation": "text",
            "ai_analysis": "detailed analysis"
        }
    """
    try:
        from services.vertex_ai import call_gemini
        import json
        
        if not headlines:
            return {
                "sentiment": "NEUTRAL",
                "score": 0.0,
                "confidence": 0.5,
                "fear_greed_index": 50,
                "key_factors": [],
                "recommendation": "Haber bulunamadı",
                "ai_analysis": "Analiz edilecek haber yok"
            }
        
        symbol_context = f" for {symbol}" if symbol else ""
        headlines_text = "\n".join([f"- {h}" for h in headlines[:10]])  # Max 10 headlines
        
        prompt = f"""You are an expert crypto market sentiment analyst. Analyze the following news headlines{symbol_context} and provide a comprehensive sentiment analysis.

**News Headlines:**
{headlines_text}

**Analyze and respond in the following JSON format ONLY:**
{{
    "sentiment": "VERY_BULLISH" | "BULLISH" | "NEUTRAL" | "BEARISH" | "VERY_BEARISH",
    "score": -1.0 to 1.0 (negative = bearish, positive = bullish),
    "confidence": 0.0 to 1.0 (how confident are you in this analysis),
    "fear_greed_index": 0 to 100 (0 = extreme fear, 50 = neutral, 100 = extreme greed),
    "key_factors": ["list", "of", "key", "factors", "affecting", "sentiment"],
    "market_impact": "SHORT_TERM" | "MEDIUM_TERM" | "LONG_TERM",
    "recommendation": "Brief trading recommendation in Turkish",
    "ai_analysis": "Detailed analysis in Turkish (max 100 words)"
}}

Be objective and consider:
1. The tone and implications of each headline
2. Potential market impact
3. Credibility indicators
4. Any contradicting signals

Respond with valid JSON only, no markdown."""

        response_text = await call_gemini(prompt, temperature=0.2)
        
        # Parse JSON response
        try:
            json_start = response_text.find("{")
            json_end = response_text.rfind("}") + 1
            if json_start != -1:
                result = json.loads(response_text[json_start:json_end])
                
                # Validate and normalize
                result["sentiment"] = result.get("sentiment", "NEUTRAL")
                result["score"] = max(-1.0, min(1.0, float(result.get("score", 0))))
                result["confidence"] = max(0.0, min(1.0, float(result.get("confidence", 0.5))))
                result["fear_greed_index"] = max(0, min(100, int(result.get("fear_greed_index", 50))))
                result["key_factors"] = result.get("key_factors", [])[:5]
                result["market_impact"] = result.get("market_impact", "SHORT_TERM")
                result["recommendation"] = result.get("recommendation", "Analiz tamamlandı")
                result["ai_analysis"] = result.get("ai_analysis", "AI analizi tamamlandı")
                result["source"] = "AI"
                
                logger.info(f"🤖 AI Sentiment for {symbol}: {result['sentiment']} (score: {result['score']:.2f}, confidence: {result['confidence']:.2f})")
                
                return result
        except json.JSONDecodeError as e:
            logger.warning(f"AI response parse error: {e}")
        
        # Fallback to keyword analysis
        return await _fallback_sentiment_analysis(headlines, symbol)
        
    except Exception as e:
        logger.error(f"AI Sentiment analysis failed: {e}")
        return await _fallback_sentiment_analysis(headlines, symbol)


async def _fallback_sentiment_analysis(headlines: List[str], symbol: str = None) -> Dict:
    """Fallback to keyword-based analysis when AI is unavailable."""
    scores = []
    for headline in headlines:
        _, score = analyze_sentiment(headline)
        scores.append(score)
    
    avg_score = sum(scores) / len(scores) if scores else 0
    
    if avg_score >= 0.6:
        sentiment = "VERY_BULLISH"
    elif avg_score >= 0.2:
        sentiment = "BULLISH"
    elif avg_score <= -0.6:
        sentiment = "VERY_BEARISH"
    elif avg_score <= -0.2:
        sentiment = "BEARISH"
    else:
        sentiment = "NEUTRAL"
    
    fear_greed = int(50 + (avg_score * 50))  # Convert -1,1 to 0,100
    
    return {
        "sentiment": sentiment,
        "score": round(avg_score, 3),
        "confidence": 0.6,  # Lower confidence for keyword-based
        "fear_greed_index": fear_greed,
        "key_factors": [],
        "market_impact": "SHORT_TERM",
        "recommendation": "Keyword analizi kullanıldı",
        "ai_analysis": f"AI servisine ulaşılamadı. Keyword analizi sonucu: {sentiment}",
        "source": "KEYWORD"
    }


async def get_ai_market_sentiment(symbol: str = None) -> Dict:
    """
    Get comprehensive AI-powered market sentiment for a symbol.
    Combines news fetching with AI analysis.
    """
    # Fetch latest news
    news_items = await fetch_crypto_news(symbol, limit=10)
    
    if not news_items:
        return {
            "symbol": symbol,
            "sentiment": "NEUTRAL",
            "score": 0.0,
            "confidence": 0.5,
            "fear_greed_index": 50,
            "news_count": 0,
            "headlines": [],
            "key_factors": [],
            "recommendation": "Haber bulunamadı",
            "ai_analysis": "Analiz edilecek haber yok",
            "source": "NONE"
        }
    
    # Extract headlines
    headlines = [item.get("title", "") for item in news_items if item.get("title")]
    
    # Analyze with AI
    ai_result = await analyze_sentiment_with_ai(headlines, symbol)
    
    # Combine results
    return {
        "symbol": symbol,
        "sentiment": ai_result["sentiment"],
        "score": ai_result["score"],
        "confidence": ai_result["confidence"],
        "fear_greed_index": ai_result["fear_greed_index"],
        "news_count": len(news_items),
        "headlines": [
            {
                "title": item.get("title", "")[:100],
                "source": item.get("source", ""),
                "published_at": item.get("published_at", "")
            }
            for item in news_items[:5]
        ],
        "key_factors": ai_result.get("key_factors", []),
        "market_impact": ai_result.get("market_impact", "SHORT_TERM"),
        "recommendation": ai_result["recommendation"],
        "ai_analysis": ai_result["ai_analysis"],
        "source": ai_result.get("source", "AI")
    }


async def get_news_signal(symbol: str) -> Dict:
    """
    Get aggregated news signal for a symbol.
    Returns dict with sentiment summary and recommendation.
    """
    news_items = await fetch_crypto_news(symbol, limit=10)
    
    if not news_items:
        return {
            "symbol": symbol,
            "sentiment": NewsSentiment.NEUTRAL.value,
            "score": 0.0,
            "signal": "HOLD",
            "news_count": 0,
            "headlines": [],
            "recommendation": "No recent news found"
        }
    
    # Analyze each headline
    sentiments = []
    headlines = []
    
    for item in news_items:
        title = item.get("title", "")
        sentiment, score = analyze_sentiment(title)
        sentiments.append(score)
        headlines.append({
            "title": title[:100],
            "sentiment": sentiment.value,
            "score": score,
            "source": item.get("source", "")
        })
    
    # Calculate aggregate score
    avg_score = sum(sentiments) / len(sentiments) if sentiments else 0
    
    # Determine overall sentiment
    if avg_score >= 0.3:
        overall_sentiment = NewsSentiment.BULLISH
        signal = "BUY"
        recommendation = "Recent news sentiment is positive. Consider buying."
    elif avg_score <= -0.3:
        overall_sentiment = NewsSentiment.BEARISH
        signal = "SELL"
        recommendation = "Recent news sentiment is negative. Consider selling or avoiding."
    else:
        overall_sentiment = NewsSentiment.NEUTRAL
        signal = "HOLD"
        recommendation = "News sentiment is neutral. Wait for clearer signals."
    
    return {
        "symbol": symbol,
        "sentiment": overall_sentiment.value,
        "score": round(avg_score, 3),
        "signal": signal,
        "news_count": len(news_items),
        "headlines": headlines[:5],  # Top 5 headlines
        "recommendation": recommendation
    }


async def should_trade_based_on_news(symbol: str, trade_side: str, use_ai: bool = True) -> tuple[bool, str]:
    """
    Check if news sentiment supports the trade.
    Uses AI-powered sentiment analysis when available.
    Returns (should_trade, reason)
    
    Args:
        symbol: Trading pair (e.g., BTCUSDT)
        trade_side: "BUY" or "SELL"
        use_ai: Whether to use AI analysis (default True)
    """
    try:
        # Use AI-powered analysis if enabled
        if use_ai:
            signal = await get_ai_market_sentiment(symbol)
            source = signal.get("source", "AI")
        else:
            signal = await get_news_signal(symbol)
            source = "KEYWORD"
        
        news_sentiment = signal.get("sentiment", "NEUTRAL")
        news_score = signal.get("score", 0)
        confidence = signal.get("confidence", 0.5)
        fear_greed = signal.get("fear_greed_index", 50)
        
        # Build detailed reason
        reason_parts = [f"{source}"]
        
        # If buying, avoid very bearish sentiment
        if trade_side == "BUY":
            if news_sentiment == "VERY_BEARISH":
                return False, f"🔴 AI: Çok düşüş sinyali ({news_score:.2f}, FG:{fear_greed})"
            elif news_sentiment == "BEARISH" and news_score < -0.4:
                return False, f"🔴 AI: Güçlü düşüş haberleri ({news_score:.2f})"
            elif fear_greed < 20:  # Extreme Fear
                return False, f"😱 AI: Aşırı korku ortamı (FG:{fear_greed})"
        
        # If selling, avoid very bullish sentiment
        elif trade_side == "SELL":
            if news_sentiment == "VERY_BULLISH":
                return False, f"🟢 AI: Çok yükseliş sinyali ({news_score:.2f}, FG:{fear_greed})"
            elif news_sentiment == "BULLISH" and news_score > 0.4:
                return False, f"🟢 AI: Güçlü yükseliş haberleri ({news_score:.2f})"
            elif fear_greed > 80:  # Extreme Greed
                return False, f"🤑 AI: Aşırı açgözlülük ortamı (FG:{fear_greed})"
        
        # Sentiment supports the trade
        emoji = "🟢" if news_sentiment in ["BULLISH", "VERY_BULLISH"] else "🔴" if news_sentiment in ["BEARISH", "VERY_BEARISH"] else "⚪"
        return True, f"{emoji} AI: {news_sentiment} (skor:{news_score:.2f}, FG:{fear_greed}, güven:{confidence:.0%})"
        
    except Exception as e:
        logger.warning(f"AI News check failed for {symbol}: {e}")
        return True, "⚠️ AI analiz hatası, devam ediliyor"


async def should_trade_based_on_news_fast(symbol: str, trade_side: str) -> tuple[bool, str]:
    """
    Fast keyword-based news check (no AI).
    Use this when speed is critical or AI quota is limited.
    """
    return await should_trade_based_on_news(symbol, trade_side, use_ai=False)

