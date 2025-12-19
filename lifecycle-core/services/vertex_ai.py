"""
Google Vertex AI / Gemini Integration for Advanced Signal Generation & Assistant.
This service provides AI-powered market analysis, sentiment analysis, and chat capabilities.
"""
import asyncio
import logging
import httpx
import os
import json
from typing import Optional, Dict, Any, List
from datetime import datetime

logger = logging.getLogger("vertex_ai")

# Configuration
GOOGLE_AI_SECRET = os.getenv("GOOGLE_AI_SECRET", "")
GEMINI_API_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash-exp:generateContent"

async def call_gemini(prompt: str, temperature: float = 0.3) -> str:
    """Helper to call Gemini API"""
    if not GOOGLE_AI_SECRET:
        return "AI_NOT_CONFIGURED"
        
    headers = {"Content-Type": "application/json"}
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": temperature,
            "maxOutputTokens": 1000
        }
    }
    
    try:
        url = f"{GEMINI_API_URL}?key={GOOGLE_AI_SECRET}"
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(url, json=payload, headers=headers)
            
            # Handle Quota Limit (429) specifically
            if response.status_code == 429:
                logger.warning("⚠️ Gemini API Quota Limit Reached (429). Pausing requests.")
                # Return explicit error signal that caller can handle (or just error string)
                return "ERROR: RESOURCE_EXHAUSTED"

            if response.status_code != 200:
                logger.error(f"Gemini API Error: {response.text}")
                return f"ERROR: {response.status_code}"
            
            data = response.json()
            return data.get("candidates", [{}])[0].get("content", {}).get("parts", [{}])[0].get("text", "")
            
    except Exception as e:
        logger.error(f"Gemini Call Failed: {e}")
        return f"ERROR: {e}"

async def analyze_market_with_ai(
    symbol: str,
    current_price: float,
    rsi: float,
    ema_score: float,
    macd_trend: str,
    volume_24h: float,
    price_change_24h: float
) -> Dict[str, Any]:
    """
    Send market data to Google Gemini for AI analysis.
    """
    prompt = f"""You are an expert cryptocurrency trading analyst. Analyze the following market data and provide a trading recommendation.

**Market Data for {symbol}:**
- Current Price: ${current_price:,.2f}
- 24h Price Change: {price_change_24h:+.2f}%
- RSI (14): {rsi:.1f}
- EMA Score (0-1): {ema_score:.2f} (0.5 is neutral, >0.7 bullish, <0.3 bearish)
- MACD Trend: {macd_trend}
- 24h Volume: ${volume_24h:,.0f}

**Provide your analysis in the following JSON format (ONLY JSON):**
{{
    "action": "BUY" or "SELL" or "HOLD",
    "confidence": 0.0 to 1.0,
    "reasoning": "Brief explanation (max 100 words)",
    "risk_level": "LOW" or "MEDIUM" or "HIGH",
    "price_target": optional price target,
    "stop_loss": suggested stop loss price
}}

Be objective and consider both technical and risk factors. Only recommend BUY if confidence > 0.7, SELL if confidence < 0.3.
"""
    response_text = await call_gemini(prompt)

    # Check for Quota Limit
    if "RESOURCE_EXHAUSTED" in response_text:
        return {"action": "HOLD", "confidence": 0.0, "reasoning": "AI Quota Exceeded - Pausing", "risk_level": "HIGH"}
    
    # Parse JSON
    try:
        json_start = response_text.find("{")
        json_end = response_text.rfind("}") + 1
        if json_start != -1:
            return json.loads(response_text[json_start:json_end])
    except:
        pass
        
    return {"action": "HOLD", "confidence": 0.0, "reasoning": "AI Parse Error", "risk_level": "HIGH"}

async def analyze_sentiment_from_text(headlines: List[str]) -> Dict[str, Any]:
    """
    Analyzes sentiment from a list of news headlines.
    """
    if not headlines:
        return {"sentiment_score": 50, "sentiment_label": "NEUTRAL"}
        
    prompt = f"""Analyze the sentiment of the following crypto news headlines and provide a Sentiment Score from 0 (Extreme Fear) to 100 (Extreme Greed).

Headlines:
{json.dumps(headlines)}

Response Format (JSON ONLY):
{{
    "sentiment_score": 0-100,
    "sentiment_label": "FEAR" | "NEUTRAL" | "GREED",
    "summary": "Brief summary of the news mood"
}}
"""
    response_text = await call_gemini(prompt)
    
    try:
        json_start = response_text.find("{")
        json_end = response_text.rfind("}") + 1
        if json_start != -1:
            return json.loads(response_text[json_start:json_end])
    except:
        pass
        
    return {"sentiment_score": 50, "sentiment_label": "NEUTRAL", "summary": "Error parsing AI response"}

async def chat_with_assistant(user_message: str, portfolio_context: Dict) -> str:
    """
    Chat with the Lifecycle Assistant.
    """
    context_str = json.dumps(portfolio_context, indent=2)
    
    prompt = f"""You are 'Lifecycle AI', a smart trading assistant. 
User's Portfolio & System Status:
{context_str}

User Question: "{user_message}"

Answer the user helpfuly, concisely, and professionally in Turkish (Türkçe). 
You can explain their portfolio status, analyze market trends (if asked), or explain system status.
If the user asks to perform an action (like "Sell BTC"), explain that you can't execute trades directly yet but can provide analysis.
"""
    return await call_gemini(prompt, temperature=0.7)

async def get_ai_market_summary(symbols: list) -> str:
    """Get a general market summary from AI."""
    prompt = f"Provide a brief (max 200 words) cryptocurrency market summary for: {', '.join(symbols)}."
    return await call_gemini(prompt)
