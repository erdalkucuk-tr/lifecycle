from dataclasses import dataclass # TODO: Clean up frustration markers
from decimal import Decimal
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                         TRADE MANAGER SERVICE                                ║
║              Unified Buy/Sell Logic with Profit/Loss Tracking                ║
╠══════════════════════════════════════════════════════════════════════════════╣
║  Merkezi konfigürasyon ile entegre edilmiştir.                               ║
║  Single source of truth for:                                                 ║
║  - Entry price tracking                                                      ║
║  - Profit/Loss calculation                                                   ║
║  - Buy execution                                                             ║
║  - Sell execution (with profit protection)                                   ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
import logging
import sys
import os
import time
from typing import Optional, Dict, Tuple
from decimal import Decimal, ROUND_DOWN
from internal.redis_utils import get_redis_client
from services.binance_trading import BinanceTradingService
from services.opportunity_manager import get_opportunity_manager
# =============================================================================
# CENTRAL CONFIGURATION INTEGRATION
# =============================================================================
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from internal.config import (
    get_redis_url,
    SL_TP_CONFIG,
    TRADING_THRESHOLDS,
)
_REDIS_URL = get_redis_url()
MIN_PROFIT_PCT = Decimal(str(SL_TP_CONFIG["MIN_PROFIT_FOR_CLOSE_PCT"]))
MIN_VALUE_USDT = Decimal(str(TRADING_THRESHOLDS["MIN_TRADE_AMOUNT_USDT"]))
_TRADING_FEE_PCT = Decimal(str(TRADING_THRESHOLDS["TRADING_FEE_PCT"]))
_CENTRAL_CONFIG_LOADED = True
logger = logging.getLogger("trade_manager")
@dataclass
class TradeEntry:
    """Represents a trade entry with all tracking data."""
    symbol: str
    entry_price: Decimal
    quantity: Decimal
    entry_time: str
    user_email: str
@dataclass
class ProfitResult:
    """Result of profit calculation."""
    entry_price: Decimal
    current_price: Decimal
    quantity: Decimal
    profit_pct: Decimal
    profit_usdt: Decimal
    is_profitable: bool  # True if profit >= MIN_PROFIT_PCT
# =============================================================================
# ENTRY PRICE MANAGEMENT
# =============================================================================
async def save_entry_price(user_email: str, symbol: str, price: Decimal) -> bool:
    """Save entry price to Redis after successful BUY."""
    try:
        redis = await get_redis_client()
        await redis.hset(f"entry_prices:{user_email}", symbol, str(price))
        logger.info(f"💾 [{user_email}] Entry price saved: {symbol} @ {price}")
        return True
    except Exception as e:
        logger.error(f"❌ Failed to save entry price: {e}")
        return False
async def get_entry_price(user_email: str, symbol: str) -> Optional[Decimal]:
    """Get entry price from Redis."""
    try:
        redis = await get_redis_client()
        price_str = await redis.hget(f"entry_prices:{user_email}", symbol)
        if price_str:
            return Decimal(price_str)
        return None
    except Exception as e:
        logger.error(f"❌ Failed to get entry price: {e}")
        return None
async def delete_entry_price(user_email: str, symbol: str) -> bool:
    """Delete entry price from Redis after successful SELL."""
    try:
        redis = await get_redis_client()
        await redis.hdel(f"entry_prices:{user_email}", symbol)
        logger.info(f"🗑️ [{user_email}] Entry price deleted: {symbol}")  # nosec B608
        return True
    except Exception as e:
        logger.error(f"❌ Failed to delete entry price: {e}")  # nosec B608
        return False
async def get_all_entry_prices(user_email: str) -> Dict[str, Decimal]:
    """Get all entry prices for a user."""
    try:
        redis = await get_redis_client()
        prices = await redis.hgetall(f"entry_prices:{user_email}")
        return {k: Decimal(v) for k, v in prices.items()}
    except Exception as e:
        logger.error(f"❌ Failed to get all entry prices: {e}")
        return {}
