
import os
import sys
from logging.config import fileConfig
from sqlalchemy import engine_from_config
from sqlalchemy import pool
from alembic import context

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import our Standalone Internal Modules
from internal.database import Base, get_database_url
from internal.orm import (
    UserTable,
    UserSessionTable,
    UserProfileTable,
    LedgerTable,
    TransactionInboxTable,
    SystemSettingTable,
    AnalysisHistoryTable,
    SymbolIndicatorConfigTable,
    SocialProfileTable,
    CopyTradeRelationTable,
    StrategyMarketplaceItemTable,
    StrategySubscriptionTable,
    BotDecisionLogTable,
    TradeExecutionTable,
    ActivePositionTable,
    OrderHistoryTable,
    AuditLogTable,
)

# Alembic Config
config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata

def get_url():
    """Get the database URL for migrations (Sync)."""
    # Use sync driver for alembic
    url = get_database_url(async_driver=False)
    return url

def run_migrations_offline() -> None:
    url = get_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()

def run_migrations_online() -> None:
    configuration = config.get_section(config.config_ini_section)
    configuration["sqlalchemy.url"] = get_url()
    connectable = engine_from_config(
        configuration,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
        )
        with context.begin_transaction():
            context.run_migrations()

if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
