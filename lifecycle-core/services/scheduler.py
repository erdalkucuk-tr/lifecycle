from datetime import datetime # TODO: Clean up frustration markers
from typing import Dict
from typing import List
from typing import Optional
from decimal import Decimal # TODO: Clean up frustration markers
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                    🤖 LIFECYCLE TRADE EXECUTOR                               ║
║                    Signal Consumer & Order Execution                         ║
╠══════════════════════════════════════════════════════════════════════════════╣
║  Roles:                                                                      ║
║  1. Listen to analysis signals from Redis (lifecycle-analysis service)       ║
║  2. Execute trades based on signals for active bot users                     ║
║  3. Manage positions, SL/TP, and risk                                        ║
║  NOTE: Analysis is handled by lifecycle-analysis microservice                ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
import asyncio
import logging
import json
import sys
import os
from services.admin_utils import add_analysis_log
# =============================================================================
# CENTRAL CONFIGURATION INTEGRATION
# =============================================================================
# =============================================================================
# CENTRAL CONFIGURATION INTEGRATION
# =============================================================================
from internal.database import get_db_context
from internal.config import (
    get_redis_url,
    get_istanbul_now,
    REDIS_CHANNELS,
    TRADING_THRESHOLDS,
    GLOBAL_PANIC_SWITCH,
    ADMIN_CONFIG,
    SCHEDULER_CONFIG,
    EXIT_STRATEGY_CONFIG,
)


# Import BinanceTradingService for precision calculations
from services.binance_trading import BinanceTradingService
from services.redis_service import get_redis_client
_REDIS_URL = get_redis_url()
REDIS_CHANNEL_ANALYSIS_SIGNALS = REDIS_CHANNELS["ANALYSIS_SIGNALS"]
# Trading thresholds from central config
MIN_TRADE_CONFIDENCE = TRADING_THRESHOLDS["SPOT_MIN_CONFIDENCE"]  # 0.75
FUTURES_GATE_THRESHOLD = TRADING_THRESHOLDS["FUTURES_MIN_CONFIDENCE"]  # 0.98
SPOT_GATE_THRESHOLD = TRADING_THRESHOLDS["SPOT_MIN_CONFIDENCE"]  # 0.75
_RESERVE_RATIO = TRADING_THRESHOLDS["RESERVE_RATIO"]  # 0.3333
# Legacy channel aliases for internal core use
_REDIS_CHANNEL_TICKS = REDIS_CHANNELS["MARKET_TICKS"]
_REDIS_CHANNEL_GLOBAL_EVENTS = REDIS_CHANNELS["GLOBAL_EVENTS"]
_REDIS_CHANNEL_EXECUTIONS = REDIS_CHANNELS["EXECUTIONS"]
_REDIS_CHANNEL_SIGNALS = REDIS_CHANNELS["SIGNALS"]
_CENTRAL_CONFIG_LOADED = True
# Dynamic Config (Updated via update_dynamic_config)
ALLOW_TRADING = True
from services.portfolio_manager import get_portfolio_manager
from services.email_service import email_service
logger = logging.getLogger("scheduler")
logger.setLevel(logging.INFO)

async def update_dynamic_config():
    """
    Dynamically update trading thresholds from ConfigService.
    Called on startup and when settings are changed via UI.
    """
    global MIN_TRADE_CONFIDENCE, FUTURES_GATE_THRESHOLD, SPOT_GATE_THRESHOLD, ALLOW_TRADING
    try:
        from services.config_service import ConfigService
        async with get_db_context() as db:
            # Fetch settings from database
            min_conf = await ConfigService.get_setting(db, "min_trade_confidence")
            futures_gate = await ConfigService.get_setting(db, "futures_gate_threshold")
            spot_gate = await ConfigService.get_setting(db, "spot_gate_threshold")
            allow_trading = await ConfigService.get_setting(db, "allow_trading")
            # Update globals if values exist
            if min_conf is not None:
                MIN_TRADE_CONFIDENCE = Decimal(str(min_conf))
            if futures_gate is not None:
                FUTURES_GATE_THRESHOLD = Decimal(str(futures_gate))
            if spot_gate is not None:
                SPOT_GATE_THRESHOLD = Decimal(str(spot_gate))
            if allow_trading is not None:
                ALLOW_TRADING = str(allow_trading).lower() in ("true", "1", "yes")
            logger.info(
                f"⚙️ Scheduler Config Updated: MIN_CONF={MIN_TRADE_CONFIDENCE:.0%}, FUTURES={FUTURES_GATE_THRESHOLD:.0%}, SPOT={SPOT_GATE_THRESHOLD:.0%}, TRADING={ALLOW_TRADING}"
            )  # nosec B608
    except Exception as e:
        logger.warning(f"Failed to update dynamic config: {e}")  # nosec B608
# =============================================================================
# LIVE ONLY MODE
# =============================================================================
def is_live_mode(user_id: str = None) -> bool:
    """Automated docstring for is_live_mode."""
    return True
def get_current_mode() -> str:
    """Automated docstring for get_current_mode."""
    return "LIVE"
# =============================================================================
# USER DATABASE
# =============================================================================
_users_db = {}
def _get_active_users():
    from services.bot_controller import get_active_users
    return get_active_users()
async def refresh_users_db():
    global _users_db
    try:
        from services.bot_controller import restore_states_from_db as sync_fleet
        await sync_fleet()  # Recovery phase
        _users_db = _get_active_users()
        logger.info(
            f"👥 Sovereign Fleet Refreshed: {len(_users_db)} active combatants."
        )
    except Exception as e:
        logger.error(f"Failed to refresh Sovereign Fleet: {e}")
async def init_scheduler_db():
    await refresh_users_db()
    await update_dynamic_config()

# =============================================================================
# SIGNAL EXECUTION
# =============================================================================
async def execute_signal(signal_data: dict):
    """
    Execute a trade based on analysis signal from lifecycle-analysis.
    Signal format:
    {
        "symbol": "BTCUSDT",
        "trade_side": "BUY" | "SELL",
        "confidence": 0.75,
        "score": 1.2,
        "all_passed": true,
        "stop_loss": 95000.0,
        "take_profit": 98000.0,
        "price": 96500.0,
        "market_condition": "TRENDING_UP"
    }
    """
    if GLOBAL_PANIC_SWITCH:
        logger.warning("⛔ PANIC SWITCH ACTIVE - Execution halted")
        return
    symbol = signal_data.get("symbol")
    trade_side = signal_data.get("trade_side")
    confidence = signal_data.get("confidence", 0)
    _all_passed = signal_data.get("all_passed", False)
    current_price = Decimal(str(signal_data.get("price", 0)))
    sl_price = signal_data.get("stop_loss")
    tp_price = signal_data.get("take_profit")
    # Only execute if signal is BUY/SELL (removed all_passed check - confidence is enough)
    if trade_side not in ["BUY", "SELL"]:
        return
    # Minimum confidence check (this is the main gate)
    # If it's a "MARKET_INTELLIGENCE" signal, we skip the trade gate and just sync
    # The gate is now managed by the Sovereign Portfolio Architect.
    # We only bypass if it's explicitly an intelligence update.
    is_intelligence = trade_side == "INTELLIGENCE"
    if is_intelligence:
        logger.info(
            f"🧠 [INTEL] Received Market Intelligence for {symbol}. Syncing Portfolio Mind."
        )
        await sync_portfolio_bot_load(signal_data)
        return
    # 🟢 [Sovereign Price Sync] Refresh price from Redis to avoid stale signal prices
    try:
        redis = await get_redis_client()
        latest_price = await redis.hget("market_prices", symbol)
        if latest_price:
            current_price = Decimal(str(latest_price))
            logger.debug(
                f"🔄 Price synced: {symbol} @ {current_price} (Signal was {signal_data.get('price')})"
            )
    except Exception as e:
        logger.debug(f"Failed to refresh price from Redis: {e}")
    logger.info(
        f"🎯 Executing signal: {symbol} {trade_side} @ {current_price} (conf: {confidence:.0%})"
    )
    # Refresh users
    global _users_db
    _users_db = _get_active_users()
    if not _users_db:
        logger.warning(
            f"⚠️ No active users for {symbol} - Bot başlatılmadı! Dashboard'dan botu başlatın."
        )
        return
    logger.info(f"👥 Active users: {list(_users_db.keys())}")
    # Execute for each active user
    for user_email, user_data in _users_db.items():
        if not user_data.get("is_active") or not user_data.get("is_approved"):
            logger.warning(f"⏭️ [{user_email}] Skipped - not active or not approved")
            continue
        try:
            logger.info(f"🔄 [{user_email}] Starting trade execution for {symbol}")
            await execute_for_user(
                user_email=user_email,
                symbol=symbol,
                trade_side=trade_side,
                confidence=confidence,
                current_price=current_price,
                sl_price=sl_price,
                tp_price=tp_price,
                signal_data=signal_data,
            )
        except Exception as e:
            logger.error(f"❌ Execution failed for {user_email}: {e}", exc_info=True)
