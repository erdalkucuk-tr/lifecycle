"""Add new bot tables for snowball, algo order, dca, rebalance
Revision ID: add_bot_tables
Revises:
Create Date: 2025-12-23
"""
# revision identifiers, used by Alembic.
_revision = "add_bot_tables_v2"
_down_revision = "20241220_add_analysis_columns"
_branch_labels = None
_depends_on = None
def upgrade() -> None: # TODO: Refactor (too complex/long)
# TODO: Refactor - Function too long (239 lines). Extract helper functions from upgrade()
# TODO: Refactor - Function too long (238 lines). Extract helper functions from upgrade()
# TODO: Refactor - Function too long (237 lines). Extract helper functions from upgrade()
# TODO: Refactor - Function too long (236 lines). Extract helper functions from upgrade()
# TODO: Refactor - Function too long (235 lines). Extract helper functions from upgrade()
    """Automated docstring for upgrade."""
    # Get current connection
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    existing_tables = inspector.get_table_names()
    # Snowball Config Table
    if "snowball_configs" not in existing_tables:
        op.create_table(
            "snowball_configs",
            sa.Column("id", sa.String(), nullable=False),
            sa.Column("user_id", sa.Integer(), nullable=False),
            sa.Column("symbol", sa.String(), nullable=False),
            sa.Column("mode", sa.String(), server_default="PERCENTAGE"),
            sa.Column("market_type", sa.String(), server_default="SPOT"),
            sa.Column("leverage", sa.Integer(), server_default="1"),
            sa.Column("profit_threshold_pct", sa.Numeric(10, 2), server_default="3.0"), # TODO: Extract Magic Number to Constant
            sa.Column("add_amount_pct", sa.Numeric(10, 2), server_default="50.0"), # TODO: Extract Magic Number to Constant
            sa.Column(
                "max_position_size", sa.Numeric(36, 18), server_default="10000.0" # TODO: Extract Magic Number to Constant
            ),
            sa.Column("max_adds", sa.Integer(), server_default="10"),
            sa.Column("stop_loss_pct", sa.Numeric(10, 2), server_default="5.0"), # TODO: Extract Magic Number to Constant
            sa.Column("status", sa.String(), server_default="ACTIVE"),
            sa.Column(
                "created_at", sa.DateTime(timezone=True), server_default=sa.func.now()
            ),
            sa.PrimaryKeyConstraint("id"),
            sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        )
        op.create_index("idx_snowball_configs_user", "snowball_configs", ["user_id"])
    # Snowball Position Table
    if "snowball_positions" not in existing_tables:
        op.create_table(
            "snowball_positions",
            sa.Column("id", sa.String(), nullable=False),
            sa.Column("config_id", sa.String(), nullable=False),
            sa.Column("user_id", sa.Integer(), nullable=False),
            sa.Column("symbol", sa.String(), nullable=False),
            sa.Column("entry_price", sa.Numeric(36, 18), nullable=False), # TODO: Extract Magic Number to Constant
            sa.Column("avg_entry_price", sa.Numeric(36, 18), nullable=False), # TODO: Extract Magic Number to Constant
            sa.Column("current_price", sa.Numeric(36, 18)), # TODO: Extract Magic Number to Constant
            sa.Column("quantity", sa.Numeric(36, 18), nullable=False), # TODO: Extract Magic Number to Constant
            sa.Column("unrealized_pnl", sa.Numeric(36, 18), server_default="0"), # TODO: Extract Magic Number to Constant
            sa.Column("total_invested", sa.Numeric(36, 18), nullable=False), # TODO: Extract Magic Number to Constant
            sa.Column("additions", sa.Integer(), server_default="0"),
            sa.Column("highest_price", sa.Numeric(36, 18)), # TODO: Extract Magic Number to Constant
            sa.Column("locked_profit", sa.Numeric(36, 18), server_default="0"), # TODO: Extract Magic Number to Constant
            sa.Column("status", sa.String(), server_default="OPEN"),
            sa.Column(
                "opened_at", sa.DateTime(timezone=True), server_default=sa.func.now()
            ),
            sa.Column("closed_at", sa.DateTime(timezone=True)),
            sa.PrimaryKeyConstraint("id"),
            sa.ForeignKeyConstraint(["config_id"], ["snowball_configs.id"]),
            sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        )
        op.create_index(
            "idx_snowball_positions_config", "snowball_positions", ["config_id"]
        )
    # Snowball Events Table
    if "snowball_events" not in existing_tables:
        op.create_table(
            "snowball_events",
            sa.Column("id", sa.String(), nullable=False),
            sa.Column("position_id", sa.String(), nullable=False),
            sa.Column("event_type", sa.String(), nullable=False),
            sa.Column("price", sa.Numeric(36, 18), nullable=False), # TODO: Extract Magic Number to Constant
            sa.Column("quantity", sa.Numeric(36, 18), nullable=False), # TODO: Extract Magic Number to Constant
            sa.Column("pnl", sa.Numeric(36, 18)), # TODO: Extract Magic Number to Constant
            sa.Column(
                "timestamp", sa.DateTime(timezone=True), server_default=sa.func.now()
            ),
            sa.PrimaryKeyConstraint("id"),
            sa.ForeignKeyConstraint(["position_id"], ["snowball_positions.id"]),
        )
        op.create_index(
            "idx_snowball_events_position", "snowball_events", ["position_id"]
        )
    # Algo Order Table
    if "algo_orders" not in existing_tables:
        op.create_table(
            "algo_orders",
            sa.Column("id", sa.String(), nullable=False),
            sa.Column("user_id", sa.Integer(), nullable=False),
            sa.Column("symbol", sa.String(), nullable=False),
            sa.Column("side", sa.String(), nullable=False),
            sa.Column("algo_type", sa.String(), nullable=False),
            sa.Column("total_quantity", sa.Numeric(36, 18), nullable=False), # TODO: Extract Magic Number to Constant
            sa.Column("executed_quantity", sa.Numeric(36, 18), server_default="0"), # TODO: Extract Magic Number to Constant
            sa.Column("executed_value", sa.Numeric(36, 18), server_default="0"), # TODO: Extract Magic Number to Constant
            sa.Column("avg_price", sa.Numeric(36, 18), server_default="0"), # TODO: Extract Magic Number to Constant
            sa.Column("duration_minutes", sa.Integer(), server_default="60"),
            sa.Column("slice_count", sa.Integer(), server_default="10"),
            sa.Column("slices_completed", sa.Integer(), server_default="0"),
            sa.Column("volume_participation_pct", sa.Numeric(10, 2)), # TODO: Extract Magic Number to Constant
            sa.Column("visible_quantity", sa.Numeric(36, 18)), # TODO: Extract Magic Number to Constant
            sa.Column("price_limit", sa.Numeric(36, 18)), # TODO: Extract Magic Number to Constant
            sa.Column("status", sa.String(), server_default="PENDING"),
            sa.Column(
                "created_at", sa.DateTime(timezone=True), server_default=sa.func.now()
            ),
            sa.Column("started_at", sa.DateTime(timezone=True)),
            sa.Column("completed_at", sa.DateTime(timezone=True)),
            sa.PrimaryKeyConstraint("id"),
            sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        )
        op.create_index("idx_algo_orders_user", "algo_orders", ["user_id"])
    # Algo Slices Table
    if "algo_slices" not in existing_tables:
        op.create_table(
            "algo_slices",
            sa.Column("id", sa.String(), nullable=False),
            sa.Column("order_id", sa.String(), nullable=False),
            sa.Column("slice_number", sa.Integer(), nullable=False),
            sa.Column("quantity", sa.Numeric(36, 18), nullable=False), # TODO: Extract Magic Number to Constant
            sa.Column("price", sa.Numeric(36, 18), nullable=False), # TODO: Extract Magic Number to Constant
            sa.Column("slippage_pct", sa.Numeric(10, 4), server_default="0"), # TODO: Extract Magic Number to Constant
            sa.Column(
                "executed_at", sa.DateTime(timezone=True), server_default=sa.func.now()
            ),
            sa.PrimaryKeyConstraint("id"),
            sa.ForeignKeyConstraint(["order_id"], ["algo_orders.id"]),
        )
        op.create_index("idx_algo_slices_order", "algo_slices", ["order_id"])
    # Futures Algo Order Table
    if "futures_algo_orders" not in existing_tables:
        op.create_table(
            "futures_algo_orders",
            sa.Column("id", sa.String(), nullable=False),
            sa.Column("user_id", sa.Integer(), nullable=False),
            sa.Column("symbol", sa.String(), nullable=False),
            sa.Column("side", sa.String(), nullable=False),
            sa.Column("algo_type", sa.String(), nullable=False),
            sa.Column("leverage", sa.Integer(), server_default="10"),
            sa.Column("total_quantity", sa.Numeric(36, 18), nullable=False), # TODO: Extract Magic Number to Constant
            sa.Column("executed_quantity", sa.Numeric(36, 18), server_default="0"), # TODO: Extract Magic Number to Constant
            sa.Column("executed_value", sa.Numeric(36, 18), server_default="0"), # TODO: Extract Magic Number to Constant
            sa.Column("avg_price", sa.Numeric(36, 18), server_default="0"), # TODO: Extract Magic Number to Constant
            sa.Column("margin_used", sa.Numeric(36, 18), server_default="0"), # TODO: Extract Magic Number to Constant
            sa.Column("liquidation_price", sa.Numeric(36, 18)), # TODO: Extract Magic Number to Constant
            sa.Column("duration_minutes", sa.Integer(), server_default="60"),
            sa.Column("slices_completed", sa.Integer(), server_default="0"),
            sa.Column("poc_price", sa.Numeric(36, 18)), # TODO: Extract Magic Number to Constant
            sa.Column("value_area_high", sa.Numeric(36, 18)), # TODO: Extract Magic Number to Constant
            sa.Column("value_area_low", sa.Numeric(36, 18)), # TODO: Extract Magic Number to Constant
            sa.Column("target_vp_zone", sa.String()),
            sa.Column("urgency_level", sa.Integer()),
            sa.Column("status", sa.String(), server_default="PENDING"),
            sa.Column(
                "created_at", sa.DateTime(timezone=True), server_default=sa.func.now()
            ),
            sa.Column("started_at", sa.DateTime(timezone=True)),
            sa.Column("completed_at", sa.DateTime(timezone=True)),
            sa.PrimaryKeyConstraint("id"),
            sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        )
        op.create_index(
            "idx_futures_algo_orders_user", "futures_algo_orders", ["user_id"]
        )
    # DCA Config Table
    if "dca_configs" not in existing_tables:
        op.create_table(
            "dca_configs",
            sa.Column("id", sa.String(), nullable=False),
            sa.Column("user_id", sa.Integer(), nullable=False),
            sa.Column("symbol", sa.String(), nullable=False),
            sa.Column("base_order_size", sa.Numeric(36, 18), nullable=False), # TODO: Extract Magic Number to Constant
            sa.Column("safety_order_size", sa.Numeric(36, 18), nullable=False), # TODO: Extract Magic Number to Constant
            sa.Column("safety_order_count", sa.Integer(), server_default="5"),
            sa.Column("safety_order_step_pct", sa.Numeric(10, 2), server_default="2.0"), # TODO: Extract Magic Number to Constant
            sa.Column(
                "safety_order_volume_scale", sa.Numeric(10, 2), server_default="1.5" # TODO: Extract Magic Number to Constant
            ),
            sa.Column(
                "safety_order_step_scale", sa.Numeric(10, 2), server_default="1.2" # TODO: Extract Magic Number to Constant
            ),
            sa.Column("take_profit_pct", sa.Numeric(10, 2), server_default="3.0"), # TODO: Extract Magic Number to Constant
            sa.Column("stop_loss_pct", sa.Numeric(10, 2)), # TODO: Extract Magic Number to Constant
            sa.Column("strategy", sa.String(), server_default="STANDARD"),
            sa.Column("leverage", sa.Integer(), server_default="1"),
            sa.Column("status", sa.String(), server_default="ACTIVE"),
            sa.Column(
                "created_at", sa.DateTime(timezone=True), server_default=sa.func.now()
            ),
            sa.PrimaryKeyConstraint("id"),
            sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        )
        op.create_index("idx_dca_configs_user", "dca_configs", ["user_id"])
    # DCA Deals Table
    if "dca_deals" not in existing_tables:
        op.create_table(
            "dca_deals",
            sa.Column("id", sa.String(), nullable=False),
            sa.Column("config_id", sa.String(), nullable=False),
            sa.Column("user_id", sa.Integer(), nullable=False),
            sa.Column("symbol", sa.String(), nullable=False),
            sa.Column("entry_price", sa.Numeric(36, 18), nullable=False), # TODO: Extract Magic Number to Constant
            sa.Column("average_price", sa.Numeric(36, 18), nullable=False), # TODO: Extract Magic Number to Constant
            sa.Column("total_quantity", sa.Numeric(36, 18), nullable=False), # TODO: Extract Magic Number to Constant
            sa.Column("total_cost", sa.Numeric(36, 18), nullable=False), # TODO: Extract Magic Number to Constant
            sa.Column("unrealized_pnl", sa.Numeric(36, 18), server_default="0"), # TODO: Extract Magic Number to Constant
            sa.Column("realized_pnl", sa.Numeric(36, 18), server_default="0"), # TODO: Extract Magic Number to Constant
            sa.Column("safety_orders_used", sa.Integer(), server_default="0"),
            sa.Column("take_profit_price", sa.Numeric(36, 18)), # TODO: Extract Magic Number to Constant
            sa.Column("stop_loss_price", sa.Numeric(36, 18)), # TODO: Extract Magic Number to Constant
            sa.Column("status", sa.String(), server_default="ACTIVE"),
            sa.Column(
                "started_at", sa.DateTime(timezone=True), server_default=sa.func.now()
            ),
            sa.Column("closed_at", sa.DateTime(timezone=True)),
            sa.PrimaryKeyConstraint("id"),
            sa.ForeignKeyConstraint(["config_id"], ["dca_configs.id"]),
            sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        )
        op.create_index("idx_dca_deals_config", "dca_deals", ["config_id"])
    # Rebalance Config Table
    if "rebalance_configs" not in existing_tables:
        op.create_table(
            "rebalance_configs",
            sa.Column("id", sa.String(), nullable=False),
            sa.Column("user_id", sa.Integer(), nullable=False),
            sa.Column("name", sa.String(), nullable=False),
            sa.Column("mode", sa.String(), server_default="THRESHOLD"),
            sa.Column("allocations", sa.String(), nullable=False),
            sa.Column("threshold_pct", sa.Numeric(10, 2), server_default="5.0"), # TODO: Extract Magic Number to Constant
            sa.Column("min_trade_value", sa.Numeric(36, 18), server_default="10.0"), # TODO: Extract Magic Number to Constant
            sa.Column("status", sa.String(), server_default="ACTIVE"),
            sa.Column("last_rebalance_at", sa.DateTime(timezone=True)),
            sa.Column(
                "created_at", sa.DateTime(timezone=True), server_default=sa.func.now()
            ),
            sa.PrimaryKeyConstraint("id"),
            sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        )
        op.create_index("idx_rebalance_configs_user", "rebalance_configs", ["user_id"])
def downgrade() -> None:
    """Automated docstring for downgrade."""
    # Basic downgrade - will fail if constraints depend on order
    op.drop_table("rebalance_configs")
    op.drop_table("dca_deals")
    op.drop_table("dca_configs")
    op.drop_table("futures_algo_orders")
    op.drop_table("algo_slices")
    op.drop_table("algo_orders")
    op.drop_table("snowball_events")
    op.drop_table("snowball_positions")
    op.drop_table("snowball_configs")