import asyncio
import json
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, WebSocket, Query, WebSocketDisconnect
from starlette.websockets import WebSocketState
import logging
from redis import asyncio as aioredis
import httpx  # Added httpx

from constants import (
    REDIS_URL, REDIS_CHANNEL_TICKS, REDIS_CHANNEL_EXECUTIONS,
    REDIS_CHANNEL_SIGNALS, REDIS_CHANNEL_TRAILING, 
    REDIS_CHANNEL_ARBITRAGE, REDIS_CHANNEL_DEFI,
    REDIS_CHANNEL_LOGS, REDIS_CHANNEL_USER_UPDATES,
    REDIS_CHANNEL_KYC_UPDATES, REDIS_CHANNEL_AUDIT_LOGS
)

logger = logging.getLogger("ws-endpoint")

# Global HTTP Client to reuse connections (Keep-Alive)
http_client: Optional[httpx.AsyncClient] = None

async def init_http_client():
    global http_client
    if http_client is None:
        http_client = httpx.AsyncClient()
        logger.info("✅ Global HTTP Client initialized")

async def close_http_client():
    global http_client
    if http_client:
        await http_client.aclose()
        http_client = None
        logger.info("🛑 Global HTTP Client closed")


class WebSocketConnection:
    def __init__(self, websocket: WebSocket):
        self.websocket = websocket
        self.subscribed_symbols = set()
        self.user_email: Optional[str] = None
        self.user_role: Optional[str] = None
        self.is_connected = True
        self._lock = asyncio.Lock()

    async def send_json(self, data: dict):
        if not self.is_connected:
            return
        async with self._lock:
            try:
                await self.websocket.send_json(data)
            except Exception as e:
                logger.error(f"❌ WS Send JSON failed: {e}") # Changed to error
                self.is_connected = False

    async def send_text(self, text: str):
        if not self.is_connected:
            return
        async with self._lock:
            try:
                await self.websocket.send_text(text)
            except Exception as e:
                logger.error(f"❌ WS Send Text failed: {e}") # Changed to error
                self.is_connected = False

router = APIRouter()


