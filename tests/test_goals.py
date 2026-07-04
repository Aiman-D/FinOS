import datetime
from decimal import Decimal
from unittest.mock import patch

from finos.tools.goals import Goal, monthly_required, track_progress


@patch("finos.tools.goals.execute_sql")
def test_track_progress(mock_execute_sql):
    # Mock goals returned from db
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
            "status": "active"
        }
    ]
    
    results = track_progress("test_user_1")
    assert len(results) == 1
    
    res = results[0]
    assert res.progress_pct == Decimal("20.00")
    assert res.months_remaining == 24
    # Expected final: 1M + (50k * 24) = 1M + 1.2M = 2.2M, which is < 5M, so not on track
    assert res.on_track is False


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
            status="active"
        )
    ]
    
    # 1 year away, target 120k, 0 saved. Required without interest is 10k/month.
    # With 10% interest, it will be slightly less than 10k/mo.
    result = monthly_required("goal_2", "test_user")
    assert result.required_monthly > 0
    assert result.required_monthly < 10000  # Interest helps
