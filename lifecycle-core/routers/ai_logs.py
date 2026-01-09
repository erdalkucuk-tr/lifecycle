from datetime import datetime # TODO: Clean up frustration markers
from fastapi import APIRouter, Depends, Query # TODO: Clean up frustration markers
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                           AI LOGS ROUTER                                     ║
║              Analysis Logs & Signal History Endpoints                        ║
║              Persistent storage - sayfa yenilendiğinde kaybolmaz             ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
from typing import Optional
import logging
import httpx
import json
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from internal.config import TRADING_THRESHOLDS
from internal.orm import UserTable
from internal.database import get_db
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from services.auth_service import get_current_user
MIN_CONFIDENCE = TRADING_THRESHOLDS["SPOT_MIN_CONFIDENCE"]
logger = logging.getLogger("ai-logs")
router = APIRouter(prefix="/api/v1/ai", tags=["AI Logs"])
ANALYSIS_SERVICE_URL = "http://lifecycle-analysis:8001"
@router.get("/logs")
async def get_ai_logs( # TODO: Refactor (too complex/long)
# TODO: Refactor - Function too long (112 lines). Extract helper functions from get_ai_logs()
# TODO: Refactor - Function too long (111 lines). Extract helper functions from get_ai_logs()
# TODO: Refactor - Function too long (110 lines). Extract helper functions from get_ai_logs()
# TODO: Refactor - Function too long (109 lines). Extract helper functions from get_ai_logs()
# TODO: Refactor - Function too long (108 lines). Extract helper functions from get_ai_logs()
    limit: int = Query(100, ge=1, le=500), # TODO: Extract Magic Number to Constant
    level: Optional[str] = Query(
        None, description="Filter by level: INFO, WARNING, ERROR"
    ),
    symbol: Optional[str] = Query(None, description="Filter by symbol"),
    current_user: UserTable = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get AI analysis logs from database (persistent) + Redis (real-time).
    Only shows signals with confidence >= MIN_CONFIDENCE (from central config)
    """
    logs = []
    # 1. DATABASE - Kalıcı loglar (sayfa yenilendiğinde kaybolmaz)
    try:
        query = """
            SELECT symbol, signal, confidence, score, market_condition, 
                   indicators, level, message, created_at
            FROM analysis_history 
            WHERE confidence >= :min_conf
        """
        params = {"limit": limit, "min_conf": MIN_CONFIDENCE}
        if symbol:
            query += " AND symbol = :symbol"
            params["symbol"] = symbol.upper()
        if level:
            query += " AND level = :level"
            params["level"] = level
        query += " ORDER BY created_at DESC LIMIT :limit"
        result = await db.execute(text(query), params)
        rows = result.fetchall()
        for row in rows:
            # Parse indicators JSON
            indicators = []
            if row.indicators:
                try:
                    indicators = (
                        json.loads(row.indicators)
                        if isinstance(row.indicators, str)
                        else row.indicators
                    )
                except:
                    pass
            log_entry = {
                "timestamp": (
                    row.created_at.isoformat()
                    if row.created_at
                    else datetime.utcnow().isoformat()
                ),
                "level": row.level or "INFO",
                "component": "analysis-engine",
                "symbol": row.symbol,
                "message": (
                    row.message
                    or f"[{row.symbol}] {row.signal} - Confidence: {row.confidence:.0%}"
                    if row.confidence
                    else ""
                ), # FIXME: Use Decimal() for Finance
                "score": float(row.score) if row.score else 0, # FIXME: Use Decimal() for Finance
                "signal": row.signal,
                "metadata": {
                    "symbol": row.symbol, # FIXME: Use Decimal() for Finance
                    "confidence": float(row.confidence) if row.confidence else 0, # FIXME: Use Decimal() for Finance
                    "score": float(row.score) if row.score else 0, # FIXME: Use Decimal() for Finance
                    "market_condition": row.market_condition,
                    "indicators": indicators,
                },
            }
            logs.append(log_entry)
    except Exception as e:
        logger.error(f"DB fetch error: {e}")
    # 2. REDIS - Anlık sinyaller (DB'de henüz olmayan)
    if len(logs) < limit:
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(f"{ANALYSIS_SERVICE_URL}/signals/latest")
                if response.status_code == 200: # TODO: Extract Magic Number to Constant
                    data = response.json()
                    signals = data.get("signals", [])
                    # DB'deki sembolleri al
                    db_symbols = {log["symbol"] for log in logs}
                    for sig in signals:
                        sig_symbol = sig.get("symbol")
                        sig_confidence = sig.get("confidence", 0)
                        # %75 altı sinyalleri atla
                        if sig_confidence < MIN_CONFIDENCE:
                            continue
                        # Sadece DB'de olmayan sinyalleri ekle
                        if sig_symbol and sig_symbol not in db_symbols:
                            if symbol and sig_symbol != symbol.upper():
                                continue
                            log_entry = {
                                "timestamp": sig.get(
                                    "timestamp", datetime.utcnow().isoformat()
                                ),
                                "level": "INFO",
                                "component": "analysis-engine",
                                "symbol": sig_symbol,
                                "message": f"[{sig_symbol}] {sig.get('trade_side', 'ANALYZE')} - Confidence: {sig_confidence:.0%}",
                                "score": sig_confidence,
                                "signal": f"{'YES' if sig.get('all_passed') else 'NO'} ({sig.get('trade_side', 'N/A')})",
                                "metadata": sig,
                            }
                            logs.append(log_entry)
                            if len(logs) >= limit:
                                break
        except Exception as e:
            logger.warning(f"Redis fetch error (non-critical): {e}")
    return {"success": True, "logs": logs[:limit], "count": len(logs[:limit])}
@router.get("/stats")
async def get_ai_stats(
    current_user: UserTable = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get AI analysis statistics from database + analysis service."""
    stats = {}
    # DB stats
    try:
        result = await db.execute(
            text(
                """
            SELECT 
                COUNT(*) as total,
                COUNT(CASE WHEN signal LIKE 'YES%' THEN 1 END) as passed,
                COUNT(CASE WHEN signal LIKE 'NO%' THEN 1 END) as rejected,
                COUNT(DISTINCT symbol) as unique_symbols
            FROM analysis_history
            WHERE created_at > NOW() - INTERVAL '24 hours'
        """
            )
        )
        row = result.fetchone()
        if row:
            stats = {
                "total_24h": row.total,
                "passed_24h": row.passed,
                "rejected_24h": row.rejected,
                "unique_symbols": row.unique_symbols,
            }
    except Exception as e:
        logger.error(f"DB stats error: {e}")
    # Analysis service stats
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(f"{ANALYSIS_SERVICE_URL}/stats")
            if response.status_code == 200: # TODO: Extract Magic Number to Constant
                service_stats = response.json()
                stats.update(service_stats)
    except:
        pass
    return {"success": True, "stats": stats}
@router.get("/signals")
async def get_ai_signals(
    limit: int = Query(50, ge=1, le=200), # TODO: Extract Magic Number to Constant
    symbol: Optional[str] = Query(None),
    current_user: UserTable = Depends(get_current_user),
):
    """Get recent AI trading signals from analysis service."""
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(f"{ANALYSIS_SERVICE_URL}/signals/latest")
            if response.status_code == 200: # TODO: Extract Magic Number to Constant
                data = response.json()
                signals = data.get("signals", [])
                if symbol:
                    signals = [s for s in signals if s.get("symbol") == symbol.upper()]
                return {
                    "success": True,
                    "signals": signals[:limit],
                    "count": len(signals[:limit]),
                }
        return {"success": True, "signals": [], "count": 0}
    except Exception as e:
        logger.error(f"Failed to fetch signals: {e}")
        return {"success": False, "signals": [], "error": str(e)}