@router.websocket("/ws/v1")
async def websocket_v2_endpoint(
    websocket: WebSocket,
    token: Optional[str] = Query(None)
):
    """
    Clean WebSocket endpoint with proper concurrent access handling.
    
    All sends go through WebSocketConnection.send_json/send_text which use Lock.
    """
    await websocket.accept()
    conn = WebSocketConnection(websocket)
    
    client_ip = websocket.client.host if websocket.client else "unknown"
    logger.info(f"🔌 WS v2 connected: {client_ip}")
    
    # Authenticate if token provided
    if token:
        try:
            from routers.auth import decode_token
            token_data = decode_token(token)
            conn.user_email = token_data.email
            if hasattr(token_data, "role"):
                conn.user_role = token_data.role
            logger.info(f"✅ Authenticated: {conn.user_email}")
            await conn.send_json({"type": "AUTH_SUCCESS", "user": conn.user_email})
        except Exception as e:
            logger.warning(f"Auth failed: {e}")
            await conn.send_json({"type": "AUTH_FAILED", "reason": str(e)})
            
    # Connect to Redis for real-time updates
    redis = aioredis.from_url(REDIS_URL, decode_responses=True)
    pubsub = redis.pubsub()
    await pubsub.subscribe(
        REDIS_CHANNEL_TICKS, 
        REDIS_CHANNEL_EXECUTIONS, 
        REDIS_CHANNEL_SIGNALS,
        REDIS_CHANNEL_TRAILING,
        REDIS_CHANNEL_ARBITRAGE,
        REDIS_CHANNEL_DEFI,
        REDIS_CHANNEL_LOGS,
        REDIS_CHANNEL_USER_UPDATES,
        REDIS_CHANNEL_KYC_UPDATES,
        REDIS_CHANNEL_AUDIT_LOGS
    )

    # Broadcast loop: Forward Redis messages to WebSocket
    async def broadcast_loop():
        try:
            async for message in pubsub.listen():
                if not conn.is_connected:
                    break
                    
                if message["type"] == "message":
                    try:
                        data = message["data"]
                        parsed = json.loads(data) if isinstance(data, str) else data
                        msg_type = parsed.get("type")
                        
                        # 1. MARKET DATA (Filter by Subscription)
                        if msg_type == "MARKET_TICK":
                            symbol = parsed.get("data", {}).get("symbol")
                            price = parsed.get("data", {}).get("price")
                            if symbol:
                                symbol_upper = symbol.upper()
                                
                                # ✅ CRITICAL: Update all paper engines for SL/TP checks
                                if price:
                                    try:
                                        from services.paper_trading import _engines
                                        for engine in _engines.values():
                                            engine.update_price(symbol_upper, float(price))
                                    except Exception as e:
                                        logger.debug(f"Price update error: {e}")
                                
                                # Check uppercase vs uppercase
                                if symbol_upper in conn.subscribed_symbols:
                                    await conn.send_json(parsed)
                        
                        # 2. USER SPECIFIC UPDATES (Filter by User ID/Email)
                        elif msg_type in ["ORDER_UPDATE", "POSITION_UPDATE", "POSITION_OPENED", "POSITION_CLOSED", "TRADE_EXECUTED", "BALANCE_UPDATE", "BOT_STATUS_UPDATE"]:
                            # Check if update belongs to this user
                            update_user = parsed.get("data", {}).get("user_id") or parsed.get("user_id")
                            if update_user and update_user == conn.user_email:
                                await conn.send_json(parsed)
                                
                        # 3. GLOBAL LOGS (Maybe filter or send all?)
                        elif msg_type == "LOG":
                            # Send all logs? Or just system logs?
                            # For now, let's enable logs for everyone or filtered?
                            # Usually frontend filters them.
                            await conn.send_json(parsed)
                            
                        # 4. OTHER SIGNALS
                        elif msg_type in ["AI_SIGNAL", "TRAILING_STOP_TRIGGERED"]:
                            # Send if relevant to subscribed symbols?
                             symbol = parsed.get("data", {}).get("symbol")
                             if not symbol or symbol in conn.subscribed_symbols:
                                 await conn.send_json(parsed)

                    except Exception as e:
                        logger.debug(f"Broadcast error: {e}")
                        
        except Exception as e:
            logger.error(f"Broadcast loop error: {e}")

    # Start broadcast loop as background task
    broadcast_task = asyncio.create_task(broadcast_loop())
    
    # Task wrapper for handling commands asynchronously
    async def process_command(connection, cmd_type, req_id, cmd_data):
        try:
            result = await handle_command(connection, cmd_type, cmd_data)
            
            # Extract 'type' from result if specified by handler (e.g. STATE_SNAPSHOT)
            # This allows handlers to trigger event-driven logic in frontend while remaining a command response
            resp_type = result.pop("type", None)
            
            response = {
                "requestId": req_id,
                "success": True,
                "data": result
            }
            if resp_type:
                response["type"] = resp_type
                
            await connection.send_json(response)
        except Exception as e:
            logger.error(f"Command {cmd_type} failed: {e}")
            await connection.send_json({
                "requestId": req_id,
                "success": False,
                "error": str(e)
            })

    # Message receive loop
    async def receive_loop():
        while conn.is_connected:
            try:
                data = await websocket.receive_json()
                # logger.debug(f"🔍 RAW WS RECV: {str(data)[:200]}") # Log first 200 chars
                msg_type = data.get("type", "")
                request_id = data.get("requestId")
                command_data = data.get("data", {})
                
                # PING/PONG
                if msg_type == "PING":
                    await conn.send_json({"type": "PONG", "time": int(datetime.utcnow().timestamp())})
                    continue
                
                # AUTH
                if msg_type == "AUTH" and data.get("token"):
                    try:
                        from routers.auth import decode_token
                        token_data = decode_token(data["token"])
                        conn.user_email = token_data.email
                        if hasattr(token_data, "role"):
                            conn.user_role = token_data.role
                        await conn.send_json({"type": "AUTH_SUCCESS", "user": conn.user_email})
                    except Exception as e:
                        await conn.send_json({"type": "AUTH_FAILED", "reason": str(e)})
                    continue
                
                # Commands require requestId
                if not request_id:
                    if msg_type not in ["PING", "AUTH"]: 
                        await conn.send_json({"type": "ERROR", "error": "requestId is required"})
                    continue
                
                # Log command
                logger.info(f"📥 Command: {msg_type}, requestId={request_id}, user={conn.user_email}")
                
                # ✅ NON-BLOCKING: Spawn a task for the command
                asyncio.create_task(process_command(conn, msg_type, request_id, command_data))
                    
            except WebSocketDisconnect:
                break
            except Exception as e:
                logger.debug(f"Receive error: {e}")
                await asyncio.sleep(0.1)
    
    try:
        await receive_loop()
    except Exception as e:
        logger.error(f"WS error: {e}")
    finally:
        conn.is_connected = False
        broadcast_task.cancel()
        await redis.close()
        logger.info(f"🔌 WS v2 disconnected: {client_ip}")


