"""Deterministic Portfolio Management & Quantitative Returns Engine.

Provides:
- Exact date-based Extended Internal Rate of Return (XIRR) solver using Newton-Raphson with bisection fallback
- Compound Annual Growth Rate (CAGR) calculation
- Systematic Investment Plan (SIP) future value projector with step-up support
- Portfolio drift monitoring and rebalancing trade generation
- Benchmark outperformance comparison
"""

from __future__ import annotations

from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from pydantic import BaseModel, Field

from finos.tools.db import execute_sql


def d(val: Any) -> Decimal:
    return Decimal(str(val))


def quant(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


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
    # Query holding table with fallback for holding/holdings
    sql = """
        SELECT ticker, exchange, quantity, avg_cost, current_price, unrealised_pnl, weight_pct
        FROM holding
        WHERE user_id = :user_id
    """
    params = {"user_id": user_id}
    records = execute_sql(sql, params)

    if not records:
        # Try plural table name in case postgres has plural
        sql_alt = """
            SELECT ticker, exchange, quantity, avg_cost, current_price, unrealised_pnl, weight_pct
            FROM holdings
            WHERE user_id = :user_id
        """
        records = execute_sql(sql_alt, params)

    holdings = []
    for row in records:
        qty = d(row["quantity"])
        price = d(row["current_price"])
        holdings.append(
            Holding(
                ticker=str(row["ticker"]),
                exchange=str(row["exchange"]),
                quantity=quant(qty),
                avg_cost=quant(d(row["avg_cost"])),
                current_price=quant(price),
                unrealised_pnl=quant(d(row["unrealised_pnl"])),
                weight_pct=quant(d(row["weight_pct"])) if row.get("weight_pct") is not None else None,
                market_value=quant(qty * price),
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

    if total_value <= Decimal("0"):
        return []

    results = []
    for h in holdings:
        current_weight = (h.market_value / total_value) * Decimal("100")
        target_weight = d(target_allocations.get(h.ticker, 0.0))
        drift = current_weight - target_weight
        results.append(
            DriftResult(
                ticker=h.ticker,
                current_weight=quant(current_weight),
                target_weight=quant(target_weight),
                drift_pct=quant(drift),
            )
        )
    return results


class RebalanceAction(BaseModel):
    ticker: str
    action: str = Field(..., description="'BUY' or 'SELL'")
    quantity: Decimal
    estimated_value: Decimal


def rebalance_calc(user_id: str, target_allocations: dict[str, float]) -> list[RebalanceAction]:
    """Calculate exact buy/sell quantities to reset portfolio allocation to targets."""
    holdings = get_prices(user_id)
    total_value = sum(h.market_value for h in holdings)
    if total_value <= Decimal("0"):
        return []

    actions = []
    for h in holdings:
        target_weight = d(target_allocations.get(h.ticker, 0.0)) / Decimal("100")
        target_value = total_value * target_weight
        diff_value = target_value - h.market_value

        if h.current_price <= Decimal("0") or abs(diff_value) < h.current_price:
            continue

        quantity = abs(diff_value) / h.current_price

        actions.append(
            RebalanceAction(
                ticker=h.ticker,
                action="BUY" if diff_value > 0 else "SELL",
                quantity=quant(quantity),
                estimated_value=quant(abs(diff_value)),
            )
        )

    return actions


def calculate_cagr(
    beginning_value: Decimal | float,
    ending_value: Decimal | float,
    years: Decimal | float,
) -> float:
    """Compute Compound Annual Growth Rate (CAGR).

    CAGR = (Ending Value / Beginning Value) ** (1 / years) - 1
    """
    bv = float(beginning_value)
    ev = float(ending_value)
    y = float(years)

    if bv <= 0 or ev <= 0 or y <= 0:
        return 0.0

    cagr = (ev / bv) ** (1.0 / y) - 1.0
    return round(cagr * 100.0, 2)


class SipProjection(BaseModel):
    monthly_investment: Decimal
    tenure_years: int
    annual_return_pct: Decimal
    total_invested: Decimal
    estimated_returns: Decimal
    total_future_value: Decimal
    step_up_pct: Decimal = Decimal("0.0")


def project_sip(
    monthly_investment: Decimal | float,
    annual_return_pct: Decimal | float = 12.0,
    tenure_years: int = 10,
    step_up_pct: Decimal | float = 0.0,
) -> SipProjection:
    """Project future wealth accumulated through an Indian mutual fund SIP.

    Supports yearly step-up SIPs (annual increment in monthly SIP).
    Formula for flat SIP: FV = P * [((1 + i)^n - 1) / i] * (1 + i)
    """
    p = d(monthly_investment)
    r_annual = d(annual_return_pct)
    t = tenure_years
    step = d(step_up_pct) / Decimal("100")

    if p <= Decimal("0") or t <= 0:
        return SipProjection(
            monthly_investment=quant(p),
            tenure_years=t,
            annual_return_pct=quant(r_annual),
            total_invested=Decimal("0.00"),
            estimated_returns=Decimal("0.00"),
            total_future_value=Decimal("0.00"),
        )

    i = (r_annual / Decimal("100")) / Decimal("12")
    total_months = t * 12

    # If step-up is zero, use exact closed-form annuity formula
    if step == Decimal("0"):
        if i > Decimal("0"):
            mult = Decimal(str(pow(float(1 + i), total_months)))
            fv = p * ((mult - 1) / i) * (1 + i)
        else:
            fv = p * Decimal(str(total_months))
        invested = p * Decimal(str(total_months))
    else:
        # Month by month simulation for annual step-up
        fv = Decimal("0")
        invested = Decimal("0")
        current_monthly = p

        for m in range(total_months):
            if m > 0 and m % 12 == 0:
                current_monthly *= Decimal("1.00") + step

            invested += current_monthly
            # Each monthly installment compounds for (total_months - m) months
            months_left = total_months - m
            term = current_monthly * Decimal(str(pow(float(1 + i), months_left)))
            fv += term

    returns = max(Decimal("0.00"), fv - invested)

    return SipProjection(
        monthly_investment=quant(p),
        tenure_years=t,
        annual_return_pct=quant(r_annual),
        total_invested=quant(invested),
        estimated_returns=quant(returns),
        total_future_value=quant(fv),
        step_up_pct=quant(step * Decimal("100")),
    )


def calculate_xirr(
    cashflows: list[tuple[date, float]],
    guess: float = 0.1,
    max_iterations: int = 100,
    tolerance: float = 1e-6,
) -> float:
    """Calculate exact Extended Internal Rate of Return (XIRR) for irregular cash flows.

    Uses Newton-Raphson method with automated bisection fallback for robust convergence.
    Cashflows must contain at least one negative and one positive value.
    """
    if len(cashflows) < 2:
        return 0.0

    # Ensure cashflows are sorted chronologically
    sorted_cfs = sorted(cashflows, key=lambda x: x[0])
    d0 = sorted_cfs[0][0]

    # Verify both positive and negative values exist
    has_pos = any(cf[1] > 0 for cf in sorted_cfs)
    has_neg = any(cf[1] < 0 for cf in sorted_cfs)
    if not (has_pos and has_neg):
        return 0.0

    days = [(cf[0] - d0).days for cf in sorted_cfs]
    amounts = [float(cf[1]) for cf in sorted_cfs]

    def _npv(rate: float) -> float:
        if rate <= -1.0:
            return float("inf")
        val = 0.0
        for amt, day in zip(amounts, days, strict=False):
            val += amt / ((1.0 + rate) ** (day / 365.0))
        return val

    def _derivative(rate: float) -> float:
        if rate <= -1.0:
            return float("-inf")
        d_val = 0.0
        for amt, day in zip(amounts, days, strict=False):
            d_val -= (day / 365.0) * amt / ((1.0 + rate) ** (day / 365.0 + 1.0))
        return d_val

    # 1. Newton-Raphson
    r = guess
    for _ in range(max_iterations):
        val = _npv(r)
        if abs(val) < tolerance:
            return round(r * 100.0, 2)
        deriv = _derivative(r)
        if abs(deriv) < 1e-9:
            break
        r_new = r - val / deriv
        if r_new <= -0.999 or r_new > 10.0:
            break
        if abs(r_new - r) < tolerance:
            return round(r_new * 100.0, 2)
        r = r_new

    # 2. Bisection Fallback if Newton did not converge
    low = -0.99
    high = 5.0
    f_low = _npv(low)
    f_high = _npv(high)

    if f_low * f_high <= 0:
        for _ in range(60):
            mid = (low + high) / 2.0
            f_mid = _npv(mid)
            if abs(f_mid) < tolerance or (high - low) / 2.0 < tolerance:
                return round(mid * 100.0, 2)
            if f_mid * f_low > 0:
                low = mid
                f_low = f_mid
            else:
                high = mid
        return round(((low + high) / 2.0) * 100.0, 2)

    return 0.0


def get_xirr(user_id: str) -> float:
    """Fetch user holdings and compute annualized portfolio XIRR."""
    holdings = get_prices(user_id)
    if not holdings:
        return 0.0

    total_cost = sum(h.quantity * h.avg_cost for h in holdings)
    total_market_value = sum(h.market_value for h in holdings)

    if total_cost <= Decimal("0"):
        return 0.0

    # Build simulated 1-year historical cashflow:
    # Day 0: initial investment (-total_cost)
    # Today (Day 365): current portfolio valuation (+total_market_value)
    today = date.today()
    try:
        start_date = today.replace(year=today.year - 1)
    except ValueError:
        # Handle leap day
        start_date = today.replace(year=today.year - 1, day=28)

    cashflows = [
        (start_date, -float(total_cost)),
        (today, float(total_market_value)),
    ]

    return calculate_xirr(cashflows)


class BenchmarkComparison(BaseModel):
    portfolio_return_pct: float
    benchmark_return_pct: float
    outperformance_pct: float


def compare_benchmark(user_id: str, benchmark_return_pct: float = 12.5) -> BenchmarkComparison:
    """Compare portfolio return against a benchmark (default 12.5% Nifty 50 TRI)."""
    portfolio_return = get_xirr(user_id)

    return BenchmarkComparison(
        portfolio_return_pct=portfolio_return,
        benchmark_return_pct=benchmark_return_pct,
        outperformance_pct=round(portfolio_return - benchmark_return_pct, 2),
    )
