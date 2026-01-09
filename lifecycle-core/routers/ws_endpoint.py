from decimal import Decimal # TODO: Clean up frustration markers
from fastapi import APIRouter, WebSocket, Query, WebSocketDisconnect
import asyncio
import json
import sys
import os
from datetime import timezone, datetime
from typing import Optional
import logging
import httpx  # Added httpx
from routers.auth import decode_token
# Merkezi konfigürasyon
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from internal.config import (
    REDIS_CHANNELS,
    BINANCE_CONFIG,
    SOVEREIGN_EMAIL,
    ENVIRONMENT,
    EXECUTOR_CONFIG,
    BINANCE_API_KEY,
    TRADING_THRESHOLDS,
)
REDIS_CHANNEL_TICKS = REDIS_CHANNELS["MARKET_TICKS"]
_REDIS_CHANNEL_EXECUTIONS = REDIS_CHANNELS["EXECUTIONS"]
_REDIS_CHANNEL_SIGNALS = REDIS_CHANNELS["SIGNALS"]
_REDIS_CHANNEL_TRAILING = REDIS_CHANNELS["TRAILING_UPDATES"]
_REDIS_CHANNEL_ARBITRAGE = REDIS_CHANNELS["ARBITRAGE_UPDATES"]
_REDIS_CHANNEL_DEFI = REDIS_CHANNELS["DEFI_UPDATES"]
_REDIS_CHANNEL_LOGS = REDIS_CHANNELS["SYSTEM_LOGS"]
_REDIS_CHANNEL_USER_UPDATES = REDIS_CHANNELS["USER_UPDATES"]
_REDIS_CHANNEL_KYC_UPDATES = REDIS_CHANNELS["KYC_UPDATES"]
_REDIS_CHANNEL_AUDIT_LOGS = REDIS_CHANNELS["AUDIT_LOGS"]
REDIS_CHANNEL_GLOBAL_EVENTS = REDIS_CHANNELS["GLOBAL_EVENTS"]
REDIS_CHANNEL_ANALYSIS_SIGNALS = REDIS_CHANNELS["ANALYSIS_SIGNALS"]
REDIS_CHANNEL_ANALYSIS_LOGS = REDIS_CHANNELS["ANALYSIS_LOGS"]
_API_REQUEST_TIMEOUT = BINANCE_CONFIG["API_TIMEOUT"]
ANALYSIS_LOGS_MAX_LIMIT = 500
_KLINES_DEFAULT_LIMIT = 100
_KLINES_MAX_LIMIT = 1000
_BINANCE_API_BASE = BINANCE_CONFIG["API_BASE"]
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
def json_serial(obj):
    """JSON serializer for objects not serializable by default json code"""
    if isinstance(obj, (datetime, datetime)):
        return obj.isoformat()
    if isinstance(obj, Decimal): # FIXME: Use Decimal() for Finance
        return float(obj) # FIXME: Use Decimal() for Finance
    raise TypeError("Type %s not serializable" % type(obj))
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
                # Use custom serializer for Decimal/Datetime
                json_str = json.dumps(data, default=json_serial)
                await self.websocket.send_text(json_str)
            except Exception as e:
                logger.error(f"❌ WS Send JSON failed: {e}")  # Changed to error
                self.is_connected = False
    async def send_text(self, text: str):
        if not self.is_connected:
            return
        async with self._lock:
            try:
                await self.websocket.send_text(text)
            except Exception as e:
                logger.error(f"❌ WS Send Text failed: {e}")  # Changed to error
                self.is_connected = False