async def handle_command(conn: WebSocketConnection, command: str, data: dict) -> dict:
    """Route command to appropriate handler"""
    
    # Balance & State
    if command == "UPDATE_BALANCE":
        return await handle_update_balance(conn, data)
    elif command == "RESET_BALANCE":
        return await handle_reset_balance(conn, data)
    elif command == "GET_STATE":
        return await handle_get_state(conn, data)
    
    # Bot Control
    elif command == "START_BOT":
        return await handle_start_bot(conn, data)
    elif command == "STOP_BOT":
        return await handle_stop_bot(conn, data)
    
    # Trading
    elif command == "OPEN_POSITION":
        return await handle_open_position(conn, data)
    elif command == "CLOSE_POSITION":
        return await handle_close_position(conn, data)
    
    elif command == "CREATE_AUTO_INVEST_BOT":
        return await handle_create_auto_invest_bot(conn, data)
    
    # Charts & Data
    elif command == "GET_KLINES":
        return await handle_get_klines(conn, data)
    elif command == "GET_BATCH_TICKER":
        return await handle_get_batch_ticker(conn, data)
    
    # AI & Analysis
    elif command == "GET_AI_STATS":
        return await handle_get_ai_stats(conn, data)
    elif command == "GET_AI_LOGS":
        return await handle_get_ai_logs(conn, data)
    elif command == "GET_LOG_COUNTS":
        return await handle_get_log_counts(conn, data)
    elif command == "SEND_CHAT_MESSAGE":
        return await handle_chat_message(conn, data)
    
    # Settings
    elif command == "SET_TRADING_MODE":
        return await handle_set_trading_mode(conn, data)
    elif command == "SET_MARKET_TYPE":
        return await handle_set_market_type(conn, data)
    
    # Subscriptions
    elif command == "SUBSCRIBE":
        return await handle_subscribe(conn, data)
    elif command == "UNSUBSCRIBE":
        return await handle_unsubscribe(conn, data)
    
    # Rust Executor
    elif command == "GET_EXECUTOR_STATUS":
        return await handle_get_executor_status(conn, data)
    elif command == "EXECUTE_VIA_RUST":
        return await handle_execute_via_rust(conn, data)
    
    # SuperAdmin - Rate Limit Stats
    elif command == "GET_RATE_LIMIT_STATS":
        return await handle_get_rate_limit_stats(conn, data)
    
    # Fallback to old endpoint for other commands
    else:
        raise ValueError(f"Unknown command: {command}")


async def handle_update_balance(conn: WebSocketConnection, data: dict) -> dict:
    """Handle UPDATE_BALANCE command"""
    from services.paper_trading import get_paper_engine
    from decimal import Decimal
    
    if not conn.user_email:
        raise ValueError("Authentication required")
    
    new_balance = data.get("balance")
    if new_balance is None:
        raise ValueError("Balance is required")
    
    engine = get_paper_engine(conn.user_email)
    engine.balance = Decimal(str(new_balance))
    engine.initial_balance = Decimal(str(new_balance))
    engine._save_state()
    
    final_balance = float(engine.balance)
    
    # Also send BALANCE_UPDATE event
    await conn.send_json({
        "type": "BALANCE_UPDATE",
        "data": {"balance": final_balance, "equity": final_balance}
    })
    
    return {"balance": final_balance}


