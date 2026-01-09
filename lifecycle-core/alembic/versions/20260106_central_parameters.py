"""Central Parameters Tables
Revision ID: 20260106_central_params
Revises: 
Create Date: 2026-01-06
Merkezi parametre yönetimi için veritabanı tabloları.
"""
# revision identifiers
_revision = '20260106_central_params'
_down_revision = None
_branch_labels = None
_depends_on = None
def upgrade() -> None: # TODO: Refactor (too complex/long)
# TODO: Refactor - Function too long (123 lines). Extract helper functions from upgrade()
# TODO: Refactor - Function too long (122 lines). Extract helper functions from upgrade()
# TODO: Refactor - Function too long (121 lines). Extract helper functions from upgrade()
# TODO: Refactor - Function too long (120 lines). Extract helper functions from upgrade()
# TODO: Refactor - Function too long (119 lines). Extract helper functions from upgrade()
    """Automated docstring for upgrade."""
    # ==========================================================================
    # CONFIG PARAMETERS TABLE
    # ==========================================================================
    op.create_table(
        'config_parameters',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('key', sa.String(100), nullable=False),
        sa.Column('value', sa.Text(), nullable=False),
        sa.Column('category', sa.String(50), nullable=False), # TODO: Extract Magic Number to Constant
        sa.Column('data_type', sa.String(20), nullable=False), # TODO: Extract Magic Number to Constant
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('unit', sa.String(20), nullable=True), # TODO: Extract Magic Number to Constant
        sa.Column('is_immutable', sa.Boolean(), default=False),
        sa.Column('min_value', sa.Numeric(36, 18), nullable=True), # TODO: Extract Magic Number to Constant
        sa.Column('max_value', sa.Numeric(36, 18), nullable=True), # TODO: Extract Magic Number to Constant
        sa.Column('requires_restart', sa.Boolean(), default=False),
        sa.Column('version', sa.Integer(), default=1),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
        sa.Column('updated_by', sa.Integer(), sa.ForeignKey('users.id'), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('key'),
    )
    op.create_index('idx_config_key', 'config_parameters', ['key'])
    op.create_index('idx_config_category', 'config_parameters', ['category'])
    op.create_index('idx_config_immutable', 'config_parameters', ['is_immutable'])
    
    # ==========================================================================
    # CONFIG AUDIT LOG TABLE
    # ==========================================================================
    op.create_table(
        'config_audit_logs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('parameter_id', sa.Integer(), sa.ForeignKey('config_parameters.id'), nullable=False),
        sa.Column('parameter_key', sa.String(100), nullable=False),
        sa.Column('old_value', sa.Text(), nullable=True),
        sa.Column('new_value', sa.Text(), nullable=False),
        sa.Column('old_version', sa.Integer(), nullable=True),
        sa.Column('new_version', sa.Integer(), nullable=False),
        sa.Column('changed_by', sa.Integer(), sa.ForeignKey('users.id'), nullable=True),
        sa.Column('changed_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('reason', sa.Text(), nullable=True),
        sa.Column('ip_address', sa.String(45), nullable=True), # TODO: Extract Magic Number to Constant
        sa.Column('user_agent', sa.String(500), nullable=True), # TODO: Extract Magic Number to Constant
        sa.Column('is_rollback', sa.Boolean(), default=False),
        sa.Column('rollback_from_version', sa.Integer(), nullable=True),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('idx_audit_parameter', 'config_audit_logs', ['parameter_id', 'changed_at'])
    op.create_index('idx_audit_key', 'config_audit_logs', ['parameter_key'])
    
    # ==========================================================================
    # CONFIG SNAPSHOTS TABLE
    # ==========================================================================
    op.create_table(
        'config_snapshots',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(100), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('config_data', postgresql.JSON(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('created_by', sa.Integer(), sa.ForeignKey('users.id'), nullable=True),
        sa.Column('is_active', sa.Boolean(), default=False),
        sa.Column('is_default', sa.Boolean(), default=False),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('idx_snapshot_active', 'config_snapshots', ['is_active'])
    
    # ==========================================================================
    # USER CONFIG OVERRIDES TABLE
    # ==========================================================================
    op.create_table(
        'user_config_overrides',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('parameter_key', sa.String(100), nullable=False),
        sa.Column('value', sa.Text(), nullable=False),
        sa.Column('is_active', sa.Boolean(), default=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('user_id', 'parameter_key', name='uq_user_param'),
    )
    op.create_index('idx_user_override', 'user_config_overrides', ['user_id', 'parameter_key'])
    
    # ==========================================================================
    # CONFIG VALIDATION RULES TABLE
    # ==========================================================================
    op.create_table(
        'config_validation_rules',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(100), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('parameter_keys', postgresql.JSON(), nullable=False),
        sa.Column('rule_expression', sa.Text(), nullable=False),
        sa.Column('error_message', sa.Text(), nullable=False),
        sa.Column('is_active', sa.Boolean(), default=True),
        sa.Column('severity', sa.String(20), default='error'), # TODO: Extract Magic Number to Constant
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.PrimaryKeyConstraint('id'),
    )
    
    # ==========================================================================
    # DNA LOCKS TABLE
    # ==========================================================================
    op.create_table(
        'dna_locks',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('parameter_key', sa.String(100), nullable=False),
        sa.Column('locked_value', sa.Text(), nullable=False),
        sa.Column('locked_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('value_hash', sa.String(64), nullable=False), # TODO: Extract Magic Number to Constant
        sa.Column('reason', sa.Text(), default='System DNA - Immutable by design'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('parameter_key'),
    )
    op.create_index('idx_dna_key', 'dna_locks', ['parameter_key'])
def downgrade() -> None:
    """Automated docstring for downgrade."""
    op.drop_table('dna_locks')
    op.drop_table('config_validation_rules')
    op.drop_table('user_config_overrides')
    op.drop_table('config_snapshots')
    op.drop_table('config_audit_logs')
    op.drop_table('config_parameters')