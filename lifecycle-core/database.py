from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.ext.declarative import declarative_base
from contextlib import asynccontextmanager
from constants import DATABASE_URL

engine = create_async_engine(
    DATABASE_URL, 
    echo=False, 
    future=True,
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True  # Check connection health before using
)

# Sync Engine (for legacy/sync code integration like PaperTrading)
SYNC_DATABASE_URL = DATABASE_URL.replace("+asyncpg", "")
sync_engine = create_engine(
    SYNC_DATABASE_URL, 
    pool_pre_ping=True
)
SyncSessionLocal = sessionmaker(
    bind=sync_engine, autocommit=False, autoflush=False
)

def get_db_session_sync():
    return SyncSessionLocal()

AsyncSessionLocal = sessionmaker(
    engine, class_=AsyncSession, expire_on_commit=False, autoflush=False
)

Base = declarative_base()

async def get_db():
    """Dependency for FastAPI endpoints"""
    async with AsyncSessionLocal() as session:
        yield session

@asynccontextmanager
async def get_db_context():
    """Context manager for background tasks and non-FastAPI code"""
    session = AsyncSessionLocal()
    try:
        yield session
    except Exception:
        await session.rollback()
        raise
    finally:
        await session.close()

async def init_db():
    """Initialize database tables (for development)"""
    # Import models here to ensure they are registered with Base.metadata
    from orm import (
        UserTable, LedgerTable, UserSessionTable, SystemSettingTable,
        AnalysisHistoryTable, SymbolIndicatorConfigTable,
        SocialProfileTable, CopyTradeRelationTable,
        StrategyMarketplaceItemTable, StrategySubscriptionTable,
        PaperBalanceTable, PaperPositionTable, PaperOrderTable, PaperTradeHistoryTable,
        BotDecisionLogTable
    )
    from sqlalchemy import text
    
    async with engine.begin() as conn:
        # 1. Create Standard Tables
        await conn.run_sync(Base.metadata.create_all)
        
        # 2. Enable TimescaleDB Extension (Must be Superuser usually, but worth a try or assume it's there)
        try:
            await conn.execute(text("CREATE EXTENSION IF NOT EXISTS timescaledb CASCADE;"))
        except Exception as e:
            # Often fails if not superuser, but in many docker setups it's pre-installed or enabled.
            print(f"TimescaleDB Extension Warning: {e}")

    # 3. Convert to Hypertables (if not already)
    # We use separate blocks to avoid InFailedSqlTransaction errors if one fails
    
    # Analysis History (Time-series of AI decisions)
    try:
        async with engine.begin() as conn:
            await conn.execute(text("SELECT create_hypertable('analysis_history', 'created_at', if_not_exists => TRUE);"))
            print("✅ Converted analysis_history to Hypertable")
    except Exception as e:
        print(f"⚠️ Could not convert analysis_history: {e}")

    # Paper Trade History (Time-series of trades)
    try:
        async with engine.begin() as conn:
            await conn.execute(text("SELECT create_hypertable('paper_trade_history', 'timestamp', if_not_exists => TRUE);"))
            print("✅ Converted paper_trade_history to Hypertable")
    except Exception as e:
        print(f"⚠️ Could not convert paper_trade_history: {e}")

    # Bot Decision Logs (Time-series of detailed logs)
    try:
        async with engine.begin() as conn:
            await conn.execute(text("SELECT create_hypertable('bot_decision_logs', 'timestamp', if_not_exists => TRUE);"))
            print("✅ Converted bot_decision_logs to Hypertable")
    except Exception as e:
        print(f"⚠️ Could not convert bot_decision_logs: {e}")