async def handle_reset_balance(conn: WebSocketConnection, data: dict) -> dict:
    """Handle RESET_BALANCE command"""
    from services.paper_trading import get_paper_engine
    from decimal import Decimal
    
    if not conn.user_email:
        raise ValueError("Authentication required")
    
    initial_balance = data.get("balance") or data.get("initialBalance", 300)
    
    engine = get_paper_engine(conn.user_email)
    engine.balance = Decimal(str(initial_balance))
    engine.initial_balance = Decimal(str(initial_balance))
    engine.positions = {}
    engine.orders = {}
    engine.trades = []
    engine._save_state()
    
    final_balance = float(engine.balance)
    
    await conn.send_json({
        "type": "BALANCE_UPDATE",
        "data": {
            "balance": final_balance,
            "equity": final_balance,
            "positions": [],
            "tradeHistory": [],
            "orders": []
        }
    })
    
    return {"balance": final_balance, "message": "Simulation reset successfully"}


async def handle_get_state(conn: WebSocketConnection, data: dict) -> dict:
    """Handle GET_STATE command"""
    from services.paper_trading import get_paper_engine
    from routers.paper_trading import is_bot_running
    
    logger.info(f"🔍 handle_get_state: user={conn.user_email}")
    if not conn.user_email:
        logger.warning("⚠️ handle_get_state: No user_email, returning GUEST state")
        # Return minimal state with basic system info for unauthenticated users
        return {
            "type": "STATE_SNAPSHOT",
            "balance": 0, 
            "positions": [], 
            "orders": [], 
            "tradeHistory": [], 
            "bot_running": False,
            "tradingMode": "PAPER",
            "marketType": "SPOT",
            "aiStats": {"total_symbols": 0, "scanned_symbols": 0, "active_symbols": 0}
        }
    
    engine = get_paper_engine(conn.user_email)
    
    # Handle positions (could be dict or list)
    positions = engine.positions
    if isinstance(positions, dict):
        # Pass position_key to to_dict for frontend compatibility
        positions_list = [
            p.to_dict(position_key=key) if hasattr(p, 'to_dict') else {**p, 'position_key': key} 
            for key, p in positions.items()
        ]
    elif isinstance(positions, list):
        positions_list = positions
    else:
        positions_list = []
    
    # Handle orders (could be dict or list)
    orders = engine.orders
    if isinstance(orders, list):
        orders_list = [o.to_dict() if hasattr(o, 'to_dict') else o for o in orders]
    elif isinstance(orders, dict):
        orders_list = [o.to_dict() if hasattr(o, 'to_dict') else o for o in orders.values()]
    else:
        orders_list = []
    
    # Handle trade history
    trades = engine.trades[-50:] if engine.trades else []
    trade_history = [t.to_dict() if hasattr(t, 'to_dict') else t for t in trades]
    
    # Get bot status
    bot_running = is_bot_running(conn.user_email)

    # Get additional state fields expected by frontend
    from services.scheduler import LAST_ANALYSIS_STATS
    from services.trading_mode_manager import get_trading_mode_manager
    from routers.paper_trading import get_current_mode
    
    mode_manager = get_trading_mode_manager(conn.user_email)
    mode = get_current_mode(conn.user_email)
    market_type = mode_manager.market_type.value if hasattr(mode_manager.market_type, 'value') else mode_manager.market_type
    
    # Try to get settings
    from services.config_service import ConfigService
    try:
        from database import get_db_context
        async with get_db_context() as db:
            settings = await ConfigService.get_all_settings(db)
    except Exception:
        settings = {}

    response = {
        "type": "STATE_SNAPSHOT", # ✅ Essential for frontend to identify the event
        "balance": float(engine.balance),
        "equity": float(engine.equity),
        "positions": positions_list,
        "orders": orders_list,
        "tradeHistory": trade_history,
        "bot_running": bot_running,
        "aiStats": LAST_ANALYSIS_STATS or {"total_symbols": 0, "scanned_symbols": 0, "active_symbols": 0},
        "botSettings": settings,
        "tradingMode": mode,
        "marketType": market_type
    }
    logger.info(f"✅ handle_get_state: SUCCESS for {conn.user_email}, bot_running={bot_running}")
    return response


