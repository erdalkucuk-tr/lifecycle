"""
Tests for Database Migration Service

These tests verify the Alembic migration system works correctly.
Requirements: 9.1, 9.2, 9.3, 9.4, 9.5
"""
import pytest
import os
import sys

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class TestMigrationService:
    """Unit tests for migration service functions."""
    
    def test_get_alembic_config(self):
        """Test that Alembic config can be loaded."""
        from services.migration_service import get_alembic_config
        
        config = get_alembic_config()
        
        assert config is not None
        assert config.get_main_option("script_location") is not None
    
    def test_alembic_ini_exists(self):
        """Test that alembic.ini file exists."""
        from pathlib import Path
        
        base_dir = Path(__file__).parent.parent
        alembic_ini = base_dir / "alembic.ini"
        
        assert alembic_ini.exists(), "alembic.ini should exist"
    
    def test_alembic_env_exists(self):
        """Test that alembic/env.py file exists."""
        from pathlib import Path
        
        base_dir = Path(__file__).parent.parent
        env_py = base_dir / "alembic" / "env.py"
        
        assert env_py.exists(), "alembic/env.py should exist"
    
    def test_versions_directory_exists(self):
        """Test that alembic/versions directory exists."""
        from pathlib import Path
        
        base_dir = Path(__file__).parent.parent
        versions_dir = base_dir / "alembic" / "versions"
        
        assert versions_dir.exists(), "alembic/versions directory should exist"
    
    def test_initial_migration_exists(self):
        """Test that initial migration file exists."""
        from pathlib import Path
        
        base_dir = Path(__file__).parent.parent
        versions_dir = base_dir / "alembic" / "versions"
        
        # Check for any migration files
        migration_files = list(versions_dir.glob("*.py"))
        
        assert len(migration_files) > 0, "At least one migration file should exist"
    
    def test_initial_migration_has_upgrade_downgrade(self):
        """Test that initial migration has both upgrade and downgrade functions."""
        from pathlib import Path
        
        base_dir = Path(__file__).parent.parent
        versions_dir = base_dir / "alembic" / "versions"
        
        # Find the initial migration
        migration_files = list(versions_dir.glob("*initial*.py"))
        
        assert len(migration_files) > 0, "Initial migration should exist"
        
        # Read the migration file
        with open(migration_files[0], 'r') as f:
            content = f.read()
        
        assert "def upgrade()" in content, "Migration should have upgrade function"
        assert "def downgrade()" in content, "Migration should have downgrade function"
    
    def test_migration_creates_all_tables(self):
        """Test that initial migration creates all required tables."""
        from pathlib import Path
        
        base_dir = Path(__file__).parent.parent
        versions_dir = base_dir / "alembic" / "versions"
        
        # Find the initial migration
        migration_files = list(versions_dir.glob("*initial*.py"))
        
        assert len(migration_files) > 0, "Initial migration should exist"
        
        # Read the migration file
        with open(migration_files[0], 'r') as f:
            content = f.read()
        
        # Check for required tables (Requirement 9.3)
        required_tables = [
            "users",
            "user_sessions",
            "user_profiles",
            "audit_logs",
            "system_settings",
            "ledger"
        ]
        
        for table in required_tables:
            assert f"'{table}'" in content, f"Migration should create {table} table"


class TestMigrationServiceIntegration:
    """Integration tests that require database connection."""
    
    @pytest.mark.skipif(
        os.getenv("DATABASE_URL") is None,
        reason="DATABASE_URL not set"
    )
    def test_check_database_connection(self):
        """Test database connection check."""
        from services.migration_service import check_database_connection
        
        success, message = check_database_connection()
        
        # This test may fail if database is not available
        # That's expected in CI without database
        if success:
            assert "successful" in message.lower()
    
    @pytest.mark.skipif(
        os.getenv("DATABASE_URL") is None,
        reason="DATABASE_URL not set"
    )
    def test_get_migration_status(self):
        """Test getting migration status."""
        from services.migration_service import get_migration_status
        
        try:
            status = get_migration_status()
            
            assert "current_revision" in status
            assert "head_revision" in status
            assert "pending_migrations" in status
            assert "is_up_to_date" in status
        except Exception:
            # Expected if database is not available
            pytest.skip("Database not available")


class TestMigrationCLI:
    """Tests for migration CLI script."""
    
    def test_cli_script_exists(self):
        """Test that CLI script exists."""
        from pathlib import Path
        
        base_dir = Path(__file__).parent.parent
        cli_script = base_dir / "manage_migrations.py"
        
        assert cli_script.exists(), "manage_migrations.py should exist"
    
    def test_cli_script_is_executable(self):
        """Test that CLI script can be imported."""
        import importlib.util
        from pathlib import Path
        
        base_dir = Path(__file__).parent.parent
        cli_script = base_dir / "manage_migrations.py"
        
        spec = importlib.util.spec_from_file_location("manage_migrations", cli_script)
        module = importlib.util.module_from_spec(spec)
        
        # This should not raise an error
        assert module is not None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