# =============================================================================
# PROFIT/LOSS CALCULATION
# =============================================================================
def calculate_profit(
    entry_price: Decimal, current_price: Decimal, quantity: Decimal
) -> ProfitResult:
    """
    Calculate profit/loss for a position.
    Returns ProfitResult with:
    - profit_pct: Percentage profit (can be negative)
    - profit_usdt: Absolute profit in USDT
    - is_profitable: True if profit >= MIN_PROFIT_PCT
    """
    if entry_price <= 0:
        return ProfitResult(
            entry_price=entry_price,
            current_price=current_price,
            quantity=quantity,
            profit_pct=Decimal("0"),
            profit_usdt=Decimal("0"),
            is_profitable=False,
        )
    profit_pct = ((current_price - entry_price) / entry_price) * 100
    profit_usdt = (current_price - entry_price) * quantity
    is_profitable = profit_pct >= MIN_PROFIT_PCT
    return ProfitResult(
        entry_price=entry_price,
        current_price=current_price,
        quantity=quantity,
        profit_pct=profit_pct,
        profit_usdt=profit_usdt,
        is_profitable=is_profitable,
    )
async def get_position_profit(
    user_email: str, symbol: str, current_price: Decimal, quantity: Decimal
) -> ProfitResult:
    """Get profit for a position, fetching entry price from Redis."""
    entry_price = await get_entry_price(user_email, symbol)
    if entry_price is None:
        # No entry price found - use current price (0% profit)
        logger.warning(
            f"⚠️ [{user_email}] No entry price for {symbol}, using current price"
        )
        entry_price = current_price
    return calculate_profit(entry_price, current_price, quantity)
# =============================================================================
# LOT SIZE VALIDATION
# =============================================================================
async def validate_quantity(
    symbol: str, quantity: Decimal
) -> Tuple[Decimal, bool, str]:
    """
    Validate and round quantity according to Binance LOT_SIZE.
    Returns: (rounded_quantity, is_valid, error_message)
    """
    try:
        temp_service = BinanceTradingService("", "")
        symbol_info = await temp_service.get_symbol_info(symbol)
        if not symbol_info:
            return (
                quantity.quantize(Decimal("0.00000001"), rounding=ROUND_DOWN),
                True,
                "",
            )
        _, qty_prec, min_qty, min_notional, step_size, _ = temp_service._get_precision(
            symbol_info
        )
        # Round to step_size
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
            return (
                Decimal("0"),
                False,
                f"Miktar çok düşük: {rounded_qty} < min {min_qty}",
            )
        return rounded_qty, True, ""
    except Exception as e:
        logger.error(f"❌ LOT_SIZE validation error: {e}")
        return quantity.quantize(Decimal("0.00000001"), rounding=ROUND_DOWN), True, ""
# =============================================================================
# BUY COOLDOWN MANAGEMENT
# =============================================================================
BUY_COOLDOWN_SECONDS = 3600  # 1 hour cooldown between buys for same symbol
async def get_last_buy_time(user_email: str, symbol: str) -> Optional[float]:
    """Get last buy time for a symbol from Redis."""
    try:
        redis = await get_redis_client()
        time_str = await redis.get(f"last_buy_time:{user_email}:{symbol}")
        if time_str:
            return float(time_str) # FIXME: Use Decimal() for Finance
        return None
    except Exception as e:
        logger.error(f"❌ Failed to get last buy time: {e}")
        return None
async def save_last_buy_time(user_email: str, symbol: str) -> bool:
    """Save last buy time to Redis after successful BUY."""
    try:
        redis = await get_redis_client()
        current_time = time.time()
        # Store with expiration (1 hour + 1 minute buffer)
        await redis.setex(
            f"last_buy_time:{user_email}:{symbol}",
            BUY_COOLDOWN_SECONDS + 60,
            str(current_time)
        )
        logger.info(f"💾 [{user_email}] Last buy time saved: {symbol} @ {current_time}")
        return True
    except Exception as e:
        logger.error(f"❌ Failed to save last buy time: {e}")
        return False
async def check_buy_cooldown(user_email: str, symbol: str) -> Tuple[bool, Optional[str]]:
    """
    Check if buy cooldown is active for a symbol.
    
    Returns:
        (is_allowed, error_message)
        is_allowed: True if buy is allowed, False if cooldown is active
        error_message: None if allowed, cooldown message if not allowed
    """
    try:
        last_buy_time = await get_last_buy_time(user_email, symbol)
        
        if last_buy_time is None:
            # No previous buy, allowed
            return True, None
        
        current_time = time.time()
        time_since_last_buy = current_time - last_buy_time
        
        if time_since_last_buy < BUY_COOLDOWN_SECONDS:
            remaining_seconds = int(BUY_COOLDOWN_SECONDS - time_since_last_buy)
            remaining_minutes = remaining_seconds // 60
            remaining_secs = remaining_seconds % 60
            
            error_msg = (
                f"⏳ Cooldown aktif: {symbol} için son alım {remaining_minutes} dakika "
                f"{remaining_secs} saniye önce yapıldı. "
                f"Tekrar alım için {remaining_minutes + 1} dakika bekleyin."
            )
            return False, error_msg
        
        # Cooldown expired, allowed
        return True, None
    except Exception as e:
        logger.error(f"❌ Cooldown check failed: {e}")
        # On error, allow the trade (fail open)
        return True, None