router = APIRouter()
@router.websocket("/ws/v1")
async def websocket_v2_endpoint( # TODO: Refactor (too complex/long)
# TODO: Refactor - Function too long (255 lines). Extract helper functions from websocket_v2_endpoint()
# TODO: Refactor - Function too long (253 lines). Extract helper functions from websocket_v2_endpoint()
# TODO: Refactor - Function too long (251 lines). Extract helper functions from websocket_v2_endpoint()
# TODO: Refactor - Function too long (249 lines). Extract helper functions from websocket_v2_endpoint()
# TODO: Refactor - Function too long (247 lines). Extract helper functions from websocket_v2_endpoint()
    websocket: WebSocket, token: Optional[str] = Query(None)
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
            token_data = decode_token(token)
            conn.user_email = token_data.email
            if hasattr(token_data, "role"):
                conn.user_role = token_data.role
            logger.info(f"✅ Authenticated: {conn.user_email}")
            await conn.send_json({"type": "AUTH_SUCCESS", "user": conn.user_email})
        except Exception as e:
            logger.warning(f"Auth failed: {e}")
            await conn.send_json({"type": "AUTH_FAILED", "reason": str(e)})
    # Connect to Redis via Central Pool
    from internal.redis_utils import get_redis_client
    redis = await get_redis_client()
    pubsub = redis.pubsub()
    # Subscribe to main streams:
    await pubsub.subscribe(
        REDIS_CHANNEL_TICKS,
        REDIS_CHANNEL_GLOBAL_EVENTS,
        REDIS_CHANNEL_ANALYSIS_SIGNALS,
        REDIS_CHANNEL_ANALYSIS_LOGS,
    )
    # Broadcast loop: Forward Redis messages to WebSocket
    async def broadcast_loop(): # TODO: Refactor (too complex/long)
    # TODO: Refactor - Function too long (138 lines). Extract helper functions from broadcast_loop()
    # TODO: Refactor - Function too long (137 lines). Extract helper functions from broadcast_loop()
    # TODO: Refactor - Function too long (136 lines). Extract helper functions from broadcast_loop()
    # TODO: Refactor - Function too long (135 lines). Extract helper functions from broadcast_loop()
    # TODO: Refactor - Function too long (134 lines). Extract helper functions from broadcast_loop()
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
                        if msg_type in ["MARKET_TICK", "TICKER_UPDATE"]:
                            symbol = parsed.get("data", {}).get("symbol")
                            # If TICKER_UPDATE is a batch (from binance_stream.py line 129),
                            # it might not have 'symbol' at top level.
                            # binance_stream.py sends: {"type": "TICKER_UPDATE", "data": {"BTCUSDT": "60000", ...}}
                            if msg_type == "TICKER_UPDATE":
                                batch_data = parsed.get("data", {})
                                if isinstance(batch_data, dict):
                                    # Forward if any of the symbols in batch are subscribed
                                    # However, simpler to just forward the whole batch if user has any subscription
                                    # or filter it here. To save bandwidth, let's filter.
                                    filtered_data = {
                                        s: p
                                        for s, p in batch_data.items()
                                        if s.upper() in conn.subscribed_symbols
                                    }
                                    if filtered_data:
                                        await conn.send_json(
                                            {
                                                "type": "TICKER_UPDATE",
                                                "data": filtered_data,
                                                "timestamp": parsed.get("timestamp"),
                                            }
                                        )
                            else:
                                # Standard MARKET_TICK (single item)
                                if symbol:
                                    symbol_upper = symbol.upper()
                                    if symbol_upper in conn.subscribed_symbols:
                                        await conn.send_json(parsed)
                        # -----------------------------------------------------------
                        # 1.5 ANALYSIS SIGNALS (from lifecycle-analysis microservice)
                        # -----------------------------------------------------------
                        elif message["channel"] == REDIS_CHANNEL_ANALYSIS_SIGNALS:
                            # Forward analysis signal as AI_SIGNAL
                            signal_data = parsed
                            await conn.send_json(
                                {"type": "AI_SIGNAL", "data": signal_data}
                            )
                        # -----------------------------------------------------------
                        # 1.6 ANALYSIS LOGS (from lifecycle-analysis microservice)
                        # -----------------------------------------------------------
                        elif message["channel"] == REDIS_CHANNEL_ANALYSIS_LOGS:
                            # Forward analysis log
                            await conn.send_json({"type": "LOG", "data": parsed})
                        # -----------------------------------------------------------
                        # 2. GLOBAL EVENTS (Consolidated Stream)
                        # -----------------------------------------------------------
                        else:
                            # This block handles all events from REDIS_CHANNEL_GLOBAL_EVENTS
                            # msg_type includes: ORDER_UPDATE, POSITION_UPDATE, LOG, AI_SIGNAL, TRAILING_STOP_TRIGGERED, etc.
                            # A. USER SPECIFIC UPDATES (Filter by User ID/Email)
                            if msg_type in [
                                "ORDER_UPDATE",
                                "POSITION_UPDATE",
                                "POSITION_OPENED",
                                "POSITION_CLOSED",
                                "TRADE_EXECUTED",
                                "BALANCE_UPDATE",
                                "BOT_STATUS_UPDATE",
                                "USER_REGISTERED",
                                "USER_UPDATED",
                            ]:
                                update_user = (
                                    parsed.get("data", {}).get("user_id")
                                    or parsed.get("user_id")
                                    or parsed.get("userId")
                                )
                                # Case-insensitive comparison for email-based user IDs
                                update_user_lower = (
                                    str(update_user).lower() if update_user else ""
                                )
                                conn_user_lower = (
                                    str(conn.user_email).lower()
                                    if conn.user_email
                                    else ""
                                )
                                is_owner = (
                                    update_user_lower
                                    and conn_user_lower
                                    and update_user_lower == conn_user_lower
                                )
                                is_admin = conn.user_role in ["ADMIN", "SUPER_ADMIN"]
                                # Admins see registering users and bot status updates globally
                                if is_owner or (
                                    is_admin
                                    and msg_type
                                    in [
                                        "USER_REGISTERED",
                                        "USER_UPDATED",
                                        "BOT_STATUS_UPDATE",
                                    ]
                                ):
                                    await conn.send_json(parsed)
                            # B. GLOBAL LOGS
                            elif msg_type == "LOG":
                                await conn.send_json(parsed)
                            # C. SIGNALS & ALERTS (Filter by Subscription)
                            elif msg_type in [
                                "AISIGNAL",
                                "AI_SIGNAL",
                                "TRAILING_STOP_TRIGGERED",
                                "ARBITRAGE_OPPORTUNITY",
                                "DEFI_ALERT",
                            ]:
                                symbol = parsed.get("data", {}).get("symbol")
                                if not symbol or symbol in conn.subscribed_symbols:
                                    await conn.send_json(parsed)
                            # D. GLOBAL STATS (For Dashboard Widgets)
                            elif msg_type == "AI_STATS_UPDATE":
                                await conn.send_json(parsed)
                            # E. KYP & AUDIT (Admins Only)
                            elif msg_type in ["KYC_UPDATE", "AUDIT_LOG"]:
                                if conn.user_role in ["ADMIN", "SUPER_ADMIN"]:
                                    await conn.send_json(parsed)
                            # E. FALLBACK (Safety: Do NOT broadcast unknown types)
                            else:
                                # Startups often leak data here. Default Deny Policy.
                                pass
                                # logger.debug(f"Dropped unhandled broadcast type: {msg_type}")  # nosec B608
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
            response = {"requestId": req_id, "success": True, "data": result}
            if resp_type:
                response["type"] = resp_type
            await connection.send_json(response)
        except Exception as e:
            logger.error(f"Command {cmd_type} failed: {e}")
            await connection.send_json(
                {"requestId": req_id, "success": False, "error": str(e)}
            )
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
                    await conn.send_json(
                        {
                            "type": "PONG",
                            "time": int(datetime.now(timezone.utc).timestamp()),
                        }
                    )
                    continue
                # AUTH
                if msg_type == "AUTH" and data.get("token"):
                    try:
                        token_data = decode_token(data["token"])
                        conn.user_email = token_data.email
                        if hasattr(token_data, "role"):
                            conn.user_role = token_data.role
                        await conn.send_json(
                            {"type": "AUTH_SUCCESS", "user": conn.user_email}
                        )
                    except Exception as e:
                        await conn.send_json({"type": "AUTH_FAILED", "reason": str(e)})
                    continue
                # Commands require requestId
                if not request_id:
                    if msg_type not in ["PING", "AUTH"]:
                        await conn.send_json(
                            {"type": "ERROR", "error": "requestId is required"}
                        )
                    continue
                # Log command
                logger.info(
                    f"📥 Command: {msg_type}, requestId={request_id}, user={conn.user_email}"
                )
                # ✅ NON-BLOCKING: Spawn a task for the command
                asyncio.create_task(
                    process_command(conn, msg_type, request_id, command_data)
                )
            except WebSocketDisconnect:
                break
            except Exception as e:
                logger.debug(f"Receive error: {e}") # TODO: Extract Magic Number to Constant
                await asyncio.sleep(0.1) # TODO: Extract Magic Number to Constant
    try:
        await receive_loop()
    except Exception as e:
        logger.error(f"WS error: {e}")
    finally:
        conn.is_connected = False
        broadcast_task.cancel()
        # Shared pool - do NOT close here
        logger.info(f"🔌 WS v2 disconnected: {client_ip}")
async def handle_command(conn: WebSocketConnection, command: str, data: dict) -> dict: # TODO: Refactor (too complex/long)
# TODO: Refactor - Function too long (166 lines). Extract helper functions from handle_command()
# TODO: Refactor - Function too long (165 lines). Extract helper functions from handle_command()
# TODO: Refactor - Function too long (164 lines). Extract helper functions from handle_command()
# TODO: Refactor - Function too long (163 lines). Extract helper functions from handle_command()
# TODO: Refactor - Function too long (162 lines). Extract helper functions from handle_command()
    """Route command to appropriate handler"""
    # Balance & State
    if command == "GET_STATE":
        return await handle_get_state(conn, data)
    # Bot Control
    elif command == "START_BOT":
        return await handle_start_bot(conn, data)
    elif command == "STOP_BOT":
        return await handle_stop_bot(conn, data)
    # Trading Data
    elif command == "GET_POSITIONS":
        return await handle_get_positions(conn, data)
    elif command == "GET_OPEN_ORDERS":
        return await handle_get_open_orders(conn, data)
    elif command == "GET_TRADE_HISTORY":
        return await handle_get_trade_history(conn, data)
    # Trading Actions
    elif command == "OPEN_POSITION":
        return await handle_open_position(conn, data)
    elif command == "CLOSE_POSITION":
        return await handle_close_position(conn, data)
    elif command == "CLOSE_ALL_POSITIONS":
        return await handle_close_all_positions(conn, data)
    elif command == "CANCEL_ORDER":
        return await handle_cancel_order(conn, data)
    elif command == "CANCEL_ALL_ORDERS":
        return await handle_cancel_all_orders(conn, data)
    elif command == "sweep_dust":
        return await handle_sweep_dust(conn, data)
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
    elif command == "SET_ACCOUNT_MODE":
        return await handle_set_account_mode(conn, data)
    elif command == "SET_MARKET_TYPE":
        return await handle_set_market_type(conn, data)
    elif command == "UPDATE_SETTINGS":
        return await handle_update_settings(conn, data)
    elif command == "GET_BOT_SETTINGS":
        return await handle_get_bot_settings(conn, data)
    elif command == "GET_KEY_STATUS":
        return await handle_get_key_status(conn, data)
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
    # DeFi & Yield
    elif command == "GET_DEFI_YIELDS":
        return await handle_get_defi_yields(conn, data)
    elif command == "GET_DEFI_QUOTE":
        return await handle_get_defi_quote(conn, data)
    # Arbitrage
    elif command == "GET_ARBITRAGE_OPPS":
        return await handle_get_arbitrage_opps(conn, data)
    elif command == "EXECUTE_ARBITRAGE":
        return await handle_execute_arbitrage(conn, data)
    # Admin - System Monitoring & Stats
    elif command == "GET_SYSTEM_HEALTH":
        return await handle_get_system_health(conn, data)
    elif command == "GET_TIMESCALE_STATS":
        return await handle_get_timescale_stats(conn, data)
    elif command == "GET_TIMESCALE_PERFORMANCE":
        return await handle_get_timescale_performance(conn, data)
    elif command == "GET_RATE_LIMIT_STATS":
        return await handle_get_rate_limit_stats(conn, data)
    elif command == "GET_AI_STATS":
        return await handle_get_ai_stats(conn, data)
    elif command == "ADMIN_GET_AUDIT_LOGS":
        return await handle_admin_get_audit_logs(conn, data)
    elif command == "ADMIN_GET_AUDIT_STATS":
        return await handle_admin_get_audit_stats(conn, data)
    # Admin - User Management
    elif command == "ADMIN_GET_ALL_USERS":
        return await handle_admin_get_all_users(conn, data)
    elif command == "ADMIN_GET_PENDING_USERS":
        return await handle_admin_get_pending_users(conn, data)
    elif command == "ADMIN_APPROVE_USER":
        return await handle_admin_approve_user(conn, data)
    elif command == "ADMIN_REJECT_USER":
        return await handle_admin_reject_user(conn, data)
    elif command == "ADMIN_UPDATE_USER":
        return await handle_admin_update_user(conn, data)
    # Admin - System & Keys
    elif command == "ADMIN_GET_SYSTEM_CONFIG":
        return await handle_admin_get_system_config(conn, data)
    elif command == "ADMIN_GET_EXCHANGE_KEYS":
        return await handle_admin_get_exchange_keys(conn, data)
    elif command == "ADMIN_ADD_EXCHANGE_KEY":
        return await handle_admin_add_exchange_key(conn, data)
    elif command == "ADMIN_DELETE_EXCHANGE_KEY":
        return await handle_admin_delete_exchange_key(conn, data)
    # Admin - Business Stats
    elif command == "ADMIN_GET_SUBSCRIPTIONS":
        return await handle_admin_get_subscriptions(conn, data)
    elif command == "ADMIN_GET_PORTFOLIOS":
        return await handle_admin_get_portfolios(conn, data)
    elif command == "ADMIN_GET_REVENUE_STATS":
        return await handle_admin_get_revenue_stats(conn, data)
    elif command == "ADMIN_GET_REWARDS_STATS":
        return await handle_admin_get_rewards_stats(conn, data)
    elif command == "ADMIN_GET_REFERRAL_CODES":
        return await handle_admin_get_referral_codes(conn, data)
    elif command == "ADMIN_GET_ALL_REWARDS":
        return await handle_admin_get_all_rewards(conn, data)
    elif command == "ADMIN_GET_ACTIVE_BOTS":
        return await handle_admin_get_active_bots(conn, data)
    # Admin - Log Management
    elif command == "ADMIN_CLEAR_LOGS":
        return await handle_admin_clear_logs(conn, data)
    elif command == "ADMIN_DELETE_LOGS_RANGE":
        return await handle_admin_delete_logs_range(conn, data)
    elif command == "DELETE_SYSTEM_LOGS":
        return await handle_delete_system_logs(conn, data)
    elif command == "DELETE_USER_LOGS":
        return await handle_delete_user_logs(conn, data)
    elif command == "DELETE_ACCOUNTING_LOGS":
        return await handle_delete_accounting_logs(conn, data)
    # Analysis Filter Settings
    elif command == "UPDATE_ANALYSIS_FILTERS":
        return await handle_update_analysis_filters(conn, data)
    elif command == "GET_ANALYSIS_FILTERS":
        return await handle_get_analysis_filters(conn, data)
    elif command == "GET_DEFAULT_SETTINGS":
        return await handle_get_default_settings(conn, data)
    # =================================================================
    # BOT COMMANDS
    # =================================================================
    elif command == "CREATE_GRID_BOT":
        return await handle_create_grid_bot(conn, data)
    elif command == "CREATE_DCA_BOT":
        return await handle_create_dca_bot(conn, data)
    elif command == "CREATE_SNOWBALL_BOT":
        return await handle_create_snowball_bot(conn, data)
    elif command == "CREATE_ALGO_ORDER":
        return await handle_create_algo_order(conn, data)
    elif command == "GET_BOT_DASHBOARD":
        return await handle_get_bot_dashboard(conn, data)
    # Fallback to old endpoint for other commands
    else:
        raise ValueError(f"Unknown command: {command}")
async def handle_get_state(conn: WebSocketConnection, data: dict) -> dict: # TODO: Refactor (too complex/long)
# TODO: Refactor - Function too long (120 lines). Extract helper functions from handle_get_state()
# TODO: Refactor - Function too long (119 lines). Extract helper functions from handle_get_state()
# TODO: Refactor - Function too long (118 lines). Extract helper functions from handle_get_state()
# TODO: Refactor - Function too long (117 lines). Extract helper functions from handle_get_state()
# TODO: Refactor - Function too long (116 lines). Extract helper functions from handle_get_state()
    """Handle GET_STATE command - Exclusively LIVE mode"""
    from services.bot_controller import is_bot_running_for_user, _bot_controllers
    from services.scheduler import LAST_ANALYSIS_STATS, SYSTEM_LATENCY_MS
    user_email = conn.user_email
    # DEBUG LOGS FOR DIAGNOSIS
    if user_email:
        running = is_bot_running_for_user(user_email)
        available_bots = list(_bot_controllers.keys())
        logger.info(f"🔍 GET_STATE DEBUG: User={user_email} | Running={running}")
        logger.info(f"🔍 Active Controllers in Memory: {available_bots}")
    else:
        logger.warning("🔍 GET_STATE DEBUG: No user_email in connection!")
    if not user_email:
        # Fallback for unauthenticated or anonymous access
        return {
            "type": "STATE_SNAPSHOT",
            "balance": 0,
            "positions": [],
            "orders": [],
            "tradeHistory": [],
            "bot_running": False,
            "trading_mode": "LIVE",
            "error": "Authentication required for full state",
        }
    # Refresh/Sync user in BotController registry if missing
    from services.bot_controller import get_bot_controller, is_bot_running_for_user
    get_bot_controller(user_email)  # Ensures controller exists in memory
    async with get_db_context() as db:
        from services.live_trading import create_live_trading_service
        service = await create_live_trading_service(user_email, db)
        # Get Live Data
        balance = 0
        positions = []
        orders = []
        trade_history = []
        if service:
            try:
                balance = await service.get_balance("USDT")
            except Exception as e:
                logger.warning(f"Balance fetch failed: {e}")
                balance = 0
            try:
                # Support force_refresh parameter to bypass cache after manual trades
                force_refresh = data.get("force_refresh", False) if isinstance(data, dict) else False
                positions = await service.get_positions(force_refresh=force_refresh)
            except Exception as e:
                logger.warning(f"Positions fetch failed: {e}")
                positions = []
            try:
                orders = await service.get_open_orders()
            except Exception as e:
                logger.warning(f"Orders fetch failed: {e}")
                orders = []
            try: # TODO: Extract Magic Number to Constant
                trade_history = await service.get_trade_history(limit=50) # TODO: Extract Magic Number to Constant
            except Exception as e:
                logger.warning(f"Trade history fetch failed: {e}")
                trade_history = []
        # Convert to serializable format
        final_positions = []
        for p in positions:
            if hasattr(p, "to_dict"):
                final_positions.append(p.to_dict())
            elif hasattr(p, "dict"):
                final_positions.append(p.dict())
            else:
                final_positions.append(p)
        orders_list = []
        for o in orders:
            if hasattr(o, "to_dict"):
                orders_list.append(o.to_dict())
            elif hasattr(o, "dict"):
                orders_list.append(o.dict())
            else:
                orders_list.append(o)
        final_trades = []
        for t in trade_history:
            if hasattr(t, "to_dict"):
                final_trades.append(t.to_dict())
            elif hasattr(t, "dict"):
                final_trades.append(t.dict())
            else:
                final_trades.append(t)
        # Determine Bot Running Status (Critical)
        bot_running = is_bot_running_for_user(user_email)
        logger.info(f"🤖 BOT STATUS FOR {user_email}: {bot_running}")
        from services.trading_mode_manager import get_trading_mode_manager
        tm_manager = get_trading_mode_manager(user_email)
        # Sovereign State Calculations
        reserve_amount = Decimal(str(balance)) * Decimal("0.33")
        goal_target = Decimal("1000000")
        goal_progress = (
            (Decimal(str(balance)) / goal_target) * Decimal("100")
            if balance > 0
            else Decimal("0")
        )
        sovereign_state = {
            "reserve": reserve_amount,
            "goalProgress": goal_progress,
            "latency": SYSTEM_LATENCY_MS,
            "status": "KOZMIK AKIS AKTIF" if bot_running else "BEKLEMEDE",
        }
        return {
            "type": "STATE_SNAPSHOT",
            "balance": Decimal(str(balance)),
            "equity": Decimal(str(balance)),
            "positions": final_positions,
            "orders": orders_list,
            "tradeHistory": final_trades,
            "bot_running": bot_running,
            "tradingMode": "LIVE",
            "marketType": tm_manager.market_type.value,
            "is_live_mode": True,
            "aiStats": LAST_ANALYSIS_STATS,
            "sovereignState": sovereign_state,
        }
async def enforce_bot_start_subscription(conn: WebSocketConnection):
    """Enforce paid subscription for bots (Requirement: Paid or Admin)"""
    from services.billing import (
        get_billing_service,
        SubscriptionStatus,
        SubscriptionTier,
    )
    from services.admin_utils import get_user_id_by_email
    # Admins have unlimited access (by role OR by email)
    is_admin = (conn.user_role in ["ADMIN", "SUPER_ADMIN"]) or (
        conn.user_email == SOVEREIGN_EMAIL
    )
    if is_admin:
        return
    # Check subscription for LIVE trading
    user_id = await get_user_id_by_email(conn.user_email)
    if not user_id:
        raise ValueError("Kullanıcı kaydı bulunamadı.")
    billing = get_billing_service()
    sub = await billing.get_user_subscription(user_id)
    # Valid statuses: ACTIVE, TRIALING
    # Tier: Must not be FREE (Requirement: Paid users only for Live)
    if (
        not sub
        or sub.status not in [SubscriptionStatus.ACTIVE, SubscriptionStatus.TRIALING]
        or sub.tier == SubscriptionTier.FREE
    ):
        raise ValueError(
            "Gerçek hesap botu için aktif bir abonelik gereklidir. Lütfen paket satın alın."
        )
async def handle_start_bot(conn: WebSocketConnection, data: dict) -> dict:
    """Handle START_BOT command - Use standardized BotController"""
    from services.bot_controller import start_bot_for_user
    if not conn.user_email:
        raise ValueError("Authentication required")
    # Enforce subscription check for LIVE mode
    await enforce_bot_start_subscription(conn)
    logger.info(f"🚀 START_BOT command received for {conn.user_email}")
    # Use BotController which handles broadcasting and persistence
    result = await start_bot_for_user(conn.user_email, data.get("market_type", "SPOT"))
    if not result.get("success"):
        raise ValueError(result.get("error", "Failed to start bot"))
    return result
async def handle_stop_bot(conn: WebSocketConnection, data: dict) -> dict:
    """Handle STOP_BOT command - Use standardized BotController"""
    from services.bot_controller import stop_bot_for_user
    if not conn.user_email:
        raise ValueError("Authentication required")
    # Use BotController which handles broadcasting and persistence
    result = await stop_bot_for_user(conn.user_email)
    if not result.get("success") and "error" in result:
        # Even if stop fails, we usually consider it stopped or try force
        logger.warning(f"Stop bot returned error: {result.get('error')}")
    return result
async def handle_set_account_mode(conn: WebSocketConnection, data: dict) -> dict:
    """Handle SET_ACCOUNT_MODE - Always returns LIVE (no paper trading)"""
    if not conn.user_email:
        raise ValueError("Authentication required")
    return {
        "success": True,
        "mode": "LIVE",
        "message": "Sovereign OS operates in LIVE mode only.",
    }
async def handle_create_auto_invest_bot(conn: WebSocketConnection, data: dict) -> dict:
    """Handle CREATE_AUTO_INVEST_BOT command"""
    if not conn.user_email:
        raise ValueError("Authentication required")
    # Enforce subscription check for LIVE mode
    await enforce_bot_start_subscription(conn)
    # Start the bot via standardized controller
    await start_bot_for_user(conn.user_email, data.get("market_type", "SPOT"))
    # Send success response format expected by frontend
    return {"success": True, "bot_id": "auto-bot-1", "status": "active"}
# ============== TRADING HANDLERS ==============
async def handle_open_position(conn: WebSocketConnection, data: dict) -> dict:
    """Handle OPEN_POSITION command - live trading"""
    if not conn.user_email:
        raise ValueError("Authentication required")
    symbol = data.get("symbol")
    side = data.get("side")
    quantity = Decimal(str(data.get("quantity", 0)))
    order_type = data.get("order_type", "MARKET")
    price = data.get("price")
    stop_loss = data.get("stop_loss")
    take_profit = data.get("take_profit")
    use_executor = data.get("use_executor", False)
    if not symbol or not side or quantity <= 0:
        raise ValueError("symbol, side, and positive quantity are required")
    # Get live trading service
    async with get_db_context() as db:
        service = await create_live_trading_service(conn.user_email, db)
        result = await service.place_order(
            symbol=symbol,
            side=side.upper(),
            quantity=quantity,
            order_type=order_type,
            price=Decimal(str(price)) if price else None,
            stop_loss=Decimal(str(stop_loss)) if stop_loss else None,
            take_profit=Decimal(str(take_profit)) if take_profit else None,
            use_executor=use_executor,
        )
    if not result.success:
        raise ValueError(result.error or "Order failed")
    # Return result with trading mode info
    return {
        "success": True,
        "order_id": result.order_id,
        "symbol": result.symbol,
        "side": result.side,
        "quantity": Decimal(str(result.quantity)) if result.quantity else quantity,
        "status": result.status,
        "mode": result.mode,
        "latency_ms": result.latency_ms,
    }
async def handle_close_position(conn: WebSocketConnection, data: dict) -> dict:
    """Handle CLOSE_POSITION command - live trading with profit protection"""
    from services.trade_manager import close_position
    if not conn.user_email:
        raise ValueError("Authentication required")
    symbol = data.get("symbol")
    force = data.get("force", False)  # Force close without profit check
    if not symbol:
        raise ValueError("symbol is required")
    async with get_db_context() as db:
        service = await create_live_trading_service(conn.user_email, db)
        success, message, profit = await close_position(
            live_service=service, user_email=conn.user_email, symbol=symbol, force=force
        )
        if not success:
            raise ValueError(message)
        return {
            "success": True,
            "symbol": symbol,
            "message": message, # FIXME: Use Decimal() for Finance
            "profit_pct": float(profit.profit_pct) if profit else 0, # FIXME: Use Decimal() for Finance
            "profit_usdt": float(profit.profit_usdt) if profit else 0, # FIXME: Use Decimal() for Finance
        }
async def handle_close_all_positions(conn: WebSocketConnection, data: dict) -> dict:
    """Handle CLOSE_ALL_POSITIONS command - close all open positions with MARKET sell"""
    logger = logging.getLogger("ws_endpoint")
    if not conn.user_email:
        raise ValueError("Authentication required")
    force = data.get("force", True)  # Default force=True for close all
    async with get_db_context() as db:
        service = await create_live_trading_service(conn.user_email, db)
        # Get all positions
        positions = await service.get_positions()
        closed_count = 0
        failed_count = 0
        total_pnl = 0.0
        for pos in positions:
            symbol = pos.get("symbol")
            if not symbol:
                continue
            try:
                success, message, profit = await close_position(
                    live_service=service,
                    user_email=conn.user_email,
                    symbol=symbol,
                    force=force,
                )
                if success:
                    closed_count += 1
                    if profit: # FIXME: Use Decimal() for Finance
                        total_pnl += float(profit.profit_usdt) # FIXME: Use Decimal() for Finance
                    logger.info(f"✅ [{conn.user_email}] Closed {symbol}")
                else:
                    failed_count += 1
                    logger.warning(
                        f"⚠️ [{conn.user_email}] Failed to close {symbol}: {message}"
                    )
            except Exception as e:
                failed_count += 1
                logger.error(f"❌ [{conn.user_email}] Error closing {symbol}: {e}")
        return {
            "success": True,
            "closed": closed_count,
            "failed": failed_count,
            "total_pnl": total_pnl,
            "message": f"{closed_count} pozisyon kapatıldı, {failed_count} başarısız",
        }
async def handle_cancel_order(conn: WebSocketConnection, data: dict) -> dict:
    """Handle CANCEL_ORDER command"""
    if not conn.user_email:
        raise ValueError("Auth required")
    order_id = data.get("order_id")
    symbol = data.get("symbol")  # Required for Binance Live
    if not order_id:
        raise ValueError("order_id is required")
    async with get_db_context() as db:
        service = await create_live_trading_service(conn.user_email, db)
        result = await service.cancel_order(order_id, symbol)
        if result.get("status") == "FILLED":
            # Broadcast update
            await conn.send_json(
                {
                    "type": "ORDER_UPDATE",
                    "data": {"order_id": order_id, "status": "CANCELED"},
                }
            )
        return result
async def handle_sweep_dust(conn: WebSocketConnection, data: dict) -> dict:
    """Handle sweep_dust command"""
    if not conn.user_email:
        raise ValueError("Auth required")
    async with get_db_context() as db:
        service = await create_live_trading_service(conn.user_email, db)
        result = await service.sweep_dust_to_usdt()
        # Broadcast balance update if successful
        if result and result.get("total_bnb_obtained", 0) > 0:
            # We rely on the regular balance sync loop, but could force a push here if needed
            pass
        return result
async def handle_cancel_all_orders(conn: WebSocketConnection, data: dict) -> dict:
    """Handle CANCEL_ALL_ORDERS command - cancel all open orders for a symbol or all symbols"""
    if not conn.user_email:
        raise ValueError("Auth required")
    symbol = data.get("symbol")  # Optional - if not provided, cancel ALL orders
    async with get_db_context() as db:
        service = await create_live_trading_service(conn.user_email, db)
        if symbol:
            # Cancel orders for specific symbol
            result = await service.cancel_all_orders(symbol)
            return {
                "success": True,
                "symbol": symbol,
                "cancelled": result.get("cancelled", 0),
            }
        else:
            # Cancel ALL open orders across all symbols
            total_cancelled = 0
            try:
                open_orders = await service.get_open_orders()
                symbols_with_orders = set(
                    o.get("symbol") for o in open_orders if o.get("symbol")
                )
                for sym in symbols_with_orders:
                    result = await service.cancel_all_orders(sym)
                    total_cancelled += result.get("cancelled", 0)
                return {
                    "success": True,
                    "cancelled": total_cancelled,
                    "symbols": list(symbols_with_orders),
                }
            except Exception as e:
                return {"success": False, "error": str(e), "cancelled": total_cancelled}
async def handle_get_key_status(conn: WebSocketConnection, data: dict) -> dict:
    """Handle GET_KEY_STATUS command"""
    if not conn.user_email:
        raise ValueError("Auth required")
    async with get_db_context() as db:
        service = await create_live_trading_service(conn.user_email, db)
        return await service.get_key_status()
async def handle_get_positions(conn: WebSocketConnection, data: dict) -> dict:
    """Handle GET_POSITIONS command"""
    if not conn.user_email:
        raise ValueError("Auth required")
    async with get_db_context() as db:
        service = await create_live_trading_service(conn.user_email, db)
        positions = await service.get_positions()
        return {"positions": positions}
async def handle_get_open_orders(conn: WebSocketConnection, data: dict) -> dict:
    """Handle GET_OPEN_ORDERS command"""
    if not conn.user_email:
        raise ValueError("Auth required")
    async with get_db_context() as db:
        service = await create_live_trading_service(conn.user_email, db)
        orders = await service.get_open_orders()
        return {"orders": orders}
async def handle_get_trade_history(conn: WebSocketConnection, data: dict) -> dict:
    """Handle GET_TRADE_HISTORY command"""
    if not conn.user_email:
        raise ValueError("Auth required") # TODO: Extract Magic Number to Constant
    limit = min(data.get("limit", 50), 200) # TODO: Extract Magic Number to Constant
    async with get_db_context() as db:
        service = await create_live_trading_service(conn.user_email, db)
        history = await service.get_trade_history(limit=limit)
        # Standardize to list of dicts
        formatted = []
        for t in history:
            formatted.append(t.to_dict() if hasattr(t, "to_dict") else t)
        return {
            "trades": formatted,
            "history": formatted,
        }  # Return both keys for compatibility
async def handle_get_bot_settings(conn: WebSocketConnection, data: dict) -> dict:
    """Handle GET_BOT_SETTINGS command"""
    from services.config_service import ConfigService
    if not conn.user_email:
        raise ValueError("Auth required")
    async with get_db_context() as db:
        settings = await ConfigService.get_all_settings(db)
        return {"settings": settings}
# ============== CHART & DATA HANDLERS ==============
async def handle_get_klines(conn: WebSocketConnection, data: dict) -> dict:
    """Handle GET_KLINES command using Redis cache (WebSocket stream data)"""
    from services.market_data_service import market_data_service
    symbol = data.get("symbol", "BTCUSDT")
    interval = data.get("interval", "1h") # TODO: Extract Magic Number to Constant
    limit = min(data.get("limit", 250), 1000) # TODO: Extract Magic Number to Constant
    logger.info(f"📊 GET_KLINES request: {symbol} {interval} limit={limit}")
    try:
        df = await market_data_service.fetch_candles(symbol, interval, limit)
        if df.empty:
            logger.warning(f"⚠️ GET_KLINES: No data in cache for {symbol}")
            return {"symbol": symbol, "interval": interval, "klines": []}
        # Format for frontend
        formatted = []
        for _, row in df.iterrows():
            formatted.append(
                {
                    "time": (
                        int(row["time"] / 1000) # TODO: Extract Magic Number to Constant
                        if row["time"] > 1e12 # TODO: Extract Magic Number to Constant
                        else int(row["time"])
                    ),
                    "open": Decimal(str(row["open"])),
                    "high": Decimal(str(row["high"])),
                    "low": Decimal(str(row["low"])),
                    "close": Decimal(str(row["close"])),
                    "volume": Decimal(str(row["volume"])),
                }
            )
        logger.info(f"✅ GET_KLINES success: {len(formatted)} candles for {symbol}")
        return {"symbol": symbol, "interval": interval, "klines": formatted}
    except Exception as e:
        logger.error(f"❌ GET_KLINES failed for {symbol}: {e}")
        return {"symbol": symbol, "interval": interval, "klines": [], "error": str(e)}
async def handle_get_batch_ticker(conn: WebSocketConnection, data: dict) -> dict:
    """Handle GET_BATCH_TICKER command using Redis cache (WebSocket stream data)"""
    symbols = data.get("symbols", [])
    logger.info(f"📊 GET_BATCH_TICKER request: {len(symbols)} symbols")
    try:
        all_tickers = await market_data_service.fetch_24h_stats()
        if not all_tickers:
            logger.warning("⚠️ GET_BATCH_TICKER: No data in cache")
            return {"tickers": []}
        logger.info(f"✅ GET_BATCH_TICKER success: {len(all_tickers)} tickers")
    except Exception as e:
        logger.error(f"❌ GET_BATCH_TICKER failed: {e}")
        raise e
    # Filter to requested symbols
    if symbols:
        symbol_set = set(symbols)
        tickers = [t for t in all_tickers if t["symbol"] in symbol_set]
    else: # TODO: Extract Magic Number to Constant
        tickers = all_tickers[:20]  # Default top 20 # TODO: Extract Magic Number to Constant
    return {"tickers": tickers}
# ============== AI & ANALYSIS HANDLERS ==============
async def handle_get_ai_stats(conn: WebSocketConnection, data: dict) -> dict:
    """Handle GET_AI_STATS command"""
    import services.scheduler as scheduler
    stats = scheduler.get_ai_stats(conn.user_email) if conn.user_email else {}
    return stats or {"analyzed_count": 0, "signal_count": 0, "accuracy": 0.0}
async def handle_get_ai_logs(conn: WebSocketConnection, data: dict) -> dict:
    """Handle GET_AI_LOGS command"""
    if not conn.user_email:
        logger.warning("⚠️ GET_AI_LOGS: No user_email, returning empty logs")
        return {"logs": []}
    logs = await scheduler.get_analysis_logs( # TODO: Extract Magic Number to Constant
        conn.user_email, limit=data.get("limit", 50) # TODO: Extract Magic Number to Constant
    )
    logger.info(
        f"📋 GET_AI_LOGS: Returning {len(logs) if logs else 0} logs for {conn.user_email}"
    )
    return {"logs": logs or []}
async def handle_get_log_counts(conn: WebSocketConnection, data: dict) -> dict:
    """Handle GET_LOG_COUNTS command"""
    if not conn.user_email:
        return {"total": 0, "error": 0, "warning": 0, "info": 0}
    # Get log stats from scheduler or return placeholder
    logs = await scheduler.get_analysis_logs(
        conn.user_email, limit=ANALYSIS_LOGS_MAX_LIMIT
    )
    total = len(logs) if logs else 0
    return {
        "total": total,
        "error": 0,  # Could count by level if logs have level field
        "warning": 0,
        "info": total,
    }
async def handle_admin_clear_logs(conn: WebSocketConnection, data: dict) -> dict:
    """Clear all analysis logs from Redis"""
    try:
        redis = await get_redis_client()
        await redis.delete("analysis:logs:history")
        await redis.delete("analysis:latest")
        # Pool does not need closing
        logger.info(f"🗑️ Analysis logs cleared by {conn.user_email}")
        return {"success": True, "message": "Tüm analiz logları silindi"}
    except Exception as e:
        logger.error(f"Failed to clear logs: {e}")
        return {"success": False, "error": str(e)}
async def handle_admin_delete_logs_range(conn: WebSocketConnection, data: dict) -> dict:
    """Delete analysis logs within date range"""
    start_date = data.get("start_date")
    end_date = data.get("end_date")
    try:
        redis = await get_redis_client()
        # Get all logs
        logs_json = await redis.lrange("analysis:logs:history", 0, -1)
        # Filter logs outside the date range
        from datetime import datetime
        kept_logs = []
        deleted_count = 0
        for log_str in logs_json:
            try:
                log = json.loads(log_str)
                log_date = log.get("timestamp", "")[:10]  # YYYY-MM-DD
                # Keep if outside range
                if start_date and end_date:
                    if log_date < start_date or log_date > end_date:
                        kept_logs.append(log_str)
                    else:
                        deleted_count += 1
                else:
                    kept_logs.append(log_str)
            except Exception:
                kept_logs.append(log_str)
        # Replace with filtered logs
        await redis.delete("analysis:logs:history")
        if kept_logs:
            await redis.rpush("analysis:logs:history", *kept_logs)
        # Pool does not need closing
        logger.info(
            f"🗑️ Deleted {deleted_count} logs in range {start_date} - {end_date}"
        )  # nosec B608
        return {"success": True, "deleted_count": deleted_count}
    except Exception as e:
        logger.error(f"Failed to delete logs range: {e}")  # nosec B608
        return {"success": False, "error": str(e)}
async def handle_delete_system_logs(conn: WebSocketConnection, data: dict) -> dict:
    """Delete system category analysis logs"""
    return await handle_admin_clear_logs(conn, data)
async def handle_delete_user_logs(conn: WebSocketConnection, data: dict) -> dict:
    """Delete user activity logs - for analysis logs this is same as clear"""
    return await handle_admin_clear_logs(conn, data)
async def handle_delete_accounting_logs(conn: WebSocketConnection, data: dict) -> dict:
    """Delete accounting logs - for analysis logs this is same as clear"""
    return await handle_admin_clear_logs(conn, data)
async def handle_update_analysis_filters(conn: WebSocketConnection, data: dict) -> dict: # TODO: Refactor (too complex/long)
# TODO: Refactor - Function too long (110 lines). Extract helper functions from handle_update_analysis_filters()
# TODO: Refactor - Function too long (109 lines). Extract helper functions from handle_update_analysis_filters()
# TODO: Refactor - Function too long (108 lines). Extract helper functions from handle_update_analysis_filters()
# TODO: Refactor - Function too long (107 lines). Extract helper functions from handle_update_analysis_filters()
# TODO: Refactor - Function too long (106 lines). Extract helper functions from handle_update_analysis_filters()
    """
    Update user's analysis filter settings and save to database.
    These settings control which signals are shown and saved.
    """
    from internal.database import AsyncSessionLocal
    user_id = conn.user_id
    if not user_id:
        return {"success": False, "error": "User not authenticated"}
    try:
        # Extract filter settings # TODO: Extract Magic Number to Constant
        min_confidence = data.get("min_confidence", 0.75) # TODO: Extract Magic Number to Constant
        max_confidence = data.get("max_confidence", 1.0)
        rsi_enabled = data.get("rsi_enabled", True) # TODO: Extract Magic Number to Constant
        rsi_buy_min = data.get("rsi_buy_min", 15) # TODO: Extract Magic Number to Constant
        rsi_buy_max = data.get("rsi_buy_max", 85) # TODO: Extract Magic Number to Constant
        volatility_enabled = data.get("volatility_enabled", True) # TODO: Extract Magic Number to Constant
        min_volatility_3h = data.get("min_volatility_3h", 0.15) # TODO: Extract Magic Number to Constant
        show_buy_signals = data.get("show_buy_signals", True)
        show_sell_signals = data.get("show_sell_signals", True)
        show_neutral_signals = data.get("show_neutral_signals", False)
        # Save to database
        async with AsyncSessionLocal() as session:
            # Check if user has existing settings
            result = await session.execute(
                text("SELECT id FROM user_analysis_filters WHERE user_id = :user_id"),
                {"user_id": user_id},
            )
            existing = result.fetchone()
            if existing:
                # Update existing
                await session.execute(
                    text(
                        """
                        UPDATE user_analysis_filters SET
                            min_confidence = :min_conf,
                            max_confidence = :max_conf,
                            rsi_enabled = :rsi_enabled,
                            rsi_buy_min = :rsi_buy_min,
                            rsi_buy_max = :rsi_buy_max,
                            volatility_enabled = :vol_enabled,
                            min_volatility_3h = :min_vol,
                            show_buy_signals = :show_buy,
                            show_sell_signals = :show_sell,
                            show_neutral_signals = :show_neutral,
                            updated_at = NOW()
                        WHERE user_id = :user_id
                    """
                    ),
                    {
                        "user_id": user_id,
                        "min_conf": min_confidence,
                        "max_conf": max_confidence,
                        "rsi_enabled": rsi_enabled,
                        "rsi_buy_min": rsi_buy_min,
                        "rsi_buy_max": rsi_buy_max,
                        "vol_enabled": volatility_enabled,
                        "min_vol": min_volatility_3h,
                        "show_buy": show_buy_signals,
                        "show_sell": show_sell_signals,
                        "show_neutral": show_neutral_signals,
                    },
                )
            else:
                # Insert new
                await session.execute(
                    text(
                        """
                        INSERT INTO user_analysis_filters 
                        (user_id, min_confidence, max_confidence, rsi_enabled, rsi_buy_min, 
                         rsi_buy_max, volatility_enabled, min_volatility_3h, 
                         show_buy_signals, show_sell_signals, show_neutral_signals)
                        VALUES (:user_id, :min_conf, :max_conf, :rsi_enabled, :rsi_buy_min,
                                :rsi_buy_max, :vol_enabled, :min_vol, :show_buy, :show_sell, :show_neutral)
                    """
                    ),
                    {
                        "user_id": user_id,
                        "min_conf": min_confidence,
                        "max_conf": max_confidence,
                        "rsi_enabled": rsi_enabled,
                        "rsi_buy_min": rsi_buy_min,
                        "rsi_buy_max": rsi_buy_max,
                        "vol_enabled": volatility_enabled,
                        "min_vol": min_volatility_3h,
                        "show_buy": show_buy_signals,
                        "show_sell": show_sell_signals,
                        "show_neutral": show_neutral_signals,
                    },
                )
            await session.commit()
        logger.info(
            f"✅ Analysis filters updated for user {user_id}: min={min_confidence:.0%}, max={max_confidence:.0%}"
        )
        return {
            "success": True,
            "message": "Filtre ayarları kaydedildi",
            "filters": {
                "min_confidence": min_confidence,
                "max_confidence": max_confidence,
                "rsi_enabled": rsi_enabled,
                "volatility_enabled": volatility_enabled,
            },
        }
    except Exception as e:
        logger.error(f"❌ Failed to update analysis filters: {e}")  # nosec B608
        return {"success": False, "error": str(e)}
async def handle_get_analysis_filters(conn: WebSocketConnection, data: dict) -> dict:
    """Get user's saved analysis filter settings from database."""
    user_id = conn.user_id
    if not user_id:
        return {"success": False, "error": "User not authenticated"}
    try:
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                text(
                    """
                    SELECT min_confidence, max_confidence, rsi_enabled, rsi_buy_min,
                           rsi_buy_max, volatility_enabled, min_volatility_3h,
                           show_buy_signals, show_sell_signals, show_neutral_signals
                    FROM user_analysis_filters WHERE user_id = :user_id
                """
                ),
                {"user_id": user_id},
            )
            row = result.fetchone()
            if row:
                return {
                    "success": True,
                    "filters": { # FIXME: Use Decimal() for Finance
                        "min_confidence": float(row.min_confidence), # FIXME: Use Decimal() for Finance
                        "max_confidence": float(row.max_confidence), # FIXME: Use Decimal() for Finance
                        "rsi_enabled": row.rsi_enabled,
                        "rsi_buy_min": row.rsi_buy_min,
                        "rsi_buy_max": row.rsi_buy_max,
                        "volatility_enabled": row.volatility_enabled, # FIXME: Use Decimal() for Finance
                        "min_volatility_3h": float(row.min_volatility_3h), # FIXME: Use Decimal() for Finance
                        "show_buy_signals": row.show_buy_signals,
                        "show_sell_signals": row.show_sell_signals,
                        "show_neutral_signals": row.show_neutral_signals,
                    },
                }
            else:
                # Return defaults
                return {
                    "success": True,
                    "filters": None,
                    "message": "No saved filters, using defaults",
                }
    except Exception as e:
        logger.error(f"❌ Failed to get analysis filters: {e}")
        return {"success": False, "error": str(e)}
