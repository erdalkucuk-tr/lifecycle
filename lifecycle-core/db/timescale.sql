-- ============================================================================
-- LIFECYCLE - TIMESCALEDB HYPERTABLES
-- Ultra-Fast Time-Series Data for Market Data, Trades, and Logs
-- ============================================================================

-- Enable TimescaleDB extension
CREATE EXTENSION IF NOT EXISTS timescaledb CASCADE;

-- ============================================================================
-- MARKET TICKS (Raw Price Data from Binance WebSocket)
-- Expected: ~1 million rows per day per symbol
-- ============================================================================
CREATE TABLE IF NOT EXISTS market_ticks (
    time TIMESTAMPTZ NOT NULL,
    symbol VARCHAR(20) NOT NULL,
    price NUMERIC(20, 8) NOT NULL,
    quantity NUMERIC(20, 8),
    is_buyer_maker BOOLEAN,
    trade_id BIGINT
);

-- Convert to hypertable (chunk by 1 hour for high-frequency data)
SELECT create_hypertable('market_ticks', 'time', 
    chunk_time_interval => INTERVAL '1 hour',
    if_not_exists => TRUE
);

-- Compression policy (compress chunks older than 1 day)
ALTER TABLE market_ticks SET (
    timescaledb.compress,
    timescaledb.compress_segmentby = 'symbol',
    timescaledb.compress_orderby = 'time DESC'
);

-- Auto-compress chunks older than 24 hours
SELECT add_compression_policy('market_ticks', INTERVAL '1 day', if_not_exists => TRUE);

-- Retention policy (keep only 90 days of raw tick data)
SELECT add_retention_policy('market_ticks', INTERVAL '90 days', if_not_exists => TRUE);

-- Indexes for fast querying
CREATE INDEX IF NOT EXISTS idx_ticks_symbol_time ON market_ticks(symbol, time DESC);

-- ============================================================================
-- OHLCV CANDLES (Aggregated from Ticks or Binance API)
-- ============================================================================
CREATE TABLE IF NOT EXISTS ohlcv_candles (
    time TIMESTAMPTZ NOT NULL,
    symbol VARCHAR(20) NOT NULL,
    interval VARCHAR(5) NOT NULL,  -- '1m', '5m', '15m', '1h', '4h', '1d'
    open NUMERIC(20, 8) NOT NULL,
    high NUMERIC(20, 8) NOT NULL,
    low NUMERIC(20, 8) NOT NULL,
    close NUMERIC(20, 8) NOT NULL,
    volume NUMERIC(30, 8) NOT NULL,
    quote_volume NUMERIC(30, 8),
    trades_count INTEGER
);

-- Convert to hypertable (chunk by 1 day)
SELECT create_hypertable('ohlcv_candles', 'time',
    chunk_time_interval => INTERVAL '1 day',
    if_not_exists => TRUE
);

-- Compression
ALTER TABLE ohlcv_candles SET (
    timescaledb.compress,
    timescaledb.compress_segmentby = 'symbol, interval',
    timescaledb.compress_orderby = 'time DESC'
);

SELECT add_compression_policy('ohlcv_candles', INTERVAL '7 days', if_not_exists => TRUE);

-- No retention for candles (keep all historical data for backtesting)

-- Indexes
CREATE INDEX IF NOT EXISTS idx_candles_symbol_interval_time 
    ON ohlcv_candles(symbol, interval, time DESC);

-- ============================================================================
-- TRADE EXECUTIONS (Orders executed by the engine)
-- ============================================================================
CREATE TABLE IF NOT EXISTS trade_executions (
    time TIMESTAMPTZ NOT NULL,
    execution_id UUID DEFAULT uuid_generate_v4(),
    signal_id VARCHAR(100),
    symbol VARCHAR(20) NOT NULL,
    side VARCHAR(10) NOT NULL,
    order_type VARCHAR(20) NOT NULL,
    quantity NUMERIC(20, 8) NOT NULL,
    price NUMERIC(20, 8) NOT NULL,
    commission NUMERIC(20, 8) DEFAULT 0,
    commission_asset VARCHAR(10),
    realized_pnl NUMERIC(20, 8),
    is_trailing_stop BOOLEAN DEFAULT FALSE,
    status VARCHAR(20) NOT NULL,
    binance_order_id BIGINT,
    user_id INTEGER REFERENCES users(id)
);

