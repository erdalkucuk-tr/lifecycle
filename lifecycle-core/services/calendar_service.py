from datetime import timedelta
"""
Economic Calendar Service (Bulk Fetch Optimized)
Fetches economic events globally and caches them.
Checks trade safety against cached events locally.
"""
import logging
import sys
# =============================================================================
# CENTRAL CONFIGURATION INTEGRATION
# =============================================================================
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
logger = logging.getLogger("calendar-service")
# ============================================================================
# GLOBAL CALENDAR CACHE
# ============================================================================
_CALENDAR_CACHE = []
_LAST_CALENDAR_FETCH = None
_CALENDAR_CACHE_EXPIRY = timedelta(minutes=60)  # Fetch hourly
async def fetch_calendar_events_bulk():
    """
    Fetches today's high impact economic events in a single operation.
    """
    global _CALENDAR_CACHE, _LAST_CALENDAR_FETCH
    if (
        _LAST_CALENDAR_FETCH
        and (get_istanbul_now() - _LAST_CALENDAR_FETCH) < _CALENDAR_CACHE_EXPIRY
    ):
        return
    logger.info("📅 [Bulk Calendar] Fetching Economic Events...")
    events = []
    try:
        api_key = EXTERNAL_API_CONFIG["economic_calendar"]
        if not api_key:
            logger.debug("📅 Calendar API key not configured. Skipping event fetch.")
            return
        # Example implementation structure (requires valid endpoint)
        # url = f"https://financialmodelingprep.com/api/v3/economic_calendar?apikey={api_key}"
        # async with httpx.AsyncClient() as client:
        #    resp = await client.get(url)
        #    if resp.status_code == 200:
        #        events = resp.json()
    except Exception as e:
        logger.error(f"Calendar bulk fetch failed: {e}")
    _CALENDAR_CACHE = events
    _LAST_CALENDAR_FETCH = get_istanbul_now()
async def should_trade_based_on_calendar(
    symbol: str, signal_side: str
) -> tuple[bool, str]:
    """
    Checks if a high-impact event makes trading unsafe.
    Uses memory cache.
    """
    await fetch_calendar_events_bulk()
    # 1. Determine involved fiat currencies
    # BTCUSDT -> USD
    # EURUSDT -> EUR, USD
    currencies = ["USD"]  # Default to USD for crypto
    if "EUR" in symbol:
        currencies.append("EUR")
    if "GBP" in symbol:
        currencies.append("GBP")
    if "JPY" in symbol:
        currencies.append("JPY")
    now_ts = get_istanbul_now().timestamp()
    for event in _CALENDAR_CACHE:
        if event["currency"] in currencies and event["impact"] == "HIGH":
            event_ts = event.get("timestamp", 0)
            # Risk Window: 30 mins before to 30 mins after
            diff = event_ts - now_ts
            if -1800 < diff < 1800:  # Within +/- 30 mins # TODO: Extract Magic Number to Constant
                return False, f"⛔ Event: {event['name']} is imminent!"
            # Warning Window: 2 hours before
            if 0 < diff < 7200: # TODO: Extract Magic Number to Constant
                logger.info(
                    f"⚠️ Calendar Warning: {event['name']} in {int(diff/60)} mins"
                )
    return True, "OK"