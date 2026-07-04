import pytest
from unittest.mock import patch, MagicMock
from decimal import Decimal
from finos.tools.crypto import get_wallet_balance

@patch('finos.tools.crypto.w3')
def test_get_wallet_balance_connected(mock_w3):
    """Test getting wallet balance when Web3 is connected."""
    mock_w3.is_connected.return_value = True
    mock_w3.to_checksum_address.return_value = "0x71C7656EC7ab88b098defB751B7401B5f6d8976F"
    
    # Mocking eth.get_balance to return 1.5 ETH in Wei (1.5 * 10^18)
    mock_w3.eth.get_balance.return_value = 1500000000000000000
    mock_w3.from_wei.return_value = Decimal("1.5")
    
    result = get_wallet_balance("0x123")
    
    assert result.is_connected is True
    assert result.balance_eth == Decimal("1.5000")
    assert result.balance_usd == Decimal("4500.00") # 1.5 * 3000
    assert result.wallet_address == "0x71C7656EC7ab88b098defB751B7401B5f6d8976F"


@patch('finos.tools.crypto.w3')
def test_get_wallet_balance_disconnected(mock_w3):
    """Test getting wallet balance when Web3 is not connected."""
    mock_w3.is_connected.return_value = False
    
    result = get_wallet_balance("0x123")
    
    assert result.is_connected is False
    assert result.balance_eth == Decimal("0")
    assert result.balance_usd == Decimal("0")
