"""
Database Migration Service for Lifecycle Core

This service provides utilities for managing Alembic database migrations
programmatically, including:
- Running pending migrations on startup
- Checking migration status
- Rolling back migrations
- Generating new migrations

Requirements: 9.1, 9.2, 9.3, 9.4, 9.5
"""
import os
import sys
import logging
from typing import Optional, List, Tuple
from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, text

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from constants import DATABASE_URL

logger = logging.getLogger("lifecycle-core.migrations")


def get_alembic_config() -> Config:
    """
    Get Alembic configuration object.
    
    Returns:
        Config: Alembic configuration object
    """
    # Get the directory where this file is located
    base_dir = Path(__file__).parent.parent
    alembic_ini_path = base_dir / "alembic.ini"
    
    if not alembic_ini_path.exists():
        raise FileNotFoundError(f"Alembic configuration not found at {alembic_ini_path}")
    
    config = Config(str(alembic_ini_path))
    
    # Set the script location relative to the config file
    config.set_main_option("script_location", str(base_dir / "alembic"))
    
    # Set the database URL (convert async to sync)
    sync_url = DATABASE_URL.replace("+asyncpg", "")
    config.set_main_option("sqlalchemy.url", sync_url)
    
    return config


def get_sync_engine():
    """
    Get a synchronous SQLAlchemy engine for migration operations.
    
    Returns:
        Engine: SQLAlchemy sync engine
    """
    sync_url = DATABASE_URL.replace("+asyncpg", "")
    return create_engine(sync_url, pool_pre_ping=True)


def get_current_revision() -> Optional[str]:
    """
    Get the current database revision.
    
    Returns:
        Optional[str]: Current revision ID or None if no migrations applied
    """
    engine = get_sync_engine()
    
    with engine.connect() as connection:
        context = MigrationContext.configure(connection)
        return context.get_current_revision()


def get_pending_migrations() -> List[str]:
    """
    Get list of pending migrations that haven't been applied.
    
    Returns:
        List[str]: List of pending revision IDs
    """
    config = get_alembic_config()
    script = ScriptDirectory.from_config(config)
    
    current = get_current_revision()
    head = script.get_current_head()
    
    if current == head:
        return []
    
    # Get all revisions between current and head
    pending = []
    for rev in script.iterate_revisions(head, current):
        if rev.revision != current:
            pending.append(rev.revision)
    
    return list(reversed(pending))


def get_migration_status() -> dict:
    """
    Get comprehensive migration status.
    
    Returns:
        dict: Migration status including current revision, head, and pending count
    """
    config = get_alembic_config()
    script = ScriptDirectory.from_config(config)
    
    current = get_current_revision()
    head = script.get_current_head()
    pending = get_pending_migrations()
    
    return {
        "current_revision": current,
        "head_revision": head,
        "pending_migrations": len(pending),
        "pending_revision_ids": pending,
        "is_up_to_date": current == head
    }


def run_migrations(target: str = "head") -> Tuple[bool, str]:
    """
    Run database migrations up to the specified target.
    
    Args:
        target: Target revision (default: "head" for latest)
        
    Returns:
        Tuple[bool, str]: (success, message)
    """
    try:
        config = get_alembic_config()
        
        # Check current status
        status = get_migration_status()
        
        if status["is_up_to_date"] and target == "head":
            logger.info("Database is already up to date")
            return True, "Database is already up to date"
        
        logger.info(f"Running migrations to {target}...")
        logger.info(f"Current revision: {status['current_revision']}")
        logger.info(f"Pending migrations: {status['pending_migrations']}")
        
        # Run the upgrade
        command.upgrade(config, target)
        
        # Verify the upgrade
        new_status = get_migration_status()
        
        if new_status["is_up_to_date"]:
            message = f"Successfully migrated to revision {new_status['current_revision']}"
            logger.info(message)
            return True, message
        else:
            message = f"Migration completed but not at head. Current: {new_status['current_revision']}"
            logger.warning(message)
            return True, message
            
    except Exception as e:
        error_msg = f"Migration failed: {str(e)}"
        logger.error(error_msg, exc_info=True)
        return False, error_msg