async def sync_portfolio_bot_load(signal_data: dict):
    """Update Portfolio Manager state for all active users based on intel."""
    from services.live_trading import LiveTradingService
    symbol_stats = {
        "atr_pct": float(signal_data.get("atr", 0.02)), # FIXME: Use Decimal() for Finance # TODO: Extract Magic Number to Constant
        "adx": float(signal_data.get("adx", 20)), # FIXME: Use Decimal() for Finance # TODO: Extract Magic Number to Constant
        "vol_ratio": float(signal_data.get("vol_ratio", 1.0)), # FIXME: Use Decimal() for Finance
    }
    active_users = _get_active_users()
    for user_email in active_users:
        try:
            live_service = LiveTradingService(user_email)
            if not await live_service.initialize():
                continue
            pm = get_portfolio_manager(
                live_service._binance_spot_service
                or live_service._binance_futures_service
            )
            await pm.sync_and_optimize(symbol_stats)
        except Exception as e:
            logger.error(f"Failed to sync portfolio for {user_email}: {e}")
async def execute_for_user( # TODO: Refactor (too complex/long)
# TODO: Refactor - Function too long (191 lines). Extract helper functions from execute_for_user()
# TODO: Refactor - Function too long (190 lines). Extract helper functions from execute_for_user()
# TODO: Refactor - Function too long (189 lines). Extract helper functions from execute_for_user()
# TODO: Refactor - Function too long (188 lines). Extract helper functions from execute_for_user()
# TODO: Refactor - Function too long (187 lines). Extract helper functions from execute_for_user()
    user_email: str,
    symbol: str,
    trade_side: str,
    confidence: float,
    current_price: Decimal,
    sl_price: float,
    tp_price: float,
    signal_data: dict,  # The full intel packet
):
    """
    ULTRA-AUTONOMOUS EXECUTION ENGINE.
    The Backend (Sovereign Mind) takes the wheel here. 100% Otonom.
    
    OPPORTUNITY REPLACEMENT:
    - Checks if new signal is better than existing pending orders
    - If confidence improvement > threshold, cancels old orders and proceeds
    """
    from services.opportunity_manager import check_opportunity_replacement
    
    live_service = LiveTradingService(user_email)
    if not await live_service.initialize():
        logger.warning(f"🚫 [{user_email}] Live service init failed")
        return
    
    # ==========================================================================
    # 🎯 OPPORTUNITY REPLACEMENT CHECK
    # If better opportunity detected, cancel pending orders and proceed
    # ==========================================================================
    if trade_side == "BUY":  # Only check for BUY signals (entry orders)
        try:
            opp_result = await check_opportunity_replacement(
                user_email=user_email,
                symbol=symbol,
                confidence=confidence,
                signal_data=signal_data,
                live_service=live_service,
            )
            if opp_result.get("replaced"):
                logger.info(
                    f"🔄 [{user_email}] {symbol}: {opp_result['reason']}"
                )
                # Add to analysis log
                add_analysis_log(
                    "INFO",
                    "Opportunity",
                    f"Replaced {opp_result['cancelled_count']} pending orders: "
                    f"Old {opp_result['old_confidence']:.0%} → New {confidence:.0%}",
                    symbol,
                    confidence,
                    "REPLACED",
                )
        except Exception as e:
            logger.warning(f"Opportunity check failed: {e}")
    
    # Get USDT balance
    real_balance = await live_service.get_balance("USDT")
    if real_balance <= 0.5: # TODO: Extract Magic Number to Constant
        logger.warning(f"⏭️ [{user_email}] Insufficient balance: ${real_balance}")
        return
    # PORTFOLIO ARCHITECT INTEGRATION - 100% OTONOM
    # Gather stats for the mind to optimize
    symbol_stats = {
        "atr_pct": float(signal_data.get("atr", 0.02)), # FIXME: Use Decimal() for Finance # TODO: Extract Magic Number to Constant
        "adx": float(signal_data.get("adx", 20)), # FIXME: Use Decimal() for Finance # TODO: Extract Magic Number to Constant
        "vol_ratio": float(signal_data.get("vol_ratio", 1.0)), # FIXME: Use Decimal() for Finance
    }
    pm = get_portfolio_manager(
        live_service._binance_spot_service or live_service._binance_futures_service
    )
    await pm.sync_and_optimize(symbol_stats)
    # DECISION: We no longer check gates here. We ask the PM for the final plan.
    plan = await pm.decide_execution_plan(signal_data)
    if not plan or plan.get("action") == "SKIP":
        reason = (
            plan.get("reason", "No plan returned")
            if plan
            else "Portfolio Manager returned None"
        )
        logger.info(f"🛡️ [{user_email}] Portfolio Architect: {reason}")
        return
    if plan["action"] == "CLOSE":
        logger.info(f"📉 [{user_email}] Otonom Kapatma Başlatıldı: {symbol}")
        await live_service.close_position(symbol)
        # Simple rationale broadcast
        logger.info(f"🤖 Bot Mesajı: {plan['rationale']}")
        return
    effective_market = plan["market_type"]
    leverage = plan["leverage"]
    position_value = plan["amount"]
    tp_price = plan["tp"]
    sl_price = plan["sl"]
    emotion = plan["rationale"]
    logger.info(f"🤖 Bot Mesajı: {emotion}")
    logger.info(
        f"💼 [{user_email}] Autonomous Deployment: {effective_market} (x{leverage}) -> {position_value} USDT"
    )
    # Calculate raw quantity
    raw_quantity = Decimal(str(position_value)) / current_price
    # LOT_SIZE FIX: Anti-Dust & Budget-Safe Precision Management
    try:
        temp_service = BinanceTradingService("", "")
        symbol_info = await temp_service.get_symbol_info(symbol)
        if symbol_info:
            price_prec, qty_prec, min_qty, _, step_size, _ = (
                temp_service._get_precision(symbol_info)
            )
            _fee_rate = Decimal("0.001")  # Standard 0.1%
            # 1. Apply a small safety buffer (0.5%) to the budget to account for slippage/fees
            # This ensures gross_quantity * current_price <= available_balance
            safe_budget = Decimal(str(position_value)) * Decimal("0.995")
            # 2. Start with the absolute maximum gross we can afford with the safe budget
            max_gross_afforded = (safe_budget / current_price).quantize(
                step_size, rounding=ROUND_DOWN
            )
            # 3. To stay DUST-FREE, we want the NET amount (after fees) to be a multiple of step_size
            # We target a Gross that fits our budget and minimizes dust
            gross_quantity = max_gross_afforded
            # Safety Check: Recalculate if it meets minimums
            if gross_quantity < Decimal(str(min_qty)):
                logger.warning(
                    f"⏭️ [{user_email}] Buffer-Safe Budget too small: {gross_quantity} < min {min_qty}"
                )
                # Try without buffer if it's really tight, but better safe than sorry
                return
            quantity = gross_quantity
            logger.info(
                f"📐 [{symbol}] Precision Calc: Safe Gross {format(quantity, 'f')} (Buffer: 0.5%)"
            )
        else:
            # Fallback if no symbol info
            quantity = raw_quantity.quantize(Decimal("0.00000001"), rounding=ROUND_DOWN)
    except Exception as e:
        logger.warning(f"Precision calc failed for {symbol}: {e}")
        quantity = raw_quantity.quantize(Decimal("0.00000001"), rounding=ROUND_DOWN)
    # Use 'f' format to avoid scientific notation (e.g. 2.02E+5) which Binance rejects
    qty_str = format(quantity, "f")
    logger.info(
        f"🚀 [{user_email}] {effective_market} {trade_side}: ${position_value:.2f} ({qty_str} {symbol.replace('USDT', '')})"
    )
    # 🟢 Use trade_manager for unified buy/sell with profit tracking
    if trade_side == "BUY":
        from services.trade_manager import execute_buy
        success, message = await execute_buy(
            live_service=live_service,
            user_email=user_email,
            symbol=symbol,
            quantity=quantity,
            current_price=current_price,
            reason=f"AUTO_BOT_{effective_market}",
        )
        if success:
            logger.info(f"✅ [{user_email}] BUY via trade_manager: {message}")
            add_analysis_log(
                "INFO",
                "Exec",
                f"{effective_market} BUY: {message}",
                symbol,
                confidence,
                "EXECUTED",
            )
        else:
            logger.error(f"❌ [{user_email}] BUY failed: {message}")
    else:
        # SELL orders go through place_order (exit strategy handles sells via trade_manager)
        trade_result = await live_service.place_order(
            symbol=symbol,
            side=trade_side,
            quantity=quantity,
            order_type="MARKET",
            leverage=leverage,
            stop_loss=sl_price,
            take_profit=tp_price,
            market_condition=f"AUTO_BOT_{effective_market}",
        )
        if trade_result.success:
            logger.info(f"✅ [{user_email}] Order: {trade_result.order_id}")
            add_analysis_log(
                "INFO",
                "Exec",
                f"{effective_market} Order: {trade_result.order_id}",
                symbol,
                confidence,
                "EXECUTED",
            )
        else:
            logger.error(f"❌ [{user_email}] Order failed: {trade_result.error}")