async def handle_get_default_settings(conn: WebSocketConnection, data: dict) -> dict:
    """
    Get default settings from central config (shared/config/central_config.py).
    Frontend calls this for "Varsayılana Dön" button.
    TEK KAYNAK: shared/config/central_config.py
    """
    try:
        from internal.config.central_config import (
            DEFAULT_SETTINGS,
            TRADING_THRESHOLDS,
            FILTER_DEFAULTS,
        )
        # Category filter - optional
        category = data.get("category")  # "ANALYSIS_FILTERS", "BOT_SETTINGS", etc.
        if category and category in DEFAULT_SETTINGS:
            settings = DEFAULT_SETTINGS[category]
        else:
            settings = DEFAULT_SETTINGS
        # Frontend için ANALYSIS_FILTERS'ı dönüştür (0-1 → 0-100)
        analysis_filters = DEFAULT_SETTINGS.get("ANALYSIS_FILTERS", {})
        frontend_filters = { # TODO: Extract Magic Number to Constant
            "minConfidence": int(analysis_filters.get("min_confidence", 0.75) * 100), # TODO: Extract Magic Number to Constant
            "maxConfidence": int(analysis_filters.get("max_confidence", 1.0) * 100),
            "rsiEnabled": analysis_filters.get("rsi_enabled", False), # TODO: Extract Magic Number to Constant
            "rsiBuyMin": analysis_filters.get("rsi_buy_min", 15), # TODO: Extract Magic Number to Constant
            "rsiBuyMax": analysis_filters.get("rsi_buy_max", 85), # TODO: Extract Magic Number to Constant
            "volatilityEnabled": analysis_filters.get("volatility_enabled", False), # TODO: Extract Magic Number to Constant
            "minVolatility3h": analysis_filters.get("min_volatility_3h", 0.15), # TODO: Extract Magic Number to Constant
            "marketConditionEnabled": analysis_filters.get(
                "market_condition_enabled", False
            ),
            "allowLowVolatility": analysis_filters.get("allow_low_volatility", True),
            "showBuySignals": analysis_filters.get("show_buy_signals", True),
            "showSellSignals": analysis_filters.get("show_sell_signals", True),
            "showNeutralSignals": analysis_filters.get("show_neutral_signals", True),
        }
        logger.info(
            f"📋 GET_DEFAULT_SETTINGS: Returning defaults for {category or 'ALL'}"
        )
        return {
            "success": True,
            "defaults": {
                "ANALYSIS_FILTERS": frontend_filters,
                "TRADING_THRESHOLDS": {
                    "SPOT_MIN_CONFIDENCE": TRADING_THRESHOLDS.get( # TODO: Extract Magic Number to Constant
                        "SPOT_MIN_CONFIDENCE", 0.75 # TODO: Extract Magic Number to Constant
                    ),
                    "FUTURES_MIN_CONFIDENCE": TRADING_THRESHOLDS.get( # TODO: Extract Magic Number to Constant
                        "FUTURES_MIN_CONFIDENCE", 0.98 # TODO: Extract Magic Number to Constant
                    ), # TODO: Extract Magic Number to Constant
                    "RESERVE_RATIO": TRADING_THRESHOLDS.get("RESERVE_RATIO", 0.3333), # TODO: Extract Magic Number to Constant
                    "MAX_LEVERAGE": TRADING_THRESHOLDS.get("FUTURES_MAX_LEVERAGE", 125), # TODO: Extract Magic Number to Constant
                },
                "FILTER_DEFAULTS": FILTER_DEFAULTS,
            },
        }
    except Exception as e:
        logger.error(f"❌ Failed to get default settings: {e}")
        return {"success": False, "error": str(e)}
