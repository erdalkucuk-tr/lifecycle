"""Fix database schema issues # TODO: Clean up frustration markers
Revision ID: 20260107_fix_schema_issues
Revises: 20260106_system_config_table
Create Date: 2026-01-07
Fixes:
- Add current_price column to analysis_history
- Add execution_id and missing columns to trade_executions
- Add totp_backup_codes and risk_level to user_profiles
- Fix analysis_history primary key for TimescaleDB hypertable
- Add missing tables: compliance_reports, analysis_logs
- Fix bot_decision_logs created_at column
"""
# revision identifiers, used by Alembic.
_revision = "20260107_fix_schema_issues"
_down_revision = "20260106_config"
_branch_labels = None
_depends_on = None
def upgrade() -> None: # TODO: Refactor (too complex/long)
# TODO: Refactor - Function too long (317 lines). Extract helper functions from upgrade()
# TODO: Refactor - Function too long (316 lines). Extract helper functions from upgrade()
# TODO: Refactor - Function too long (315 lines). Extract helper functions from upgrade()
# TODO: Refactor - Function too long (314 lines). Extract helper functions from upgrade()
# TODO: Refactor - Function too long (313 lines). Extract helper functions from upgrade()
    """Automated docstring for upgrade."""
    # =========================================================================
    # Fix analysis_history table
    # =========================================================================
    
    # Add current_price column if not exists
    op.execute(
        """
        DO $$ BEGIN
            ALTER TABLE analysis_history ADD COLUMN current_price NUMERIC(36, 18);
        EXCEPTION
            WHEN duplicate_column THEN NULL;
        END $$;
    """
    )
    
    # Fix primary key to include created_at for TimescaleDB hypertable
    # Note: This only applies if the table is not already a hypertable
    # If it's already a hypertable, the primary key constraint is handled by TimescaleDB
    op.execute(
        """
        DO $$ 
        BEGIN
            -- Only modify primary key if table is not a hypertable yet
            IF NOT EXISTS (
                SELECT 1 FROM timescaledb_information.hypertables 
                WHERE hypertable_name = 'analysis_history'
            ) THEN
                -- Check if primary key exists and doesn't include created_at
                IF EXISTS (
                    SELECT 1 FROM pg_constraint 
                    WHERE conname = 'analysis_history_pkey' 
                    AND conrelid = 'analysis_history'::regclass
                    AND NOT EXISTS (
                        SELECT 1 FROM pg_constraint c
                        JOIN pg_index i ON i.indexrelid = c.conindid
                        JOIN pg_attribute a ON a.attrelid = i.indrelid AND a.attnum = ANY(i.indkey)
                        WHERE c.conname = 'analysis_history_pkey'
                        AND a.attname = 'created_at'
                    )
                ) THEN
                    -- Drop existing primary key
                    ALTER TABLE analysis_history DROP CONSTRAINT analysis_history_pkey;
                    
                    -- Create composite primary key with id and created_at
                    ALTER TABLE analysis_history ADD CONSTRAINT analysis_history_pkey 
                        PRIMARY KEY (id, created_at);
                END IF;
            END IF;
        EXCEPTION
            WHEN duplicate_object THEN NULL;
            WHEN OTHERS THEN NULL; -- Ignore errors if table structure is different
        END $$;
    """
    )
    
    # =========================================================================
    # Fix trade_executions table
    # =========================================================================
    
    # Add execution_id column if not exists
    op.execute(
        """
        DO $$ BEGIN
            ALTER TABLE trade_executions ADD COLUMN execution_id VARCHAR(100);
        EXCEPTION
            WHEN duplicate_column THEN NULL;
        END $$;
    """
    )
    
    # Add signal_id column if not exists
    op.execute(
        """
        DO $$ BEGIN
            ALTER TABLE trade_executions ADD COLUMN signal_id VARCHAR(100);
        EXCEPTION
            WHEN duplicate_column THEN NULL;
        END $$;
    """
    )
    
    # Add commission_asset column if not exists
    op.execute(
        """
        DO $$ BEGIN
            ALTER TABLE trade_executions ADD COLUMN commission_asset VARCHAR(10);
        EXCEPTION
            WHEN duplicate_column THEN NULL;
        END $$;
    """
    )
    
    # Add realized_pnl column if not exists
    op.execute(
        """
        DO $$ BEGIN
            ALTER TABLE trade_executions ADD COLUMN realized_pnl NUMERIC(36, 18);
        EXCEPTION
            WHEN duplicate_column THEN NULL;
        END $$;
    """
    )
    
    # Add is_trailing_stop column if not exists
    op.execute(
        """
        DO $$ BEGIN
            ALTER TABLE trade_executions ADD COLUMN is_trailing_stop BOOLEAN DEFAULT FALSE;
        EXCEPTION
            WHEN duplicate_column THEN NULL;
        END $$;
    """
    )
    
    # Add status column if not exists
    op.execute(
        """
        DO $$ BEGIN
            ALTER TABLE trade_executions ADD COLUMN status VARCHAR(20);
        EXCEPTION
            WHEN duplicate_column THEN NULL;
        END $$;
    """
    )
    
    # Add binance_order_id column if not exists
    op.execute(
        """
        DO $$ BEGIN
            ALTER TABLE trade_executions ADD COLUMN binance_order_id BIGINT;
        EXCEPTION
            WHEN duplicate_column THEN NULL;
        END $$;
    """
    )
    
    # Rename timestamp to time if timestamp exists and time doesn't
    op.execute(
        """
        DO $$ 
        BEGIN
            IF EXISTS (
                SELECT 1 FROM information_schema.columns 
                WHERE table_name = 'trade_executions' 
                AND column_name = 'timestamp'
            ) AND NOT EXISTS (
                SELECT 1 FROM information_schema.columns 
                WHERE table_name = 'trade_executions' 
                AND column_name = 'time'
            ) THEN
                ALTER TABLE trade_executions RENAME COLUMN timestamp TO time;
            END IF;
        END $$;
    """
    )
    
    # Rename fee to commission if fee exists and commission doesn't
    op.execute(
        """
        DO $$ 
        BEGIN
            IF EXISTS (
                SELECT 1 FROM information_schema.columns 
                WHERE table_name = 'trade_executions' 
                AND column_name = 'fee'
            ) AND NOT EXISTS (
                SELECT 1 FROM information_schema.columns 
                WHERE table_name = 'trade_executions' 
                AND column_name = 'commission'
            ) THEN
                ALTER TABLE trade_executions RENAME COLUMN fee TO commission;
            END IF;
        END $$;
    """
    )
    
    # Rename fee_asset to commission_asset if fee_asset exists
    op.execute(
        """
        DO $$ 
        BEGIN
            IF EXISTS (
                SELECT 1 FROM information_schema.columns 
                WHERE table_name = 'trade_executions' 
                AND column_name = 'fee_asset'
            ) AND NOT EXISTS (
                SELECT 1 FROM information_schema.columns 
                WHERE table_name = 'trade_executions' 
                AND column_name = 'commission_asset'
            ) THEN
                ALTER TABLE trade_executions RENAME COLUMN fee_asset TO commission_asset;
            END IF;
        END $$;
    """
    )
    
    # Rename pnl to realized_pnl if pnl exists and realized_pnl doesn't
    op.execute(
        """
        DO $$ 
        BEGIN
            IF EXISTS (
                SELECT 1 FROM information_schema.columns 
                WHERE table_name = 'trade_executions' 
                AND column_name = 'pnl'
            ) AND NOT EXISTS (
                SELECT 1 FROM information_schema.columns 
                WHERE table_name = 'trade_executions' 
                AND column_name = 'realized_pnl'
            ) THEN
                ALTER TABLE trade_executions RENAME COLUMN pnl TO realized_pnl;
            END IF;
        END $$;
    """
    )
    
    # =========================================================================
    # Fix user_profiles table
    # =========================================================================
    
    # Add totp_backup_codes column if not exists
    op.execute(
        """
        DO $$ BEGIN
            ALTER TABLE user_profiles ADD COLUMN totp_backup_codes TEXT;
        EXCEPTION
            WHEN duplicate_column THEN NULL;
        END $$;
    """
    )
    
    # Add risk_level column if not exists
    op.execute(
        """
        DO $$ BEGIN
            ALTER TABLE user_profiles ADD COLUMN risk_level VARCHAR(20) DEFAULT 'medium';
        EXCEPTION
            WHEN duplicate_column THEN NULL;
        END $$;
    """
    )
    
    # =========================================================================
    # Fix bot_decision_logs table
    # =========================================================================
    
    # Add created_at column if it doesn't exist (rename _timestamp if needed)
    op.execute(
        """
        DO $$ 
        BEGIN
            -- If _timestamp exists but created_at doesn't, rename it
            IF EXISTS (
                SELECT 1 FROM information_schema.columns 
                WHERE table_name = 'bot_decision_logs' 
                AND column_name = '_timestamp'
            ) AND NOT EXISTS (
                SELECT 1 FROM information_schema.columns 
                WHERE table_name = 'bot_decision_logs' 
                AND column_name = 'created_at'
            ) THEN
                ALTER TABLE bot_decision_logs RENAME COLUMN _timestamp TO created_at;
            -- If neither exists, add created_at
            ELSIF NOT EXISTS (
                SELECT 1 FROM information_schema.columns 
                WHERE table_name = 'bot_decision_logs' 
                AND column_name = 'created_at'
            ) THEN
                ALTER TABLE bot_decision_logs ADD COLUMN created_at TIMESTAMPTZ DEFAULT NOW();
            END IF;
        END $$;
    """
    )
    
    # =========================================================================
    # Create missing tables
    # =========================================================================
    
    # Create compliance_reports table if not exists
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS compliance_reports (
            report_id VARCHAR(100) PRIMARY KEY,
            report_type VARCHAR(50) NOT NULL,
            generated_at TIMESTAMP NOT NULL,
            status VARCHAR(20) NOT NULL,
            compliance_score FLOAT,
            evidence_data JSONB,
            pdf_path VARCHAR(500),
            signed_by VARCHAR(100)
        );
    """
    )
    
    # Create analysis_logs table if not exists
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS analysis_logs (
            id SERIAL PRIMARY KEY,
            level VARCHAR(20) NOT NULL,
            component VARCHAR(100) NOT NULL,
            message TEXT NOT NULL,
            symbol VARCHAR(20),
            trace_id VARCHAR(100),
            created_at TIMESTAMPTZ DEFAULT NOW()
        );
        
        CREATE INDEX IF NOT EXISTS idx_analysis_logs_level ON analysis_logs(level);
        CREATE INDEX IF NOT EXISTS idx_analysis_logs_component ON analysis_logs(component);
        CREATE INDEX IF NOT EXISTS idx_analysis_logs_created_at ON analysis_logs(created_at DESC);
    """
    )
def downgrade() -> None:
    """Automated docstring for downgrade."""
    # Remove added columns (optional - can be left empty for safety)
    pass