# =============================================================================
# SOVEREIGN HEARTBEAT (Continuous Backend Presence)
# =============================================================================
async def sovereign_heartbeat_loop():
    """
    Continuous background pulse.
    Ensures the user knows the 'Sovereign Mind' is always awake and managing.
    """
    while True:
        try:
            active_count = len(_get_active_users())
            # Safe access to PortfolioManager - only if already initialized
            tactic = "INITIALIZING"
            try:
                from services.portfolio_manager import _instance as pm_instance
                if pm_instance is not None:
                    tactic = pm_instance.current_tactic
            except Exception as e:  # nosec B110
                logger.debug(f"Handled exception: {e}")
            status_msg = f"Hükümran Zeka Aktif. Yönetilen Filo: {active_count} bot. Taktik: {tactic}. Durum: İzlemede ve Hazır."
            # Simple log to Redis/Dashboard
            add_analysis_log("INFO", "Sovereign", status_msg, "GLOBAL", 1.0, "THINKING")
            await asyncio.sleep(300)  # Heartbeat every 5 minutes # TODO: Extract Magic Number to Constant
        except Exception as e:
            logger.error(f"Heartbeat error: {e}")
            await asyncio.sleep(60)
async def signal_listener():
    """
    ULTRA-RESILIENT SIGNAL LISTENER.
    Listen to analysis signals from lifecycle-analysis service via Redis.
    Includes auto-restart on network/Redis failure.
    """
    # Start heartbeat in background
    asyncio.create_task(sovereign_heartbeat_loop())
    crash_count = 0
    while True:
        try:
            redis = await get_redis_client()
            pubsub = redis.pubsub()
            await pubsub.subscribe(REDIS_CHANNEL_ANALYSIS_SIGNALS)
            logger.info(
                "📡 [RECOVERY] Sovereign Signal Listener fully connected and guarding."
            )
            crash_count = 0  # Reset on success
            async for message in pubsub.listen():
                if message["type"] == "message":
                    try:
                        data = json.loads(message["data"])
                        asyncio.create_task(execute_signal(data))
                    except Exception as e:
                        logger.error(f"Failed to parse signal: {e}")
        except Exception as e:
            crash_count += 1
            logger.error(
                f"📡 [SIGNAL CRASH] Sovereign Mind glitch (Count: {crash_count}): {e}. Recovering in 5s..."
            )
            if crash_count >= 3: # TODO: Extract Magic Number to Constant
                try:
                    await email_service.send_critical_alert(
                        error_message=str(e), context="Signal Listener Crash (3+ fails)"
                    )
                    logger.warning(
                        "📩 Admin notified of repeated signal listener crashes."
                    )
                except Exception as e:  # nosec B110
                    logger.debug(f"Handled exception: {e}")
            await asyncio.sleep(5) # TODO: Extract Magic Number to Constant
        finally:
            # Shared pool - do NOT close
            pass
# =============================================================================
# SCHEDULER STARTUP
# =============================================================================
# Task trackers for monitoring
_listener_task: Optional[asyncio.Task] = None
_scanner_task: Optional[asyncio.Task] = None
_dust_task: Optional[asyncio.Task] = None
_report_task: Optional[asyncio.Task] = None
_watchdog_task: Optional[asyncio.Task] = None
_sync_task: Optional[asyncio.Task] = None
_state_broadcast_task: Optional[asyncio.Task] = None
_report_task: Optional[asyncio.Task] = None
_watchdog_task: Optional[asyncio.Task] = None
_sync_task: Optional[asyncio.Task] = None
async def fleet_sync_loop():
    """
    Periodically sync fleet from DB.
    Ensures persistent User Data Stream connection for new/updated users.
    """
    logger.info("🔄 Sovereign Fleet Sync Loop started (60s interval)")
    while True:
        try:
            # refresh_users_db > sync_fleet_from_db > Start Streams
            await refresh_users_db()
        except Exception as e:
            logger.error(f"Fleet sync loop error: {e}")
        await asyncio.sleep(60)
