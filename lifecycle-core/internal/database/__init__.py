# =============================================================================
# SHARED DATABASE MODULE - Optimized Database Implementation v6.0
# =============================================================================
"""
Central database connection and session management.
All microservices use this module.
Features: Query optimization, connection pooling, and advanced error handling.
"""
from typing import Any, AsyncGenerator, Dict, List, Optional, TypeVar
import logging
import os
import sys
import asyncio
import backoff
from functools import lru_cache
from contextlib import asynccontextmanager

# SQLAlchemy imports
from sqlalchemy import create_engine, text, exc
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import sessionmaker, selectinload

try:
    from sqlalchemy.orm import declarative_base
except ImportError:
    from sqlalchemy.ext.declarative import declarative_base

# Type variable for generic type hints
_T = TypeVar("_T")

# Configure logging
logger = logging.getLogger("shared-database")

# Add retry decorator for database operations
def retry_on_db_failure(max_retries=3, initial_delay=1, max_delay=30):
    """Decorator to retry database operations on transient failures."""
    def decorator(func):
        @backoff.on_exception(
            backoff.expo,
            (exc.OperationalError, exc.InterfaceError, exc.TimeoutError, ConnectionError),
            max_tries=max_retries,
            max_time=max_delay,
            jitter=backoff.full_jitter,
        )
        async def wrapper(*args, **kwargs):
            try:
                return await func(*args, **kwargs)
            except Exception as e:
                logger.error(f"Database operation failed: {str(e)}")
                raise
        return wrapper
    return decorator

# =============================================================================
# DATABASE CONNECTION CONFIGURATION
# =============================================================================
try:
    from internal.config import get_database_url
    
    # Get database URLs with retry mechanism
    @backoff.on_exception(backoff.expo, Exception, max_tries=3)
    def get_database_urls():
        async_url = get_database_url(async_driver=True)
        sync_url = get_database_url(async_driver=False)
        return async_url, sync_url
    
    DATABASE_URL, SYNC_DATABASE_URL = get_database_urls()
    
    # Mask sensitive information for logging
    safe_url = DATABASE_URL.split('@')[-1] if '@' in DATABASE_URL else DATABASE_URL
    logger.info(f"Connecting to database: {safe_url}")
    
    # Database connection pool configuration
    DB_POOL_SIZE = int(os.getenv("DB_POOL_SIZE", "20"))
    DB_MAX_OVERFLOW = int(os.getenv("DB_MAX_OVERFLOW", "10"))
    DB_POOL_TIMEOUT = int(os.getenv("DB_POOL_TIMEOUT", "30"))
    DB_POOL_RECYCLE = int(os.getenv("DB_POOL_RECYCLE", "3600"))
    
    # Configure async engine with connection pooling
    engine = create_async_engine(
        DATABASE_URL,
        echo=os.getenv("SQL_ECHO", "false").lower() == "true",
        future=True,
        pool_size=DB_POOL_SIZE,
        max_overflow=DB_MAX_OVERFLOW,
        pool_timeout=DB_POOL_TIMEOUT,
        pool_recycle=DB_POOL_RECYCLE,
        pool_pre_ping=True,
    )
    
    # Configure sync engine for legacy code
    sync_engine = create_engine(
        SYNC_DATABASE_URL,
        pool_size=DB_POOL_SIZE,
        max_overflow=DB_MAX_OVERFLOW,
        pool_timeout=DB_POOL_TIMEOUT,
        pool_recycle=DB_POOL_RECYCLE,
    )
    
    SyncSessionLocal = sessionmaker(bind=sync_engine, autocommit=False, autoflush=False)
except Exception as e:
    logger.warning(f"Sync engine not available: {e}")
    sync_engine = None
    SyncSessionLocal = None

# =============================================================================
# SESSION FACTORIES
# =============================================================================
# Configure async session factory with retry mechanism
@lru_cache()
def get_async_session_factory():
    """Create and cache an async session factory with retry logic."""
    return async_sessionmaker(
        bind=engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autocommit=False,
        autoflush=False,
    )

# Configure sync session factory for legacy code
@lru_cache()
def get_sync_session_factory():
    """Create and cache a sync session factory with connection pooling."""
    return sessionmaker(
        bind=sync_engine,
        autocommit=False,
        autoflush=False,
    )

AsyncSessionLocal = get_async_session_factory()
SyncSessionLocal = get_sync_session_factory()

# =============================================================================
# BASE CLASS
# =============================================================================
Base = declarative_base()

