"""
Property-Based Tests for Model Compliance
Tests that all position/order/trade creation uses only fields defined in models.py

**Feature: lifecycle-trading-system, Property 10: Model Compliance**
**Validates: Requirements 13.1, 13.2, 13.3, 13.4, 13.5**
"""

import pytest
from decimal import Decimal
from datetime import datetime
from hypothesis import given, strategies as st, settings
from typing import Set

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models import (
    PaperPosition, PaperOrder, PaperTrade,
    OrderSide, OrderType, OrderStatus, MarketType
)


def get_model_fields(model_class) -> Set[str]:
    """Get all field names defined in a Pydantic model."""
    if hasattr(model_class, 'model_fields'):  # Pydantic v2
        return set(model_class.model_fields.keys())
    elif hasattr(model_class, '__fields__'):  # Pydantic v1
        return set(model_class.__fields__.keys())
    else:
        raise ValueError(f"Cannot get fields from {model_class}")


class TestPaperPositionModelCompliance:
    """
    **Feature: lifecycle-trading-system, Property 10: Model Compliance**
    **Validates: Requirements 13.1**
    
    For any position created, all fields SHALL match the PaperPosition model definition;
    no undefined fields SHALL be used.
    """
    
    # Expected fields from models.py PaperPosition
    EXPECTED_FIELDS = {
        'symbol', 'side', 'quantity', 'entry_price', 'current_price',
        'leverage', 'liquidation_price', 'stop_loss', 'take_profit',
        'trailing_stop_pct', 'market_condition', 'opened_at'
    }
    
    def test_paper_position_has_expected_fields(self):
        """
        **Feature: lifecycle-trading-system, Property 10: Model Compliance**
        
        Verify PaperPosition model has exactly the expected fields.
        """
        actual_fields = get_model_fields(PaperPosition)
        
        assert actual_fields == self.EXPECTED_FIELDS, \
            f"PaperPosition fields mismatch.\nExpected: {self.EXPECTED_FIELDS}\nActual: {actual_fields}\n" \
            f"Missing: {self.EXPECTED_FIELDS - actual_fields}\nExtra: {actual_fields - self.EXPECTED_FIELDS}"
    
    @given(
        symbol=st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=('L', 'N'))),
        side=st.sampled_from([OrderSide.BUY, OrderSide.SELL]),
        quantity=st.decimals(min_value=Decimal("0.00000001"), max_value=Decimal("1000000"), places=8),
        entry_price=st.decimals(min_value=Decimal("0.00000001"), max_value=Decimal("1000000"), places=8),
        leverage=st.integers(min_value=1, max_value=125)
    )
    @settings(max_examples=100)
    def test_paper_position_creation_uses_valid_fields(
        self, symbol: str, side: OrderSide, quantity: Decimal, 
        entry_price: Decimal, leverage: int
    ):
        """
        **Feature: lifecycle-trading-system, Property 10: Model Compliance**
        
        Property: For any valid inputs, PaperPosition creation should succeed
        using only defined fields.
        """
        position = PaperPosition(
            symbol=symbol,
            side=side,
            quantity=quantity,
            entry_price=entry_price,
            current_price=entry_price,
            leverage=leverage,
            liquidation_price=Decimal("0"),
            stop_loss=None,
            take_profit=None,
            trailing_stop_pct=None,
            market_condition=None
        )
        
        # Verify all fields are from the expected set
        if hasattr(position, 'model_dump'):  # Pydantic v2
            position_dict = position.model_dump()
        else:  # Pydantic v1
            position_dict = position.dict()
        
        for field in position_dict.keys():
            assert field in self.EXPECTED_FIELDS, \
                f"Unexpected field '{field}' in PaperPosition"
    
    @given(
        side=st.sampled_from([OrderSide.BUY, OrderSide.SELL])
    )
    @settings(max_examples=50)
    def test_paper_position_side_uses_enum(self, side: OrderSide):
        """
        **Feature: lifecycle-trading-system, Property 10: Model Compliance**
        
        Property: PaperPosition side field SHALL use OrderSide enum.
        """
        position = PaperPosition(
            symbol="BTCUSDT",
            side=side,
            quantity=Decimal("1"),
            entry_price=Decimal("50000"),
            current_price=Decimal("50000"),
            leverage=1,
            liquidation_price=Decimal("0")
        )
        
        assert isinstance(position.side, OrderSide), \
            f"Position side should be OrderSide enum, got {type(position.side)}"
        assert position.side in [OrderSide.BUY, OrderSide.SELL], \
            f"Position side should be BUY or SELL, got {position.side}"


