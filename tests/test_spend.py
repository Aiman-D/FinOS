from decimal import Decimal
from unittest.mock import patch

from finos.tools.spend import subscription_scan


@patch("finos.tools.spend.execute_sql")
def test_subscription_scan(mock_execute_sql):
    mock_execute_sql.return_value = [
        {"merchant": "Netflix", "freq": "3", "avg_cost": "649.00"},
        {"merchant": "Spotify", "freq": "4", "avg_cost": "119.00"}
    ]
    
    subs = subscription_scan("user_1")
    
    assert len(subs) == 2
    assert subs[0].merchant == "Netflix"
    assert subs[0].monthly_cost == Decimal("649.00")
    assert subs[0].frequency_detected == 3
    
    assert subs[1].merchant == "Spotify"
    assert subs[1].monthly_cost == Decimal("119.00")
