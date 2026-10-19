from datetime import date
from decimal import Decimal
from unittest.mock import patch

from finos.tools.portfolio import (
    Holding,
    calculate_cagr,
    calculate_xirr,
    compute_drift,
    get_prices,
    get_xirr,
    project_sip,
    rebalance_calc,
)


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

    target_allocations = {"HDFCBANK": 50.0, "RELIANCE": 50.0}
    drifts = compute_drift("user_1", target_allocations)
    assert len(drifts) == 2

    hdfc_drift = next(d for d in drifts if d.ticker == "HDFCBANK")
    assert round(hdfc_drift.current_weight, 2) == Decimal("53.33")
    assert round(hdfc_drift.drift_pct, 2) == Decimal("3.33")

    # Empty portfolio
    mock_get_prices.return_value = []
    assert compute_drift("user_1", target_allocations) == []


@patch("finos.tools.portfolio.get_prices")
def test_rebalance_calc(mock_get_prices):
    mock_get_prices.return_value = [
        Holding(
            ticker="HDFCBANK",
            exchange="NSE",
            quantity=Decimal("10"),
            avg_cost=Decimal("1000"),
            current_price=Decimal("1000"),
            unrealised_pnl=Decimal("0"),
            market_value=Decimal("10000"),
        ),
        Holding(
            ticker="RELIANCE",
            exchange="NSE",
            quantity=Decimal("10"),
            avg_cost=Decimal("3000"),
            current_price=Decimal("3000"),
            unrealised_pnl=Decimal("0"),
            market_value=Decimal("30000"),
        ),
    ]
    # Total = 40,000. Target 50/50 -> 20,000 each.
    # HDFC needs +10,000 (buy 10 @ 1000)
    # Reliance needs -10,000 (sell 3.33 @ 3000)
    targets = {"HDFCBANK": 50.0, "RELIANCE": 50.0}
    actions = rebalance_calc("user_1", targets)
    assert len(actions) == 2

    hdfc_action = next(a for a in actions if a.ticker == "HDFCBANK")
    assert hdfc_action.action == "BUY"
    assert hdfc_action.quantity == Decimal("10.00")

    rel_action = next(a for a in actions if a.ticker == "RELIANCE")
    assert rel_action.action == "SELL"


def test_calculate_cagr():
    cagr = calculate_cagr(beginning_value=100000, ending_value=200000, years=5)
    assert cagr == 14.87  # (2)^(1/5) - 1 = ~14.87%

    # Invalid cases
    assert calculate_cagr(0, 100, 5) == 0.0
    assert calculate_cagr(100, 0, 5) == 0.0
    assert calculate_cagr(100, 200, 0) == 0.0


def test_project_sip_flat_and_stepup():
    # Flat SIP
    flat = project_sip(monthly_investment=10000, annual_return_pct=12.0, tenure_years=10, step_up_pct=0.0)
    assert flat.total_invested == Decimal("1200000.00")
    assert flat.total_future_value > Decimal("2300000.00")
    assert flat.estimated_returns > Decimal("1100000.00")

    # Step-up SIP (10% annual increase)
    step = project_sip(monthly_investment=10000, annual_return_pct=12.0, tenure_years=5, step_up_pct=10.0)
    assert step.step_up_pct == Decimal("10.00")
    assert step.total_invested > Decimal("600000.00")
    assert step.total_future_value > step.total_invested

    # Zero tenure
    zero = project_sip(monthly_investment=0, annual_return_pct=12.0, tenure_years=0)
    assert zero.total_future_value == Decimal("0.00")


def test_calculate_xirr_edge_cases():
    # Regular valid cashflows
    cfs = [
        (date(2023, 1, 1), -100000.0),
        (date(2024, 1, 1), 115000.0),
    ]
    xirr = calculate_xirr(cfs)
    assert 14.5 <= xirr <= 15.5

    # Invalid: fewer than 2 cashflows
    assert calculate_xirr([(date(2023, 1, 1), -100000.0)]) == 0.0

    # Invalid: all positive or all negative
    assert calculate_xirr([(date(2023, 1, 1), 100.0), (date(2024, 1, 1), 200.0)]) == 0.0
    assert calculate_xirr([(date(2023, 1, 1), -100.0), (date(2024, 1, 1), -200.0)]) == 0.0


@patch("finos.tools.portfolio.execute_sql")
def test_get_prices_from_db(mock_execute_sql):
    mock_execute_sql.return_value = [
        {"ticker": "INFY", "exchange": "NSE", "quantity": "100", "avg_cost": "1400", "current_price": "1800", "unrealised_pnl": "40000", "weight_pct": "100"}
    ]
    prices = get_prices("user_1")
    assert len(prices) == 1
    assert prices[0].ticker == "INFY"
    assert prices[0].market_value == Decimal("180000.00")


@patch("finos.tools.portfolio.get_prices")
def test_get_xirr(mock_get_prices):
    mock_get_prices.return_value = [
        Holding(
            ticker="TCS",
            exchange="NSE",
            quantity=Decimal("10"),
            avg_cost=Decimal("3000"),
            current_price=Decimal("3600"),
            unrealised_pnl=Decimal("6000"),
            market_value=Decimal("36000"),
        )
    ]
    xirr = get_xirr("user_1")
    assert xirr > 0.0

    # Empty
    mock_get_prices.return_value = []
    assert get_xirr("user_1") == 0.0