class TestPaperOrderModelCompliance:
    """
    **Feature: lifecycle-trading-system, Property 10: Model Compliance**
    **Validates: Requirements 13.2**
    
    For any order created, all fields SHALL match the PaperOrder model definition;
    no undefined fields SHALL be used.
    """
    
    # Expected fields from models.py PaperOrder
    EXPECTED_FIELDS = {
        'order_id', 'symbol', 'side', 'quantity', 'price', 'status',
        'filled_at', 'created_at', 'stop_loss', 'take_profit',
        'trailing_stop_pct', 'market_condition'
    }
    
    def test_paper_order_has_expected_fields(self):
        """
        **Feature: lifecycle-trading-system, Property 10: Model Compliance**
        
        Verify PaperOrder model has exactly the expected fields.
        """
        actual_fields = get_model_fields(PaperOrder)
        
        assert actual_fields == self.EXPECTED_FIELDS, \
            f"PaperOrder fields mismatch.\nExpected: {self.EXPECTED_FIELDS}\nActual: {actual_fields}\n" \
            f"Missing: {self.EXPECTED_FIELDS - actual_fields}\nExtra: {actual_fields - self.EXPECTED_FIELDS}"
    
    @given(
        order_id=st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=('L', 'N', 'P'))),
        symbol=st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=('L', 'N'))),
        side=st.sampled_from([OrderSide.BUY, OrderSide.SELL]),
        quantity=st.decimals(min_value=Decimal("0.00000001"), max_value=Decimal("1000000"), places=8),
        price=st.decimals(min_value=Decimal("0.00000001"), max_value=Decimal("1000000"), places=8),
        status=st.sampled_from([OrderStatus.PENDING, OrderStatus.FILLED, OrderStatus.CANCELLED, OrderStatus.REJECTED])
    )
    @settings(max_examples=100)
    def test_paper_order_creation_uses_valid_fields(
        self, order_id: str, symbol: str, side: OrderSide,
        quantity: Decimal, price: Decimal, status: OrderStatus
    ):
        """
        **Feature: lifecycle-trading-system, Property 10: Model Compliance**
        
        Property: For any valid inputs, PaperOrder creation should succeed
        using only defined fields.
        """
        order = PaperOrder(
            order_id=order_id,
            symbol=symbol,
            side=side,
            quantity=quantity,
            price=price,
            status=status,
            filled_at=None,
            stop_loss=None,
            take_profit=None,
            trailing_stop_pct=None,
            market_condition=None
        )
        
        # Verify all fields are from the expected set
        if hasattr(order, 'model_dump'):  # Pydantic v2
            order_dict = order.model_dump()
        else:  # Pydantic v1
            order_dict = order.dict()
        
        for field in order_dict.keys():
            assert field in self.EXPECTED_FIELDS, \
                f"Unexpected field '{field}' in PaperOrder"
    
    @given(
        side=st.sampled_from([OrderSide.BUY, OrderSide.SELL]),
        status=st.sampled_from([OrderStatus.PENDING, OrderStatus.FILLED, OrderStatus.CANCELLED, OrderStatus.REJECTED])
    )
    @settings(max_examples=50)
    def test_paper_order_uses_enums(self, side: OrderSide, status: OrderStatus):
        """
        **Feature: lifecycle-trading-system, Property 10: Model Compliance**
        
        Property: PaperOrder side and status fields SHALL use proper enums.
        """
        order = PaperOrder(
            order_id="test-order-123",
            symbol="BTCUSDT",
            side=side,
            quantity=Decimal("1"),
            price=Decimal("50000"),
            status=status
        )
        
        assert isinstance(order.side, OrderSide), \
            f"Order side should be OrderSide enum, got {type(order.side)}"
        assert isinstance(order.status, OrderStatus), \
            f"Order status should be OrderStatus enum, got {type(order.status)}"