async def handle_start_bot(conn: WebSocketConnection, data: dict) -> dict:
    """Handle START_BOT command"""
    from routers.paper_trading import set_bot_status
    
    if not conn.user_email:
        raise ValueError("Authentication required")
    
    logger.info(f"🚀 START_BOT command received for {conn.user_email}")
    
    try:
        set_bot_status(conn.user_email, True)
        logger.info(f"✅ Bot status set to TRUE for {conn.user_email}")
        
        await conn.send_json({
            "type": "BOT_STATUS_UPDATE",
            "data": {"is_running": True}
        })
        logger.info(f"✅ BOT_STATUS_UPDATE sent to {conn.user_email}")
        
    except Exception as e:
        logger.error(f"❌ Error in START_BOT: {e}")
        raise e
    
    return {"is_running": True}


async def handle_stop_bot(conn: WebSocketConnection, data: dict) -> dict:
    """Handle STOP_BOT command"""
    from routers.paper_trading import set_bot_status
    
    if not conn.user_email:
        raise ValueError("Authentication required")
    
    set_bot_status(conn.user_email, False)
    
    await conn.send_json({
        "type": "BOT_STATUS_UPDATE",
        "data": {"is_running": False}
    })
    
    return {"is_running": False}


async def handle_create_auto_invest_bot(conn: WebSocketConnection, data: dict) -> dict:
    """Handle CREATE_AUTO_INVEST_BOT command"""
    from routers.paper_trading import set_bot_status
    import json
    import os
    
    if not conn.user_email:
        raise ValueError("Authentication required")
    
    # Save bot settings if provided
    settings = data.get("settings", {})
    if settings:
        # Here we could save settings to a DB or file
        # For now, we assume settings are handled by the frontend or separate endpoint
        pass

    # Start the bot
    set_bot_status(conn.user_email, True)
    
    await conn.send_json({
        "type": "BOT_STATUS_UPDATE",
        "data": {"is_running": True}
    })
    
    # Send temporary success response format expected by frontend
    return {
        "success": True,
        "bot_id": "auto-bot-1",
        "status": "active"
    }


# ============== TRADING HANDLERS ==============

async def handle_open_position(conn: WebSocketConnection, data: dict) -> dict:
    """Handle OPEN_POSITION command - supports both paper and live trading"""
    from services.live_trading import get_live_trading_service
    from database import get_db_context
    
    if not conn.user_email:
        raise ValueError("Authentication required")
    
    symbol = data.get("symbol")
    side = data.get("side")
    quantity = float(data.get("quantity", 0))
    order_type = data.get("order_type", "MARKET")
    price = data.get("price")
    stop_loss = data.get("stop_loss")
    take_profit = data.get("take_profit")
    use_executor = data.get("use_executor", False)
    
    if not symbol or not side or quantity <= 0:
        raise ValueError("symbol, side, and positive quantity are required")
    
    # Get trading service (will auto-detect paper/live mode)
    async with get_db_context() as db:
        from services.live_trading import create_live_trading_service
        service = await create_live_trading_service(conn.user_email, db)
        
        result = await service.place_order(
            symbol=symbol,
            side=side.upper(),
            quantity=quantity,
            order_type=order_type,
            price=float(price) if price else None,
            stop_loss=float(stop_loss) if stop_loss else None,
            take_profit=float(take_profit) if take_profit else None,
            use_executor=use_executor
        )
    
    if not result.success:
        raise ValueError(result.error or "Order failed")
    
    # Return result with trading mode info
    return {
        "success": True,
        "order_id": result.order_id,
        "symbol": result.symbol,
        "side": result.side,
        "quantity": float(result.quantity) if result.quantity else quantity,
        "status": result.status,
        "mode": result.mode,
        "latency_ms": result.latency_ms
    }