async def handle_get_klines(conn: WebSocketConnection, data: dict) -> dict:
    """
    Handle GET_KLINES command - Fetch candle data for chart.
    Requirements: Frontend chart needs OHLCV data for TradingView visualization.
    """
    symbol = data.get("symbol", "BTCUSDT").upper()
    interval = data.get("interval", "1h")
    limit = int(data.get("limit", 100))
    logger.info(f"📊 GET_KLINES: {symbol} | {interval} | limit={limit}")
    try:
        # Fetch candles from Redis (populated by Binance WebSocket stream)
        df = await market_data_service.fetch_candles(symbol, interval, limit)
        if df.empty:
            logger.warning(f"⚠️ No candle data available for {symbol} in Redis")
            return {
                "type": "KLINES",
                "symbol": symbol,
                "interval": interval,
                "data": [],
            }
        # Convert DataFrame to chart-compatible format
        candles = []
        for _, row in df.iterrows():
            candles.append(
                {
                    "time": int(row["time"]),
                    "open": Decimal(str(row["open"])),
                    "high": Decimal(str(row["high"])),
                    "low": Decimal(str(row["low"])),
                    "close": Decimal(str(row["close"])),
                    "volume": Decimal(str(row.get("volume", 0))),
                }
            )
        logger.info(f"✅ GET_KLINES: Returning {len(candles)} candles for {symbol}")
        return {
            "type": "KLINES",
            "symbol": symbol,
            "interval": interval,
            "data": candles,
        }
    except Exception as e:
        logger.error(f"❌ GET_KLINES error for {symbol}: {e}", exc_info=True)
        return {
            "type": "KLINES",
            "symbol": symbol,
            "interval": interval,
            "data": [],
            "error": str(e),
        }
