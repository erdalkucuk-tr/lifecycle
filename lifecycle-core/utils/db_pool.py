"""
Database Connection Pool Optimization
Improves database performance and prevents connection exhaustion
"""
import sys
# =============================================================================
# CENTRAL CONFIGURATION INTEGRATION
# =============================================================================
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
import logging
logger = logging.getLogger(__name__)
# Optimized connection pool settings
POOL_SETTINGS = {
    # Connection pool size
    "pool_size": 20,  # Number of connections to maintain # TODO: Extract Magic Number to Constant
    "max_overflow": 10,  # Additional connections when pool is full
    # Connection lifecycle
    "pool_recycle": 3600,  # Recycle connections after 1 hour
    "pool_pre_ping": True,  # Test connections before using
    "pool_timeout": 30,  # Timeout for getting connection from pool # TODO: Extract Magic Number to Constant
    # Echo SQL (disable in production)
    "echo": DEBUG,
    "echo_pool": DEBUG,
}
def create_optimized_engine(database_url: str):
    """
    Create database engine with optimized connection pool
    """
    engine = create_engine(database_url, poolclass=QueuePool, **POOL_SETTINGS)
    # Event listeners for monitoring
    @event.listens_for(engine, "connect")
    def receive_connect(dbapi_conn, connection_record):
        """Called when new connection is created"""
        logger.debug("New database connection established")
    @event.listens_for(engine, "checkout")
    def receive_checkout(dbapi_conn, connection_record, connection_proxy):
        """Called when connection is retrieved from pool"""
        logger.debug("Connection checked out from pool")
    @event.listens_for(engine, "checkin")
    def receive_checkin(dbapi_conn, connection_record):
        """Called when connection is returned to pool"""
        logger.debug("Connection returned to pool")
    return engine
def get_pool_status(engine):
    """
    Get current connection pool status
    Useful for monitoring and debugging
    """
    pool = engine.pool
    return {
        "size": pool.size(),
        "checked_in": pool.checkedin(),
        "checked_out": pool.checkedout(),
        "overflow": pool.overflow(),
        "total": pool.size() + pool.overflow(),
    }
def log_pool_status(engine):
    """Log current pool status"""
    status = get_pool_status(engine)
    logger.info(f"Connection Pool Status: {status}")
# Session factory with optimized settings
def create_session_factory(engine):
    """
    Create session factory with optimized settings
    """
    return sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine,
        expire_on_commit=False,  # Don't expire objects after commit
    )
# Context manager for database sessions
class DatabaseSession:
    """
    Context manager for database sessions
    Ensures proper cleanup and error handling
    """
    def __init__(self, session_factory):
        self.session_factory = session_factory
        self.session = None
    def __enter__(self):
        self.session = self.session_factory()
        return self.session
    def __exit__(self, exc_type, exc_val, exc_tb):
        try:
            if exc_type is None:
                self.session.commit()
            else:
                self.session.rollback()
        finally:
            self.session.close()
# Async session support
def create_async_optimized_engine(database_url: str):
    """
    Create async database engine with optimized pool
    """
    # Convert sync URL to async (postgresql -> postgresql+asyncpg)
    async_url = database_url.replace("postgresql://", "postgresql+asyncpg://")
    engine = create_async_engine(
        async_url,
        poolclass=pool.AsyncAdaptedQueuePool,
        pool_size=20, # TODO: Extract Magic Number to Constant
        max_overflow=10,
        pool_recycle=3600,
        pool_pre_ping=True,
        echo=DEBUG,
    )
    return engine
def create_async_session_factory(engine):
    """Create async session factory"""
    return async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
# Health check
async def check_database_health(engine):
    """
    Check database connection health
    Returns True if healthy, False otherwise
    """
    try:
        async with engine.connect() as conn:
            await conn.execute("SELECT 1")
        return True
    except Exception as e:
        logger.error(f"Database health check failed: {e}")
        return False
