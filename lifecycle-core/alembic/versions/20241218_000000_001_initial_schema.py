"""Initial schema - captures all existing tables

Revision ID: 001
Revises: 
Create Date: 2024-12-18 00:00:00.000000

This migration creates all the initial tables for the Lifecycle Core application.
It captures the existing schema from orm.py including:
- User management (users, user_sessions, user_profiles)
- Financial (ledger, transaction_inbox)
- Trading (paper_balances, paper_positions, paper_orders, paper_trade_history)
- Analysis (analysis_history, symbol_indicator_configs, bot_decision_logs)
- Social (social_profiles, copy_trade_relations)
- Marketplace (strategy_marketplace_items, strategy_subscriptions)
- System (system_settings, audit_logs)
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '001'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create all initial tables."""
    
    # =========================================================================
    # USERS TABLE
    # =========================================================================
    op.create_table(
        'users',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('email', sa.String(), nullable=False),
        sa.Column('name', sa.String(), nullable=True),
        sa.Column('password_hash', sa.String(), nullable=True),
        sa.Column('role', sa.String(), nullable=True, server_default='USER'),
        sa.Column('is_active', sa.Boolean(), nullable=True, server_default='true'),
        sa.Column('is_approved', sa.Boolean(), nullable=True, server_default='false'),
        sa.Column('approved_by', sa.Integer(), nullable=True),
        sa.Column('approved_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('last_login', sa.DateTime(timezone=True), nullable=True),
        sa.Column('encrypted_api_key', sa.String(), nullable=True),
        sa.Column('encrypted_api_secret', sa.String(), nullable=True),
        sa.Column('binance_id', sa.String(), nullable=True),
        sa.ForeignKeyConstraint(['approved_by'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_users_email'), 'users', ['email'], unique=True)
    op.create_index(op.f('ix_users_id'), 'users', ['id'], unique=False)

    # =========================================================================
    # USER SESSIONS TABLE
    # =========================================================================
    op.create_table(
        'user_sessions',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('session_id', sa.String(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('ip_address', sa.String(), nullable=True),
        sa.Column('user_agent', sa.String(), nullable=True),
        sa.Column('is_valid', sa.Boolean(), nullable=True, server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_user_sessions_id'), 'user_sessions', ['id'], unique=False)
    op.create_index(op.f('ix_user_sessions_session_id'), 'user_sessions', ['session_id'], unique=True)

    # =========================================================================
    # USER PROFILES TABLE
    # =========================================================================
    op.create_table(
        'user_profiles',
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('portfolio_size', sa.String(), nullable=True),
        sa.Column('trading_experience', sa.String(), nullable=True),
        sa.Column('application_reason', sa.String(), nullable=True),
        sa.Column('full_name', sa.String(), nullable=True),
        sa.Column('phone', sa.String(), nullable=True),
        sa.Column('country', sa.String(), nullable=True),
        sa.Column('city', sa.String(), nullable=True),
        sa.Column('timezone', sa.String(), nullable=True, server_default='Europe/Istanbul'),
        sa.Column('language', sa.String(), nullable=True, server_default='tr'),
        sa.Column('avatar_url', sa.String(), nullable=True),
        sa.Column('kyc_status', sa.String(), nullable=True, server_default='PENDING'),
        sa.Column('kyc_level', sa.Integer(), nullable=True, server_default='0'),
        sa.Column('kyc_submitted_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('kyc_verified_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('kyc_verified_by', sa.Integer(), nullable=True),
        sa.Column('kyc_rejection_reason', sa.String(), nullable=True),
        sa.Column('referral_code', sa.String(), nullable=True),
        sa.Column('referred_by', sa.String(), nullable=True),
        sa.Column('theme', sa.String(), nullable=True, server_default='dark'),
        sa.Column('email_notifications', sa.Boolean(), nullable=True, server_default='true'),
        sa.Column('telegram_notifications', sa.Boolean(), nullable=True, server_default='false'),
        sa.Column('telegram_chat_id', sa.String(), nullable=True),
        sa.Column('discord_notifications', sa.Boolean(), nullable=True, server_default='false'),
        sa.Column('discord_user_id', sa.String(), nullable=True),
        sa.Column('totp_secret', sa.String(), nullable=True),
        sa.Column('totp_enabled', sa.Boolean(), nullable=True, server_default='false'),
        sa.Column('backup_codes', sa.String(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.ForeignKeyConstraint(['kyc_verified_by'], ['users.id'], ),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('user_id')
    )
    op.create_index(op.f('ix_user_profiles_referral_code'), 'user_profiles', ['referral_code'], unique=True)

    # =========================================================================
    # LEDGER TABLE
    # =========================================================================
    op.create_table(
        'ledger',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('asset', sa.String(), nullable=False),
        sa.Column('amount', sa.Numeric(precision=36, scale=18), nullable=False, server_default='0'),
        sa.Column('balance_type', sa.String(), nullable=False, server_default='FREE'),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.CheckConstraint('amount >= 0', name='check_ledger_positive_balance'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_ledger_id'), 'ledger', ['id'], unique=False)
    op.create_index(op.f('ix_ledger_user_id'), 'ledger', ['user_id'], unique=False)
    op.create_index(op.f('ix_ledger_asset'), 'ledger', ['asset'], unique=False)
    op.create_index('idx_user_asset_type', 'ledger', ['user_id', 'asset', 'balance_type'], unique=True)

    # =========================================================================
    # TRANSACTION INBOX TABLE
    # =========================================================================
    op.create_table(
        'transaction_inbox',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('idempotency_key', sa.String(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('operation_type', sa.String(), nullable=False),
        sa.Column('status', sa.String(), nullable=True, server_default='COMPLETED'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_transaction_inbox_id'), 'transaction_inbox', ['id'], unique=False)
    op.create_index(op.f('ix_transaction_inbox_idempotency_key'), 'transaction_inbox', ['idempotency_key'], unique=True)

    # =========================================================================
    # SYSTEM SETTINGS TABLE
    # =========================================================================
    op.create_table(
        'system_settings',
        sa.Column('key', sa.String(), nullable=False),
        sa.Column('value', sa.String(), nullable=False),
        sa.Column('data_type', sa.String(), nullable=True, server_default='string'),
        sa.Column('description', sa.String(), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.PrimaryKeyConstraint('key')
    )
    op.create_index(op.f('ix_system_settings_key'), 'system_settings', ['key'], unique=False)

    # =========================================================================
    # ANALYSIS HISTORY TABLE (TimescaleDB Hypertable candidate)
    # =========================================================================
    op.create_table(
        'analysis_history',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('symbol', sa.String(), nullable=True),
        sa.Column('signal', sa.String(), nullable=True),
        sa.Column('confidence', sa.Numeric(precision=10, scale=2), nullable=True),
        sa.Column('score', sa.Numeric(precision=10, scale=2), nullable=True),
        sa.Column('market_condition', sa.String(), nullable=True),
        sa.Column('indicators', sa.String(), nullable=True),
        sa.Column('actual_outcome', sa.String(), nullable=True),
        sa.Column('pnl_percent', sa.Numeric(precision=10, scale=2), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_analysis_history_id'), 'analysis_history', ['id'], unique=False)
    op.create_index(op.f('ix_analysis_history_symbol'), 'analysis_history', ['symbol'], unique=False)

    # =========================================================================
    # SYMBOL INDICATOR CONFIGS TABLE
    # =========================================================================
    op.create_table(
        'symbol_indicator_configs',
        sa.Column('symbol', sa.String(), nullable=False),
        sa.Column('config', sa.String(), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.PrimaryKeyConstraint('symbol')
    )

    # =========================================================================
    # SOCIAL PROFILES TABLE
    # =========================================================================
    op.create_table(
        'social_profiles',
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('slug', sa.String(), nullable=True),
        sa.Column('bio', sa.String(), nullable=True),
        sa.Column('is_public', sa.Boolean(), nullable=True, server_default='false'),
        sa.Column('success_fee_pct', sa.Numeric(precision=5, scale=2), nullable=True, server_default='10.00'),
        sa.Column('followers_count', sa.Integer(), nullable=True, server_default='0'),
        sa.Column('total_pnl_pct', sa.Numeric(precision=10, scale=2), nullable=True, server_default='0.0'),
        sa.Column('win_rate', sa.Numeric(precision=5, scale=2), nullable=True, server_default='0.0'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('user_id')
    )
    op.create_index(op.f('ix_social_profiles_slug'), 'social_profiles', ['slug'], unique=True)

    # =========================================================================
    # COPY TRADE RELATIONS TABLE
    # =========================================================================
    op.create_table(
        'copy_trade_relations',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('follower_id', sa.Integer(), nullable=False),
        sa.Column('leader_id', sa.Integer(), nullable=False),
        sa.Column('allocated_amount', sa.Numeric(precision=36, scale=18), nullable=False),
        sa.Column('status', sa.String(), nullable=True, server_default='ACTIVE'),
        sa.Column('started_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.ForeignKeyConstraint(['follower_id'], ['users.id'], ),
        sa.ForeignKeyConstraint(['leader_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_copy_trade_relations_follower_id'), 'copy_trade_relations', ['follower_id'], unique=False)
    op.create_index(op.f('ix_copy_trade_relations_leader_id'), 'copy_trade_relations', ['leader_id'], unique=False)

    # =========================================================================
    # STRATEGY MARKETPLACE ITEMS TABLE
    # =========================================================================
    op.create_table(
        'strategy_marketplace_items',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('developer_id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('description', sa.String(), nullable=True),
        sa.Column('price_monthly', sa.Numeric(precision=10, scale=2), nullable=True, server_default='0.0'),
        sa.Column('encrypted_code_url', sa.String(), nullable=True),
        sa.Column('is_verified', sa.Boolean(), nullable=True, server_default='false'),
        sa.Column('active_subscribers', sa.Integer(), nullable=True, server_default='0'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.ForeignKeyConstraint(['developer_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id')
    )

    # =========================================================================
    # STRATEGY SUBSCRIPTIONS TABLE
    # =========================================================================
    op.create_table(
        'strategy_subscriptions',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('strategy_id', sa.Integer(), nullable=False),
        sa.Column('status', sa.String(), nullable=True, server_default='ACTIVE'),
        sa.Column('payment_method', sa.String(), nullable=True, server_default='BINANCE_PAY'),
        sa.Column('payment_tx_hash', sa.String(), nullable=True),
        sa.Column('payment_amount', sa.Numeric(precision=18, scale=8), nullable=True, server_default='0'),
        sa.Column('payment_asset', sa.String(), nullable=True, server_default='USDT'),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.ForeignKeyConstraint(['strategy_id'], ['strategy_marketplace_items.id'], ),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id')
    )

    # =========================================================================
    # BOT DECISION LOGS TABLE (TimescaleDB Hypertable candidate)
    # =========================================================================
    op.create_table(
        'bot_decision_logs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('symbol', sa.String(), nullable=False),
        sa.Column('bot_type', sa.String(), nullable=False),
        sa.Column('news_sentiment_score', sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column('trend_analysis', sa.String(), nullable=True),
        sa.Column('backtest_score', sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column('prediction_confidence', sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column('decision', sa.String(), nullable=False),
        sa.Column('rejection_reason', sa.String(), nullable=True),
        sa.Column('timestamp', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_bot_decision_logs_user_id'), 'bot_decision_logs', ['user_id'], unique=False)
    op.create_index(op.f('ix_bot_decision_logs_symbol'), 'bot_decision_logs', ['symbol'], unique=False)

    # =========================================================================
    # PAPER BALANCES TABLE
    # =========================================================================
    op.create_table(
        'paper_balances',
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('balance', sa.Numeric(precision=36, scale=18), nullable=True, server_default='10000.0'),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('user_id')
    )

    # =========================================================================
    # PAPER POSITIONS TABLE
    # =========================================================================
    op.create_table(
        'paper_positions',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('position_uid', sa.String(), nullable=True),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('symbol', sa.String(), nullable=False),
        sa.Column('side', sa.String(), nullable=False),
        sa.Column('quantity', sa.Numeric(precision=36, scale=18), nullable=False),
        sa.Column('entry_price', sa.Numeric(precision=36, scale=18), nullable=False),
        sa.Column('stop_loss', sa.Numeric(precision=36, scale=18), nullable=True),
        sa.Column('take_profit', sa.Numeric(precision=36, scale=18), nullable=True),
        sa.Column('trailing_stop_pct', sa.Numeric(precision=10, scale=2), nullable=True),
        sa.Column('opened_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('strategy_name', sa.String(), nullable=True),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_paper_positions_id'), 'paper_positions', ['id'], unique=False)
    op.create_index(op.f('ix_paper_positions_position_uid'), 'paper_positions', ['position_uid'], unique=True)
    op.create_index(op.f('ix_paper_positions_user_id'), 'paper_positions', ['user_id'], unique=False)

    # =========================================================================
    # PAPER ORDERS TABLE
    # =========================================================================
    op.create_table(
        'paper_orders',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('order_uid', sa.String(), nullable=True),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('symbol', sa.String(), nullable=False),
        sa.Column('side', sa.String(), nullable=False),
        sa.Column('order_type', sa.String(), nullable=False),
        sa.Column('status', sa.String(), nullable=False),
        sa.Column('quantity', sa.Numeric(precision=36, scale=18), nullable=False),
        sa.Column('price', sa.Numeric(precision=36, scale=18), nullable=True),
        sa.Column('stop_loss', sa.Numeric(precision=36, scale=18), nullable=True),
        sa.Column('take_profit', sa.Numeric(precision=36, scale=18), nullable=True),
        sa.Column('filled_price', sa.Numeric(precision=36, scale=18), nullable=True),
        sa.Column('filled_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_paper_orders_id'), 'paper_orders', ['id'], unique=False)
    op.create_index(op.f('ix_paper_orders_order_uid'), 'paper_orders', ['order_uid'], unique=True)
    op.create_index(op.f('ix_paper_orders_user_id'), 'paper_orders', ['user_id'], unique=False)

    # =========================================================================
    # PAPER TRADE HISTORY TABLE (TimescaleDB Hypertable candidate)
    # =========================================================================
    op.create_table(
        'paper_trade_history',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('symbol', sa.String(), nullable=False),
        sa.Column('side', sa.String(), nullable=False),
        sa.Column('quantity', sa.Numeric(precision=36, scale=18), nullable=False),
        sa.Column('price', sa.Numeric(precision=36, scale=18), nullable=False),
        sa.Column('pnl', sa.Numeric(precision=36, scale=18), nullable=True),
        sa.Column('pnl_pct', sa.Numeric(precision=10, scale=2), nullable=True),
        sa.Column('reason', sa.String(), nullable=True),
        sa.Column('timestamp', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_paper_trade_history_id'), 'paper_trade_history', ['id'], unique=False)
    op.create_index(op.f('ix_paper_trade_history_user_id'), 'paper_trade_history', ['user_id'], unique=False)

    # =========================================================================
    # AUDIT LOGS TABLE
    # =========================================================================
    op.create_table(
        'audit_logs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=True),
        sa.Column('admin_id', sa.Integer(), nullable=True),
        sa.Column('action', sa.String(), nullable=False),
        sa.Column('resource_type', sa.String(), nullable=True),
        sa.Column('resource_id', sa.String(), nullable=True),
        sa.Column('details', sa.String(), nullable=True),
        sa.Column('ip_address', sa.String(), nullable=True),
        sa.Column('user_agent', sa.String(), nullable=True),
        sa.Column('status', sa.String(), nullable=True, server_default='SUCCESS'),
        sa.Column('error_message', sa.String(), nullable=True),
        sa.Column('timestamp', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.ForeignKeyConstraint(['admin_id'], ['users.id'], ),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_audit_logs_id'), 'audit_logs', ['id'], unique=False)
    op.create_index(op.f('ix_audit_logs_user_id'), 'audit_logs', ['user_id'], unique=False)
    op.create_index(op.f('ix_audit_logs_action'), 'audit_logs', ['action'], unique=False)
    op.create_index(op.f('ix_audit_logs_timestamp'), 'audit_logs', ['timestamp'], unique=False)
    op.create_index('idx_audit_user_action', 'audit_logs', ['user_id', 'action'], unique=False)


def downgrade() -> None:
    """Drop all tables in reverse order."""
    op.drop_table('audit_logs')
    op.drop_table('paper_trade_history')
    op.drop_table('paper_orders')
    op.drop_table('paper_positions')
    op.drop_table('paper_balances')
    op.drop_table('bot_decision_logs')
    op.drop_table('strategy_subscriptions')
    op.drop_table('strategy_marketplace_items')
    op.drop_table('copy_trade_relations')
    op.drop_table('social_profiles')
    op.drop_table('symbol_indicator_configs')
    op.drop_table('analysis_history')
    op.drop_table('system_settings')
    op.drop_table('transaction_inbox')
    op.drop_table('ledger')
    op.drop_table('user_profiles')
    op.drop_table('user_sessions')
    op.drop_table('users')