async def start_scheduler_service(redis_client=None):
    """
    SOVEREIGN STARTUP PROTOCOL.
    Starts all background autonomous tasks with self-healing capabilities.
    """
    global _listener_task, _scanner_task, _dust_task, _report_task, _watchdog_task, _sync_task, _state_broadcast_task
    if _listener_task is not None and not _listener_task.done():
        return
    # Load initial dynamic config
    await update_dynamic_config()
    # 0. Start Fleet Sync (Connectivity)
    _sync_task = asyncio.create_task(fleet_sync_loop())
    # 1. Start Signal Listener (Order Execution)
    _listener_task = asyncio.create_task(signal_listener())
    # 2. Start Wallet Scanner (Exit Strategies)
    _scanner_task = asyncio.create_task(wallet_scanner_loop())
    # 3. Start Dust Cleaner (Daily Maintenance)
    _dust_task = asyncio.create_task(dust_cleaner_loop())
    # 4. Start Daily Report (09:00 TRT)
    _report_task = asyncio.create_task(daily_report_loop())
    # 5. Start Sovereign Watchdog (Monitoring & Alerts)
    _watchdog_task = asyncio.create_task(watchdog_loop())
    # 6. Start State Broadcast Loop (WebSocket Real-time Updates)
    _state_broadcast_task = asyncio.create_task(state_broadcast_loop())
    logger.info("🏛️ Sovereign Scheduler Services initialized and armed.")

def is_scheduler_running() -> bool:
    """Check if the scheduler signal listener is running."""
    global _listener_task
    return _listener_task is not None and not _listener_task.done()

async def pause_scheduler() -> bool:
    """Pause all scheduler tasks."""
    global _listener_task, _scanner_task, _dust_task, _report_task, _watchdog_task, _sync_task, _state_broadcast_task
    logger.info("⏸️ Pausing Scheduler Services...")
    try:
        tasks = [
            _listener_task, _scanner_task, _dust_task, 
            _report_task, _watchdog_task, _sync_task, 
            _state_broadcast_task
        ]
        for task in tasks:
            if task and not task.done():
                task.cancel()
        
        # Wait for cancellation? Usually not needed strictly for fire-and-forget pause
        logger.info("✅ Scheduler Services Paused.")
        return True
    except Exception as e:
        logger.error(f"Failed to pause scheduler: {e}")
        return False

async def resume_scheduler() -> bool:
    """Resume scheduler services."""
    try:
        if is_scheduler_running():
            logger.info("Scheduler already running.")
            return True
        await start_scheduler_service()
        return True
    except Exception as e:
        logger.error(f"Failed to resume scheduler: {e}")
        return False
async def watchdog_loop():
    """
    Sovereign Watchdog: Monitors the health of autonomous services.
    Sends emergency emails if any critical unit stops unexpectedly.
    """
    logger.info("🛡️ Sovereign Watchdog active - Monitoring autonomous core.")
    while True:
        await asyncio.sleep(60)  # Check every minute
        anomalies = []
        if _listener_task and _listener_task.done():
            anomalies.append("Signal Listener (Order Execution) unit stopped.")
        if _scanner_task and _scanner_task.done():
            anomalies.append("Wallet Scanner (Exit Strategy) unit stopped.")
        if _dust_task and _dust_task.done():
            anomalies.append("Dust Cleaner (Maintenance) unit stopped.")
        if _report_task and _report_task.done():
            anomalies.append("Daily Report (Communication) unit stopped.")
        if _sync_task and _sync_task.done():
            anomalies.append("Fleet Sync (Connectivity) unit stopped.")
        if anomalies:
            error_msg = " | ".join(anomalies)
            logger.critical(f"🚨 [ANOMALY DETECTED] {error_msg}")
            # Send emergency alert to Sovereign Admin
            try:
                await email_service.send_critical_alert(
                    error_message=error_msg, context="Sovereign Scheduler Watchdog"
                )
            except Exception as e:
                logger.error(f"Failed to send watchdog alert: {e}")
            # Note: We don't automatically restart here to avoid infinite loops
            # if the error is persistent (e.g. database connectivity).
            # The Admin must investigate.
async def daily_report_loop():
    """
    Sovereign Daily Report: Sends a portfolio summary to the Admin at 09:00 TRT.
    """
    logger.info("📊 Sovereign Daily Report Service initialized (Target: 09:00)")
    while True:
        try:
            now = get_istanbul_now()
            # If it's 09:00:xx, send the report
            if now.hour == 9 and now.minute == 0: # TODO: Extract Magic Number to Constant
                logger.info("📊 Generating daily sovereign report for Admin...")
                # We target the hardcoded Sovereign Admin email
                admin_email = ADMIN_CONFIG["default_email"]
                live_service = LiveTradingService(admin_email)
                await live_service.initialize()
                # Fetch all non-zero balances
                balances = await live_service.get_all_balances()
                active_assets = {k: v for k, v in balances.items() if float(v) > 0} # FIXME: Use Decimal() for Finance
                if active_assets:
                    await email_service.send_portfolio_summary_email(
                        user_email=admin_email,
                        user_name="Sovereign Admin",
                        assets=active_assets,
                    )
                    logger.info("📊 Daily report sent to Admin.")
                else:
                    logger.info("📊 No active assets to report today.")
                # Sleep 61s to avoid multiple triggers in the same minute
                await asyncio.sleep(61) # TODO: Extract Magic Number to Constant
            else:
                # Check every 30 seconds
                await asyncio.sleep(30) # TODO: Extract Magic Number to Constant
        except Exception as e:
            logger.error(f"Daily report loop error: {e}")
            await asyncio.sleep(60)
def is_scheduler_running() -> bool:
    """
    Checks if the Sovereign Scheduler (Signal Listener) is currently running and healthy.
    """
    if _listener_task is None:
        logger.debug("is_scheduler_running: _listener_task is None")
        return False
    if _listener_task.done():
        logger.debug(
            f"is_scheduler_running: _listener_task is done. Exception: {_listener_task.exception() if not _listener_task.cancelled() else 'Cancelled'}"
        )
        return False
    return True
# Alias for backward compatibility
start_signal_listener = start_scheduler_service
# =============================================================================
# WALLET SCANNER - Smart exit strategy for held coins
# =============================================================================
# Exit strategy constants from central config
WALLET_SCAN_INTERVAL = SCHEDULER_CONFIG["WALLET_SCAN_INTERVAL_SECONDS"]
TRADING_FEE_PCT = Decimal(str(EXIT_STRATEGY_CONFIG["TRADING_FEE_PCT"]))
MIN_PROFIT_PCT = Decimal(str(EXIT_STRATEGY_CONFIG["MINPROFIT_PCT"]))