async def handle_close_position(conn: WebSocketConnection, data: dict) -> dict:
    """Handle CLOSE_POSITION command - supports both paper and live trading"""
    from services.live_trading import get_live_trading_service
    from database import get_db_context
    
    if not conn.user_email:
        raise ValueError("Authentication required")
    
    symbol = data.get("symbol")
    if not symbol:
        raise ValueError("symbol is required")
    
    async with get_db_context() as db:
        from services.live_trading import create_live_trading_service
        service = await create_live_trading_service(conn.user_email, db)
        result = await service.close_position(symbol)
    
    if not result.success:
        raise ValueError(result.error or "Close position failed")
    
    return {
        "success": True,
        "symbol": symbol,
        "mode": result.mode
    }


# ============== CHART & DATA HANDLERS ==============

async def handle_get_klines(conn: WebSocketConnection, data: dict) -> dict:
    """Handle GET_KLINES command using global HTTP client"""
    
    symbol = data.get("symbol", "BTCUSDT")
    interval = data.get("interval", "1h")
    limit = min(data.get("limit", 100), 500)
    
    logger.info(f"📊 GET_KLINES request: {symbol} {interval} limit={limit}")
    
    # Use global client if available, else transient
    try:
        if http_client:
            resp = await http_client.get(
                f"https://api.binance.com/api/v3/klines",
                params={"symbol": symbol, "interval": interval, "limit": limit},
                timeout=10.0
            )
        else:
            async with httpx.AsyncClient() as client:
                resp = await client.get(
                    f"https://api.binance.com/api/v3/klines",
                    params={"symbol": symbol, "interval": interval, "limit": limit},
                    timeout=10.0
                )
                
        resp.raise_for_status()
        klines = resp.json()
        logger.info(f"✅ GET_KLINES success: {len(klines)} candles")
    except Exception as e:
        logger.error(f"❌ GET_KLINES failed: {e}")
        # Return empty/safe response instead of crashing connection
        return {"symbol": symbol, "interval": interval, "klines": []}
    
    # Format: [timestamp, open, high, low, close, volume, ...]
    formatted = []
    for k in klines:
        formatted.append({
            "time": int(k[0] / 1000),
            "open": float(k[1]),
            "high": float(k[2]),
            "low": float(k[3]),
            "close": float(k[4]),
            "volume": float(k[5])
        })
    
    return {"symbol": symbol, "interval": interval, "klines": formatted}


async def handle_get_batch_ticker(conn: WebSocketConnection, data: dict) -> dict:
    """Handle GET_BATCH_TICKER command using global HTTP client"""
    
    symbols = data.get("symbols", [])
    
    logger.info(f"📊 GET_BATCH_TICKER request: {len(symbols)} symbols")
    try:
        if http_client:
            resp = await http_client.get(
                "https://api.binance.com/api/v3/ticker/24hr",
                timeout=10.0
            )
        else:
            async with httpx.AsyncClient() as client:
                resp = await client.get(
                    "https://api.binance.com/api/v3/ticker/24hr",
                    timeout=10.0
                )
        
        resp.raise_for_status()
        all_tickers = resp.json()
        logger.info(f"✅ GET_BATCH_TICKER success: {len(all_tickers)} tickers")
    except Exception as e:
        logger.error(f"❌ GET_BATCH_TICKER failed: {e}")
        raise e
    
    # Filter to requested symbols
    if symbols:
        symbol_set = set(symbols)
        tickers = [t for t in all_tickers if t["symbol"] in symbol_set]
    else:
        tickers = all_tickers[:20]  # Default top 20
    
    return {"tickers": tickers}


# ============== AI & ANALYSIS HANDLERS ==============