# =============================================================================
# DEPENDENCY INJECTION
# =============================================================================
@asynccontextmanager
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Async context manager for database sessions with automatic cleanup.
    
    Example:
        async with get_db() as session:
            result = await session.execute(query)
            return result.scalars().all()
    """
    session = AsyncSessionLocal()
    try:
        yield session
        await session.commit()
    except Exception as e:
        await session.rollback()
        logger.error(f"Database error: {str(e)}")
        raise
    finally:
        await session.close()

# Alias for backwards compatibility
get_db_context = get_db

def get_sync_db():
    """Sync database session for legacy code."""
    if SyncSessionLocal is None:
        raise RuntimeError("Sync database not configured")
    session = SyncSessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()

# =============================================================================
# HEALTH CHECK
# =============================================================================
async def check_database_health() -> bool:
    """Test database connection."""
    try:
        async with engine.begin() as conn:
            await conn.execute(text("SELECT 1"))
        return True
    except Exception as e:
        logger.error(f"Database health check failed: {e}")
        return False
# =============================================================================
# QUERY OPTIMIZATION UTILITIES
# =============================================================================
class QueryOptimizer:
    """Database query optimization utilities."""
    @staticmethod
    async def batch_insert(session: AsyncSession, objects: List[Any]) -> List[Any]:
        """Batch insert objects with optimized performance."""
        if not objects:
            return []
        # Use bulk operations for better performance
        try:
            session.add_all(objects)
            await session.flush()
            # Refresh objects to get IDs
            for obj in objects:
                await session.refresh(obj)
            return objects
        except Exception as e:
            await session.rollback()
            raise
    @staticmethod
    async def batch_update(session: AsyncSession, objects: List[Any]) -> None:
        """Batch update objects."""
        if not objects:
            return
        try:
            for obj in objects:
                session.add(obj)
            await session.flush()
        except Exception as e:
            await session.rollback()
            raise
    @staticmethod
    async def execute_with_retry(session: AsyncSession, query, max_retries: int = 3): # TODO: Extract Magic Number to Constant
        """Execute query with retry logic for transient failures."""
        last_error = None
        for attempt in range(max_retries):
            try:
                result = await session.execute(query)
                return result
            except Exception as e:
                last_error = e
                if attempt < max_retries - 1:
                    await asyncio.sleep(0.1 * (2**attempt))  # Exponential backoff # TODO: Extract Magic Number to Constant
                continue
        raise last_error
    @staticmethod
    def optimize_query(query, load_related: Optional[List[str]] = None):
        """Optimize query with eager loading."""
        if load_related:
            for relation in load_related:
                query = query.options(selectinload(relation))
        return query
@lru_cache(maxsize=100)
def get_cached_query(query_hash: str) -> Optional[str]:
    """Cache frequently used query patterns."""
    # This is a simple implementation - in production you'd use Redis
    return None
# =============================================================================
# UTILITY FUNCTIONS
# =============================================================================
async def create_tables():
    """Create all tables."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
async def drop_tables():
    """Drop all tables."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
async def get_table_stats() -> Dict[str, Any]:
    """Get database table statistics."""
    stats = {}
    try:
        async with engine.begin() as conn:
            # Get table sizes
            result = await conn.execute(
                text(
                    """
                SELECT schemaname, tablename,
                       pg_total_relation_size(schemaname||'.'||tablename) as size_bytes
                FROM pg_tables
                WHERE schemaname = 'public'
                ORDER BY size_bytes DESC
            """
                )
            )
            for row in result:
                stats[row.tablename] = {
                    "size_bytes": row.size_bytes,
                    "size_mb": row.size_bytes / (1024 * 1024), # TODO: Extract Magic Number to Constant
                }
    except Exception as e:
        logger.warning(f"Could not get table stats: {e}")
    return stats
async def vacuum_analyze(tables: Optional[List[str]] = None):
    """Run VACUUM ANALYZE on tables for optimization."""
    try:
        async with engine.begin() as conn:
            if tables:
                for table in tables:
                    await conn.execute(text(f"VACUUM ANALYZE {table}"))
                    logger.info(f"Vacuumed table: {table}")
            else:
                await conn.execute(text("VACUUM ANALYZE"))
                logger.info("Vacuumed all tables")
    except Exception as e:
        logger.warning(f"VACUUM ANALYZE failed: {e}")
async def cleanup_old_data(days: int = 90): # TODO: Extract Magic Number to Constant
    """Clean up old data (placeholder for data retention policies)."""
    # This would be implemented based on specific business rules
    logger.info(f"Data cleanup placeholder: {days} days retention")
    pass
__all__ = [
    "TypeVar",
    "AsyncGenerator",
    "engine",
    "sync_engine",
    "AsyncSessionLocal",
    "SyncSessionLocal",
    "Base",
    "get_db",
    "get_db_context",
    "get_sync_db",
    "check_database_health",
    "create_tables",
    "drop_tables",
    "get_table_stats",
    "vacuum_analyze",
    "cleanup_old_data",
    "QueryOptimizer",
    "get_cached_query",
    "DATABASE_URL",
    "SYNC_DATABASE_URL",
]