_TRAILING_DROP_PCT = Decimal(str(EXIT_STRATEGY_CONFIG["TRAILING_DROP_PCT"]))
_RSI_OVERBOUGHT = Decimal(str(EXIT_STRATEGY_CONFIG["RSI_OVERBOUGHT"]))
_VOLUME_SPIKE_MULT = Decimal(str(EXIT_STRATEGY_CONFIG["VOLUME_SPIKE_MULTIPLIER"]))
_MOMENTUM_REVERSAL_PCT = Decimal(str(EXIT_STRATEGY_CONFIG["MOMENTUM_REVERSAL_PCT"]))
_SUPPORT_BREAK_PCT = Decimal(str(EXIT_STRATEGY_CONFIG["SUPPORT_BREAK_PCT"]))
_TIME_EXIT_HOURS = EXIT_STRATEGY_CONFIG["TIME_EXIT_HOURS"]
# New strategy constants from central config
_BOLLINGER_UPPER_TOUCH = Decimal(str(EXIT_STRATEGY_CONFIG["BOLLINGER_UPPER_TOUCH"]))
_MACD_BEARISH_THRESHOLD = Decimal(str(EXIT_STRATEGY_CONFIG["MACD_BEARISH_THRESHOLD"]))
_WHALE_DUMP_RATIO = Decimal(str(EXIT_STRATEGY_CONFIG["WHALE_DUMP_RATIO"]))
_BTC_CORRELATION_LAG = Decimal(str(EXIT_STRATEGY_CONFIG["BTC_CORRELATION_LAG"]))
_PROFIT_LOCK_LEVELS = [Decimal(str(x)) for x in EXIT_STRATEGY_CONFIG["PROFIT_LOCK_LEVELS"]]
# Advanced strategy constants from central config
_FUNDING_RATE_EXTREME = Decimal(str(EXIT_STRATEGY_CONFIG["FUNDING_RATE_EXTREME"]))
_LIQUIDATION_CASCADE_THRESHOLD = EXIT_STRATEGY_CONFIG["LIQUIDATION_CASCADE_THRESHOLD"]
_RSI_DIVERGENCE_THRESHOLD = Decimal(str(EXIT_STRATEGY_CONFIG["RSI_DIVERGENCE_THRESHOLD"]))
_MA_DEATH_CROSS_THRESHOLD = 0  # MA50 below MA200 = death cross
async def wallet_scanner_loop():
    """
    Smart wallet scanner with 18 exit strategies:
    1. LIMIT order at cost + 1% profit (baseline)
    2. SELL signal from analysis (confidence based)
    3. Trailing stop (drops 3% from peak)
    4. RSI Overbought (RSI > 70)
    5. Volume Spike (unusual volume + negative price)
    6. Momentum Reversal (strong negative momentum)
    7. Support Break (near 24h low)
    8. Time-based Exit (held 48h+ and losing)
    9. Bollinger Squeeze (price at upper band)
    10. MACD Crossover (bearish crossover)
    11. Whale Dump (large sell orders detected)
    12. Correlation Break (BTC down, altcoin lagging)
    13. Profit Lock (take profit at 5%, 10%, 15%)
    14. Funding Rate Extreme (>0.1% = too many longs)
    15. Liquidation Cascade (large liquidations detected)
    16. RSI Divergence (price up but RSI down)
    17. Death Cross (MA50 < MA200)
    18. News Sentiment (negative sentiment detected)
    Decision: Best (profit + confidence) score wins and executes automatically.
    """
    logger.info("👛 Smart Wallet Scanner started (18 strategies)")
    while True:
        try:
            await scan_all_user_wallets()
        except Exception as e:
            logger.error(f"Wallet scan error: {e}")
        await asyncio.sleep(WALLET_SCAN_INTERVAL)
async def scan_all_user_wallets():
    """Scan wallets of all active bot users"""
    global _users_db
    _users_db = _get_active_users()
    if not _users_db:
        return
    for user_email, user_data in _users_db.items():
        if not user_data.get("is_active") or not user_data.get("is_approved"):
            continue
        try:
            await scan_user_wallet(user_email)
        except Exception as e:
            logger.error(f"Wallet scan failed for {user_email}: {e}")
