"""Add missing real money and billing tables
Revision ID: 20251230_add_real_money_tables
Revises: add_bot_tables_v2
Create Date: 2025-12-30
"""
# revision identifiers, used by Alembic.
_revision = "20251230_add_real_money_tables"
_down_revision = "add_bot_tables_v2"
_branch_labels = None
_depends_on = None
def upgrade() -> None: # TODO: Refactor (too complex/long)
# TODO: Refactor - Function too long (280 lines). Extract helper functions from upgrade()
# TODO: Refactor - Function too long (279 lines). Extract helper functions from upgrade()
# TODO: Refactor - Function too long (278 lines). Extract helper functions from upgrade()
# TODO: Refactor - Function too long (277 lines). Extract helper functions from upgrade()
# TODO: Refactor - Function too long (276 lines). Extract helper functions from upgrade()
    """Automated docstring for upgrade."""
    # 1. Trade Execution Table
    op.create_table(
        "trade_executions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("symbol", sa.String(), nullable=False),
        sa.Column("side", sa.String(), nullable=False),
        sa.Column("order_type", sa.String(), server_default="MARKET"),
        sa.Column("quantity", sa.Numeric(36, 18), nullable=False), # TODO: Extract Magic Number to Constant
        sa.Column("price", sa.Numeric(36, 18), nullable=False), # TODO: Extract Magic Number to Constant
        sa.Column("cost", sa.Numeric(36, 18), nullable=False), # TODO: Extract Magic Number to Constant
        sa.Column("fee", sa.Numeric(36, 18), server_default="0"), # TODO: Extract Magic Number to Constant
        sa.Column("fee_asset", sa.String(), server_default="USDT"),
        sa.Column("pnl", sa.Numeric(36, 18), nullable=True), # TODO: Extract Magic Number to Constant
        sa.Column("pnl_pct", sa.Numeric(10, 2), nullable=True), # TODO: Extract Magic Number to Constant
        sa.Column("strategy_name", sa.String(), nullable=True),
        sa.Column(
            "timestamp", sa.DateTime(timezone=True), server_default=sa.text("now()")
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_trade_executions_id"), "trade_executions", ["id"], unique=False
    )
    op.create_index(
        op.f("ix_trade_executions_symbol"), "trade_executions", ["symbol"], unique=False
    )
    op.create_index(
        op.f("ix_trade_executions_user_id"),
        "trade_executions",
        ["user_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_trade_executions_timestamp"),
        "trade_executions",
        ["timestamp"],
        unique=False,
    )
    # 2. Active Positions Table
    op.create_table(
        "active_positions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("symbol", sa.String(), nullable=False),
        sa.Column("side", sa.String(), nullable=False),
        sa.Column("quantity", sa.Numeric(36, 18), nullable=False), # TODO: Extract Magic Number to Constant
        sa.Column("entry_price", sa.Numeric(36, 18), nullable=False), # TODO: Extract Magic Number to Constant
        sa.Column("stop_loss", sa.Numeric(36, 18), nullable=True), # TODO: Extract Magic Number to Constant
        sa.Column("take_profit", sa.Numeric(36, 18), nullable=True), # TODO: Extract Magic Number to Constant
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("symbol"),
    )
    op.create_index(
        op.f("ix_active_positions_id"), "active_positions", ["id"], unique=False
    )
    op.create_index(
        op.f("ix_active_positions_user_id"),
        "active_positions",
        ["user_id"],
        unique=False,
    )
    # 3. Order History Table
    op.create_table(
        "order_history",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("order_uid", sa.String(), nullable=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("symbol", sa.String(), nullable=False),
        sa.Column("side", sa.String(), nullable=False),
        sa.Column("order_type", sa.String(), nullable=False),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("quantity", sa.Numeric(36, 18), nullable=False), # TODO: Extract Magic Number to Constant
        sa.Column("price", sa.Numeric(36, 18), nullable=True), # TODO: Extract Magic Number to Constant
        sa.Column("avg_price", sa.Numeric(36, 18), nullable=True), # TODO: Extract Magic Number to Constant
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_order_history_id"), "order_history", ["id"], unique=False)
    op.create_index(
        op.f("ix_order_history_order_uid"), "order_history", ["order_uid"], unique=True
    )
    op.create_index(
        op.f("ix_order_history_symbol"), "order_history", ["symbol"], unique=False
    )
    op.create_index(
        op.f("ix_order_history_user_id"), "order_history", ["user_id"], unique=False
    )
    # 4. Subscriptions Table
    op.create_table(
        "subscriptions",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("tier", sa.String(), nullable=False),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("billing_cycle", sa.String(), server_default="monthly"),
        sa.Column("current_period_start", sa.DateTime(timezone=True), nullable=True),
        sa.Column("current_period_end", sa.DateTime(timezone=True), nullable=True),
        sa.Column("cancel_at_period_end", sa.Boolean(), server_default="false"),
        sa.Column("trial_end", sa.DateTime(timezone=True), nullable=True),
        sa.Column("stripe_subscription_id", sa.String(), nullable=True),
        sa.Column("stripe_customer_id", sa.String(), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id"),
    )
    op.create_index(
        op.f("ix_subscriptions_user_id"), "subscriptions", ["user_id"], unique=True
    )
    # 5. Billing Usage Table
    op.create_table(
        "billing_usage",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("day", sa.DateTime(timezone=True), nullable=False),
        sa.Column("trades_count", sa.Integer(), server_default="0"),
        sa.Column("api_calls_count", sa.Integer(), server_default="0"),
        sa.Column("ai_analysis_count", sa.Integer(), server_default="0"),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_user_day", "billing_usage", ["user_id", "day"], unique=True)
    op.create_index(
        op.f("ix_billing_usage_user_id"), "billing_usage", ["user_id"], unique=False
    )
    # 6. Invoices Table
    op.create_table(
        "invoices",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("subscription_id", sa.String(), nullable=False),
        sa.Column("amount", sa.Numeric(10, 2), nullable=False), # TODO: Extract Magic Number to Constant
        sa.Column("currency", sa.String(), server_default="USD"),
        sa.Column("status", sa.String(), server_default="PENDING"),
        sa.Column("stripe_invoice_id", sa.String(), nullable=True),
        sa.Column("paid_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")
        ),
        sa.ForeignKeyConstraint(
            ["subscription_id"],
            ["subscriptions.id"],
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_invoices_user_id"), "invoices", ["user_id"], unique=False)
    # 7. Grid Bot Tables
    op.create_table(
        "grid_bots",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("symbol", sa.String(), nullable=False),
        sa.Column("status", sa.String(), server_default="RUNNING"),
        sa.Column("config", sa.String(), nullable=False),
        sa.Column("total_investment", sa.Numeric(36, 18), nullable=True), # TODO: Extract Magic Number to Constant
        sa.Column("realized_pnl", sa.Numeric(36, 18), server_default="0"), # TODO: Extract Magic Number to Constant
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_grid_bots_user_id"), "grid_bots", ["user_id"], unique=False
    )
    op.create_table(
        "grid_orders",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("grid_id", sa.String(), nullable=False),
        sa.Column("price", sa.Numeric(36, 18), nullable=False), # TODO: Extract Magic Number to Constant
        sa.Column("quantity", sa.Numeric(36, 18), nullable=False), # TODO: Extract Magic Number to Constant
        sa.Column("side", sa.String(), nullable=False),
        sa.Column("status", sa.String(), server_default="PENDING"),
        sa.Column("filled_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")
        ),
        sa.ForeignKeyConstraint(
            ["grid_id"],
            ["grid_bots.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_grid_orders_grid_id"), "grid_orders", ["grid_id"], unique=False
    )
    # 8. Auto Invest Tables
    op.create_table(
        "auto_invest_plans",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("symbol", sa.String(), nullable=False),
        sa.Column("amount_per_interval", sa.Numeric(36, 18), nullable=False), # TODO: Extract Magic Number to Constant
        sa.Column("interval", sa.String(), nullable=False),
        sa.Column("strategy", sa.String(), server_default="FIXED"),
        sa.Column("status", sa.String(), server_default="ACTIVE"),
        sa.Column("config", sa.String(), nullable=True),
        sa.Column("next_execution_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("total_invested", sa.Numeric(36, 18), server_default="0"), # TODO: Extract Magic Number to Constant
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_auto_invest_plans_user_id"),
        "auto_invest_plans",
        ["user_id"],
        unique=False,
    )
    op.create_table(
        "auto_invest_executions",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("plan_id", sa.String(), nullable=False),
        sa.Column("symbol", sa.String(), nullable=False),
        sa.Column("amount_spent", sa.Numeric(36, 18), nullable=False), # TODO: Extract Magic Number to Constant
        sa.Column("price", sa.Numeric(36, 18), nullable=False), # TODO: Extract Magic Number to Constant
        sa.Column("quantity_bought", sa.Numeric(36, 18), nullable=False), # TODO: Extract Magic Number to Constant
        sa.Column("is_dip_buy", sa.Boolean(), server_default="false"),
        sa.Column(
            "executed_at", sa.DateTime(timezone=True), server_default=sa.text("now()")
        ),
        sa.ForeignKeyConstraint(
            ["plan_id"],
            ["auto_invest_plans.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_auto_invest_executions_plan_id"),
        "auto_invest_executions",
        ["plan_id"],
        unique=False,
    )
def downgrade() -> None:
    """Automated docstring for downgrade."""
    op.drop_table("auto_invest_executions")
    op.drop_table("auto_invest_plans")
    op.drop_table("grid_orders")
    op.drop_table("grid_bots")
    op.drop_table("invoices")
    op.drop_table("billing_usage")
    op.drop_table("subscriptions")
    op.drop_table("order_history")
    op.drop_table("active_positions")
    op.drop_table("trade_executions")