def rollback_migration(steps: int = 1) -> Tuple[bool, str]:
    """
    Rollback database migrations by specified number of steps.
    
    Args:
        steps: Number of migrations to rollback (default: 1)
        
    Returns:
        Tuple[bool, str]: (success, message)
    """
    try:
        config = get_alembic_config()
        
        current = get_current_revision()
        if current is None:
            return False, "No migrations to rollback"
        
        logger.info(f"Rolling back {steps} migration(s) from {current}...")
        
        # Run the downgrade
        command.downgrade(config, f"-{steps}")
        
        new_revision = get_current_revision()
        message = f"Successfully rolled back to revision {new_revision}"
        logger.info(message)
        return True, message
        
    except Exception as e:
        error_msg = f"Rollback failed: {str(e)}"
        logger.error(error_msg, exc_info=True)
        return False, error_msg


def create_migration(message: str, autogenerate: bool = True) -> Tuple[bool, str]:
    """
    Create a new migration file.
    
    Args:
        message: Description of the migration
        autogenerate: Whether to auto-generate from model changes
        
    Returns:
        Tuple[bool, str]: (success, message/path)
    """
    try:
        config = get_alembic_config()
        
        if autogenerate:
            command.revision(config, message=message, autogenerate=True)
        else:
            command.revision(config, message=message)
        
        return True, f"Migration created: {message}"
        
    except Exception as e:
        error_msg = f"Failed to create migration: {str(e)}"
        logger.error(error_msg, exc_info=True)
        return False, error_msg


def check_database_connection() -> Tuple[bool, str]:
    """
    Check if database connection is working.
    
    Returns:
        Tuple[bool, str]: (success, message)
    """
    try:
        engine = get_sync_engine()
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return True, "Database connection successful"
    except Exception as e:
        return False, f"Database connection failed: {str(e)}"


def ensure_migrations_table_exists() -> bool:
    """
    Ensure the alembic_version table exists.
    
    Returns:
        bool: True if table exists or was created
    """
    try:
        engine = get_sync_engine()
        with engine.connect() as connection:
            # Check if alembic_version table exists
            result = connection.execute(text("""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables 
                    WHERE table_name = 'alembic_version'
                )
            """))
            exists = result.scalar()
            
            if not exists:
                # Stamp the database with the initial revision if tables exist
                # This handles the case where tables were created manually
                result = connection.execute(text("""
                    SELECT EXISTS (
                        SELECT FROM information_schema.tables 
                        WHERE table_name = 'users'
                    )
                """))
                users_exist = result.scalar()
                
                if users_exist:
                    # Tables exist but no alembic_version - stamp with initial
                    config = get_alembic_config()
                    command.stamp(config, "001")
                    logger.info("Stamped existing database with initial migration")
                    
            return True
            
    except Exception as e:
        logger.error(f"Failed to check/create migrations table: {e}")
        return False


async def run_migrations_on_startup() -> None:
    """
    Run pending migrations on application startup.
    
    This function is designed to be called during FastAPI lifespan startup.
    It checks for pending migrations and applies them automatically.
    
    Requirements: 9.1 - Auto-run migrations on deployment
    """
    logger.info("🔄 Checking database migrations...")
    
    # First check database connection
    connected, msg = check_database_connection()
    if not connected:
        logger.error(f"❌ {msg}")
        raise RuntimeError(msg)
    
    # Ensure migrations table exists (handles existing databases)
    ensure_migrations_table_exists()
    
    # Get migration status
    status = get_migration_status()
    
    if status["is_up_to_date"]:
        logger.info(f"✅ Database is up to date (revision: {status['current_revision']})")
        return
    
    # Run pending migrations
    logger.info(f"📦 Found {status['pending_migrations']} pending migration(s)")
    
    success, message = run_migrations()
    
    if success:
        logger.info(f"✅ {message}")
    else:
        logger.error(f"❌ {message}")
        raise RuntimeError(f"Migration failed: {message}")
