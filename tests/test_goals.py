import datetime
from decimal import Decimal
from unittest.mock import patch

from finos.tools.goals import (
    Goal,
    compute_gap,
    goal_impact,
    monthly_required,
    simulate_new_goal,
    track_progress,
)


@patch("finos.tools.goals.execute_sql")
def test_track_progress(mock_execute_sql):
    mock_execute_sql.return_value = [
        {
            "id": "goal_1",
            "user_id": "test_user_1",
            "name": "House Downpayment",
            "target_amount": "5000000",
            "target_date": str(datetime.date.today().replace(year=datetime.date.today().year + 2)),
            "current_saved": "1000000",
            "monthly_contribution": "50000",
            "priority": 1,
            "status": "active",
        }
    ]

    results = track_progress("test_user_1")
    assert len(results) == 1

    res = results[0]
    assert res.progress_pct == Decimal("20.00")
    assert res.months_remaining == 24
    assert res.on_track is False


@patch("finos.tools.goals.get_goals")
def test_compute_gap(mock_get_goals):
    mock_get_goals.return_value = [
        Goal(
            id="g1",
            user_id="u1",
            name="Emergency Fund",
            target_amount=Decimal("500000"),
            target_date=datetime.date.today().replace(year=datetime.date.today().year + 1),
            current_saved=Decimal("200000"),
            monthly_contribution=Decimal("10000"),
            priority=1,
            status="active",
        )
    ]
    # In 12 months, 200k + (10k * 12) = 320k. Shortfall = 500k - 320k = 180k
    gaps = compute_gap("u1")
    assert len(gaps) == 1
    assert gaps[0].shortfall == Decimal("180000.00")


@patch("finos.tools.goals.get_goals")
def test_monthly_required(mock_get_goals):
    mock_get_goals.return_value = [
        Goal(
            id="goal_2",
            user_id="test_user",
            name="Test Goal",
            target_amount=Decimal("120000"),
            target_date=datetime.date.today().replace(year=datetime.date.today().year + 1),
            current_saved=Decimal("0"),
            monthly_contribution=Decimal("0"),
            priority=1,
            status="active",
        )
    ]

    result = monthly_required("goal_2", "test_user")
    assert result.required_monthly > 0
    assert result.required_monthly < 10000  # Interest helps


@patch("finos.tools.goals.get_goals")
def test_goal_impact(mock_get_goals):
    mock_get_goals.return_value = [
        Goal(
            id="g_impact",
            user_id="u1",
            name="Car Downpayment",
            target_amount=Decimal("300000"),
            target_date=None,
            current_saved=Decimal("100000"),
            monthly_contribution=Decimal("20000"),
            priority=1,
            status="active",
        )
    ]

    # Remaining = 200k / 20k = 10 months.
    # Take away 40k -> Remaining = 240k / 20k = 12 months -> 2 months delay
    impact = goal_impact("g_impact", "u1", Decimal("40000"))
    assert impact.original_months_remaining == 10
    assert impact.new_months_remaining == 12
    assert impact.delay_in_months == 2


def test_simulate_new_goal():
    sim = simulate_new_goal(target_amount=Decimal("1000000"), years=5, assumed_return_pct=Decimal("12.0"))
    assert "required_monthly_sip" in sim
    assert float(sim["required_monthly_sip"]) > 0

    err = simulate_new_goal(target_amount=Decimal("1000000"), years=0)
    assert "error" in err
