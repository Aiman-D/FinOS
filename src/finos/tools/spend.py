"""Spend agent tools."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from pydantic import BaseModel

from finos.tools.db import execute_sql


class Transaction(BaseModel):
    id: str
    account_id: str
    amount: Decimal
    merchant: str
    category: str
    upi_ref: str | None = None
    ts: datetime
    is_recurring: bool
    is_anomaly: bool
    anomaly_score: Decimal | None = None


def get_transactions(user_id: str, days: int = 30) -> list[Transaction]:
    """Retrieve recent transactions for a user."""
    sql = """
        SELECT t.id, t.account_id, t.amount, t.merchant, t.category, t.upi_ref, t.ts,
        t.is_recurring, t.is_anomaly, t.anomaly_score
        FROM finos.transactions t
        JOIN finos.accounts a ON t.account_id = a.id
        WHERE a.user_id = :user_id
          AND t.ts >= :start_date
        ORDER BY t.ts DESC
    """
    start_date = (datetime.now(UTC) - timedelta(days=days)).isoformat()
    params = [
        {"name": "user_id", "value": {"stringValue": user_id}},
        {"name": "start_date", "value": {"stringValue": start_date}}
    ]
    records = execute_sql(sql, params)
    
    transactions = []
    for row in records:
        ts_str = row.get("ts")
        # Ensure 'ts' format matches Redshift string output
        # E.g., '2026-06-25 10:00:00'
        if ts_str and " " in ts_str and not ts_str.endswith("Z"):
            ts_str = ts_str.replace(" ", "T") + "Z"
            
        transactions.append(
            Transaction(
                id=str(row["id"]),
                account_id=str(row["account_id"]),
                amount=Decimal(str(row["amount"])),
                merchant=row["merchant"],
                category=row["category"],
                upi_ref=row.get("upi_ref"),
                ts=(
                    datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
                    if ts_str else datetime.now(UTC)
                ),
                is_recurring=bool(row["is_recurring"]),
                is_anomaly=bool(row["is_anomaly"]),
                anomaly_score=(
                    Decimal(str(row["anomaly_score"]))
                    if row.get("anomaly_score") is not None else None
                ),
            )
        )
    return transactions


class AnomalyResult(BaseModel):
    transaction_id: str
    amount: Decimal
    merchant: str
    category_avg: Decimal
    multiplier: Decimal


def detect_anomaly(user_id: str) -> list[AnomalyResult]:
    """Basic Z-score or threshold-based anomaly detection on spend.
    
    Returns transactions from the last 7 days that are > 3x the category average.
    """
    # Using SQL to compute category averages and join with recent transactions
    sql = """
        WITH category_avgs AS (
            SELECT category, AVG(amount) as avg_amount
            FROM finos.transactions t
            JOIN finos.accounts a ON t.account_id = a.id
            WHERE a.user_id = :user_id
            GROUP BY category
        )
        SELECT t.id, t.amount, t.merchant, c.avg_amount, t.category
        FROM finos.transactions t
        JOIN finos.accounts a ON t.account_id = a.id
        JOIN category_avgs c ON t.category = c.category
        WHERE a.user_id = :user_id
          AND t.ts >= :start_date
          AND t.amount > (c.avg_amount * 3)
          AND c.avg_amount > 0
    """
    start_date = (datetime.now(UTC) - timedelta(days=7)).isoformat()
    params = [
        {"name": "user_id", "value": {"stringValue": user_id}},
        {"name": "start_date", "value": {"stringValue": start_date}}
    ]
    records = execute_sql(sql, params)
    
    anomalies = []
    for row in records:
        amt = Decimal(str(row["amount"]))
        avg = Decimal(str(row["avg_amount"]))
        multiplier = amt / avg if avg > 0 else Decimal("0")
        anomalies.append(
            AnomalyResult(
                transaction_id=str(row["id"]),
                amount=round(amt, 2),
                merchant=row["merchant"],
                category_avg=round(avg, 2),
                multiplier=round(multiplier, 2)
            )
        )
    return anomalies


class Subscription(BaseModel):
    merchant: str
    monthly_cost: Decimal
    frequency_detected: int


def subscription_scan(user_id: str) -> list[Subscription]:
    """Identifies recurring merchants (potential subscriptions)."""
    # Simple logic: merchants with > 2 transactions in the last 90 days
    # marked as recurring, or where the name matches subscription patterns.
    sql = """
        SELECT merchant, COUNT(id) as freq, AVG(amount) as avg_cost
        FROM finos.transactions t
        JOIN finos.accounts a ON t.account_id = a.id
        WHERE a.user_id = :user_id
          AND t.ts >= :start_date
          AND t.is_recurring = true
        GROUP BY merchant
        HAVING COUNT(id) > 1
    """
    start_date = (datetime.now(UTC) - timedelta(days=90)).isoformat()
    params = [
        {"name": "user_id", "value": {"stringValue": user_id}},
        {"name": "start_date", "value": {"stringValue": start_date}}
    ]
    records = execute_sql(sql, params)
    
    subscriptions = []
    for row in records:
        subscriptions.append(
            Subscription(
                merchant=row["merchant"],
                monthly_cost=round(Decimal(str(row["avg_cost"])), 2),
                frequency_detected=int(row["freq"])
            )
        )
    return subscriptions


class LifestyleCreepResult(BaseModel):
    category: str
    current_month_spend: Decimal
    trailing_3m_avg: Decimal
    increase_pct: Decimal


def lifestyle_creep(user_id: str) -> list[LifestyleCreepResult]:
    """Analyzes trailing 3-month averages for category increases > 20%."""
    # current month
    now = datetime.now(UTC)
    current_month_start = now.replace(day=1, hour=0, minute=0, second=0).isoformat()
    # 3 months prior to current month
    three_months_ago = (now.replace(day=1) - timedelta(days=90)).replace(
        day=1, hour=0, minute=0, second=0
    ).isoformat()
    
    sql = """
        WITH trailing_spend AS (
            SELECT category, SUM(amount) / 3 as avg_spend
            FROM finos.transactions t
            JOIN finos.accounts a ON t.account_id = a.id
            WHERE a.user_id = :user_id
              AND t.ts >= :three_months_ago
              AND t.ts < :current_month_start
            GROUP BY category
        ),
        current_spend AS (
            SELECT category, SUM(amount) as total_spend
            FROM finos.transactions t
            JOIN finos.accounts a ON t.account_id = a.id
            WHERE a.user_id = :user_id
              AND t.ts >= :current_month_start
            GROUP BY category
        )
        SELECT c.category, c.total_spend, t.avg_spend
        FROM current_spend c
        JOIN trailing_spend t ON c.category = t.category
        WHERE t.avg_spend > 0
          AND c.total_spend > (t.avg_spend * 1.2) -- > 20% increase
    """
    params = [
        {"name": "user_id", "value": {"stringValue": user_id}},
        {"name": "current_month_start", "value": {"stringValue": current_month_start}},
        {"name": "three_months_ago", "value": {"stringValue": three_months_ago}}
    ]
    records = execute_sql(sql, params)
    
    creep = []
    for row in records:
        curr = Decimal(str(row["total_spend"]))
        avg = Decimal(str(row["avg_spend"]))
        inc = ((curr - avg) / avg) * Decimal("100")
        
        creep.append(
            LifestyleCreepResult(
                category=row["category"],
                current_month_spend=round(curr, 2),
                trailing_3m_avg=round(avg, 2),
                increase_pct=round(inc, 2)
            )
        )
    return creep


class CategoryBreakdown(BaseModel):
    category: str
    total_spend: Decimal
    percentage: Decimal


def category_breakdown(user_id: str, month: int, year: int) -> list[CategoryBreakdown]:
    """Groups spend by category for a given month and year."""
    start_date = datetime(year, month, 1, tzinfo=UTC).isoformat()
    if month == 12:
        end_date = datetime(year + 1, 1, 1, tzinfo=UTC).isoformat()
    else:
        end_date = datetime(year, month + 1, 1, tzinfo=UTC).isoformat()
        
    sql = """
        SELECT category, SUM(amount) as total_spend
        FROM finos.transactions t
        JOIN finos.accounts a ON t.account_id = a.id
        WHERE a.user_id = :user_id
          AND t.ts >= :start_date
          AND t.ts < :end_date
        GROUP BY category
    """
    params = [
        {"name": "user_id", "value": {"stringValue": user_id}},
        {"name": "start_date", "value": {"stringValue": start_date}},
        {"name": "end_date", "value": {"stringValue": end_date}}
    ]
    records = execute_sql(sql, params)
    
    total_all = sum(Decimal(str(r.get("total_spend") or 0)) for r in records)
    
    breakdown = []
    for row in records:
        cat_total = Decimal(str(row.get("total_spend") or 0))
        pct = (cat_total / total_all) * Decimal("100") if total_all > 0 else Decimal("0")
        breakdown.append(
            CategoryBreakdown(
                category=row["category"],
                total_spend=round(cat_total, 2),
                percentage=round(pct, 2)
            )
        )
    
    return sorted(breakdown, key=lambda x: x.total_spend, reverse=True)
