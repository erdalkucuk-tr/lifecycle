"""
Crypto Calendar/Events Signal Service
Tracks important crypto events (token unlocks, listings, upgrades, etc.)
and provides signals based on upcoming events.
"""
import httpx
import logging
from typing import Dict, List, Optional
from datetime import datetime, timedelta
from enum import Enum

logger = logging.getLogger("calendar-service")


class EventImpact(Enum):
    HIGH = "HIGH"       # Major impact (halving, ETF, mainnet)
    MEDIUM = "MEDIUM"   # Moderate impact (listing, partnership)
    LOW = "LOW"         # Minor impact (AMA, update)


class EventType(Enum):
    TOKEN_UNLOCK = "TOKEN_UNLOCK"       # Bearish - supply increase
    LISTING = "LISTING"                  # Bullish - new exchange
    DELISTING = "DELISTING"             # Bearish - removed from exchange
    MAINNET = "MAINNET"                  # Bullish - major upgrade
    HALVING = "HALVING"                  # Bullish - supply decrease
    AIRDROP = "AIRDROP"                  # Mixed - free tokens
    FORK = "FORK"                        # Mixed - chain split
    BURN = "BURN"                        # Bullish - supply decrease
    PARTNERSHIP = "PARTNERSHIP"          # Bullish - adoption
    UPGRADE = "UPGRADE"                  # Bullish - improvement
    CONFERENCE = "CONFERENCE"            # Neutral - exposure
    EARNINGS = "EARNINGS"                # Mixed - financial report
    TOKEN_SALE = "TOKEN_SALE"            # Bearish - supply increase
    STAKING = "STAKING"                  # Bullish - locked supply


# Event impact on price direction
EVENT_SIGNALS = {
    EventType.TOKEN_UNLOCK: ("BEARISH", -0.5),    # Selling pressure
    EventType.LISTING: ("BULLISH", 0.6),          # More accessibility
    EventType.DELISTING: ("BEARISH", -0.8),       # Panic sell
    EventType.MAINNET: ("BULLISH", 0.7),          # Major milestone
    EventType.HALVING: ("BULLISH", 0.9),          # Scarcity
    EventType.AIRDROP: ("NEUTRAL", 0.1),          # Short-term sell pressure
    EventType.FORK: ("NEUTRAL", 0.0),             # Uncertainty
    EventType.BURN: ("BULLISH", 0.5),             # Scarcity
    EventType.PARTNERSHIP: ("BULLISH", 0.4),      # Adoption
    EventType.UPGRADE: ("BULLISH", 0.3),          # Improvement
    EventType.CONFERENCE: ("NEUTRAL", 0.1),       # Potential announcements
    EventType.EARNINGS: ("NEUTRAL", 0.0),         # Depends on results
    EventType.TOKEN_SALE: ("BEARISH", -0.4),      # Dilution
    EventType.STAKING: ("BULLISH", 0.4),          # Supply lockup
}


# Keywords to detect event types from titles
EVENT_KEYWORDS = {
    EventType.TOKEN_UNLOCK: ["unlock", "release", "vesting", "cliff"],
    EventType.LISTING: ["listing", "listed", "trading starts", "launches on"],
    EventType.DELISTING: ["delist", "removal", "removed from"],
    EventType.MAINNET: ["mainnet", "main net", "launch", "goes live"],
    EventType.HALVING: ["halving", "halvening", "block reward"],
    EventType.AIRDROP: ["airdrop", "air drop", "free tokens", "claim"],
    EventType.FORK: ["fork", "hard fork", "soft fork", "upgrade fork"],
    EventType.BURN: ["burn", "burning", "destroyed", "deflation"],
    EventType.PARTNERSHIP: ["partnership", "partner", "collaboration", "integration"],
    EventType.UPGRADE: ["upgrade", "update", "v2", "v3", "improvement"],
    EventType.CONFERENCE: ["conference", "summit", "event", "meetup"],
    EventType.STAKING: ["staking", "stake", "validator", "delegation"],
}


# Cache for events
_events_cache: Dict[str, Dict] = {}
_cache_expiry = timedelta(hours=1)


def detect_event_type(title: str) -> Optional[EventType]:
    """Detect event type from title using keywords."""
    title_lower = title.lower()
    
    for event_type, keywords in EVENT_KEYWORDS.items():
        for keyword in keywords:
            if keyword in title_lower:
                return event_type
    
    return None


async def fetch_crypto_events(symbol: str = None, days_ahead: int = 7) -> List[Dict]:
    """
    Fetch upcoming crypto events.
    Uses CoinMarketCal API or fallback to manual data.
    """
    events = []
    currency = symbol.replace("USDT", "").upper() if symbol else None
    
    # Check cache
    cache_key = currency or "all"
    if cache_key in _events_cache:
        cached = _events_cache[cache_key]
        if datetime.now() - cached["timestamp"] < _cache_expiry:
            return cached["events"]
    
    try:
        # Try CoinMarketCal API (free tier)
        url = "https://coinmarketcal.com/api/v1/events"
        params = {
            "max": 20,
            "dateRangeStart": datetime.now().strftime("%Y-%m-%d"),
            "dateRangeEnd": (datetime.now() + timedelta(days=days_ahead)).strftime("%Y-%m-%d"),
        }
        if currency:
            params["coins"] = currency
        
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(url, params=params)
            if resp.status_code == 200:
                data = resp.json()
                for item in data.get("body", []):
                    event_type = detect_event_type(item.get("title", ""))
                    events.append({
                        "title": item.get("title", ""),
                        "date": item.get("date_event", ""),
                        "coins": item.get("coins", []),
                        "categories": item.get("categories", []),
                        "event_type": event_type.value if event_type else "UNKNOWN",
                        "source": "CoinMarketCal"
                    })
    except Exception as e:
        logger.debug(f"CoinMarketCal API unavailable: {e}")
    
    # Fallback: Use known major events (hardcoded for reliability)
    if not events:
        major_events = get_known_major_events(currency)
        events.extend(major_events)
    
    # Cache results
    _events_cache[cache_key] = {
        "timestamp": datetime.now(),
        "events": events
    }
    
    return events