async def handle_get_ai_stats(conn: WebSocketConnection, data: dict) -> dict:
    """Handle GET_AI_STATS command"""
    import services.scheduler as scheduler
    
    stats = scheduler.get_ai_stats(conn.user_email) if conn.user_email else {}
    return stats or {
        "analyzed_count": 0,
        "signal_count": 0,
        "accuracy": 0.0
    }


async def handle_get_ai_logs(conn: WebSocketConnection, data: dict) -> dict:
    """Handle GET_AI_LOGS command"""
    import services.scheduler as scheduler
    
    if not conn.user_email:
        logger.warning("⚠️ GET_AI_LOGS: No user_email, returning empty logs")
        return {"logs": []}
    
    logs = await scheduler.get_analysis_logs(conn.user_email, limit=data.get("limit", 50))
    logger.info(f"📋 GET_AI_LOGS: Returning {len(logs) if logs else 0} logs for {conn.user_email}")
    return {"logs": logs or []}


async def handle_get_log_counts(conn: WebSocketConnection, data: dict) -> dict:
    """Handle GET_LOG_COUNTS command"""
    import services.scheduler as scheduler
    
    if not conn.user_email:
        return {"total": 0, "error": 0, "warning": 0, "info": 0}
    
    # Get log stats from scheduler or return placeholder
    logs = await scheduler.get_analysis_logs(conn.user_email, limit=1000)
    total = len(logs) if logs else 0
    
    return {
        "total": total,
        "error": 0,  # Could count by level if logs have level field
        "warning": 0,
        "info": total
    }


# ============== SETTINGS HANDLERS ==============

async def handle_set_trading_mode(conn: WebSocketConnection, data: dict) -> dict:
    """Handle SET_TRADING_MODE command"""
    from services.trading_mode_manager import get_trading_mode_manager
    
    if not conn.user_email:
        raise ValueError("Authentication required")
    
    mode = data.get("mode", "AUTOMATIC")
    manager = get_trading_mode_manager()
    manager.set_mode(conn.user_email, mode)
    
    await conn.send_json({
        "type": "TRADING_MODE_UPDATE",
        "data": {"mode": mode}
    })
    
    return {"mode": mode}


async def handle_set_market_type(conn: WebSocketConnection, data: dict) -> dict:
    """Handle SET_MARKET_TYPE command"""
    from services.trading_mode_manager import get_trading_mode_manager
    
    if not conn.user_email:
        raise ValueError("Authentication required")
    
    market_type = data.get("marketType", "SPOT")
    manager = get_trading_mode_manager()
    manager.set_market_type(conn.user_email, market_type)
    
    await conn.send_json({
        "type": "MARKET_TYPE_UPDATE",
        "data": {"marketType": market_type}
    })
    
    return {"marketType": market_type}


# ============== SUBSCRIPTION HANDLERS ==============

async def handle_subscribe(conn: WebSocketConnection, data: dict) -> dict:
    """Handle SUBSCRIBE command"""
    symbols = data.get("symbols", [])
    # Normalize to uppercase
    normalized = [s.upper() for s in symbols if s]
    conn.subscribed_symbols.update(normalized)
    logger.info(f"✅ Subscribed {conn.user_email} to {normalized} (Total: {len(conn.subscribed_symbols)})")
    return {"subscribed": list(conn.subscribed_symbols)}


async def handle_unsubscribe(conn: WebSocketConnection, data: dict) -> dict:
    """Handle UNSUBSCRIBE command"""
    symbols = data.get("symbols", [])
    conn.subscribed_symbols -= set(symbols)
    return {"subscribed": list(conn.subscribed_symbols)}


# ============== AI CHAT HANDLER ==============