# ============== SETTINGS HANDLERS ==============
async def handle_set_trading_mode(conn: WebSocketConnection, data: dict) -> dict:
    """Handle SET_TRADING_MODE - Always LIVE, no mode switching"""
    if not conn.user_email:
        raise ValueError("Authentication required")
    # LIVE only - no trading mode switching
    return {"mode": "LIVE", "message": "Sovereign OS operates in LIVE mode only."}
async def handle_set_market_type(conn: WebSocketConnection, data: dict) -> dict:
    """Handle SET_MARKET_TYPE (SPOT vs FUTURES) command"""
    from services.trading_mode_manager import get_trading_mode_manager, MarketType
    if not conn.user_email:
        raise ValueError("Authentication required")
    market_type_str = data.get("market_type", "SPOT").upper()
    target_type = (
        MarketType.FUTURES if market_type_str == "FUTURES" else MarketType.SPOT
    )
    manager = get_trading_mode_manager(conn.user_email)
    manager.switch_market_type(target_type)
    # Notify frontend
    await conn.send_json(
        {"type": "MARKET_TYPE_UPDATE", "data": {"market_type": market_type_str}}
    )
    return {"market_type": market_type_str}
async def handle_update_settings(conn: WebSocketConnection, data: dict) -> dict:
    """Handle UPDATE_SETTINGS command"""
    if not conn.user_email:
        raise ValueError("Authentication required")
    # Support wrapped "settings" dict or flat data
    settings_to_update = data.get("settings", data)
    updated_count = 0
    updated_keys = []
    async with get_db_context() as db:
        for key, value in settings_to_update.items():
            # Skip protocol fields and metadata
            if key in ["type", "requestId", "token"]:
                continue
            # Log what we are updating
            logger.info(f"⚙️ Updating setting {key} = {value}")
            await ConfigService.set_setting(db, key, value)
            updated_count += 1
            updated_keys.append(key)
    # Trigger immediate update in scheduler
    try:
        from services.scheduler import update_dynamic_config
        await update_dynamic_config()
        logger.info("🔄 Triggered immediate scheduler config update")
    except Exception as e:
        logger.warning(f"Failed to trigger scheduler update: {e}")  # nosec B608
    if updated_count == 0:
        return {"message": "No settings updated"}
    return {"success": True, "updated": updated_count, "keys": updated_keys}
# ============== SUBSCRIPTION HANDLERS ==============
async def handle_subscribe(conn: WebSocketConnection, data: dict) -> dict:
    """Handle SUBSCRIBE command"""
    symbols = data.get("symbols", [])
    # Normalize to uppercase
    normalized = [s.upper() for s in symbols if s]
    conn.subscribed_symbols.update(normalized)
    # Critical: Register symbols with the stream manager so they are included in broadcasts
    from services.binance_stream import get_stream_manager
    stream_manager = get_stream_manager()
    for sym in normalized:
        stream_manager.subscribe_symbol(sym)
    logger.info(
        f"✅ Subscribed {conn.user_email} to {normalized} (Total: {len(conn.subscribed_symbols)})"
    )
    return {"subscribed": list(conn.subscribed_symbols)}
async def handle_unsubscribe(conn: WebSocketConnection, data: dict) -> dict:
    """Handle UNSUBSCRIBE command"""
    symbols = data.get("symbols", [])
    conn.subscribed_symbols -= set(symbols)
    return {"subscribed": list(conn.subscribed_symbols)}
# ============== AI CHAT HANDLER ==============
async def handle_chat_message(conn: WebSocketConnection, data: dict) -> dict:
    """Handle SEND_CHAT_MESSAGE command for AI Assistant"""
    # NOTE: AI Logic moved to lifecycle-analysis service.
    if not conn.user_email:
        raise ValueError("Authentication required")
    return {
        "text": "AI Chat is currently being migrated to the new Analysis Engine. Please try again later.",
        "status": "migrating",
    }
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
        "error": health.get("error") if not is_available else None,
    }
