from decimal import Decimal
from unittest.mock import patch

from finos.tools.tax import check_80c, compute_ltcg


@patch("finos.tools.tax.execute_sql")
def test_compute_ltcg_with_gain(mock_execute_sql):
    # Mocking the database response
    mock_execute_sql.return_value = [{"total_ltcg": "150000.00"}]
    
    result = compute_ltcg("test_user_1", "2023-24")
    
    assert result.total_gain == Decimal("150000.00")
    # Exemption is 125000, so taxable is 25000
    assert result.taxable_gain == Decimal("25000.00")
    # 12.5% of 25000 is 3125
    assert result.tax_liability == Decimal("3125.00")


@patch("finos.tools.tax.execute_sql")
def test_compute_ltcg_no_gain(mock_execute_sql):
    mock_execute_sql.return_value = [{"total_ltcg": "50000.00"}]
    
    result = compute_ltcg("test_user_1", "2023-24")
    
    assert result.total_gain == Decimal("50000.00")
    assert result.taxable_gain == Decimal("0")
    assert result.tax_liability == Decimal("0")


@patch("finos.tools.tax.execute_sql")
def test_check_80c_under_limit(mock_execute_sql):
    mock_execute_sql.return_value = [{"utilised": "100000.00"}]
    
    result = check_80c("test_user_1", "2023-24")
    
    assert result.utilised == Decimal("100000.00")
    assert result.gap == Decimal("50000.00")


@patch("finos.tools.tax.execute_sql")
def test_check_80c_over_limit(mock_execute_sql):
    mock_execute_sql.return_value = [{"utilised": "200000.00"}]
    
    result = check_80c("test_user_1", "2023-24")
    
    assert result.utilised == Decimal("200000.00")
    assert result.gap == Decimal("0")
