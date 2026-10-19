from decimal import Decimal

from pydantic import BaseModel

from finos.tools.db import execute_sql


class FireNumber(BaseModel):
    current_annual_spend: Decimal
    fire_target_25x: Decimal
    current_net_worth: Decimal
    gap: Decimal
    is_fi: bool


def calculate_fire_number(user_id: str) -> FireNumber:
    """Calculate the FIRE (Financial Independence, Retire Early) number based on current spend and net worth."""
    # Approximate current annual spend by multiplying last 30 days spend by 12
    spend_sql = """
        SELECT SUM(amount) as trailing_spend
        FROM transactions
        WHERE user_id = :user_id
    """
    spend_records = execute_sql(spend_sql, {"user_id": user_id})
    monthly_spend = Decimal(str(spend_records[0].get("trailing_spend") or 0)) if spend_records else Decimal("0")
    annual_spend = monthly_spend * Decimal("12")

    # Standard 4% safe withdrawal rate means target is 25x annual spend
    target = annual_spend * Decimal("25")

    # Calculate current net worth (assets - liabilities)
    assets_sql = """
        SELECT SUM(current_price * quantity) as total_assets
        FROM holding
        WHERE user_id = :user_id
    """
    assets_records = execute_sql(assets_sql, {"user_id": user_id})
    if not assets_records or assets_records[0].get("total_assets") is None:
        # Fallback to plural table name if applicable
        assets_records = execute_sql("SELECT SUM(current_price * quantity) as total_assets FROM holdings WHERE user_id = :user_id", {"user_id": user_id})
    assets = Decimal(str(assets_records[0].get("total_assets") or 0)) if assets_records else Decimal("0")

    debt_sql = """
        SELECT SUM(balance) as total_debt
        FROM loans
        WHERE user_id = :user_id
    """
    debt_records = execute_sql(debt_sql, {"user_id": user_id})
    debt = Decimal(str(debt_records[0].get("total_debt") or 0)) if debt_records else Decimal("0")

    net_worth = assets - debt
    gap = max(Decimal("0"), target - net_worth)

    return FireNumber(
        current_annual_spend=round(annual_spend, 2),
        fire_target_25x=round(target, 2),
        current_net_worth=round(net_worth, 2),
        gap=round(gap, 2),
        is_fi=net_worth >= target and target > 0,
    )
