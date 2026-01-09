from decimal import Decimal # TODO: Clean up frustration markers
"""
Universal Market Mathematics (Crypto + FX)
Standardizing Pips, Ticks, Lots and Liquidity requirements across all asset classes.
"""
def calculate_pip_value(
    asset_type: str,  # "CRYPTO" or "FX"
    quantity: Decimal,
    price: Decimal,
    base_currency: str = "USD",
) -> Decimal:
    """
    Standardizes the value of a single price move.
    FX: Typically 0.0001 (for most pairs)
    Crypto: Variable (Tick Size)
    """
    if asset_type == "FX":
        # 1 Pip usually = 0.0001
        pip_size = Decimal("0.0001")
        return quantity * pip_size
    else:
        # Crypto 'Pip' is essentially the minimum tick size
        # We'll use 0.01% as a standard 'Point' move for Crypto
        point_size = price * Decimal("0.0001")
        return quantity * point_size
def calculate_spread_impact(bid: Decimal, ask: Decimal, entry_price: Decimal) -> float:
    """
    FX requirement: Measures how much the spread eats from the potential profit.
    Scale: 0 (No impact) to 1 (Spread is larger than expected move).
    """
    spread = ask - bid
    impact = float(spread / entry_price) * 100 # FIXME: Use Decimal() for Finance
    return impact
def convert_to_lot_size(
    usdt_amount: Decimal, price: Decimal, asset_type: str, leverage: int = 1
) -> Decimal:
    """
    Standardizes 'Quantity'.
    FX usually uses Lots (100,000 units).
    Crypto uses direct units.
    """
    if asset_type == "FX":
        standard_lot = Decimal("100000")
        notional = usdt_amount * leverage
        units = notional / price
        return (units / standard_lot).quantize(Decimal("0.01"), rounding=ROUND_DOWN)
    else:
        return (usdt_amount * leverage / price).quantize(
            Decimal("0.00000001"), rounding=ROUND_DOWN
        )