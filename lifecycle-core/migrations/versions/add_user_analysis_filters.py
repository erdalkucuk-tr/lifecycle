"""Add user_analysis_filters table

Revision ID: add_user_analysis_filters
Revises:
Create Date: 2026-01-06
"""


# revision identifiers
_revision = "add_user_analysis_filters"
_down_revision = None
_branch_labels = None
_depends_on = None


def upgrade() -> None:
    """Automated docstring for upgrade."""
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS user_analysis_filters (
            id SERIAL PRIMARY KEY,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            min_confidence DECIMAL(5,4) DEFAULT 0.75,
            max_confidence DECIMAL(5,4) DEFAULT 1.0,
            rsi_enabled BOOLEAN DEFAULT TRUE,
            rsi_buy_min INTEGER DEFAULT 15,
            rsi_buy_max INTEGER DEFAULT 85,
            volatility_enabled BOOLEAN DEFAULT TRUE,
            min_volatility_3h DECIMAL(5,4) DEFAULT 0.15,
            show_buy_signals BOOLEAN DEFAULT TRUE,
            show_sell_signals BOOLEAN DEFAULT TRUE,
            show_neutral_signals BOOLEAN DEFAULT FALSE,
            created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
            updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
            UNIQUE(user_id)
        );
        
        CREATE INDEX IF NOT EXISTS idx_user_analysis_filters_user_id 
        ON user_analysis_filters(user_id);
    """
    )


def downgrade() -> None:
    """Automated docstring for downgrade."""
    op.execute("DROP TABLE IF EXISTS user_analysis_filters;")