# =============================================================================
# BUY EXECUTION
# =============================================================================
async def execute_buy(
    live_service,
    user_email: str,
    symbol: str,
    quantity: Decimal,
    current_price: Decimal,
    reason: str = "SIGNAL",
    use_take_profit: bool = True,
    take_profit_percent: Decimal = Decimal("5"),
) -> Tuple[bool, str]:
    """
    Execute a BUY order with automatic LIMIT SELL at +5% profit.
    SOVEREIGN RULE: Minimum %5 kar garantisi
    Flow: MARKET BUY → Cüzdanda coin görülür → LIMIT SELL @+5% → Açık emirlerde bekler
    
    COOLDOWN RULE: Aynı sembolden en erken 1 saat sonra tekrar alım yapılabilir
    Args:
        use_take_profit: If True, use BUY_WITH_TP strategy (default: True)
        take_profit_percent: Target profit % (default: 5%, minimum: 5%)
    Returns: (success, message)
    """
    # 🛡️ Check buy cooldown for this symbol (1 hour rule)
    is_allowed, cooldown_error = await check_buy_cooldown(user_email, symbol)
    if not is_allowed:
        return False, cooldown_error
    # Ensure minimum 5% take profit
    if take_profit_percent < MIN_PROFIT_PCT:
        take_profit_percent = MIN_PROFIT_PCT
    # Validate quantity
    rounded_qty, is_valid, error = await validate_quantity(symbol, quantity)
    if not is_valid:
        return False, error
    # Check minimum value
    value_usdt = rounded_qty * current_price
    if value_usdt < MIN_VALUE_USDT:
        return False, f"Değer çok düşük: ${value_usdt:.2f} < ${MIN_VALUE_USDT}"
    # 🛡️ Check USDT balance BEFORE buying
    try:
        usdt_balance = await live_service.get_balance("USDT")
        if usdt_balance < value_usdt:
            return False, f"Yetersiz bakiye: ${usdt_balance:.2f} < ${value_usdt:.2f}"
    except Exception as e:
        logger.warning(f"Balance check failed: {e}")
    logger.info(
        f"🟢 [{user_email}] BUY_WITH_TP {symbol}: {rounded_qty} @ {current_price} (${value_usdt:.2f}) TP={take_profit_percent}% - {reason}"
    )
    # Execute BUY with automatic Take Profit
    if use_take_profit:
        result = await live_service.place_order(
            symbol=symbol,
            side="BUY",
            quantity=float(rounded_qty), # FIXME: Use Decimal() for Finance
            order_type="MARKET",
            use_executor=True,
            use_take_profit=True,
            take_profit_percent=take_profit_percent,
        )
    else:
        # Legacy: Manual BUY without auto TP
        result = await live_service.place_order(
            symbol=symbol, side="BUY", quantity=float(rounded_qty), order_type="MARKET" # FIXME: Use Decimal() for Finance
        )
    if result.success:
        # Save entry price AFTER successful buy
        await save_entry_price(user_email, symbol, current_price)
        
        # Save last buy time to enforce cooldown
        await save_last_buy_time(user_email, symbol)
        
        # Clear pending order confidence (order filled, no longer pending)
        try:
            opp_manager = get_opportunity_manager(user_email)
            await opp_manager.clear_confidence(symbol)
        except Exception as e:
            logger.debug(f"Failed to clear opportunity confidence: {e}")
        if use_take_profit:
            target_price = current_price * (Decimal("1") + take_profit_percent / 100)
            logger.info(
                f"✅ [{user_email}] BUY_WITH_TP SUCCESS: {symbol} @ {current_price} → TP @ {target_price:.8f} (+{take_profit_percent}%)"
            )
            return (
                True,
                f"Alım + %{take_profit_percent} TP: {symbol} @ {current_price} → Hedef: {target_price:.8f}",
            )
        else:
            logger.info(f"✅ [{user_email}] BUY SUCCESS: {symbol} @ {current_price}")
            return True, f"Alım başarılı: {symbol} @ {current_price}"
    else:
        logger.error(f"❌ [{user_email}] BUY FAILED: {result.error}")
        return False, result.error or "Alım başarısız"