-- Convert to hypertable
SELECT create_hypertable('trade_executions', 'time',
    chunk_time_interval => INTERVAL '1 day',
    if_not_exists => TRUE
);

-- Compression
ALTER TABLE trade_executions SET (
    timescaledb.compress,
    timescaledb.compress_segmentby = 'symbol',
    timescaledb.compress_orderby = 'time DESC'
);

SELECT add_compression_policy('trade_executions', INTERVAL '30 days', if_not_exists => TRUE);

-- Indexes
CREATE INDEX IF NOT EXISTS idx_executions_symbol_time ON trade_executions(symbol, time DESC);
CREATE INDEX IF NOT EXISTS idx_executions_user ON trade_executions(user_id, time DESC);

-- ============================================================================
-- BOT LOGS (System Events & Diagnostics)
-- ============================================================================
CREATE TABLE IF NOT EXISTS bot_logs (
    time TIMESTAMPTZ NOT NULL,
    level VARCHAR(10) NOT NULL,  -- DEBUG, INFO, WARN, ERROR, FATAL
    component VARCHAR(50) NOT NULL,  -- engine, core, stream, risk, etc.
    message TEXT NOT NULL,
    metadata JSONB,
    trace_id UUID
);

-- Convert to hypertable
SELECT create_hypertable('bot_logs', 'time',
    chunk_time_interval => INTERVAL '1 day',
    if_not_exists => TRUE
);

-- Compression
ALTER TABLE bot_logs SET (
    timescaledb.compress,
    timescaledb.compress_segmentby = 'component',
    timescaledb.compress_orderby = 'time DESC'
);

SELECT add_compression_policy('bot_logs', INTERVAL '3 days', if_not_exists => TRUE);

-- Retention (keep only 30 days of logs)
SELECT add_retention_policy('bot_logs', INTERVAL '30 days', if_not_exists => TRUE);

-- Index for level filtering
CREATE INDEX IF NOT EXISTS idx_logs_level_time ON bot_logs(level, time DESC);
CREATE INDEX IF NOT EXISTS idx_logs_component_time ON bot_logs(component, time DESC);

-- ============================================================================
-- CONTINUOUS AGGREGATES (Pre-computed for dashboards)
-- ============================================================================

-- 1-minute candles from ticks (auto-updated)
CREATE MATERIALIZED VIEW IF NOT EXISTS ohlcv_1m
WITH (timescaledb.continuous) AS
SELECT
    time_bucket('1 minute', time) AS bucket,
    symbol,
    first(price, time) AS open,
    max(price) AS high,
    min(price) AS low,
    last(price, time) AS close,
    sum(quantity) AS volume,
    count(*) AS trades
FROM market_ticks
GROUP BY bucket, symbol
WITH NO DATA;

-- Refresh every minute for real-time
SELECT add_continuous_aggregate_policy('ohlcv_1m',
    start_offset => INTERVAL '1 hour',
    end_offset => INTERVAL '1 minute',
    schedule_interval => INTERVAL '1 minute',
    if_not_exists => TRUE
);

-- Hourly stats for dashboard
CREATE MATERIALIZED VIEW IF NOT EXISTS hourly_stats
WITH (timescaledb.continuous) AS
SELECT
    time_bucket('1 hour', time) AS hour,
    symbol,
    first(price, time) AS open_price,
    last(price, time) AS close_price,
    max(price) AS high,
    min(price) AS low,
    (last(price, time) - first(price, time)) / first(price, time) * 100 AS change_pct
