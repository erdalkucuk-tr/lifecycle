"""Create system_config table for centralized configuration
Revision ID: 20260106_config
Revises:
Create Date: 2026-01-06
This migration creates a comprehensive system_config table that stores
all configurable parameters. This allows runtime configuration changes
without code deployment.
"""
# revision identifiers
_revision = "20260106_config"
_down_revision = None
_branch_labels = None
_depends_on = None
def upgrade(): # TODO: Refactor (too complex/long)
# TODO: Refactor - Function too long (144 lines). Extract helper functions from upgrade()
# TODO: Refactor - Function too long (143 lines). Extract helper functions from upgrade()
# TODO: Refactor - Function too long (142 lines). Extract helper functions from upgrade()
# TODO: Refactor - Function too long (141 lines). Extract helper functions from upgrade()
# TODO: Refactor - Function too long (140 lines). Extract helper functions from upgrade()
    """Automated docstring for upgrade."""
    # Create system_config table
    op.create_table(
        "system_config",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("category", sa.String(50), nullable=False, index=True), # TODO: Extract Magic Number to Constant
        sa.Column("key", sa.String(100), nullable=False),
        sa.Column("value", sa.Text(), nullable=False),
        sa.Column("data_type", sa.String(20), nullable=False, default="string"), # TODO: Extract Magic Number to Constant
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("is_editable", sa.Boolean(), default=True),
        sa.Column("min_value", sa.Numeric(36, 18), nullable=True), # TODO: Extract Magic Number to Constant
        sa.Column("max_value", sa.Numeric(36, 18), nullable=True), # TODO: Extract Magic Number to Constant
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now()
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            onupdate=sa.func.now(),
        ),
        sa.Column("updated_by", sa.Integer(), nullable=True),
        sa.UniqueConstraint("category", "key", name="uq_system_config_category_key"),
    )
    # Create index for faster lookups
    op.create_index("idx_system_config_category", "system_config", ["category"])
    op.create_index("idx_system_config_key", "system_config", ["key"])
    # Insert default configuration values
    op.execute(
        """
        INSERT INTO system_config (category, key, value, data_type, description, is_editable, min_value, max_value) VALUES
        -- TRADING THRESHOLDS
        ('TRADING', 'FUTURES_MIN_CONFIDENCE', '0.98', 'float', 'Minimum confidence for futures trading (98%)', true, 0.90, 1.0),
        ('TRADING', 'SPOT_MIN_CONFIDENCE', '0.75', 'float', 'Minimum confidence for spot trading (75%)', true, 0.50, 1.0),
        ('TRADING', 'NO_TRADE_THRESHOLD', '0.75', 'float', 'Below this confidence, no trade is executed', true, 0.50, 1.0),
        ('TRADING', 'MAX_OPEN_POSITIONS', '25', 'int', 'Maximum number of open positions', true, 1, 100),
        ('TRADING', 'MAX_POSITIONS_PER_SYMBOL', '5', 'int', 'Maximum positions per symbol', true, 1, 20),
        ('TRADING', 'MIN_TRADE_AMOUNT_USDT', '10.0', 'float', 'Minimum trade amount in USDT', true, 5, 1000),
        ('TRADING', 'RESERVE_RATIO', '0.3333', 'float', 'Sacred reserve ratio (1/3)', false, 0.3333, 0.3333),
        ('TRADING', 'FUTURES_DEFAULT_LEVERAGE', '3', 'int', 'Default leverage for futures', true, 1, 125),
        ('TRADING', 'FUTURES_MAX_LEVERAGE', '125', 'int', 'Maximum allowed leverage', false, 125, 125),
        ('TRADING', 'TRADING_FEE_PCT', '0.1', 'float', 'Trading fee percentage (0.1%)', true, 0.01, 1.0),
        
        -- SL/TP CONFIG
        ('SL_TP', 'DEFAULT_SL_PCT', '30.0', 'float', 'Default stop loss percentage', true, 1, 50),
        ('SL_TP', 'DEFAULT_TP_PCT', '0.5', 'float', 'Default take profit percentage', true, 0.1, 10),
        ('SL_TP', 'ELITE_TP_PCT', '3.0', 'float', 'Elite mode take profit (95%+ confidence)', true, 1, 20),
        ('SL_TP', 'MIN_PROFIT_FOR_CLOSE_PCT', '5.0', 'float', 'Minimum profit for manual close protection', true, 0, 20),
        ('SL_TP', 'MIN_PROFIT_FOR_EMAIL_PCT', '2.0', 'float', 'Minimum profit for email notification', true, 0, 10),
        
        -- RSI CONFIG
        ('RSI', 'PERIOD', '14', 'int', 'RSI calculation period', true, 5, 30),
        ('RSI', 'OVERBOUGHT', '70', 'int', 'RSI overbought threshold', true, 60, 90),
        ('RSI', 'OVERSOLD', '30', 'int', 'RSI oversold threshold', true, 10, 40),
        ('RSI', 'BUY_MIN', '15', 'int', 'Minimum RSI for buy signal', true, 5, 40),
        ('RSI', 'BUY_MAX', '85', 'int', 'Maximum RSI for buy signal', true, 60, 95),
        ('RSI', 'EXTREME_OVERBOUGHT', '90', 'int', 'Extreme overbought threshold', true, 80, 99),
        ('RSI', 'EXTREME_OVERSOLD', '10', 'int', 'Extreme oversold threshold', true, 1, 20),
        
        -- VOLATILITY CONFIG
        ('VOLATILITY', 'MIN_3H_CHANGE_PCT', '0.05', 'float', 'Minimum 3-hour price change percentage', true, 0, 5),
        ('VOLATILITY', 'HIGH_VOLATILITY_PCT', '5.0', 'float', 'High volatility threshold', true, 2, 20),
        ('VOLATILITY', 'LOW_VOLATILITY_PCT', '1.0', 'float', 'Low volatility threshold', true, 0.1, 5),
        
        -- INDICATOR CONFIG
        ('INDICATOR', 'SMA_FAST_PERIOD', '10', 'int', 'SMA fast period', true, 5, 50),
        ('INDICATOR', 'SMA_SLOW_PERIOD', '30', 'int', 'SMA slow period', true, 20, 200),
        ('INDICATOR', 'EMA_FAST_PERIOD', '12', 'int', 'EMA fast period', true, 5, 50),
        ('INDICATOR', 'EMA_SLOW_PERIOD', '26', 'int', 'EMA slow period', true, 20, 200),
        ('INDICATOR', 'MACD_SIGNAL_PERIOD', '9', 'int', 'MACD signal period', true, 5, 20),
        ('INDICATOR', 'BOLLINGER_PERIOD', '20', 'int', 'Bollinger bands period', true, 10, 50),
        ('INDICATOR', 'BOLLINGER_STD', '2', 'float', 'Bollinger bands standard deviation', true, 1, 3),
        ('INDICATOR', 'ATR_PERIOD', '14', 'int', 'ATR calculation period', true, 5, 30),
        
        -- CONFIDENCE SCORES
        ('CONFIDENCE', 'STRONG_SIGNAL', '0.85', 'float', 'Strong signal confidence', true, 0.7, 1.0),
        ('CONFIDENCE', 'MACD_CROSSOVER', '0.80', 'float', 'MACD crossover confidence', true, 0.6, 1.0),
        ('CONFIDENCE', 'SUPERTREND_FLIP', '0.85', 'float', 'SuperTrend flip confidence', true, 0.7, 1.0),
        ('CONFIDENCE', 'BOLLINGER_EXTREME', '0.75', 'float', 'Bollinger extreme confidence', true, 0.6, 1.0),
        ('CONFIDENCE', 'DEFAULT', '0.60', 'float', 'Default confidence score', true, 0.4, 0.8),
        ('CONFIDENCE', 'NEUTRAL', '0.50', 'float', 'Neutral signal confidence', true, 0.3, 0.7),
        
        -- SCALPING CONFIG
        ('SCALPING', 'TP_PCT', '0.005', 'float', 'Scalping take profit (0.5%)', true, 0.001, 0.02),
        ('SCALPING', 'SL_PCT', '0.003', 'float', 'Scalping stop loss (0.3%)', true, 0.001, 0.01),
        ('SCALPING', 'TRIGGER_THRESHOLD', '0.1', 'float', 'Scalping trigger threshold', true, 0.01, 0.5),
        
        -- TRADING FORMULAS
        ('FORMULAS', 'MMR', '0.004', 'float', 'Maintenance Margin Rate (0.4%)', true, 0.001, 0.01),
        ('FORMULAS', 'FEE_RATE', '0.0004', 'float', 'Futures taker fee (0.04%)', true, 0.0001, 0.001),
        
        -- PORTFOLIO CONFIG
        ('PORTFOLIO', 'TIER_1_MAX', '1000', 'float', 'Tier 1 max balance (acceleration)', true, 100, 10000),
        ('PORTFOLIO', 'TIER_2_MAX', '100000', 'float', 'Tier 2 max balance (compounding)', true, 10000, 1000000),
        ('PORTFOLIO', 'TIER_1_BASE_PCT', '0.30', 'float', 'Tier 1 base position %', true, 0.1, 0.5),
        ('PORTFOLIO', 'TIER_2_BASE_PCT', '0.15', 'float', 'Tier 2 base position %', true, 0.05, 0.3),
        ('PORTFOLIO', 'TIER_3_BASE_PCT', '0.05', 'float', 'Tier 3 base position %', true, 0.01, 0.15),
        ('PORTFOLIO', 'AMBITION_FACTOR', '2.8', 'float', 'Ambition factor for position sizing', true, 1.0, 5.0),
        ('PORTFOLIO', 'FUTURES_MULTIPLIER', '0.6', 'float', 'Futures risk multiplier', true, 0.3, 1.0),
        ('PORTFOLIO', 'BINANCE_MIN_ORDER', '10.1', 'float', 'Binance minimum order USDT', false, 10.1, 10.1),
        ('PORTFOLIO', 'MIN_BALANCE_THRESHOLD', '5.0', 'float', 'Critical balance threshold', true, 1, 50),
        
        -- RISK INTELLIGENCE
        ('RISK', 'TARGET_RISK_PERCENT', '0.01', 'float', 'Target risk per trade (1%)', true, 0.005, 0.05),
        ('RISK', 'ATR_SL_MULTIPLIER', '2.0', 'float', 'ATR multiplier for stop-loss', true, 1.0, 5.0),
        ('RISK', 'REFERENCE_ATR_PERCENT', '0.02', 'float', 'Reference ATR percentage', true, 0.01, 0.05),
        ('RISK', 'CORRELATION_THRESHOLD', '0.80', 'float', 'Correlation threshold for rejection', true, 0.5, 0.95),
        ('RISK', 'MAX_GROUP_EXPOSURE', '0.50', 'float', 'Max exposure to correlated group', true, 0.3, 0.8),
        
        -- RATE LIMITER
        ('RATE_LIMIT', 'BINANCE_WEIGHT_LIMIT', '6000', 'int', 'Binance weight limit per minute', false, 6000, 6000),
        ('RATE_LIMIT', 'SAFETY_BUFFER_PCT', '0.85', 'float', 'Safety buffer (85% utilization)', true, 0.7, 0.95),
        ('RATE_LIMIT', 'SYSTEM_LIMIT_PER_MINUTE', '1800', 'int', 'System limit per minute', true, 500, 5000),
        
        -- ARBITRAGE
        ('ARBITRAGE', 'MIN_SPREAD_PCT', '0.5', 'float', 'Minimum spread for arbitrage', true, 0.1, 2.0),
        
        -- EXECUTION
        ('EXECUTION', 'LARGE_ORDER_THRESHOLD', '10000', 'float', 'Large order threshold USDT', true, 1000, 100000),
        ('EXECUTION', 'DEFAULT_TWAP_DURATION', '1800', 'int', 'Default TWAP duration seconds', true, 300, 7200),
        ('EXECUTION', 'MIN_SLICES', '5', 'int', 'Minimum execution slices', true, 2, 20),
        ('EXECUTION', 'MAX_SLICES', '50', 'int', 'Maximum execution slices', true, 10, 100),
        
        -- FILTER DEFAULTS (Boolean)
        ('FILTERS', 'RSI_ENABLED', 'false', 'bool', 'RSI filter enabled by default', true, NULL, NULL),
        ('FILTERS', 'VOLATILITY_ENABLED', 'false', 'bool', 'Volatility filter enabled by default', true, NULL, NULL),
        ('FILTERS', 'MARKET_CONDITION_ENABLED', 'false', 'bool', 'Market condition filter enabled', true, NULL, NULL),
        ('FILTERS', 'ALLOW_LOW_VOLATILITY', 'true', 'bool', 'Allow low volatility trades', true, NULL, NULL),
        ('FILTERS', 'SHOW_BUY_SIGNALS', 'true', 'bool', 'Show buy signals in UI', true, NULL, NULL),
        ('FILTERS', 'SHOW_SELL_SIGNALS', 'true', 'bool', 'Show sell signals in UI', true, NULL, NULL),
        ('FILTERS', 'SHOW_NEUTRAL_SIGNALS', 'true', 'bool', 'Show neutral signals in UI', true, NULL, NULL),
        
        -- NOTIFICATION CONFIG
        ('NOTIFICATION', 'MIN_PROFIT_FOR_EMAIL_PCT', '2.0', 'float', 'Min profit for email notification', true, 0, 10),
        ('NOTIFICATION', 'MIN_LOSS_FOR_ALERT_PCT', '5.0', 'float', 'Min loss for alert', true, 1, 20),
        ('NOTIFICATION', 'PRICE_ALERT_CHANGE_PCT', '3.0', 'float', 'Price change for alert', true, 1, 10),
        ('NOTIFICATION', 'VOLUME_SPIKE_MULTIPLIER', '3.0', 'float', 'Volume spike multiplier', true, 1.5, 10)
    """
    )
def downgrade():
    """Automated docstring for downgrade."""
    op.drop_index("idx_system_config_key", table_name="system_config")
    op.drop_index("idx_system_config_category", table_name="system_config")
    op.drop_table("system_config")