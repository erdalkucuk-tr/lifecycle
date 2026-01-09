"""Add missing columns to analysis_history

Revision ID: 20241220_add_analysis_columns
Revises: 20241218_000000_001_initial_schema
Create Date: 2025-12-20
"""


# revision identifiers
_revision = "20241220_add_analysis_columns"
_down_revision = "001"
_branch_labels = None
_depends_on = None


def upgrade() -> None:
    """Automated docstring for upgrade."""
    # Add level column if not exists
    op.execute(
        """
        DO $$ BEGIN
            ALTER TABLE analysis_history ADD COLUMN level VARCHAR(20);
        EXCEPTION
            WHEN duplicate_column THEN NULL;
        END $$;
    """
    )

    # Add message column if not exists
    op.execute(
        """
        DO $$ BEGIN
            ALTER TABLE analysis_history ADD COLUMN message TEXT;
        EXCEPTION
            WHEN duplicate_column THEN NULL;
        END $$;
    """
    )

    # Create index on level
    op.execute(
        """
        CREATE INDEX IF NOT EXISTS ix_analysis_history_level ON analysis_history(level);
    """
    )


def downgrade() -> None:
    """Automated docstring for downgrade."""
    op.execute("DROP INDEX IF EXISTS ix_analysis_history_level;")
    op.execute("ALTER TABLE analysis_history DROP COLUMN IF EXISTS level;")
    op.execute("ALTER TABLE analysis_history DROP COLUMN IF EXISTS message;")