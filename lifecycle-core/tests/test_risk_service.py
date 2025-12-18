import pytest
import logging
from services.risk_service import RiskService

# Disable logging during tests
logging.getLogger("risk_service").setLevel(logging.CRITICAL)

@pytest.mark.asyncio
async def test_empty_portfolio_risk():
    service = RiskService()
    positions = []
    balance = 10000
    equity = 10000
    
    result = await service.calculate_portfolio_risk(positions, balance, equity)
    
    assert result["risk_score"] == 0
    assert result["risk_level"] == "LOW"
    assert result["active_positions_count"] == 0

@pytest.mark.asyncio
async def test_high_margin_usage_risk():
    service = RiskService()
    # User has 10k equity but 9k exposure (90% usage)
    positions = [
        {"symbol": "BTCUSDT", "entry_price": 45000, "quantity": 0.2} # 9000 USDT
    ]
    balance = 1000
    equity = 10000 
    
    result = await service.calculate_portfolio_risk(positions, balance, equity)
    
    assert result["margin_usage_pct"] == 90.0
    assert result["risk_level"] in ["HIGH", "CRITICAL"]

@pytest.mark.asyncio
async def test_high_concentration_risk():
    service = RiskService()
    # User has 10k equity. 1 position is 8k (80% concentration)
    positions = [
        {"symbol": "BTCUSDT", "entry_price": 8000, "quantity": 1} 
    ]
    balance = 2000
    equity = 10000
    
    result = await service.calculate_portfolio_risk(positions, balance, equity)
    
    assert result["largest_position_pct"] == 80.0
    # Expect warnings about concentration
    assert any("Tek bir coine" in r for r in result["recommendations"])

@pytest.mark.asyncio
async def test_calculate_position_size_valid():
    service = RiskService()
    balance = 10000
    risk_pct = 1     # Risking $100
    entry = 100
    stop = 90        # 10% diff
    
    # Risk = 100
    # Stop Diff = 10%
    # Position Size = 100 / 0.10 = 1000
    # Qty = 10
    
    result = await service.calculate_position_size(balance, risk_pct, entry, stop)
    
    assert result["risk_amount_usdt"] == 100.0
    assert result["recommended_size_usdt"] == 1000.0
    assert result["recommended_quantity"] == 10.0

@pytest.mark.asyncio
async def test_calculate_position_size_invalid_inputs():
    service = RiskService()
    
    # Negative Prices
    res1 = await service.calculate_position_size(10000, 1, -100, 90)
    assert "error" in res1
    
    # Zero Diff (Stop = Entry)
    res2 = await service.calculate_position_size(10000, 1, 100, 100)
    assert "error" in res2
