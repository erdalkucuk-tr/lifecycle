"""
Alembic Environment Configuration for Lifecycle Core

This module configures Alembic to work with both sync and async SQLAlchemy engines.
It reads the database URL from environment variables and supports automatic migration
on application startup.
"""
import os
import sys
from logging.config import fileConfig

from sqlalchemy import engine_from_config
from sqlalchemy import pool
from sqlalchemy import create_engine

from alembic import context

# Add the parent directory to sys.path to import our modules
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import our models and base
from database import Base
from orm import (
    UserTable, UserSessionTable, UserProfileTable, LedgerTable,
    TransactionInboxTable, SystemSettingTable, AnalysisHistoryTable,
    SymbolIndicatorConfigTable, SocialProfileTable, CopyTradeRelationTable,
    StrategyMarketplaceItemTable, StrategySubscriptionTable, BotDecisionLogTable,
    PaperBalanceTable, PaperPositionTable, PaperOrderTable, PaperTradeHistoryTable,
    AuditLogTable
)

# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
config = context.config

# Interpret the config file for Python logging.
# This line sets up loggers basically.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# add your model's MetaData object here
# for 'autogenerate' support
target_metadata = Base.metadata

# Get database URL from environment variable
# Convert async URL to sync URL for Alembic (it uses sync connections)
DATABASE_URL = os.getenv(
    "DATABASE_URL", 
    "postgresql+asyncpg://admin:admin@timescaledb:5432/lifecycle"
)
# Convert asyncpg to psycopg2 for sync operations
SYNC_DATABASE_URL = DATABASE_URL.replace("+asyncpg", "")


def get_url():
    """Get the database URL for migrations."""
    return SYNC_DATABASE_URL


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode.

    This configures the context with just a URL
    and not an Engine, though an Engine is acceptable
    here as well.  By skipping the Engine creation
    we don't even need a DBAPI to be available.

    Calls to context.execute() here emit the given string to the
    script output.
    """
    url = get_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
        compare_server_default=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode.

    In this scenario we need to create an Engine
    and associate a connection with the context.
    """
    # Create engine configuration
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
            compare_server_default=True,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
