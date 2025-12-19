-- ============================================================================
-- LIFECYCLE - DATABASE INITIALIZATION SCRIPT
-- Standard PostgreSQL Tables (Non-TimeSeries)
-- ============================================================================

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ============================================================================
-- USERS TABLE (With Approval System)
-- ============================================================================
CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    name VARCHAR(255),
    password_hash VARCHAR(255),
    role VARCHAR(20) DEFAULT 'USER',  -- SUPER_ADMIN, ADMIN, USER, VIEWER
    is_active BOOLEAN DEFAULT TRUE,
    
    -- Approval System
    is_approved BOOLEAN DEFAULT FALSE,  -- New users need SUPER_ADMIN approval
    approved_by INTEGER REFERENCES users(id),
    approved_at TIMESTAMPTZ,
    
    created_at TIMESTAMPTZ DEFAULT NOW(),
    last_login TIMESTAMPTZ,
    encrypted_api_key TEXT,
    encrypted_api_secret TEXT
);

-- Default SUPER_ADMIN user (password: lifecycle2024!)
-- This user is pre-approved and can approve other users
INSERT INTO users (email, name, password_hash, role, is_active, is_approved, approved_at)
VALUES (
    'superadmin@lifecycle.tr',
    'Super Admin',
    '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewKyNiAYMyzJ/IHy', -- bcrypt hash of lifecycle2024!
    'SUPER_ADMIN',
    TRUE,
    TRUE,  -- Pre-approved
    NOW()
) ON CONFLICT (email) DO NOTHING;

-- Default ADMIN user (password: lifecycle2024!) - Pre-approved
INSERT INTO users (email, name, password_hash, role, is_active, is_approved, approved_at)
VALUES (
    'admin@lifecycle.tr',
    'Admin',
    '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewKyNiAYMyzJ/IHy',
    'ADMIN',
    TRUE,
    TRUE,
    NOW()
) ON CONFLICT (email) DO NOTHING;

-- ============================================================================
-- USER SESSIONS TABLE
-- ============================================================================
CREATE TABLE IF NOT EXISTS user_sessions (
    id SERIAL PRIMARY KEY,
    session_id VARCHAR(255) UNIQUE NOT NULL,
    user_id INTEGER NOT NULL REFERENCES users(id),
    ip_address VARCHAR(45),
    user_agent TEXT,
    is_valid BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    expires_at TIMESTAMPTZ NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_user_sessions_user_id ON user_sessions(user_id);
CREATE INDEX IF NOT EXISTS idx_user_sessions_expires ON user_sessions(expires_at);

-- ============================================================================
-- LEDGER TABLE (Double-Entry Accounting)
-- ============================================================================
CREATE TABLE IF NOT EXISTS ledger (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    asset VARCHAR(20) NOT NULL,
    amount NUMERIC(30, 10) NOT NULL,
    balance_type VARCHAR(10) DEFAULT 'FREE',
    description TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_ledger_user_asset ON ledger(user_id, asset);
CREATE INDEX IF NOT EXISTS idx_ledger_created ON ledger(created_at);

-- ============================================================================
-- SYSTEM SETTINGS TABLE
-- ============================================================================
CREATE TABLE IF NOT EXISTS system_settings (
    id SERIAL PRIMARY KEY,
    key VARCHAR(100) UNIQUE NOT NULL,
    value TEXT NOT NULL,
    description TEXT,
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Default settings
INSERT INTO system_settings (key, value, description) VALUES
    ('MOCK_MODE', 'true', 'Enable simulated trading'),
    ('MAX_ORDER_VALUE', '10000', 'Maximum order value in USDT'),
    ('MAX_DAILY_LOSS', '500', 'Maximum daily loss in USDT'),
    ('DEFAULT_TRAILING_STOP', '0.02', 'Default trailing stop percentage'),
    ('AI_ANALYSIS_INTERVAL', '60', 'AI analysis interval in seconds')
ON CONFLICT (key) DO NOTHING;

-- ============================================================================
-- AI SIGNALS TABLE (Processed by Core)
-- ============================================================================
CREATE TABLE IF NOT EXISTS ai_signals (
    id SERIAL PRIMARY KEY,
    signal_id UUID DEFAULT uuid_generate_v4(),
    symbol VARCHAR(20) NOT NULL,
    side VARCHAR(10) NOT NULL,
    confidence_score NUMERIC(5, 4) NOT NULL,
    reasoning TEXT,
    indicators JSONB,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_ai_signals_symbol ON ai_signals(symbol);
CREATE INDEX IF NOT EXISTS idx_ai_signals_created ON ai_signals(created_at DESC);

-- ============================================================================
-- SYMBOL INDICATOR CONFIGURATIONS
-- Per-symbol indicator settings that can be customized
-- ============================================================================
CREATE TABLE IF NOT EXISTS symbol_indicator_configs (
    id SERIAL PRIMARY KEY,
    symbol VARCHAR(20) UNIQUE NOT NULL,
    config JSONB NOT NULL,  -- Full SymbolIndicatorConfig as JSON
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_symbol_config ON symbol_indicator_configs(symbol);

-- ============================================================================
-- ANALYSIS HISTORY (For ML learning)
-- ============================================================================
CREATE TABLE IF NOT EXISTS analysis_history (
    id SERIAL PRIMARY KEY,
    symbol VARCHAR(20) NOT NULL,
    signal VARCHAR(20) NOT NULL,
    confidence NUMERIC(5, 4) NOT NULL,
    score NUMERIC(5, 4) NOT NULL,
    market_condition VARCHAR(30) NOT NULL,
    indicators JSONB NOT NULL,
    actual_outcome VARCHAR(20),  -- Filled after trade closes (SUCCESS/FAIL)
    pnl_percent NUMERIC(10, 4),  -- Actual P/L percentage
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_analysis_symbol ON analysis_history(symbol);
CREATE INDEX IF NOT EXISTS idx_analysis_created ON analysis_history(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_analysis_outcome ON analysis_history(actual_outcome) WHERE actual_outcome IS NOT NULL;