class TestPaperTradeModelCompliance:
    """
    **Feature: lifecycle-trading-system, Property 10: Model Compliance**
    **Validates: Requirements 13.3**
    
    For any trade record created, all fields SHALL match the PaperTrade model definition;
    no undefined fields SHALL be used.
    """
    
    # Expected fields from models.py PaperTrade
    EXPECTED_FIELDS = {
        'trade_id', 'symbol', 'side', 'quantity', 'entry_price',
        'exit_price', 'pnl', 'pnl_pct', 'opened_at', 'closed_at'
    }
    
    def test_paper_trade_has_expected_fields(self):
        """
        **Feature: lifecycle-trading-system, Property 10: Model Compliance**
        
        Verify PaperTrade model has exactly the expected fields.
        """
        actual_fields = get_model_fields(PaperTrade)
        
        assert actual_fields == self.EXPECTED_FIELDS, \
            f"PaperTrade fields mismatch.\nExpected: {self.EXPECTED_FIELDS}\nActual: {actual_fields}\n" \
            f"Missing: {self.EXPECTED_FIELDS - actual_fields}\nExtra: {actual_fields - self.EXPECTED_FIELDS}"
    
    @given(
        trade_id=st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=('L', 'N', 'P'))),
        symbol=st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=('L', 'N'))),
        side=st.sampled_from([OrderSide.BUY, OrderSide.SELL]),
        quantity=st.decimals(min_value=Decimal("0.00000001"), max_value=Decimal("1000000"), places=8),
        entry_price=st.decimals(min_value=Decimal("0.00000001"), max_value=Decimal("1000000"), places=8),
        exit_price=st.decimals(min_value=Decimal("0.00000001"), max_value=Decimal("1000000"), places=8),
        pnl_pct=st.floats(min_value=-100.0, max_value=1000.0, allow_nan=False, allow_infinity=False)
    )
    @settings(max_examples=100)
    def test_paper_trade_creation_uses_valid_fields(
        self, trade_id: str, symbol: str, side: OrderSide,
        quantity: Decimal, entry_price: Decimal, exit_price: Decimal,
        pnl_pct: float
    ):
        """
        **Feature: lifecycle-trading-system, Property 10: Model Compliance**
        
        Property: For any valid inputs, PaperTrade creation should succeed
        using only defined fields.
        """
        # Calculate PnL based on side
        if side == OrderSide.BUY:
            pnl = (exit_price - entry_price) * quantity
        else:
            pnl = (entry_price - exit_price) * quantity
        
        now = datetime.now()
        trade = PaperTrade(
            trade_id=trade_id,
            symbol=symbol,
            side=side,
            quantity=quantity,
            entry_price=entry_price,
            exit_price=exit_price,
            pnl=pnl,
            pnl_pct=pnl_pct,
            opened_at=now,
            closed_at=now
        )
        
        # Verify all fields are from the expected set
        if hasattr(trade, 'model_dump'):  # Pydantic v2
            trade_dict = trade.model_dump()
        else:  # Pydantic v1
            trade_dict = trade.dict()
        
        for field in trade_dict.keys():
            assert field in self.EXPECTED_FIELDS, \
                f"Unexpected field '{field}' in PaperTrade"
    
    @given(
        side=st.sampled_from([OrderSide.BUY, OrderSide.SELL])
    )
    @settings(max_examples=50)
    def test_paper_trade_side_uses_enum(self, side: OrderSide):
        """
        **Feature: lifecycle-trading-system, Property 10: Model Compliance**
        
        Property: PaperTrade side field SHALL use OrderSide enum.
        """
        now = datetime.now()
        trade = PaperTrade(
            trade_id="test-trade-123",
            symbol="BTCUSDT",
            side=side,
            quantity=Decimal("1"),
            entry_price=Decimal("50000"),
            exit_price=Decimal("51000"),
            pnl=Decimal("1000"),
            pnl_pct=2.0,
            opened_at=now,
            closed_at=now
        )
        
        assert isinstance(trade.side, OrderSide), \
            f"Trade side should be OrderSide enum, got {type(trade.side)}"