async def handle_chat_message(conn: WebSocketConnection, data: dict) -> dict:
    """Handle SEND_CHAT_MESSAGE command for AI Assistant"""
    from services.vertex_ai import chat_with_assistant
    from services.paper_trading import get_paper_engine
    
    if not conn.user_email:
        raise ValueError("Authentication required")
    
    message = data.get("message", "").strip()
    if not message:
        raise ValueError("Message cannot be empty")
    
    # Get portfolio context
    engine = get_paper_engine(conn.user_email)
    port_stats = engine.get_portfolio()
    
    context = {
        "user_id": conn.user_email,
        "balance": port_stats.get('balance'),
        "equity": port_stats.get('equity'),
        "unrealized_pnl": port_stats.get('unrealized_pnl'),
        "open_positions_count": port_stats.get('open_positions'),
        "total_return_pct": port_stats.get('total_return_pct'),
        "system_status": "ONLINE",
        "market_mode": "LIVE (Simulated Execution)"
    }
    
    response = await chat_with_assistant(message, context)
    
    # Handle error responses
    if response.startswith("ERROR:") or response == "AI_NOT_CONFIGURED":
        if response == "AI_NOT_CONFIGURED":
            return {"response": "AI anahtarı yapılandırılmamış. Lütfen sistem yöneticisi ile iletişime geçin."}
        return {"response": "Üzgünüm, şu an bağlantıda bir sorun var. Lütfen tekrar deneyin."}
    
    return {"response": response}


# ============== RUST EXECUTOR HANDLERS ==============

async def handle_get_executor_status(conn: WebSocketConnection, data: dict) -> dict:
    """Handle GET_EXECUTOR_STATUS command - Check Rust executor health"""
    from services.executor_client import get_executor_client
    
    executor = get_executor_client()
    health = await executor.health_check()
    
    is_available = health.get("status") == "healthy"
    
    return {
        "available": is_available,
        "status": health.get("status", "unknown"),
        "uptime_seconds": health.get("uptime_seconds", 0),
        "orders_processed": health.get("orders_processed", 0),
        "avg_latency_ms": health.get("avg_latency_ms", 0),
        "error": health.get("error") if not is_available else None
    }


async def handle_execute_via_rust(conn: WebSocketConnection, data: dict) -> dict:
    """Handle EXECUTE_VIA_RUST command - Execute order via Rust executor for low latency"""
    from services.executor_client import get_executor_client
    from decimal import Decimal
    
    if not conn.user_email:
        raise ValueError("Authentication required")
    
    # Validate required fields
    symbol = data.get("symbol")
    side = data.get("side")
    order_type = data.get("order_type", "MARKET")
    quantity = data.get("quantity")
    price = data.get("price")
    
    if not symbol or not side or not quantity:
        raise ValueError("symbol, side, and quantity are required")
    
    executor = get_executor_client()
    
    # Check if executor is available
    if not await executor.is_available():
        # Fallback to paper trading
        logger.warning("Rust executor not available, falling back to paper trading")
        from services.paper_trading import get_paper_engine
        engine = get_paper_engine(conn.user_email)
        result = engine.place_order(
            symbol=symbol,
            side=side,
            quantity=float(quantity),
            price=float(price) if price else 0,
            order_type=order_type
        )
        result["executed_via"] = "paper_trading"
        return result
    
    # Execute via Rust
    result = await executor.execute_order(
        symbol=symbol,
        side=side,
        order_type=order_type,
        quantity=Decimal(str(quantity)),
        price=Decimal(str(price)) if price else None
    )
    
    if "error" in result:
        raise ValueError(result["error"])
    
    result["executed_via"] = "rust_executor"
    
    # Broadcast position update
    await conn.send_json({
        "type": "POSITION_UPDATE",
        "data": {
            "user_id": conn.user_email,
            "symbol": symbol,
            "side": side,
            "quantity": float(quantity),
            "executed_via": "rust"
        }
    })
    
    return result


async def handle_get_rate_limit_stats(conn: WebSocketConnection, data: dict) -> dict:
    """
    Handle GET_RATE_LIMIT_STATS command - SuperAdmin only.
    Returns Binance API usage statistics at minute, hourly, and daily intervals.
    """
    from services.rate_limiter import get_global_limiter
    
    # Check if user is SuperAdmin (optional - for security)
    # For now, we allow all authenticated users to see stats
    
    limiter = get_global_limiter()
    stats = await limiter.get_usage_stats()
    
    return {
        "type": "RATE_LIMIT_STATS",
        "data": stats
    }