FROM market_ticks
GROUP BY hour, symbol
WITH NO DATA;

SELECT add_continuous_aggregate_policy('hourly_stats',
    start_offset => INTERVAL '3 hours',
    end_offset => INTERVAL '1 minute',
    schedule_interval => INTERVAL '5 minutes',
    if_not_exists => TRUE
);

-- Daily trading performance
CREATE MATERIALIZED VIEW IF NOT EXISTS daily_performance
WITH (timescaledb.continuous) AS
SELECT
    time_bucket('1 day', time) AS day,
    symbol,
    count(*) AS total_trades,
    sum(CASE WHEN realized_pnl > 0 THEN 1 ELSE 0 END) AS winning_trades,
    sum(CASE WHEN realized_pnl < 0 THEN 1 ELSE 0 END) AS losing_trades,
    sum(realized_pnl) AS total_pnl,
    sum(quantity * price) AS volume_usdt
FROM trade_executions
WHERE status = 'FILLED'
GROUP BY day, symbol
WITH NO DATA;

SELECT add_continuous_aggregate_policy('daily_performance',
    start_offset => INTERVAL '2 days',
    end_offset => INTERVAL '1 hour',
    schedule_interval => INTERVAL '1 hour',
    if_not_exists => TRUE
);

-- ============================================================================
-- HELPER FUNCTIONS
-- ============================================================================

-- Get latest price for a symbol
CREATE OR REPLACE FUNCTION get_latest_price(p_symbol VARCHAR)
RETURNS NUMERIC AS $$
    SELECT price FROM market_ticks 
    WHERE symbol = p_symbol 
    ORDER BY time DESC 
    LIMIT 1;
$$ LANGUAGE SQL;

-- Get OHLCV for any interval (uses pre-aggregated if available)
CREATE OR REPLACE FUNCTION get_ohlcv(
    p_symbol VARCHAR,
    p_interval VARCHAR,
    p_limit INTEGER DEFAULT 100
)
RETURNS TABLE(
    bucket TIMESTAMPTZ,
    open NUMERIC,
    high NUMERIC,
    low NUMERIC,
    close NUMERIC,
    volume NUMERIC
) AS $$
BEGIN
    -- First try stored candles
    RETURN QUERY
    SELECT 
        c.time, c.open, c.high, c.low, c.close, c.volume
    FROM ohlcv_candles c
    WHERE c.symbol = p_symbol AND c.interval = p_interval
    ORDER BY c.time DESC
    LIMIT p_limit;
END;
$$ LANGUAGE plpgsql;

-- Calculate strategy performance
CREATE OR REPLACE FUNCTION calculate_performance(
    p_symbol VARCHAR,
    p_start_date TIMESTAMPTZ,
    p_end_date TIMESTAMPTZ DEFAULT NOW()
)
RETURNS TABLE(
    total_trades BIGINT,
    winning_trades BIGINT,
    losing_trades BIGINT,
    win_rate NUMERIC,
    total_pnl NUMERIC,
    avg_pnl NUMERIC,
    max_profit NUMERIC,
    max_loss NUMERIC
) AS $$
    SELECT
        count(*),
        sum(CASE WHEN realized_pnl > 0 THEN 1 ELSE 0 END),
        sum(CASE WHEN realized_pnl < 0 THEN 1 ELSE 0 END),
        ROUND(sum(CASE WHEN realized_pnl > 0 THEN 1 ELSE 0 END)::NUMERIC / NULLIF(count(*), 0) * 100, 2),
        sum(realized_pnl),
        avg(realized_pnl),
        max(realized_pnl),
        min(realized_pnl)
    FROM trade_executions
    WHERE symbol = p_symbol
      AND time BETWEEN p_start_date AND p_end_date
      AND status = 'FILLED';
$$ LANGUAGE SQL;

-- ============================================================================
-- GRANTS
-- ============================================================================
-- Grant access to the main user (will be created if needed by application)
-- GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO admin;
-- GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO admin;