class TestEnumCompliance:
    """
    **Feature: lifecycle-trading-system, Property 10: Model Compliance**
    **Validates: Requirements 13.4**
    
    All enum values used in WebSocket events and data structures SHALL use
    enum values defined in models.py (OrderSide, OrderType, OrderStatus, MarketType).
    """
    
    def test_order_side_enum_values(self):
        """
        **Feature: lifecycle-trading-system, Property 10: Model Compliance**
        
        Verify OrderSide enum has expected values.
        """
        assert OrderSide.BUY.value == "BUY"
        assert OrderSide.SELL.value == "SELL"
        assert len(OrderSide) == 2
    
    def test_order_type_enum_values(self):
        """
        **Feature: lifecycle-trading-system, Property 10: Model Compliance**
        
        Verify OrderType enum has expected values.
        """
        assert OrderType.MARKET.value == "MARKET"
        assert OrderType.LIMIT.value == "LIMIT"
        assert len(OrderType) == 2
    
    def test_order_status_enum_values(self):
        """
        **Feature: lifecycle-trading-system, Property 10: Model Compliance**
        
        Verify OrderStatus enum has expected values.
        """
        assert OrderStatus.PENDING.value == "PENDING"
        assert OrderStatus.FILLED.value == "FILLED"
        assert OrderStatus.CANCELLED.value == "CANCELLED"
        assert OrderStatus.REJECTED.value == "REJECTED"
        assert len(OrderStatus) == 4
    
    def test_market_type_enum_values(self):
        """
        **Feature: lifecycle-trading-system, Property 10: Model Compliance**
        
        Verify MarketType enum has expected values.
        """
        assert MarketType.SPOT.value == "SPOT"
        assert MarketType.FUTURES.value == "FUTURES"
        assert len(MarketType) == 2
    
    @given(
        side_str=st.sampled_from(["BUY", "SELL"])
    )
    @settings(max_examples=50)
    def test_order_side_string_conversion(self, side_str: str):
        """
        **Feature: lifecycle-trading-system, Property 10: Model Compliance**
        
        Property: String values can be converted to OrderSide enum.
        """
        side_enum = OrderSide(side_str)
        assert side_enum.value == side_str
    
    @given(
        status_str=st.sampled_from(["PENDING", "FILLED", "CANCELLED", "REJECTED"])
    )
    @settings(max_examples=50)
    def test_order_status_string_conversion(self, status_str: str):
        """
        **Feature: lifecycle-trading-system, Property 10: Model Compliance**
        
        Property: String values can be converted to OrderStatus enum.
        """
        status_enum = OrderStatus(status_str)
        assert status_enum.value == status_str
    
    @given(
        market_str=st.sampled_from(["SPOT", "FUTURES"])
    )
    @settings(max_examples=50)
    def test_market_type_string_conversion(self, market_str: str):
        """
        **Feature: lifecycle-trading-system, Property 10: Model Compliance**
        
        Property: String values can be converted to MarketType enum.
        """
        market_enum = MarketType(market_str)
        assert market_enum.value == market_str


class TestModelFieldTypes:
    """
    Additional tests for model field type compliance.
    """
    
    @given(
        quantity=st.decimals(min_value=Decimal("0.00000001"), max_value=Decimal("1000000"), places=8),
        price=st.decimals(min_value=Decimal("0.00000001"), max_value=Decimal("1000000"), places=8)
    )
    @settings(max_examples=100)
    def test_paper_position_decimal_fields(self, quantity: Decimal, price: Decimal):
        """
        Property: PaperPosition numeric fields should accept and store Decimal values.
        """
        position = PaperPosition(
            symbol="BTCUSDT",
            side=OrderSide.BUY,
            quantity=quantity,
            entry_price=price,
            current_price=price,
            leverage=1,
            liquidation_price=Decimal("0")
        )
        
        assert isinstance(position.quantity, Decimal), \
            f"quantity should be Decimal, got {type(position.quantity)}"
        assert isinstance(position.entry_price, Decimal), \
            f"entry_price should be Decimal, got {type(position.entry_price)}"
        assert isinstance(position.current_price, Decimal), \
            f"current_price should be Decimal, got {type(position.current_price)}"
    
    @given(
        leverage=st.integers(min_value=1, max_value=125)
    )
    @settings(max_examples=50)
    def test_paper_position_leverage_is_int(self, leverage: int):
        """
        Property: PaperPosition leverage field should be an integer.
        """
        position = PaperPosition(
            symbol="BTCUSDT",
            side=OrderSide.BUY,
            quantity=Decimal("1"),
            entry_price=Decimal("50000"),
            current_price=Decimal("50000"),
            leverage=leverage,
            liquidation_price=Decimal("0")
        )
        
        assert isinstance(position.leverage, int), \
            f"leverage should be int, got {type(position.leverage)}"
        assert position.leverage == leverage
