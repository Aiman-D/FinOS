from decimal import Decimal
from unittest.mock import patch

from finos.tools.retirement import calculate_fire_number


@patch("finos.tools.retirement.execute_sql")
def test_calculate_fire_number(mock_execute_sql):
    def side_effect(sql, params):
        if "transactions" in sql:
            # Trailing monthly spend = 1,00,000 -> Annual spend = 12,00,000
            # Target (25x) = 3,00,00,000 (3 Crore)
            return [{"trailing_spend": 100000.0}]
        elif "holding" in sql:
            # Total assets = 1,50,00,000 (1.5 Crore)
            return [{"total_assets": 15000000.0}]
        elif "loans" in sql:
            # Total debt = 30,00,000 (30 Lakh)
            return [{"total_debt": 3000000.0}]
        return []

    mock_execute_sql.side_effect = side_effect

    fire = calculate_fire_number("user_test")

    assert fire.current_annual_spend == Decimal("1200000.00")
    assert fire.fire_target_25x == Decimal("30000000.00")
    # Net worth = 1.5 Crore - 30 Lakh = 1.2 Crore
    assert fire.current_net_worth == Decimal("12000000.00")
    # Gap = 3 Crore - 1.2 Crore = 1.8 Crore
    assert fire.gap == Decimal("18000000.00")
    assert fire.is_fi is False
