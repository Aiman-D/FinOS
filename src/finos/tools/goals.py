"""Goal agent tools."""

import math
from datetime import date
from decimal import Decimal

from pydantic import BaseModel

from finos.tools.db import execute_sql


class Goal(BaseModel):
    id: str
    user_id: str
    name: str
    target_amount: Decimal
    target_date: date | None = None
    current_saved: Decimal
    monthly_contribution: Decimal
    priority: int
    status: str


def get_goals(user_id: str) -> list[Goal]:
    """List all goals for a user."""
    sql = """
        SELECT id, user_id, name, target_amount, target_date, current_amount as current_saved,
        0 as monthly_contribution, 1 as priority, 'active' as status
        FROM goals
        WHERE user_id = :user_id
    """
    params = [{"name": "user_id", "value": {"stringValue": user_id}}]
    records = execute_sql(sql, params)

    goals = []
    for row in records:
        td = row.get("target_date")
        goals.append(
            Goal(
                id=str(row["id"]),
                user_id=row["user_id"],
                name=row["name"],
                target_amount=Decimal(str(row["target_amount"])),
                target_date=date.fromisoformat(str(td)[:10]) if td else None,  # str, date or datetime depending on driver
                current_saved=Decimal(str(row["current_saved"])),
                monthly_contribution=Decimal(str(row["monthly_contribution"])),
                priority=int(row["priority"]),
                status=row["status"],
            )
        )
    return goals


class GoalProgress(BaseModel):
    goal_id: str
    name: str
    progress_pct: Decimal
    on_track: bool
    months_remaining: int


def track_progress(user_id: str) -> list[GoalProgress]:
    """Track progress percentage and on-track status for all goals."""
    goals = get_goals(user_id)
    results = []
    today = date.today()

    for g in goals:
        progress = (g.current_saved / g.target_amount) * Decimal("100") if g.target_amount > 0 else Decimal("100")
        months_remaining = 0
        if g.target_date:
            months_remaining = (g.target_date.year - today.year) * 12 + g.target_date.month - today.month

        # Simplified on-track logic:
        # Is current_saved + (monthly_contribution * months_remaining) >= target_amount?
        expected_final = g.current_saved + (g.monthly_contribution * max(0, months_remaining))
        on_track = expected_final >= g.target_amount

        results.append(
            GoalProgress(
                goal_id=g.id,
                name=g.name,
                progress_pct=round(progress, 2),
                on_track=on_track,
                months_remaining=max(0, months_remaining),
            )
        )
    return results


class GoalGap(BaseModel):
    goal_id: str
    shortfall: Decimal


def compute_gap(user_id: str) -> list[GoalGap]:
    """Calculate monetary shortfall for each goal based on current trajectory."""
    goals = get_goals(user_id)
    results = []
    today = date.today()

    for g in goals:
        months_remaining = 0
        if g.target_date:
            months_remaining = (g.target_date.year - today.year) * 12 + g.target_date.month - today.month

        expected_final = g.current_saved + (g.monthly_contribution * max(0, months_remaining))
        shortfall = max(Decimal("0"), g.target_amount - expected_final)

        results.append(GoalGap(goal_id=g.id, shortfall=round(shortfall, 2)))

    return results


class MonthlyRequired(BaseModel):
    goal_id: str
    required_monthly: Decimal
    current_monthly: Decimal
    difference: Decimal


def monthly_required(goal_id: str, user_id: str, assumed_return_pct: Decimal = Decimal("10.0")) -> MonthlyRequired:
    """Determine required monthly SIP to meet a goal, assuming a specified annual return."""
    goals = get_goals(user_id)
    target_goal = next((g for g in goals if g.id == goal_id), None)
    if not target_goal:
        raise ValueError(f"Goal {goal_id} not found")

    today = date.today()
    months_remaining = 0
    if target_goal.target_date:
        months_remaining = (target_goal.target_date.year - today.year) * 12 + target_goal.target_date.month - today.month

    if months_remaining <= 0:
        req = max(Decimal("0"), target_goal.target_amount - target_goal.current_saved)
        return MonthlyRequired(
            goal_id=goal_id,
            required_monthly=req,
            current_monthly=target_goal.monthly_contribution,
            difference=req - target_goal.monthly_contribution,
        )

    monthly_rate = (assumed_return_pct / Decimal("100")) / Decimal("12")

    # Future value of current savings
    fv_current = target_goal.current_saved * ((Decimal("1") + monthly_rate) ** months_remaining)
    remaining_target = max(Decimal("0"), target_goal.target_amount - fv_current)

    if remaining_target == 0:
        req = Decimal("0")
    else:
        # Future value of annuity formula to find PMT
        # FV = PMT * (((1 + r)^n - 1) / r) * (1+r)  -- if invested at start of month
        factor = (((Decimal("1") + monthly_rate) ** months_remaining) - Decimal("1")) / monthly_rate
        # Assuming end of month contributions for simplicity
        req = remaining_target / factor

    return MonthlyRequired(
        goal_id=goal_id,
        required_monthly=round(req, 2),
        current_monthly=target_goal.monthly_contribution,
        difference=round(req - target_goal.monthly_contribution, 2),
    )


class GoalImpact(BaseModel):
    goal_id: str
    expense_amount: Decimal
    original_months_remaining: int
    new_months_remaining: int
    delay_in_months: int


def goal_impact(goal_id: str, user_id: str, expense_amount: Decimal) -> GoalImpact:
    """Re-calculate goal completion date after a simulated expense
    taking away from current_saved."""
    goals = get_goals(user_id)
    target_goal = next((g for g in goals if g.id == goal_id), None)
    if not target_goal:
        raise ValueError(f"Goal {goal_id} not found")

    if target_goal.monthly_contribution <= 0:
        raise ValueError("Cannot calculate impact without a monthly contribution")

    # Original time to goal
    remaining_original = max(Decimal("0"), target_goal.target_amount - target_goal.current_saved)
    original_months = math.ceil(remaining_original / target_goal.monthly_contribution)

    # New time to goal
    new_saved = target_goal.current_saved - expense_amount
    remaining_new = max(Decimal("0"), target_goal.target_amount - new_saved)
    new_months = math.ceil(remaining_new / target_goal.monthly_contribution)

    return GoalImpact(
        goal_id=goal_id,
        expense_amount=expense_amount,
        original_months_remaining=original_months,
        new_months_remaining=new_months,
        delay_in_months=new_months - original_months,
    )


def simulate_new_goal(target_amount: Decimal, years: int, assumed_return_pct: Decimal = Decimal("10.0")) -> dict:
    """Calculate the required monthly SIP for a hypothetical new goal."""
    if years <= 0:
        return {"error": "years must be > 0"}

    months = years * 12
    rate_monthly = assumed_return_pct / Decimal("100.0") / Decimal("12.0")

    # Future Value of Annuity formula: FV = P * (((1 + r)^n - 1) / r)
    # So P = FV * r / ((1 + r)^n - 1)
    if rate_monthly > 0:
        num = target_amount * rate_monthly
        den = Decimal(math.pow(float(1 + rate_monthly), months)) - 1
        req = num / den
    else:
        req = target_amount / Decimal(months)

    return {
        "target_amount": str(target_amount),
        "years": years,
        "assumed_return_pct": str(assumed_return_pct),
        "required_monthly_sip": str(round(req, 2)),
    }