# =============================================================================
# SELL EXECUTION
# =============================================================================
async def execute_sell(
    live_service,
    user_email: str,
    symbol: str,
    quantity: Decimal,
    current_price: Decimal,
    force: bool = False,
    reason: str = "MANUAL",
) -> Tuple[bool, str, Optional[ProfitResult]]:
    """
    Execute a SELL order with profit protection.
    Args:
        force: If True, sell regardless of profit (for manual sells)
    Returns: (success, message, profit_result)
    """
    # Get profit calculation
    profit = await get_position_profit(user_email, symbol, current_price, quantity)
    # Profit protection (unless forced)
    if not force and not profit.is_profitable:
        msg = f"🛡️ KORUMA: %{profit.profit_pct:.2f} kâr < %{MIN_PROFIT_PCT} minimum"
        logger.info(f"[{user_email}] {symbol}: {msg}")
        return False, msg, profit
    # Validate quantity
    rounded_qty, is_valid, error = await validate_quantity(symbol, quantity)
    if not is_valid:
        return False, error, profit
    # Check minimum value
    value_usdt = rounded_qty * current_price
    if value_usdt < MIN_VALUE_USDT:
        return False, f"Değer çok düşük: ${value_usdt:.2f} < ${MIN_VALUE_USDT}", profit
    profit_str = (
        f"+%{profit.profit_pct:.2f}"
        if profit.profit_pct >= 0
        else f"%{profit.profit_pct:.2f}"
    )
    logger.info(
        f"🔴 [{user_email}] SELL {symbol}: {rounded_qty} @ {current_price} ({profit_str}) - {reason}"
    )
    # Execute order
    result = await live_service.place_order(
        symbol=symbol, side="SELL", quantity=float(rounded_qty), order_type="MARKET" # FIXME: Use Decimal() for Finance
    )
    if result.success:
        # Delete entry price AFTER successful sell
        await delete_entry_price(user_email, symbol)
        profit_msg = (
            f"${profit.profit_usdt:.2f}"
            if profit.profit_usdt >= 0
            else f"-${abs(profit.profit_usdt):.2f}"
        )
        logger.info(
            f"✅ [{user_email}] SELL SUCCESS: {symbol} @ {current_price} | Kar: {profit_str} ({profit_msg})"
        )
        return True, f"Satış başarılı: {symbol} | Kar: {profit_str}", profit
    else:
        logger.error(f"❌ [{user_email}] SELL FAILED: {result.error}")
        return False, result.error or "Satış başarısız", profit
# =============================================================================
# CLOSE POSITION (Wrapper for SELL)
# =============================================================================
async def close_position(
    live_service, user_email: str, symbol: str, force: bool = False
) -> Tuple[bool, str, Optional[ProfitResult]]:
    """
    Close a position by selling all holdings.
    Args:
        force: If True, sell regardless of profit
    Returns: (success, message, profit_result)
    """
    try:
        # Get current balance
        asset = symbol.replace("USDT", "")
        balances = await live_service._binance_spot_service.get_all_balances()
        balance_info = balances.get(asset, {})
        quantity = Decimal(str(balance_info.get("free", 0)))
        if quantity <= 0:
            return False, f"{asset} bakiyesi yok", None
        # Get current price from Redis
        redis = await get_redis_client()
        price_str = await redis.hget("market_prices", symbol)
        current_price = Decimal(price_str) if price_str else Decimal("0")
        if current_price <= 0:
            # Fallback to API
            ticker = await live_service._binance_spot_service.get_ticker_price(symbol)
            current_price = Decimal(str(ticker)) if ticker else Decimal("0")
        if current_price <= 0:
            return False, "Fiyat alınamadı", None
        return await execute_sell(
            live_service=live_service,
            user_email=user_email,
            symbol=symbol,
            quantity=quantity,
            current_price=current_price,
            force=force,
            reason="CLOSE_POSITION",
        )
    except Exception as e:
        logger.error(f"❌ close_position error: {e}")
        return False, str(e), None