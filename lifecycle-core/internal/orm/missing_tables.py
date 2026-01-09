from sqlalchemy import (
    Column,
    Integer,
    String,
    Boolean,
    DateTime,
    Numeric,
    ForeignKey,
    Text,
)
from sqlalchemy.dialects.postgresql import JSONB
from internal.database import Base
from sqlalchemy.sql import func

# =============================================================================
# RESTORED TABLES - Previously missing ORM definitions
# =============================================================================

class AnalysisHistoryTable(Base):
    __tablename__ = "analysis_history"
    __table_args__ = {"extend_existing": True}

    id = Column(Integer, primary_key=True, index=True)
    symbol = Column(String, index=True)
    timeframe = Column(String)
    data = Column(JSONB)
    signal = Column(String, nullable=True)
    confidence = Column(Numeric, nullable=True)
    current_price = Column(Numeric(36, 18), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), primary_key=True) # Composite PK for Hypertable

class TradeExecutionTable(Base):
    __tablename__ = "trade_executions"
    __table_args__ = {"extend_existing": True}

    id = Column(Integer, primary_key=True, index=True)
    execution_id = Column(String, unique=True, nullable=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=True)
    symbol = Column(String, nullable=False)
    side = Column(String, nullable=False)
    price = Column(Numeric(20, 8), nullable=False)
    quantity = Column(Numeric(20, 8), nullable=False)
    commission = Column(Numeric(20, 8), default=0)
    commission_asset = Column(String, nullable=True)
    realized_pnl = Column(Numeric(36, 18), nullable=True)
    is_trailing_stop = Column(Boolean, default=False)
    status = Column(String, nullable=True)
    binance_order_id = Column(Integer, nullable=True)
    time = Column(DateTime(timezone=True), server_default=func.now())
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class BotDecisionLogTable(Base):
    __tablename__ = "bot_decision_logs"
    __table_args__ = {"extend_existing": True}

    id = Column(Integer, primary_key=True, index=True)
    bot_id = Column(Integer, ForeignKey("trading_bots.id"))
    symbol = Column(String)
    decision = Column(String)
    reason = Column(Text)
    market_data = Column(JSONB)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class AuditLogTable(Base):
    """Audit logging for user and system actions"""
    __tablename__ = "audit_logs"
    __table_args__ = {"extend_existing": True}

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    admin_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    action = Column(String, nullable=False, index=True)
    resource_type = Column(String, nullable=True)
    resource_id = Column(String, nullable=True)
    details = Column(Text, nullable=True)  # JSON string
    ip_address = Column(String, nullable=True)
    user_agent = Column(String, nullable=True)
    status = Column(String, default="SUCCESS")  # SUCCESS, FAILED, PENDING
    error_message = Column(Text, nullable=True)
    timestamp = Column(DateTime(timezone=True), server_default=func.now(), index=True)


# Placeholders for others mentioned in env.py to prevent errors
# These can be fleshed out later if schema is found

class TransactionInboxTable(Base):
    __tablename__ = "transaction_inbox"
    __table_args__ = {"extend_existing": True}
    id = Column(Integer, primary_key=True)
    # TODO: Add columns

class SystemSettingTable(Base):
    __tablename__ = "system_settings"
    __table_args__ = {"extend_existing": True}
    id = Column(Integer, primary_key=True)
    # TODO: Add columns

class SymbolIndicatorConfigTable(Base):
    __tablename__ = "symbol_indicator_configs"
    __table_args__ = {"extend_existing": True}
    id = Column(Integer, primary_key=True)
    # TODO: Add columns

class SocialProfileTable(Base):
    __tablename__ = "social_profiles"
    __table_args__ = {"extend_existing": True}
    id = Column(Integer, primary_key=True)
    # TODO: Add columns

class CopyTradeRelationTable(Base):
    __tablename__ = "copy_trade_relations"
    __table_args__ = {"extend_existing": True}
    id = Column(Integer, primary_key=True)
    # TODO: Add columns

class StrategyMarketplaceItemTable(Base):
    __tablename__ = "strategy_marketplace_items"
    __table_args__ = {"extend_existing": True}
    id = Column(Integer, primary_key=True)
    # TODO: Add columns

class StrategySubscriptionTable(Base):
    __tablename__ = "strategy_subscriptions"
    __table_args__ = {"extend_existing": True}
    id = Column(Integer, primary_key=True)
    # TODO: Add columns

class ActivePositionTable(Base):
    __tablename__ = "active_positions"  
    __table_args__ = {"extend_existing": True}
    id = Column(Integer, primary_key=True)
    # TODO: Add columns

class OrderHistoryTable(Base):
    __tablename__ = "order_history"
    __table_args__ = {"extend_existing": True}
    id = Column(Integer, primary_key=True)
    # TODO: Add columns
