from decimal import Decimal
from unittest.mock import patch

from finos.tools.portfolio import Holding, compute_drift


@patch("finos.tools.portfolio.get_prices")
def test_compute_drift(mock_get_prices):
    mock_get_prices.return_value = [
        Holding(
            ticker="HDFCBANK",
            exchange="NSE",
            quantity=Decimal("10"),
            avg_cost=Decimal("1500"),
            current_price=Decimal("1600"),
            unrealised_pnl=Decimal("1000"),
            market_value=Decimal("16000"),
        ),
        Holding(
            ticker="RELIANCE",
            exchange="NSE",
            quantity=Decimal("5"),
            avg_cost=Decimal("2500"),
            current_price=Decimal("2800"),
            unrealised_pnl=Decimal("1500"),
            market_value=Decimal("14000"),
        ),
    ]

    # Total value = 30000
    # HDFC current weight = 16000 / 30000 = 53.33%
    # Reliance current weight = 14000 / 30000 = 46.66%

    target_allocations = {"HDFCBANK": 50.0, "RELIANCE": 50.0}

    drifts = compute_drift("user_1", target_allocations)

    assert len(drifts) == 2

    hdfc_drift = next(d for d in drifts if d.ticker == "HDFCBANK")
    assert round(hdfc_drift.current_weight, 2) == Decimal("53.33")
    assert round(hdfc_drift.drift_pct, 2) == Decimal("3.33")

    rel_drift = next(d for d in drifts if d.ticker == "RELIANCE")
    assert round(rel_drift.current_weight, 2) == Decimal("46.67")
    assert round(rel_drift.drift_pct, 2) == Decimal("-3.33")