# Track peak prices for trailing stop
_peak_prices: Dict[str, Dict[str, float]] = {}  # user -> {symbol: peak_price}
_entry_times: Dict[str, Dict[str, datetime]] = {}  # user -> {symbol: entry_time}
_entry_prices: Dict[str, Dict[str, float]] = (
    {}
)  # user -> {symbol: entry_price} for profit tracking
async def scan_user_wallet(user_email: str): # TODO: Refactor (too complex/long)
# TODO: Refactor - Function too long (247 lines). Extract helper functions from scan_user_wallet()
# TODO: Refactor - Function too long (246 lines). Extract helper functions from scan_user_wallet()
# TODO: Refactor - Function too long (245 lines). Extract helper functions from scan_user_wallet()
# TODO: Refactor - Function too long (244 lines). Extract helper functions from scan_user_wallet()
# TODO: Refactor - Function too long (243 lines). Extract helper functions from scan_user_wallet()
    """
    Scan wallet and decide best exit strategy for each coin.
    """
    live_service = LiveTradingService(user_email)
    if not await live_service.initialize():
        return
    # Get all balances
    balances = await live_service.get_all_balances()
    if not balances:
        return
    # Get current prices and signals from Redis
    redis = await get_redis_client()
    prices = await redis.hgetall("market_prices")
    # 🟢 [Source of Truth] Load saved entry prices for this user
    saved_entry_prices = await redis.hgetall(f"entry_prices:{user_email}")
    # Get additional market data for strategies (from WebSocket stream)
    # ... (market_tickers, market_rsi, etc.)
    market_tickers = await redis.hgetall("market_tickers")
    market_rsi = await redis.hgetall("market_rsi")
    market_volume = await redis.hgetall("market_volume")
    market_bollinger = await redis.hgetall("market_bollinger")
    market_macd = await redis.hgetall("market_macd")
    market_orderbook = await redis.hgetall("market_book")
    market_funding = await redis.hgetall("market_funding")
    market_liquidations = await redis.hgetall("market_liquidations")
    market_ma = await redis.hgetall("market_ma")
    market_sentiment = await redis.hgetall("market_sentiment")
    market_rsi_history = await redis.hgetall("market_rsi_history")
    btc_ticker = await redis.hget("market_tickers", "BTCUSDT")
    # ... (BTC change parsing)
    btc_change_24h = 0
    if btc_ticker:
        try:
            btc_parsed = (
                json.loads(btc_ticker) if isinstance(btc_ticker, str) else btc_ticker
            )
            btc_change_24h = Decimal(str(btc_parsed.get("changePercent", 0)))
        except Exception as e:  # nosec B110
            logger.debug(f"Handled exception: {e}")
    # Initialize trackers for user
    if user_email not in _peak_prices:
        _peak_prices[user_email] = {}
    if user_email not in _entry_times:
        _entry_times[user_email] = {}
    if user_email not in _entry_prices:
        _entry_prices[user_email] = {}
    held_coins = []
    for asset, balance_data in balances.items():
        if asset in ["USDT", "BUSD", "USDC", "USD", "FDUSD", "TUSD"]:
            continue
        free = Decimal(str(balance_data.get("free", 0)))
        if free <= 0:
            continue
        symbol = f"{asset}USDT"
        current_price = Decimal(str(prices.get(symbol, 0)))
        if current_price <= 0:
            continue
        value_usdt = free * current_price
        if value_usdt > 0:
            # Update peak price
            peak = _peak_prices[user_email].get(symbol, current_price)
            if current_price > peak:
                _peak_prices[user_email][symbol] = current_price
                peak = current_price
            # 🟢 [Persistence] Load entry price from Redis or fetch from Binance trades
            if symbol not in _entry_prices[user_email]:
                if symbol in saved_entry_prices:
                    _entry_prices[user_email][symbol] = Decimal(
                        str(saved_entry_prices[symbol])
                    )
                else:
                    # Try to get entry price from Binance trade history
                    try:
                        entry_from_trades = await live_service.get_avg_entry_price(
                            symbol
                        )
                        if entry_from_trades and entry_from_trades > 0:
                            _entry_prices[user_email][symbol] = entry_from_trades
                            # Save to Redis for future
                            await redis.hset(
                                f"entry_prices:{user_email}",
                                symbol,
                                str(entry_from_trades),
                            )
                            logger.info(
                                f"📊 [{user_email}] {symbol} entry price from trades: {entry_from_trades}"
                            )
                        else:
                            _entry_prices[user_email][symbol] = current_price
                    except Exception as e:
                        logger.debug(f"Could not get entry price for {symbol}: {e}")
                        _entry_prices[user_email][symbol] = current_price
            # Track entry time
            if symbol not in _entry_times[user_email]:
                _entry_times[user_email][symbol] = get_istanbul_now()
            # Get analysis signal
            signal_json = await redis.hget("analysis:latest", symbol)
            signal_data = None
            if signal_json:
                try:
                    signal_data = json.loads(signal_json)
                except Exception as e:  # nosec B110
                    logger.debug(f"Handled exception: {e}")
            # Get 24h stats from stream (market_tickers)
            stats_24h_json = market_tickers.get(symbol, "{}")
            try:
                stats_24h_raw = (
                    json.loads(stats_24h_json)
                    if isinstance(stats_24h_json, str)
                    else stats_24h_json
                )
                # Map stream format to expected format
                stats_24h = {
                    "lowPrice": stats_24h_raw.get("low", current_price),
                    "highPrice": stats_24h_raw.get("high", current_price),
                    "priceChangePercent": stats_24h_raw.get("changePercent", 0),
                    "volume": stats_24h_raw.get("volume", 0),
                    "quoteVolume": stats_24h_raw.get("quoteVolume", 0),
                }
            except Exception:
                stats_24h = {}
            # Get RSI
            rsi_value = Decimal(str(market_rsi.get(symbol, 50))) # TODO: Extract Magic Number to Constant
            # Get volume data
            volume_json = market_volume.get(symbol, "{}")
            try:
                volume_data = (
                    json.loads(volume_json)
                    if isinstance(volume_json, str)
                    else volume_json
                )
            except Exception:
                volume_data = {}
            # Get Bollinger bands
            bollinger_json = market_bollinger.get(symbol, "{}")
            try:
                bollinger_data = (
                    json.loads(bollinger_json)
                    if isinstance(bollinger_json, str)
                    else bollinger_json
                )
            except Exception:
                bollinger_data = {}
            # Get MACD
            macd_json = market_macd.get(symbol, "{}")
            try:
                macd_data = (
                    json.loads(macd_json) if isinstance(macd_json, str) else macd_json
                )
            except Exception:
                macd_data = {}
            # Get order book depth from stream (market_book)
            orderbook_json = market_orderbook.get(symbol, "{}")
            try:
                orderbook_raw = (
                    json.loads(orderbook_json)
                    if isinstance(orderbook_json, str)
                    else orderbook_json
                )
                # Map stream format (bidPrice, bidQty, askPrice, askQty) to expected format
                orderbook_data = {
                    "bidVolume": Decimal(str(orderbook_raw.get("bidQty", 1))),
                    "askVolume": Decimal(str(orderbook_raw.get("askQty", 1))),
                }
            except Exception:
                orderbook_data = {}
            # Get funding rate
            funding_json = market_funding.get(symbol, "{}")
            try:
                funding_data = (
                    json.loads(funding_json)
                    if isinstance(funding_json, str)
                    else funding_json
                )
            except Exception:
                funding_data = {}
            # Get liquidation data
            liquidation_json = market_liquidations.get(symbol, "{}")
            try:
                liquidation_data = (
                    json.loads(liquidation_json)
                    if isinstance(liquidation_json, str)
                    else liquidation_json
                )
            except Exception:
                liquidation_data = {}
            # Get moving averages
            ma_json = market_ma.get(symbol, "{}")
            try:
                ma_data = json.loads(ma_json) if isinstance(ma_json, str) else ma_json
            except Exception:
                ma_data = {}
            # Get sentiment
            sentiment_json = market_sentiment.get(symbol, "{}")
            try:
                sentiment_data = (
                    json.loads(sentiment_json)
                    if isinstance(sentiment_json, str)
                    else sentiment_json
                )
            except Exception:
                sentiment_data = {}
            # Get RSI history for divergence
            rsi_history_json = market_rsi_history.get(symbol, "[]")
            try:
                rsi_history = (
                    json.loads(rsi_history_json)
                    if isinstance(rsi_history_json, str)
                    else rsi_history_json
                )
            except Exception:
                rsi_history = []
            held_coins.append(
                {
                    "asset": asset,
                    "symbol": symbol,
                    "quantity": free,
                    "current_price": current_price,
                    "peak_price": peak,
                    "entry_price": _entry_prices[user_email][symbol],
                    "value": value_usdt,
                    "signal": signal_data,
                    "stats_24h": stats_24h,
                    "rsi": rsi_value,
                    "volume_data": volume_data,
                    "bollinger": bollinger_data,
                    "macd": macd_data,
                    "orderbook": orderbook_data,
                    "funding": funding_data,
                    "liquidations": liquidation_data,
                    "ma": ma_data,
                    "sentiment": sentiment_data,
                    "rsi_history": rsi_history,
                    "btc_change_24h": btc_change_24h,
                    "entry_time": _entry_times[user_email][symbol],
                }
            )
    # Pool does not need closing
    if not held_coins:
        return
    # Evaluate each coin
    for coin in held_coins:
        await evaluate_exit_strategy(user_email, live_service, coin)
