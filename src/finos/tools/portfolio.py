"""Portfolio agent tools."""

from decimal import Decimal
from typing import Any

from pydantic import BaseModel, Field

from finos.tools.db import execute_sql


class Holding(BaseModel):
    ticker: str
    exchange: str
    quantity: Decimal
    avg_cost: Decimal
    current_price: Decimal
    unrealised_pnl: Decimal
    weight_pct: Decimal | None = None
    market_value: Decimal


def get_prices(user_id: str) -> list[Holding]:
    """Fetch current portfolio holdings and prices for a user."""
    sql = """
        SELECT ticker, exchange, quantity, avg_cost, current_price, unrealised_pnl, weight_pct
        FROM finos.holdings
        WHERE user_id = :user_id
    """
    params = [{"name": "user_id", "value": {"stringValue": user_id}}]
    records = execute_sql(sql, params)
    
    holdings = []
    for row in records:
        qty = Decimal(str(row["quantity"]))
        price = Decimal(str(row["current_price"]))
        holdings.append(
            Holding(
                ticker=row["ticker"],
                exchange=row["exchange"],
                quantity=qty,
                avg_cost=Decimal(str(row["avg_cost"])),
                current_price=price,
                unrealised_pnl=Decimal(str(row["unrealised_pnl"])),
                weight_pct=(
                    Decimal(str(row["weight_pct"])) if row.get("weight_pct") is not None else None
                ),
                market_value=qty * price,
            )
        )
    return holdings


class DriftResult(BaseModel):
    ticker: str
    current_weight: Decimal
    target_weight: Decimal
    drift_pct: Decimal


def compute_drift(user_id: str, target_allocations: dict[str, float]) -> list[DriftResult]:
    """Compare current allocation versus target allocation.
    
    target_allocations maps ticker -> target weight percentage (e.g. {"HDFCBANK": 20.0})
    """
    holdings = get_prices(user_id)
    total_value = sum(h.market_value for h in holdings)
    
    if total_value == Decimal("0"):
        return []
        
    results = []
    for h in holdings:
        current_weight = (h.market_value / total_value) * Decimal("100")
        target_weight = Decimal(str(target_allocations.get(h.ticker, 0.0)))
        drift = current_weight - target_weight
        results.append(
            DriftResult(
                ticker=h.ticker,
                current_weight=current_weight,
                target_weight=target_weight,
                drift_pct=drift,
            )
        )
    return results


class RebalanceAction(BaseModel):
    ticker: str
    action: str = Field(..., description="'BUY' or 'SELL'")
    quantity: Decimal
    estimated_value: Decimal


def rebalance_calc(user_id: str, target_allocations: dict[str, float]) -> list[RebalanceAction]:
    """Calculate buy/sell quantities to reset allocation to targets."""
    holdings = get_prices(user_id)
    total_value = sum(h.market_value for h in holdings)
    if total_value == Decimal("0"):
        return []

    actions = []
    for h in holdings:
        target_weight = Decimal(str(target_allocations.get(h.ticker, 0.0))) / Decimal("100")
        target_value = total_value * target_weight
        diff_value = target_value - h.market_value
        
        if abs(diff_value) < h.current_price:
            continue  # Not enough to buy/sell one full share
            
        quantity = abs(diff_value) / h.current_price
        
        actions.append(
            RebalanceAction(
                ticker=h.ticker,
                action="BUY" if diff_value > 0 else "SELL",
                quantity=quantity,
                estimated_value=abs(diff_value),
            )
        )
        
    return actions


def get_xirr(user_id: str) -> float:
    """Calculate the Extended Internal Rate of Return (XIRR) for the portfolio.
    
    Note: For this skeleton, we use a simplified approximation or dummy return.
    In production, this would fetch all tax_events and compute the exact roots.
    """
    # Fetch unrealized PNL over total cost as a naive return
    sql = """
        SELECT SUM(unrealised_pnl) as total_pnl, SUM(quantity * avg_cost) as total_cost
        FROM finos.holdings
        WHERE user_id = :user_id
    """
    params = [{"name": "user_id", "value": {"stringValue": user_id}}]
    records = execute_sql(sql, params)
    if not records or not records[0].get("total_cost"):
        return 0.0
        
    pnl = float(records[0]["total_pnl"] or 0)
    cost = float(records[0]["total_cost"])
    
    if cost == 0:
        return 0.0
    return (pnl / cost) * 100.0


class BenchmarkComparison(BaseModel):
    portfolio_return_pct: float
    benchmark_return_pct: float
    outperformance_pct: float


def compare_benchmark(user_id: str) -> BenchmarkComparison:
    """Compare portfolio return against a fixed benchmark (Nifty 50)."""
    portfolio_return = get_xirr(user_id)
    # Dummy Nifty 50 trailing return
    benchmark_return = 12.5 
    
    return BenchmarkComparison(
        portfolio_return_pct=portfolio_return,
        benchmark_return_pct=benchmark_return,
        outperformance_pct=portfolio_return - benchmark_return
    )


def sql_query(sql: str) -> list[dict[str, Any]]:
    """Execute a raw SQL query. Restricted to read-only statements."""
    if not sql.strip().upper().startswith("SELECT"):
        raise ValueError("Only SELECT queries are allowed for security.")
    return execute_sql(sql)
