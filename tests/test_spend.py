from decimal import Decimal
from unittest.mock import patch

from finos.tools.spend import (
    category_breakdown,
    detect_anomaly,
    get_transactions,
    lifestyle_creep,
    subscription_scan,
)


@patch("finos.tools.spend.execute_sql")
def test_subscription_scan(mock_execute_sql):
    mock_execute_sql.return_value = [
        {"merchant": "Netflix", "freq": "3", "avg_cost": "649.00"},
        {"merchant": "Spotify", "freq": "4", "avg_cost": "119.00"},
    ]

    subs = subscription_scan("user_1")
    assert len(subs) == 2
    assert subs[0].merchant == "Netflix"
    assert subs[0].monthly_cost == Decimal("649.00")
    assert subs[0].frequency_detected == 3
    assert subs[1].merchant == "Spotify"
    assert subs[1].monthly_cost == Decimal("119.00")


@patch("finos.tools.spend.execute_sql")
def test_get_transactions(mock_execute_sql):
    mock_execute_sql.return_value = [
        {
            "id": "t1",
            "user_id": "u1",
            "amount": "1200.50",
            "merchant": "Swiggy",
            "category": "Food",
            "ts": "2026-10-15T12:00:00Z",
            "is_recurring": False,
            "is_anomaly": False,
            "anomaly_score": None,
        }
    ]
    txns = get_transactions("u1", days=30)
    assert len(txns) == 1
    assert txns[0].merchant == "Swiggy"
    assert txns[0].amount == Decimal("1200.50")


@patch("finos.tools.spend.execute_sql")
def test_detect_anomaly(mock_execute_sql):
    mock_execute_sql.return_value = [
        {
            "id": "t_anom",
            "amount": "25000.00",
            "merchant": "Apple Store",
            "avg_amount": "2000.00",
            "category": "Shopping",
        }
    ]
    anomalies = detect_anomaly("u1")
    assert len(anomalies) == 1
    assert anomalies[0].merchant == "Apple Store"
    assert anomalies[0].amount == Decimal("25000.00")


@patch("finos.tools.spend.execute_sql")
def test_lifestyle_creep(mock_execute_sql):
    mock_execute_sql.return_value = [{"category": "Dining", "total_spend": "30000.00", "avg_spend": "15000.00"}]
    creep = lifestyle_creep("u1")
    assert len(creep) == 1
    assert creep[0].category == "Dining"
    assert creep[0].increase_pct == Decimal("100.00")


@patch("finos.tools.spend.execute_sql")
def test_category_breakdown(mock_execute_sql):
    mock_execute_sql.return_value = [
        {"category": "Food", "total_spend": "15000"},
        {"category": "Travel", "total_spend": "5000"},
    ]
    breakdown = category_breakdown("u1", month=10, year=2026)
    assert len(breakdown) == 2
    assert breakdown[0].category == "Food"
    assert breakdown[0].percentage == Decimal("75.00")
    assert breakdown[1].category == "Travel"
    assert breakdown[1].percentage == Decimal("25.00")