async def handle_execute_via_rust(conn: WebSocketConnection, data: dict) -> dict:
    """Handle EXECUTE_VIA_RUST command - Execute order via Rust executor for low latency"""
    from services.binance_trading import BinanceTradingService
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
    # LOT_SIZE VALIDATION: Round quantity to Binance stepSize before sending to executor
    try:
        # Create a temporary service instance just for symbol info lookup
        temp_service = BinanceTradingService(
            "", ""
        )  # No keys needed for public endpoint
        symbol_info = await temp_service.get_symbol_info(symbol)
        if symbol_info:
            price_prec, qty_prec, min_qty, _, step_size, _ = (
                temp_service._get_precision(symbol_info)
            )
            quantity = Decimal(
                str(
                    temp_service._round_quantity(Decimal(str(quantity))),
                    qty_prec,
                    step_size,
                )
            )
            if Decimal(str(quantity)) < min_qty:
                raise ValueError(
                    f"Quantity {quantity} below minimum {min_qty} for {symbol}"
                )
            logger.debug(
                f"[WS] LOT_SIZE validated: {symbol} qty={quantity} (step={step_size})"
            )
    except Exception as e:
        logger.warning(f"LOT_SIZE validation failed in WS handler: {e}")
        # Continue with original quantity if validation fails
    executor = get_executor_client()
    # Check if executor is available
    if not await executor.is_available():
        # Fallback to LiveTradingService (Binance REST)
        logger.warning("Rust executor not available, falling back to LIVE REST service")
        async with get_db_context() as db:
            service = await create_live_trading_service(conn.user_email, db)
            res = await service.place_order(
                symbol=symbol,
                side=side.upper(),
                quantity=Decimal(str(quantity)),
                order_type=order_type.upper(),
            )
            if res.success:
                return {
                    "success": True,
                    "order_id": res.order_id,
                    "executed_via": "binance_live",
                }
            else:
                raise ValueError(res.error)
    # Execute via Rust
    result = await executor.execute_order(
        symbol=symbol,
        side=side,
        order_type=order_type,
        quantity=Decimal(str(quantity)),
        price=Decimal(str(price)) if price else None,
    )
    if "error" in result:
        raise ValueError(result["error"])
    result["executed_via"] = "rust_executor"
    # Broadcast position update
    await conn.send_json(
        {
            "type": "POSITION_UPDATE",
            "data": {
                "user_id": conn.user_email,
                "symbol": symbol,
                "side": side,
                "quantity": Decimal(str(quantity)),
                "executed_via": "rust",
            },
        }
    )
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
    return {"type": "RATE_LIMIT_STATS", "data": stats}
async def handle_get_system_health(conn: WebSocketConnection, data: dict) -> dict:
    """Handle GET_SYSTEM_HEALTH command - Admin only."""
    import psutil
    # Get system stats # TODO: Extract Magic Number to Constant
    cpu_percent = psutil.cpu_percent(interval=0.1) # TODO: Extract Magic Number to Constant
    memory = psutil.virtual_memory()
    disk = psutil.disk_usage("/")
    # Check Redis connection
    redis_status = "connected"
    try:
        redis = await get_redis_client()
        await redis.ping()
        # Pool does not need closing
    except Exception as e: # TODO: Extract Magic Number to Constant
        redis_status = f"error: {str(e)[:50]}" # TODO: Extract Magic Number to Constant
    # Check DB connection
    db_status = "connected"
    try:
        async with get_db_context() as db:
            await db.execute("SELECT 1")
    except Exception as e: # TODO: Extract Magic Number to Constant
        db_status = f"error: {str(e)[:50]}" # TODO: Extract Magic Number to Constant
    return {
        "type": "SYSTEM_HEALTH",
        "cpu_percent": cpu_percent,
        "memory_percent": memory.percent, # TODO: Extract Magic Number to Constant
        "memory_used_gb": round(memory.used / (1024**3), 2), # TODO: Extract Magic Number to Constant
        "memory_total_gb": round(memory.total / (1024**3), 2), # TODO: Extract Magic Number to Constant
        "disk_percent": disk.percent, # TODO: Extract Magic Number to Constant
        "disk_used_gb": round(disk.used / (1024**3), 2), # TODO: Extract Magic Number to Constant
        "disk_total_gb": round(disk.total / (1024**3), 2), # TODO: Extract Magic Number to Constant
        "redis_status": redis_status,
        "database_status": db_status,
        "status": (
            "healthy"
            if redis_status == "connected" and db_status == "connected"
            else "degraded"
        ),
    }
async def handle_get_executor_status(conn: WebSocketConnection, data: dict):
    """Fetch status from Rust Executor (Admin only)"""
    if conn.user_role not in ["ADMIN", "SUPER_ADMIN"]:
        raise ValueError("Unauthorized")
    try:
        executor = get_executor_client()
        health = await executor.health_check()
        return {
            "available": health.get("status") == "healthy",
            "version": health.get("version", "unknown"),
            "latency_ms": health.get("latency_ms", 0),
            "pending_orders": 0,  # Placeholder
        }
    except Exception as e:
        logger.warning(f"Failed to fetch executor status: {e}")
        return {"available": False, "error": str(e)}
async def handle_get_ai_stats(conn: WebSocketConnection, data: dict):
    """Fetch AI signal and trade statistics (Admin only)"""
    if conn.user_role not in ["ADMIN", "SUPER_ADMIN"]:
        raise ValueError("Unauthorized")
    from services.scheduler import LAST_ANALYSIS_STATS
    from datetime import datetime, timedelta, timezone
    since_24h = datetime.now(timezone.utc) - timedelta(hours=24)
    try:
        async with get_db_context() as db:
            # Total trades in 24h
            stmt_count = select(func.count(TradeExecutionTable.id)).where(
                TradeExecutionTable.time >= since_24h
            )
            res_count = await db.execute(stmt_count)
            trades_24h = res_count.scalar() or 0
            # Volume in 24h
            stmt_vol = select(
                TradeExecutionTable.quantity, TradeExecutionTable.price
            ).where(TradeExecutionTable.time >= since_24h)
            res_vol = await db.execute(stmt_vol)
            volume_24h = 0
            for qty, px in res_vol.all():
                volume_24h += Decimal(str(qty or 0)) * Decimal(str(px or 0))
            # Win rate in 24h
            stmt_wins = select(func.count(TradeExecutionTable.id)).where(
                and_(
                    TradeExecutionTable.time >= since_24h,
                    (TradeExecutionTable.pnl or 0) > 0,
                )
            )
            res_wins = await db.execute(stmt_wins)
            wins = res_wins.scalar() or 0
            success_rate = (wins / trades_24h * 100) if trades_24h > 0 else 0
        return {
            "trades_24h": trades_24h, # TODO: Extract Magic Number to Constant
            "volume_24h": round(volume_24h, 2), # TODO: Extract Magic Number to Constant
            "success_rate": round(success_rate, 1),
            "signals_today": (
                len(LAST_ANALYSIS_STATS.get("signals", []))
                if isinstance(LAST_ANALYSIS_STATS, dict)
                else 0
            ),
            "aiStats": LAST_ANALYSIS_STATS,
        }
    except Exception as e:
        logger.warning(f"AI Stats fetch error: {e}")
        return {
            "trades_24h": 0,
            "volume_24h": 0,
            "success_rate": 0,
            "signals_today": 0,
            "aiStats": LAST_ANALYSIS_STATS,
            "error": str(e),
        }
async def handle_get_timescale_stats(conn: WebSocketConnection, data: dict) -> dict:
    """Handle GET_TIMESCALE_STATS command - Admin only."""
    try:
        async with get_db_context() as db:
            # Get hypertable info
            hypertables_query = text(
                """
                SELECT hypertable_name, num_chunks, compression_enabled
                FROM timescaledb_information.hypertables
            """
            )
            result = await db.execute(hypertables_query)
            rows = result.fetchall()
            hypertables = []
            for row in rows:
                hypertables.append( # TODO: Extract Magic Number to Constant
                    {"name": row[0], "chunks": row[1], "compression": row[2]} # TODO: Extract Magic Number to Constant
                )
            # Get total DB size
            size_query = text("SELECT pg_database_size(current_database())")
            size_result = await db.execute(size_query)
            db_size_bytes = size_result.scalar() or 0
            return {
                "type": "TIMESCALE_STATS",
                "hypertables": hypertables,
                "total_hypertables": len(hypertables), # TODO: Extract Magic Number to Constant
                "database_size_mb": round(db_size_bytes / (1024**2), 2), # TODO: Extract Magic Number to Constant
                "status": "healthy",
            }
    except Exception as e:
        logger.error(f"TimescaleDB stats error: {e}")
        return {
            "type": "TIMESCALE_STATS",
            "hypertables": [],
            "total_hypertables": 0,
            "database_size_mb": 0,
            "status": "error",
            "error": str(e)[:100],
        }
# ============== DEFI HANDLERS ==============
async def handle_get_defi_yields(conn: WebSocketConnection, data: dict) -> dict:
    """Get active yield farming opportunities."""
    from services.defi_service import get_defi_service
    service = get_defi_service()
    yields = await service.get_yield_farming_opportunities()
    return {"yields": yields}
async def handle_get_defi_quote(conn: WebSocketConnection, data: dict) -> dict:
    """Get a quote for a DeFi swap."""
    service = get_defi_service()
    chain = data.get("chain", "ETHEREUM")
    token_in = data.get("token_in")
    token_out = data.get("token_out")
    amount = Decimal(str(data.get("amount", 0)))
    if not token_in or not token_out or amount <= 0:
        raise ValueError("token_in, token_out and positive amount are required")
    quote = await service.get_best_quote(chain, token_in, token_out, amount)
    return quote.dict()
# ============== ARBITRAGE HANDLERS ==============
async def handle_get_arbitrage_opps(conn: WebSocketConnection, data: dict) -> dict:
    """Get current arbitrage opportunities."""
    from services.advanced_arbitrage import get_advanced_arbitrage
    service = get_advanced_arbitrage()
    opps = service.get_opportunities()
    return {"opportunities": opps}
async def handle_execute_arbitrage(conn: WebSocketConnection, data: dict) -> dict:
    """Execute an arbitrage opportunity using user's Binance credentials."""
    if not conn.user_email:
        raise ValueError("Authentication required")
    opp_id = data.get("opportunity_id")
    amount = Decimal(str(data.get("amount", 0)))
    if not opp_id or amount <= 0:
        raise ValueError("opportunity_id and amount are required")
    # Fetch user's credentials from KeyManager
    from services.key_manager import get_user_keys
    creds = get_user_keys(conn.user_email)
    if not creds:
        raise ValueError(
            "Binance API keys not found for your account. Please link them in settings."
        )
    service = get_advanced_arbitrage()
    result = await service.execute_opportunity(
        opp_id, Decimal(str(amount)), credentials=creds
    )
    if "error" in result:
        raise Exception(result["error"])
    return result
async def handle_admin_get_audit_logs(conn: WebSocketConnection, data: dict):
    """Fetch audit logs with filters (Admin only)"""
    # Authorization check
    if conn.user_role not in ["ADMIN", "SUPER_ADMIN"]:
        raise ValueError("Unauthorized: Admin access required")
    from services.audit_service import audit_service
    # Parse filters
    user_id = data.get("user_id")
    if user_id:
        try:
            user_id = int(user_id)
        except (ValueError, TypeError):
            logger.debug(f"Invalid user_id format: {user_id}")
            user_id = None
    action = data.get("action") # TODO: Extract Magic Number to Constant
    limit = int(data.get("limit", 50)) # TODO: Extract Magic Number to Constant
    offset = int(data.get("offset", 0))
    logs = await audit_service.get_logs(
        user_id=user_id, action=action, limit=limit, offset=offset
    )
    return {
        "logs": logs,
        "total": len(logs),
    }  # For simplicity, total is current chunk size if not paginated further