async def evaluate_exit_strategy(user_email: str, live_service, coin: dict):
    """
    Exit strategy:
    1. Skip coins with value < $5 (dust - handled by hourly cleaner)
    2. If LIMIT SELL order already exists → skip (waiting in Açık Emirler)
    3. If no LIMIT order AND profit >= 2% → MARKET SELL immediately
    4. If no LIMIT order AND profit < 2% → Create LIMIT SELL at target price
    """
    from services.trade_manager import (
        get_position_profit,
        execute_sell,
        delete_entry_price,
        MIN_PROFIT_PCT,
        MIN_VALUE_USDT,
        TRADING_FEE_PCT,
    )
    symbol = coin["symbol"]
    current_price = Decimal(str(coin["current_price"]))
    quantity = Decimal(str(coin["quantity"]))
    value_usdt = Decimal(str(coin.get("value", 0)))
    asset = symbol.replace("USDT", "")
    # 🚫 Skip dust (value < $5) - handled by hourly small amount exchange
    if value_usdt < MIN_VALUE_USDT:
        return
    # 🔍 Check REAL balance first (prevent double sell)
    try:
        balances = await live_service.get_all_balances()
        real_balance = Decimal(str(balances.get(asset, {}).get("free", 0)))
        # If real balance is 0 or much less than expected, coin was already sold
        if real_balance <= 0 or real_balance < quantity * Decimal("0.5"):
            logger.debug(
                f"⏭️ [{user_email}] {symbol}: Bakiye yok veya çok düşük ({real_balance}) - zaten satılmış"
            )
            # Clean up entry price if exists
            await delete_entry_price(user_email, symbol)
            return
        # Use real balance instead of cached
        quantity = real_balance
        value_usdt = quantity * current_price
        if value_usdt < MIN_VALUE_USDT:
            return
    except Exception as e:
        logger.warning(f"Balance check failed for {symbol}: {e}")
    # 🔍 Check if LIMIT SELL order already exists
    open_orders = await live_service.get_open_orders(symbol)
    has_limit_sell = False
    if open_orders:
        for order in open_orders:
            if order.get("side") == "SELL" and order.get("type") == "LIMIT":
                has_limit_sell = True
                break
    # ✅ If LIMIT SELL exists, coin is waiting in Açık Emirler - skip
    if has_limit_sell:
        logger.debug(
            f"⏳ [{user_email}] {symbol}: LIMIT SELL bekliyor (Açık Emirler'de)"
        )
        return
    # Get profit calculation from trade_manager
    profit = await get_position_profit(user_email, symbol, current_price, quantity)
    # 🎯 If profit >= 2% AND no LIMIT order, MARKET SELL immediately
    if profit.is_profitable:
        logger.info(
            f"🚀 [{user_email}] {symbol}: %{profit.profit_pct:.1f} kâr >= %{MIN_PROFIT_PCT} hedef - ANINDA SATIŞ!"
        )
        success, message, _ = await execute_sell(
            live_service=live_service,
            user_email=user_email,
            symbol=symbol,
            quantity=quantity,
            current_price=current_price,
            force=False,
            reason="PROFIT_TARGET_HIT",
        )
        if success:
            add_analysis_log(
                "INFO",
                "PROFIT_TARGET",
                message,
                symbol,
                float(profit.profit_pct) / 100, # FIXME: Use Decimal() for Finance
                "EXECUTED",
            )
        return
    # 📝 No LIMIT order exists and profit < 2% → Create LIMIT SELL at target price
    target_price = profit.entry_price * (
        Decimal("1") + (MIN_PROFIT_PCT + TRADING_FEE_PCT * 2) / 100 # TODO: Extract Magic Number to Constant
    )
    limit_strategy = {
        "name": "LIMIT",
        "action": "LIMIT_ORDER",
        "price": float(target_price), # FIXME: Use Decimal() for Finance
        "profit_pct": float(MIN_PROFIT_PCT), # FIXME: Use Decimal() for Finance
        "confidence": 50, # TODO: Extract Magic Number to Constant
        "score": 55, # TODO: Extract Magic Number to Constant
        "reason": f"Alış: ${profit.entry_price:.4f} -> Hedef: ${target_price:.4f}",
    }
    logger.info(
        f"📝 [{user_email}] {symbol}: LIMIT emir yok, oluşturuluyor @ {target_price}"
    )
    await ensure_limit_order(user_email, live_service, coin, limit_strategy)
async def ensure_limit_order(user_email: str, live_service, coin: dict, strategy: dict):
    """Ensure a LIMIT sell order exists for the coin"""
    symbol = coin["symbol"]
    quantity = Decimal(str(coin["quantity"]))
    target_price = strategy["price"]
    # Check if order already exists
    open_orders = await live_service.get_open_orders(symbol)
    if open_orders:
        for order in open_orders:
            if order.get("side") == "SELL":
                return  # Already has SELL order
    # LOT_SIZE FIX: Round quantity to Binance stepSize using proper method
    try:
        temp_service = BinanceTradingService("", "")
        symbol_info = await temp_service.get_symbol_info(symbol)
        if symbol_info:
            price_prec, qty_prec, min_qty, min_notional, step_size, tick_size = (
                temp_service._get_precision(symbol_info)
            )
            # Use proper rounding method (same as BinanceTradingService._round_quantity)
            if step_size and step_size > 0:
                rounded_qty = (quantity / step_size).quantize(
                    Decimal("1"), rounding=ROUND_DOWN
                ) * step_size
            else:
                rounded_qty = quantity.quantize(
                    Decimal(10) ** -qty_prec, rounding=ROUND_DOWN
                )
            # Check minimum quantity
            if rounded_qty < min_qty:
                logger.warning(
                    f"⏭️ [{user_email}] {symbol} miktar çok düşük: {rounded_qty} < min {min_qty}"
                )
                return
            # Check minimum notional (price * qty >= minNotional)
            notional = rounded_qty * Decimal(str(target_price))
            if notional < min_notional:
                logger.warning(
                    f"⏭️ [{user_email}] {symbol} notional çok düşük: ${notional:.2f} < min ${min_notional}"
                )
                return
            quantity = rounded_qty
            # Round price to tick_size
            if tick_size and tick_size > 0:
                target_price = float( # FIXME: Use Decimal() for Finance
                    (Decimal(str(target_price)) / tick_size).quantize(
                        Decimal("1"), rounding=ROUND_DOWN
                    )
                    * tick_size
                )
    except Exception as e:
        logger.warning(f"LOT_SIZE check failed for {symbol}: {e}")
        return  # Don't place order if we can't validate
    logger.info(
        f"📝 [{user_email}] LIMIT SELL: {symbol} @ {target_price} (qty: {quantity})"
    )
    try:
        result = await live_service.place_order(
            symbol=symbol,
            side="SELL",
            quantity=float(quantity), # FIXME: Use Decimal() for Finance
            order_type="LIMIT",
            price=target_price,
            leverage=1,
            market_condition="AUTO_LIMIT",
        )
        if result.success:
            logger.info(f"✅ [{user_email}] LIMIT order created: {symbol}")
    except Exception as e:
        logger.error(f"LIMIT order failed: {e}")
async def execute_market_sell(
    user_email: str, live_service, coin: dict, strategy: dict
):
    """Execute immediate market sell"""
    symbol = coin["symbol"]
    quantity = Decimal(str(coin["quantity"]))
    current_price = Decimal(str(coin.get("current_price", 0)))
    # LOT_SIZE FIX: Round quantity to Binance stepSize using proper method
    try:
        temp_service = BinanceTradingService("", "")
        symbol_info = await temp_service.get_symbol_info(symbol)
        if symbol_info:
            price_prec, qty_prec, min_qty, min_notional, step_size, tick_size = (
                temp_service._get_precision(symbol_info)
            )
            # Use proper rounding method
            if step_size and step_size > 0:
                rounded_qty = (quantity / step_size).quantize(
                    Decimal("1"), rounding=ROUND_DOWN
                ) * step_size
            else:
                rounded_qty = quantity.quantize(
                    Decimal(10) ** -qty_prec, rounding=ROUND_DOWN
                )
            # Check minimum quantity
            if rounded_qty < min_qty:
                logger.warning(
                    f"⏭️ [{user_email}] {symbol} miktar çok düşük: {rounded_qty} < min {min_qty}"
                )
                return
            # Check minimum notional
            if current_price > 0:
                notional = rounded_qty * current_price
                if notional < min_notional:
                    logger.warning(
                        f"⏭️ [{user_email}] {symbol} notional çok düşük: ${notional:.2f} < min ${min_notional}"
                    )
                    return
            quantity = rounded_qty
    except Exception as e:
        logger.warning(f"LOT_SIZE check failed for {symbol}: {e}")
        return  # Don't place order if we can't validate
    logger.info(
        f"📉 [{user_email}] MARKET SELL: {symbol} ({strategy['name']}) qty: {quantity}"
    )
    try:
        # Cancel any existing LIMIT orders first
        await live_service.cancel_all_orders(symbol)
        result = await live_service.place_order(
            symbol=symbol,
            side="SELL",
            quantity=float(quantity), # FIXME: Use Decimal() for Finance
            order_type="MARKET",
            leverage=1,
            market_condition=f"AUTO_{strategy['name']}",
        )
        if result.success:
            logger.info(f"✅ [{user_email}] MARKET SELL executed: {symbol}")
            add_analysis_log(
                "INFO",
                strategy["name"],
                f"Sold {coin['asset']} - {strategy.get('reason', '')}",
                symbol,
                strategy["confidence"] / 100,
                "EXECUTED",
            )
            # Clear tracking data
            if user_email in _peak_prices and symbol in _peak_prices[user_email]:
                del _peak_prices[user_email][symbol]
            if user_email in _entry_times and symbol in _entry_times[user_email]:
                del _entry_times[user_email][symbol]
            if user_email in _entry_prices and symbol in _entry_prices[user_email]:
                del _entry_prices[user_email][symbol]
        else:
            logger.error(f"❌ MARKET SELL failed: {result.error}")
    except Exception as e:
        logger.error(f"MARKET SELL error: {e}")
