import pytest
import logging
from decimal import Decimal
from services.paper_trading import PaperTradingEngine, OrderSide, OrderStatus

# Disable print statements if needed or config log
logging.getLogger("paper_trading").setLevel(logging.CRITICAL)

@pytest.fixture
def engine():
    # Create isolated engine for each test
    eng = PaperTradingEngine(initial_balance=10000.0)
    # Set dummy user id to avoid overwriting real state
    eng.set_user_id("test_user_pytest")
    # Clean state
    eng.reset()
    eng.update_price("BTCUSDT", 50000.0)
    return eng

def test_initial_balance(engine):
    assert engine.balance == 10000.0

def test_place_market_buy_order(engine):
    # Buy 0.1 BTC @ 50000 = 5000 USDT Cost
    res = engine.place_order("BTCUSDT", "BUY", 0.1, order_type="MARKET")
    
    assert res["success"] is True
    assert engine.balance == 5000.0 # 10000 - 5000
    assert len(engine.positions) == 1
    
    # Check position details
    pos = list(engine.positions.values())[0]
    assert pos.symbol == "BTCUSDT"
    assert float(pos.quantity) == 0.1
    assert float(pos.entry_price) == 50000.0

def test_insufficient_balance(engine):
    # Try to buy 1 BTC @ 50000 (Need 50k, Have 10k)
    res = engine.place_order("BTCUSDT", "BUY", 1.0, order_type="MARKET")
    
    assert "error" in res
    assert len(engine.positions) == 0
    assert engine.balance == 10000.0

def test_limit_order_lifecycle(engine):
    # Limit Buy @ 45000
    res = engine.place_order("BTCUSDT", "BUY", 0.1, price=45000, order_type="LIMIT")
    
    assert res["success"] is True
    # Funds should be locked immediately in this implementation
    assert engine.balance == 10000 - 4500 # 5500
    assert len(engine.orders) == 1
    assert engine.orders[0].status == OrderStatus.PENDING
    
    # Price update creates fill
    engine.update_price("BTCUSDT", 44900)
    
    assert len(engine.positions) == 1
    assert engine.orders[0].status == OrderStatus.FILLED

def test_stop_loss_trigger(engine):
    # Enter trade: Buy @ 50000, SL @ 49000
    engine.place_order("BTCUSDT", "BUY", 0.1, order_type="MARKET", stop_loss=49000)
    pos_key = list(engine.positions.keys())[0]
    
    # Price drops to 48900
    engine.update_price("BTCUSDT", 48900)
    
    # Position should be closed
    assert pos_key not in engine.positions
    assert len(engine.trades) == 1
    
    trade = engine.trades[0]
    assert trade.exit_price == 48900
    assert trade.pnl < 0 # Loss

def test_input_validation(engine):
    # Negative qty
    res = engine.place_order("BTCUSDT", "BUY", -1)
    assert "error" in res
    
    # Negative Limit Price
    res2 = engine.place_order("BTCUSDT", "BUY", 0.1, price=-100, order_type="LIMIT")
    assert "error" in res2