def get_known_major_events(currency: str = None) -> List[Dict]:
    """
    Returns known major upcoming events.
    This is a fallback when API is unavailable.
    """
    now = datetime.now()
    events = []
    
    # Major known events (update periodically)
    known_events = [
        # Bitcoin events
        {"coin": "BTC", "title": "Bitcoin Halving 2028", "date": "2028-04-01", "type": EventType.HALVING},
        
        # Regular token unlocks (examples)
        {"coin": "ARB", "title": "Arbitrum Token Unlock", "date": "2024-03-16", "type": EventType.TOKEN_UNLOCK},
        {"coin": "APT", "title": "Aptos Token Unlock", "date": "2024-03-12", "type": EventType.TOKEN_UNLOCK},
        {"coin": "OP", "title": "Optimism Token Unlock", "date": "2024-03-29", "type": EventType.TOKEN_UNLOCK},
        
        # Ethereum upgrades
        {"coin": "ETH", "title": "Ethereum Dencun Upgrade", "date": "2024-03-13", "type": EventType.UPGRADE},
    ]
    
    for event in known_events:
        try:
            event_date = datetime.strptime(event["date"], "%Y-%m-%d")
            days_until = (event_date - now).days
            
            # Only include events within next 30 days
            if 0 <= days_until <= 30:
                if currency is None or event["coin"] == currency:
                    events.append({
                        "title": event["title"],
                        "date": event["date"],
                        "coins": [event["coin"]],
                        "event_type": event["type"].value,
                        "days_until": days_until,
                        "source": "Known Events"
                    })
        except:
            continue
    
    return events


async def get_calendar_signal(symbol: str) -> Dict:
    """
    Get calendar-based signal for a symbol.
    Returns dict with upcoming events and trading recommendation.
    """
    events = await fetch_crypto_events(symbol, days_ahead=14)
    
    if not events:
        return {
            "symbol": symbol,
            "signal": "NEUTRAL",
            "score": 0.0,
            "events_count": 0,
            "upcoming_events": [],
            "recommendation": "No significant events in the next 14 days"
        }
    
    # Analyze events
    total_score = 0.0
    analyzed_events = []
    
    for event in events:
        event_type_str = event.get("event_type", "UNKNOWN")
        
        try:
            event_type = EventType(event_type_str)
            direction, impact = EVENT_SIGNALS.get(event_type, ("NEUTRAL", 0.0))
        except:
            direction, impact = "NEUTRAL", 0.0
        
        # Calculate days until event
        try:
            event_date = datetime.strptime(event["date"][:10], "%Y-%m-%d")
            days_until = (event_date - datetime.now()).days
        except:
            days_until = 7
        
        # Closer events have more impact
        time_factor = max(0.1, 1.0 - (days_until / 14))
        adjusted_impact = impact * time_factor
        total_score += adjusted_impact
        
        analyzed_events.append({
            "title": event["title"][:80],
            "date": event["date"][:10],
            "type": event_type_str,
            "direction": direction,
            "impact": round(adjusted_impact, 2),
            "days_until": days_until
        })
    
    # Determine signal
    avg_score = total_score / len(events) if events else 0
    
    if avg_score >= 0.3:
        signal = "BUY"
        recommendation = "Upcoming events are bullish. Good time to enter."
    elif avg_score <= -0.3:
        signal = "SELL"
        recommendation = "Upcoming events are bearish. Consider avoiding or exiting."
    else:
        signal = "NEUTRAL"
        recommendation = "Mixed or neutral events. Proceed with caution."
    
    return {
        "symbol": symbol,
        "signal": signal,
        "score": round(avg_score, 3),
        "events_count": len(events),
        "upcoming_events": analyzed_events[:5],
        "recommendation": recommendation
    }


async def should_trade_based_on_calendar(symbol: str, trade_side: str) -> tuple[bool, str]:
    """
    Check if calendar events support the trade.
    Returns (should_trade, reason)
    """
    try:
        signal = await get_calendar_signal(symbol)
        
        calendar_signal = signal["signal"]
        calendar_score = signal["score"]
        events = signal["upcoming_events"]
        
        # Check for imminent high-impact bearish events (token unlocks)
        for event in events:
            if event["days_until"] <= 3:  # Within 3 days
                if event["type"] == EventType.TOKEN_UNLOCK.value:
                    if trade_side == "BUY":
                        return False, f"Token unlock in {event['days_until']} days - avoid buying"
                elif event["type"] == EventType.DELISTING.value:
                    return False, f"Delisting in {event['days_until']} days - avoid trading"
        
        # General signal check
        if trade_side == "BUY" and calendar_score < -0.4:
            return False, f"Calendar bearish ({calendar_score:.2f}), avoid buying"
        
        if trade_side == "SELL" and calendar_score > 0.4:
            return False, f"Calendar bullish ({calendar_score:.2f}), avoid selling"
        
        return True, f"Calendar OK (score: {calendar_score:.2f}, events: {signal['events_count']})"
        
    except Exception as e:
        logger.warning(f"Calendar check failed for {symbol}: {e}")
        return True, "Calendar check unavailable, proceeding"