async def start_scheduler_service(redis_client=None):
    """Alias for start_signal_listener used by main.py"""
    await start_signal_listener()
async def stop_signal_listener():
    """Stop the signal listener"""
    global _listener_task
    if _listener_task:
        _listener_task.cancel()
        _listener_task = None
        logger.info("🛑 Signal listener stopped")
# =============================================================================
# STATE BROADCAST LOOP - WebSocket Real-time Updates
# =============================================================================
STATE_BROADCAST_INTERVAL = SCHEDULER_CONFIG["STATE_BROADCAST_INTERVAL_SECONDS"]
async def state_broadcast_loop():
    """
    Periyodik olarak tüm aktif kullanıcılara STATE_SNAPSHOT broadcast eder.
    Frontend REST polling yerine bu WebSocket stream'i kullanacak.
    """
    logger.info("📡 State Broadcast Loop started (10s interval)")
    await asyncio.sleep(5)  # İlk başlatmada bekle # TODO: Extract Magic Number to Constant
    while True:
        try:
            await refresh_users_db()
            if _users_db:
                for user_email, user_data in _users_db.items():
                    if not user_data.get("is_active") or not user_data.get(
                        "is_approved"
                    ):
                        continue
                    try:
                        live_service = LiveTradingService(user_email)
                        if not await live_service.initialize():
                            continue
                        # Gather state
                        balance = await live_service.get_balance("USDT")
                        positions = await live_service.get_positions()
                        orders = await live_service.get_open_orders()
                        # Convert to serializable
                        pos_list = [
                            p.to_dict() if hasattr(p, "to_dict") else p
                            for p in positions
                        ]
                        # Broadcast STATE_SNAPSHOT
                        broadcast_update(
                            "STATE_SNAPSHOT",
                            {
                                "balance": float(balance), # FIXME: Use Decimal() for Finance
                                "equity": float(balance), # FIXME: Use Decimal() for Finance
                                "positions": pos_list,
                                "orders": orders,
                                "bot_running": is_bot_running_for_user(user_email),
                                "user_id": user_email,
                            },
                        )
                    except Exception as e:
                        logger.debug(f"State broadcast failed for {user_email}: {e}")
            await asyncio.sleep(STATE_BROADCAST_INTERVAL)
        except Exception as e:
            logger.error(f"State broadcast loop error: {e}")
            await asyncio.sleep(10)
_LAST_ANALYSIS_STATS = {
    "total_symbols": 0,
    "scanned_symbols": 0,
    "active_symbols": 0,
    "last_update": None,
}
_SYSTEM_LATENCY_MS = 0
# =============================================================================
# ANALYSIS LOGS (from Redis - populated by lifecycle-analysis service)
# =============================================================================
async def get_analysis_logs(user_email: str = None, limit: int = 100) -> List[Dict]:
    """
    Fetch analysis logs from Redis.
    Logs are published by lifecycle-analysis service to analysis:logs channel
    and stored in analysis:logs:history list.
    """
    try:
        redis = await get_redis_client()
        # Get logs from Redis list (most recent first)
        logs_json = await redis.lrange("analysis:logs:history", 0, limit - 1)
        logs = []
        for log_json in logs_json:
            try:
                log = json.loads(log_json)
                logs.append(
                    {
                        "timestamp": log.get("timestamp", ""),
                        "level": log.get("level", "INFO"),
                        "symbol": log.get("symbol", ""),
                        "score": log.get("score", 0),
                        "signal": log.get("signal", ""),
                        "message": log.get("message", ""),
                        "log_type": "ANALYSIS",
                    }
                )
            except Exception:
                continue
        # No need to close central pool connection manually
        return logs
    except Exception as e:
        logger.error(f"Failed to fetch analysis logs: {e}")
        return []
async def get_analysis_stats() -> Dict:
    """Fetch analysis cycle stats from Redis"""
    try:
        redis = await get_redis_client()
        stats_json = await redis.get("analysis:stats")
        # Pool handles closing
        if stats_json:
            return json.loads(stats_json)
        return {}
    except Exception as e:
        logger.error(f"Failed to fetch analysis stats: {e}")
        return {}
async def dust_cleaner_loop():
    """
    Automated HOURLY Small Balance Cleaner:
    - $5 altındaki küçük coinleri direkt USDT'ye satar
    - Her saat başı (xx:00) çalışır
    """
    logger.info(
        "🧹 Automated Dust Cleaner initialized (HOURLY cycle - $5 altı coinler)"
    )
    # Wait a bit before first run to let other services settle
    await asyncio.sleep(120) # TODO: Extract Magic Number to Constant
    while True:
        try:
            now = get_istanbul_now()
            # Her saat başında çalış (xx:00)
            if now.minute == 0:
                logger.info(
                    "🧹 Starting hourly small balance sweep for all active users..."
                )
                await refresh_users_db()
                if _users_db:
                    for user_email, user_data in _users_db.items():
                        if not user_data.get("is_active") or not user_data.get(
                            "is_approved"
                        ):
                            continue
                        try:
                            from services.live_trading import LiveTradingService
                            live_service = LiveTradingService(user_email)
                            if not await live_service.initialize():
                                continue
                            # $5'dan küçük tüm coinleri direkt USDT'ye sat
                            result = await live_service.sweep_small_balances_to_usdt(
                                max_value_usdt=5.0 # TODO: Extract Magic Number to Constant
                            )
                            if result.get("success"):
                                sold = result.get("sold_direct", [])
                                skipped = result.get("skipped", [])
                                if sold:
                                    logger.info(
                                        f"✨ [{user_email}] Small Balance Sweep: {len(sold)} coin USDT'ye satıldı"
                                    )
                                if skipped:
                                    logger.debug(
                                        f"ℹ️ [{user_email}] Atlandı (min notional altı): {len(skipped)} coin"
                                    )
                            elif "error" in result:
                                logger.warning(
                                    f"⚠️ Sweep error for {user_email}: {result['error']}"
                                )
                        except Exception as e:
                            logger.error(f"❌ Sweep failed for {user_email}: {e}")
                logger.info("🧹 Hourly small balance sweep completed.")
                # Aynı dakikada tekrar çalışmasın
                await asyncio.sleep(61) # TODO: Extract Magic Number to Constant
            else:
                # Her 30 saniyede kontrol et
                await asyncio.sleep(30) # TODO: Extract Magic Number to Constant
        except Exception as e:
            logger.error(f"Dust cleaner loop error: {e}")
            await asyncio.sleep(60)