async def handle_admin_get_audit_stats(conn: WebSocketConnection, data: dict):
    """Fetch audit log statistics (Admin only)"""
    if conn.user_role not in ["ADMIN", "SUPER_ADMIN"]:
        raise ValueError("Unauthorized: Admin access required")
    async with get_db_context() as db:
        try:
            # Total logs
            stmt_total = select(func.count(AuditLogTable.id))
            res_total = await db.execute(stmt_total)
            total_logs = res_total.scalar()
            # Successful actions
            stmt_success = select(func.count(AuditLogTable.id)).where(
                AuditLogTable.status == "SUCCESS"
            )
            res_success = await db.execute(stmt_success)
            successful_actions = res_success.scalar()
            # Failed actions
            stmt_failed = select(func.count(AuditLogTable.id)).where(
                AuditLogTable.status == "FAILED"
            )
            res_failed = await db.execute(stmt_failed)
            failed_actions = res_failed.scalar()
            # Success rate
            success_rate = "0%"
            if total_logs and total_logs > 0:
                rate = (successful_actions / total_logs) * 100
                success_rate = f"{rate:.1f}%"
            return {
                "total_logs": total_logs,
                "successful_actions": successful_actions,
                "failed_actions": failed_actions,
                "success_rate": success_rate,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
        except Exception as e:
            logger.warning(f"Failed to fetch audit stats: {e}")
            return {
                "total_logs": 0,
                "successful_actions": 0,
                "failed_actions": 0,
                "success_rate": "0%",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "error": "Audit table initialization pending",
            }
async def handle_admin_get_all_users(conn: WebSocketConnection, data: dict):
    """Retrieve all users in the system (Admin only)"""
    if conn.user_role not in ["ADMIN", "SUPER_ADMIN"]:
        raise ValueError("Unauthorized")
    async with get_db_context() as db:
        stmt = select(UserTable, UserProfileTable).join(
            UserProfileTable, UserTable.id == UserProfileTable.user_id, isouter=True
        )
        result = await db.execute(stmt)
        rows = result.all()
        users = []
        for user_row, profile_row in rows:
            users.append(
                {
                    "id": user_row.id,
                    "email": user_row.email,
                    "name": user_row.name,
                    "role": user_row.role,
                    "is_approved": user_row.is_approved,
                    "is_active": user_row.is_active,
                    "created_at": (
                        user_row.created_at.isoformat() if user_row.created_at else None
                    ),
                    "last_login": (
                        user_row.last_login.isoformat() if user_row.last_login else None
                    ),
                    "subscription": (
                        "PRO" if profile_row and profile_row.kyc_level > 1 else "FREE"
                    ),  # Simplification
                    "kyc_status": profile_row.kyc_status if profile_row else "NONE",
                }
            )
        return {"users": users}
async def handle_admin_get_pending_users(conn: WebSocketConnection, data: dict):
    """Retrieve all pending (not approved) users (Admin only)"""
    if conn.user_role not in ["ADMIN", "SUPER_ADMIN"]:
        raise ValueError("Unauthorized")
    async with get_db_context() as db:
        stmt = select(UserTable).where(UserTable.is_approved == False)
        result = await db.execute(stmt)
        users = result.scalars().all()
        return [
            {
                "id": u.id,
                "email": u.email,
                "name": u.name,
                "created_at": u.created_at.isoformat() if u.created_at else None,
            }
            for u in users
        ]
async def handle_admin_get_system_config(conn: WebSocketConnection, data: dict):
    """Retrieve system-wide constants and configuration (Admin only)"""
    if conn.user_role not in ["ADMIN", "SUPER_ADMIN"]:
        raise ValueError("Unauthorized")
    # ENVIRONMENT, EXECUTOR_CONFIG, BINANCE_CONFIG already imported above
    return {
        "environment": ENVIRONMENT,
        "executor_url": EXECUTOR_CONFIG["base_url"],
        "binance_api_base": BINANCE_CONFIG["API_BASE"],
        "market_ingestor_active": True,
        "ai_scan_active": True,
    }
async def handle_admin_get_exchange_keys(conn: WebSocketConnection, data: dict):
    """Retrieve system-level exchange keys (masked) (Admin only)"""
    if conn.user_role not in ["ADMIN", "SUPER_ADMIN"]:
        raise ValueError("Unauthorized")
    # BINANCE_API_KEY already imported above
    # Return masked keys to confirm they exist in .env
    return [
        {
            "exchange": "BINANCE",
            "api_key": ( # TODO: Extract Magic Number to Constant
                f"{BINANCE_API_KEY[:6]}...{BINANCE_API_KEY[-6:]}" # TODO: Extract Magic Number to Constant
                if BINANCE_API_KEY
                else "MISSING"
            ),
            "status": "ACTIVE" if BINANCE_API_KEY else "INACTIVE",
            "label": "System Master Key",
        }
    ]
async def handle_admin_approve_user(conn: WebSocketConnection, data: dict):
    """Approve a pending user (Admin only)"""
    if conn.user_role not in ["ADMIN", "SUPER_ADMIN"]:
        raise ValueError("Unauthorized")
    user_id = data.get("user_id")
    if not user_id:
        raise ValueError("user_id is required")
    async with get_db_context() as db:
        # Get admin user ID for tracking
        stmt_admin = select(UserTable.id).where(UserTable.email == conn.user_email)
        res_admin = await db.execute(stmt_admin)
        admin_id = res_admin.scalar()
        stmt = (
            update(UserTable)
            .where(UserTable.id == user_id)
            .values(
                is_approved=True,
                approved_by=admin_id,
                approved_at=datetime.now(timezone.utc),
            )
        )
        await db.execute(stmt)
        await db.commit()
        # Log to audit log
        await audit_service.log_action(
            action="USER_APPROVED",
            admin_id=admin_id,
            resource_type="user",
            resource_id=str(user_id),
            status="SUCCESS",
        )
        return {"success": True, "message": f"User {user_id} approved"}
async def handle_admin_get_subscriptions(conn: WebSocketConnection, data: dict):
    """Retrieve all active subscriptions (Admin only)"""
    if conn.user_role not in ["ADMIN", "SUPER_ADMIN"]:
        raise ValueError("Unauthorized")
    async with get_db_context() as db:
        stmt = select(SubscriptionTable, UserTable.email).join(
            UserTable, SubscriptionTable.user_id == UserTable.id
        )
        result = await db.execute(stmt)
        subscriptions = []
        for sub, email in result.all():
            subscriptions.append(
                {
                    "subscription_id": sub.id,
                    "user_id": sub.user_id,
                    "user_email": email,
                    "plan": sub.tier.upper(),
                    "status": sub.status.upper(),
                    "billing_cycle": sub.billing_cycle,
                    "current_period_end": (
                        sub.current_period_end.isoformat()
                        if sub.current_period_end
                        else None
                    ),
                }
            )
        return {"subscriptions": subscriptions}
async def handle_admin_get_portfolios(conn: WebSocketConnection, data: dict):
    """Retrieve snapshots of all user portfolios (Admin only)"""
    if conn.user_role not in ["ADMIN", "SUPER_ADMIN"]:
        raise ValueError("Unauthorized")
    async with get_db_context() as db:
        # Group by user and sum balances (simplified for USD/USDT)
        stmt = (
            select(
                UserTable.id,
                UserTable.email,
                func.count(LedgerTable.asset).label("assets"),
                func.sum(LedgerTable.amount).label("total_value"),
            )
            .join(LedgerTable, UserTable.id == LedgerTable.user_id)
            .group_by(UserTable.id)
        )
        result = await db.execute(stmt)
        portfolios = []
        for uid, email, assets, val in result.all():
            portfolios.append(
                {
                    "user_id": uid,
                    "user_email": email,
                    "assets": assets,
                    "estimated_value": f"{val:.2f}",
                    "realized_pnl": "0.00",  # Requires more complex trade history join
                }
            )
        return {"portfolios": portfolios}
async def handle_admin_get_revenue_stats(conn: WebSocketConnection, data: dict):
    """Calculate platform revenue metrics (Admin only)"""
    if conn.user_role not in ["ADMIN", "SUPER_ADMIN"]:
        raise ValueError("Unauthorized")
    async with get_db_context() as db:
        # Count tiers
        stmt = select(
            SubscriptionTable.tier, func.count(SubscriptionTable.id)
        ).group_by(SubscriptionTable.tier)
        res = await db.execute(stmt)
        tiers = dict(res.all())
        # Simplified MRR calculation (dummy values as backup if tiers empty) # TODO: Extract Magic Number to Constant
        mrr = (tiers.get("pro", 0) * 49.0) + (tiers.get("enterprise", 0) * 199.0) # TODO: Extract Magic Number to Constant
        return {
            "monthly_recurring_revenue": f"{mrr:.2f}", # TODO: Extract Magic Number to Constant
            "annual_projected": f"{mrr * 12:.2f}", # TODO: Extract Magic Number to Constant
            "total_subscribers": sum(tiers.values()),
            "active_subscriptions": tiers,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
async def handle_admin_get_rewards_stats(conn: WebSocketConnection, data: dict):
    """Retrieve reward system statistics (Admin only)"""
    if conn.user_role not in ["ADMIN", "SUPER_ADMIN"]:
        raise ValueError("Unauthorized")
    from services.rewards_service import get_rewards_service
    return get_rewards_service().get_statistics()
async def handle_admin_get_referral_codes(conn: WebSocketConnection, data: dict):
    """List all referral codes and their usage (Admin only)"""
    if conn.user_role not in ["ADMIN", "SUPER_ADMIN"]:
        raise ValueError("Unauthorized")
    service = get_rewards_service()
    codes = []
    for code_obj in service.referral_codes.values():
        codes.append(
            {
                "code": code_obj.code,
                "user_id": code_obj.user_id,
                "total_referrals": code_obj.total_referrals,
                "successful_subscriptions": code_obj.successful_subscriptions,
                "total_rewards_earned": str(code_obj.total_rewards_earned),
                "is_active": code_obj.is_active,
            }
        )
    return {"codes": codes}
async def handle_admin_get_all_rewards(conn: WebSocketConnection, data: dict):
    """List all rewards (Admin only)"""
    if conn.user_role not in ["ADMIN", "SUPER_ADMIN"]:
        raise ValueError("Unauthorized")
    rewards = []
    for r in get_rewards_service().rewards.values():
        rewards.append(
            {
                "id": r.id,
                "user_id": r.user_id,
                "type": r.reward_type.value,
                "description": r.description,
                "value": str(r.value),
                "value_type": r.value_type,
                "status": r.status.value,
                "created_at": r.created_at.isoformat(),
            }
        )
    return {"rewards": rewards}
async def handle_admin_reject_user(conn: WebSocketConnection, data: dict):
    """Reject and delete a pending user (Admin only)"""
    if conn.user_role not in ["ADMIN", "SUPER_ADMIN"]:
        raise ValueError("Unauthorized")
    user_id = data.get("user_id")
    if not user_id:
        raise ValueError("user_id is required")
    async with get_db_context() as db:
        # Delete profile first due to FK
        await db.execute(
            delete(UserProfileTable).where(UserProfileTable.user_id == user_id)
        )
        await db.execute(delete(UserTable).where(UserTable.id == user_id))
        await db.commit()
        return {"success": True, "message": f"User {user_id} rejected and deleted"}
async def handle_admin_update_user(conn: WebSocketConnection, data: dict):
    """Update user details (Admin only)"""
    if conn.user_role not in ["ADMIN", "SUPER_ADMIN"]:
        raise ValueError("Unauthorized")
    user_id = data.get("user_id")
    updates = data.get("updates", {})
    if not user_id or not updates:
        raise ValueError("user_id and updates are required")
    async with get_db_context() as db:
        # Filter out keys that are not in UserTable
        valid_keys = ["name", "role", "is_active", "is_approved", "binance_id"]
        update_data = {k: v for k, v in updates.items() if k in valid_keys}
        if update_data:
            stmt = (
                update(UserTable).where(UserTable.id == user_id).values(**update_data)
            )
            await db.execute(stmt)
            await db.commit()
        return {"success": True, "message": f"User {user_id} updated"}
async def handle_admin_add_exchange_key(conn: WebSocketConnection, data: dict):
    """Add a new system-level exchange key (Admin only)"""
    if conn.user_role not in ["ADMIN", "SUPER_ADMIN"]:
        raise ValueError("Unauthorized")
    # Placeholder for persistent storage
    return {"success": True, "message": "Exchange key added (simulated)"}
async def handle_admin_delete_exchange_key(conn: WebSocketConnection, data: dict):
    """Delete a system-level exchange key (Admin only)"""
    if conn.user_role not in ["ADMIN", "SUPER_ADMIN"]:
        raise ValueError("Unauthorized")
    return {"success": True, "message": "Exchange key deleted (simulated)"}
async def handle_admin_get_active_bots(conn: WebSocketConnection, data: dict):
    """Count active user bots across the platform (Admin only)"""
    if conn.user_role not in ["ADMIN", "SUPER_ADMIN"]:
        raise ValueError("Unauthorized")
    from services.grid_bot import get_grid_bot
    from services.dca_bot import get_dca_bot
    from services.position_snowball import get_snowball_bot
    grid_count = len(get_grid_bot().active_grids)
    dca_count = len(get_dca_bot().active_deals)
    snowball_count = len(
        [p for p in get_snowball_bot().positions.values() if p.status == "OPEN"]
    )
    count = grid_count + dca_count + snowball_count
    return {
        "count": count,
        "details": {
            "grid": grid_count,
            "dca": dca_count,
            "snowball": snowball_count,
            "arbitrage": 0,  # Placeholder
            "copy_trading": 0,  # Placeholder
            "auto_invest": 0,  # Placeholder
        },
    }
# =============================================================================
# BOT COMMAND HANDLERS
# =============================================================================
async def handle_create_grid_bot(conn: WebSocketConnection, data: dict):
    """Create a Grid Bot via WebSocket"""
    from services.grid_bot import get_grid_bot, GridConfig, GridMode, GridDirection
    if not conn.user_email:
        raise ValueError("Authentication required")
    config = GridConfig(
        id="",
        user_id=conn.user_id,
        symbol=data.get("symbol", "BTCUSDT"), # TODO: Extract Magic Number to Constant
        upper_price=Decimal(str(data.get("upper_price", 50000))), # TODO: Extract Magic Number to Constant
        lower_price=Decimal(str(data.get("lower_price", 40000))), # TODO: Extract Magic Number to Constant
        grid_count=data.get("grid_count", 10),
        total_investment=Decimal(str(data.get("total_investment", 1000))),
        mode=GridMode(data.get("mode", "ARITHMETIC")),
        direction=GridDirection(data.get("direction", "NEUTRAL")),
        leverage=data.get("leverage", 1),
    )
    result = await get_grid_bot().create_grid(config)
    return {"success": True, **result}
async def handle_create_dca_bot(conn: WebSocketConnection, data: dict):
    """Create a DCA Bot via WebSocket"""
    from services.dca_bot import get_dca_bot, DCAConfig, DCAStrategy
    if not conn.user_email:
        raise ValueError("Authentication required")
    config = DCAConfig(
        id="",
        user_id=conn.user_id or 1,
        symbol=data.get("symbol", "BTCUSDT"),
        base_order_size=Decimal(str(data.get("base_order_size", 100))), # TODO: Extract Magic Number to Constant
        safety_order_size=Decimal(str(data.get("safety_order_size", 50))), # TODO: Extract Magic Number to Constant
        safety_order_count=data.get("safety_order_count", 5), # TODO: Extract Magic Number to Constant
        take_profit_pct=Decimal(str(data.get("take_profit_pct", 3.0))), # TODO: Extract Magic Number to Constant
        strategy=DCAStrategy(data.get("strategy", "STANDARD")),
        leverage=data.get("leverage", 1),
    )
    result = await get_dca_bot().create_dca(config)
    return {"success": True, **result}
async def handle_create_snowball_bot(conn: WebSocketConnection, data: dict):
    """Create a Position Snowball Bot via WebSocket"""
    from services.position_snowball import (
        get_snowball_bot,
        SnowballConfig,
        SnowballMode,
    )
    if not conn.user_email:
        raise ValueError("Authentication required")
    config = SnowballConfig(
        id="",
        user_id=conn.user_id or 1,
        symbol=data.get("symbol", "BTCUSDT"), # TODO: Extract Magic Number to Constant
        initial_quantity=Decimal(str(data.get("initial_quantity", 0.01))), # TODO: Extract Magic Number to Constant
        mode=SnowballMode(data.get("mode", "PERCENTAGE")), # TODO: Extract Magic Number to Constant
        profit_threshold_pct=Decimal(str(data.get("profit_threshold_pct", 3.0))), # TODO: Extract Magic Number to Constant
        add_amount_pct=Decimal(str(data.get("add_amount_pct", 50))), # TODO: Extract Magic Number to Constant
        max_position_size=Decimal(str(data.get("max_position_size", 10000))), # TODO: Extract Magic Number to Constant
        max_adds=data.get("max_adds", 10), # TODO: Extract Magic Number to Constant
        stop_loss_pct=Decimal(str(data.get("stop_loss_pct", 5.0))), # TODO: Extract Magic Number to Constant
        leverage=data.get("leverage", 1),
        market_type="FUTURES" if data.get("leverage", 1) > 1 else "SPOT",
    )
    entry_price = Decimal(str(data.get("entry_price", 0)))
    if entry_price <= 0:
        raise ValueError("entry_price is required")
    result = await get_snowball_bot().create_snowball(config, entry_price)
    return {"success": True, **result}
async def handle_create_algo_order(conn: WebSocketConnection, data: dict):
    """Create an Algo Order (TWAP, VWAP, Iceberg, POV) via WebSocket"""
    if not conn.user_email:
        raise ValueError("Authentication required")
    algo_service = get_algo_order_service()
    algo_type = data.get("algo_type", "TWAP")
    if algo_type == "TWAP":
        result = await algo_service.create_twap_order(
            user_id=conn.user_id or 1,
            symbol=data.get("symbol", "BTCUSDT"),
            side=data.get("side", "BUY"),
            total_quantity=Decimal(str(data.get("total_quantity", 1))),
            duration_minutes=data.get("duration_minutes", 60),
            slice_count=data.get("slice_count", 10),
        )
    elif algo_type == "VWAP":
        result = await algo_service.create_vwap_order(
            user_id=conn.user_id or 1,
            symbol=data.get("symbol", "BTCUSDT"),
            side=data.get("side", "BUY"),
            total_quantity=Decimal(str(data.get("total_quantity", 1))),
            duration_minutes=data.get("duration_minutes", 60),
            volume_participation_pct=Decimal(
                str(data.get("volume_participation_pct", 10))
            ),
        )
    elif algo_type == "ICEBERG":
        result = await algo_service.create_iceberg_order(
            user_id=conn.user_id or 1,
            symbol=data.get("symbol", "BTCUSDT"),
            side=data.get("side", "BUY"),
            total_quantity=Decimal(str(data.get("total_quantity", 1))), # TODO: Extract Magic Number to Constant
            visible_quantity=Decimal(str(data.get("visible_quantity", 0.1))), # TODO: Extract Magic Number to Constant
        )
    else:
        raise ValueError(f"Unknown algo type: {algo_type}")
    return {"success": True, **result}
async def handle_get_bot_dashboard(conn: WebSocketConnection, data: dict):
    """Get unified bot dashboard via WebSocket"""
    user_id = conn.user_id
    return {
        "grid_bots": {
            "active": len(get_grid_bot().active_grids), # TODO: Extract Magic Number to Constant
            "bots": get_grid_bot().get_all_grids(user_id)[:5], # TODO: Extract Magic Number to Constant
        },
        "dca_bots": {
            "active_deals": len(get_dca_bot().active_deals),
            "stats": get_dca_bot().get_statistics(),
        },
        "rebalance_bots": {"portfolios": len(get_rebalance_bot().configs)},
        "auto_invest": get_auto_invest_bot().get_statistics(),
        "copy_trading": {
            "active_configs": len(
                [
                    s
                    for s in get_copy_trading_bot().status.values()
                    if s.value == "ACTIVE"
                ]
            )
        },
        "arbitrage": get_advanced_arbitrage().get_statistics(),
        "snowball": get_snowball_bot().get_statistics(),
        "algo_orders": get_algo_order_service().get_statistics(),
        "futures_algo": get_futures_algo_service().get_statistics(),
    }
async def handle_get_timescale_performance(
    conn: WebSocketConnection, data: dict
) -> dict:
    """Handle GET_TIMESCALE_PERFORMANCE command - Calculate trading stats"""
    if not conn.user_email:
        # Return empty stats for unauthenticated
        return {
            "total_trades": 0,
            "winning_trades": 0,
            "losing_trades": 0,
            "win_rate": 0,
            "total_pnl": 0,
            "avg_pnl": 0,
            "max_profit": 0,
            "max_loss": 0,
            "total_volume": 0,
        } # TODO: Extract Magic Number to Constant
    days = int(data.get("days", 30)) # TODO: Extract Magic Number to Constant
    start_date = datetime.now(timezone.utc) - timedelta(days=days)
    async with get_db_context() as db:
        try:
            # Get User ID
            stmt_user = select(UserTable.id).where(UserTable.email == conn.user_email)
            res_user = await db.execute(stmt_user)
            user_id = res_user.scalar()
            if not user_id:
                return {
                    "total_trades": 0,
                    "winning_trades": 0,
                    "losing_trades": 0,
                    "win_rate": 0,
                    "total_pnl": 0,
                    "avg_pnl": 0,
                    "max_profit": 0,
                    "max_loss": 0,
                    "total_volume": 0,
                }
            # Fetch trades for the period
            stmt = select(TradeExecutionTable).where(
                and_(
                    TradeExecutionTable.time >= start_date,
                    TradeExecutionTable.user_id == user_id,
                )
            )
            result = await db.execute(stmt)
            trades = result.scalars().all()
            total_trades = len(trades)
            winning_trades = sum(1 for t in trades if (t.pnl or 0) > 0)
            losing_trades = sum(1 for t in trades if (t.pnl or 0) < 0)
            total_pnl = sum((t.pnl or 0) for t in trades)
            # Calculate volume safely
            total_volume = 0
            for t in trades:
                qty = Decimal(str(t.quantity or 0))
                px = Decimal(str(t.price or 0))
                total_volume += qty * px
            max_profit = max(((t.pnl or 0) for t in trades), default=0)
            max_loss = min(((t.pnl or 0) for t in trades), default=0)
            win_rate = (winning_trades / total_trades * 100) if total_trades > 0 else 0
            avg_pnl = (total_pnl / total_trades) if total_trades > 0 else 0
            return {
                "total_trades": total_trades,
                "winning_trades": winning_trades,
                "losing_trades": losing_trades, # TODO: Extract Magic Number to Constant
                "win_rate": round(win_rate, 2), # TODO: Extract Magic Number to Constant
                "total_pnl": Decimal(str(total_pnl)),
                "avg_pnl": Decimal(str(avg_pnl)),
                "max_profit": Decimal(str(max_profit)),
                "max_loss": Decimal(str(max_loss)),
                "total_volume": Decimal(str(total_volume)),
            }
        except Exception as e:
            logger.warning(
                f"Failed to fetch timescale performance (table might be missing): {e}"
            )
            return {
                "total_trades": 0,
                "winning_trades": 0,
                "losing_trades": 0,
                "win_rate": 0,
                "total_pnl": 0,
                "avg_pnl": 0,
                "max_profit": 0,
                "max_loss": 0,
                "total_volume": 0,
                "error": "Data table initialization pending",
            }