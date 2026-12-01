"""FinOS MCP server.

Exposes the deterministic tools in ``finos.tools`` and the companion actions (expenses,
reminders, habits) over the Model Context Protocol, so any MCP client can query a FinOS
user's portfolio, loans, taxes, goals and spending with exact numbers.

The server talks to the database directly (same ``DATABASE_URL`` / SQLite fallback as the
API), so it needs no JWT. It acts for one user, taken from ``FINOS_USER_ID``
(default ``demo@finos.ai``, the user ``make seed`` creates). Raw SQL is deliberately not exposed.

Run it with ``finos-mcp`` (stdio transport).
"""

from __future__ import annotations

import contextlib
import logging
import os
import sys
from collections.abc import Iterator
from datetime import datetime
from decimal import Decimal
from typing import Annotated, Any, Literal

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import Field
from sqlmodel import Session

from finos.companion import service
from finos.companion.nlp import LOCAL_TZ
from finos.db import engine as db
from finos.db.models import Reminder
from finos.tools import debt, goals, portfolio, rag, spend, tax

logger = logging.getLogger("finos.mcp")

DEFAULT_USER_ID = "demo@finos.ai"

mcp = MCPServer(
    "finos",
    instructions=(
        "FinOS: personal finance data and calculators for an Indian retail investor (amounts in INR). "
        "Every number comes from deterministic code: quote tool output rather than doing arithmetic yourself. "
        "FinOS is educational, not SEBI-registered investment advice; say so when giving recommendations."
    ),
)

READ = ToolAnnotations(readOnlyHint=True, openWorldHint=False)
CALC = ToolAnnotations(readOnlyHint=True, idempotentHint=True, openWorldHint=False)
WRITE = ToolAnnotations(readOnlyHint=False, destructiveHint=False, openWorldHint=False)
DELETE = ToolAnnotations(readOnlyHint=False, destructiveHint=True, idempotentHint=True, openWorldHint=False)

Rupees = Annotated[float, Field(ge=0, description="Amount in INR")]
Pct = Annotated[float, Field(ge=0, le=100, description="Percentage, e.g. 12.5 for 12.5%")]
FinancialYear = Annotated[str, Field(pattern=r"^\d{4}-\d{2}$", description="Indian financial year, e.g. '2024-25'")]


def user_id() -> str:
    return os.getenv("FINOS_USER_ID", "").strip() or DEFAULT_USER_ID


def _dec(x: float) -> Decimal:
    return Decimal(str(x))


@contextlib.contextmanager
def _user_errors() -> Iterator[None]:
    """Surface tool-level ValueErrors (unknown id, missing data) to the client instead of a generic failure."""
    try:
        yield
    except ValueError as exc:
        raise ToolError(str(exc)) from exc


def _session() -> Session:
    return Session(db.engine)


# ----------------------------------------------------------------- portfolio


@mcp.tool(annotations=READ)
def get_holdings() -> list[portfolio.Holding]:
    """List the user's holdings with quantity, average cost, current price, market value and unrealised P&L."""
    return portfolio.get_prices(user_id())


@mcp.tool(annotations=READ)
def get_portfolio_xirr() -> dict[str, float]:
    """Annualised XIRR of the user's portfolio, as a percentage."""
    return {"xirr_pct": portfolio.get_xirr(user_id())}


@mcp.tool(annotations=READ)
def compare_to_benchmark(benchmark_return_pct: Pct = 12.5) -> portfolio.BenchmarkComparison:
    """Compare the portfolio's return with a benchmark (default 12.5%, Nifty 50 TRI)."""
    return portfolio.compare_benchmark(user_id(), benchmark_return_pct)


@mcp.tool(annotations=READ)
def portfolio_drift(target_allocations: dict[str, float]) -> list[portfolio.DriftResult]:
    """Current vs target weight per holding. target_allocations maps ticker -> target weight % (e.g. {"HDFCBANK": 20})."""
    return portfolio.compute_drift(user_id(), target_allocations)


@mcp.tool(annotations=READ)
def rebalance_plan(target_allocations: dict[str, float]) -> list[portfolio.RebalanceAction]:
    """Exact buy/sell quantities to move the portfolio to target weights (ticker -> target weight %)."""
    return portfolio.rebalance_calc(user_id(), target_allocations)


@mcp.tool(annotations=CALC)
def project_sip(
    monthly_investment: Rupees,
    annual_return_pct: Pct = 12.0,
    tenure_years: Annotated[int, Field(ge=1, le=60)] = 10,
    step_up_pct: Pct = 0.0,
) -> portfolio.SipProjection:
    """Project the future value of a monthly SIP, optionally with a yearly step-up."""
    return portfolio.project_sip(monthly_investment, annual_return_pct, tenure_years, step_up_pct)


@mcp.tool(annotations=CALC)
def calculate_cagr(
    beginning_value: Annotated[float, Field(gt=0)],
    ending_value: Annotated[float, Field(ge=0)],
    years: Annotated[float, Field(gt=0)],
) -> dict[str, float]:
    """Compound annual growth rate between two values, as a percentage."""
    return {"cagr_pct": portfolio.calculate_cagr(beginning_value, ending_value, years)}


# ---------------------------------------------------------------------- debt


@mcp.tool(annotations=READ)
def get_loans() -> list[debt.Loan]:
    """List the user's active loans with outstanding balance, rate, EMI and next due date."""
    return debt.get_emis(user_id())


@mcp.tool(annotations=READ)
def loan_amortisation(loan_id: str) -> list[debt.AmortizationRow]:
    """Month-by-month amortisation schedule for one of the user's loans (loan_id from get_loans)."""
    with _user_errors():
        return debt.amortise(loan_id, user_id())


@mcp.tool(annotations=READ)
def debt_payoff_order(method: Literal["avalanche", "snowball"] = "avalanche") -> list[debt.PayoffRank]:
    """Order in which to pay off debts: avalanche (highest rate first) or snowball (smallest balance first)."""
    return debt.payoff_rank(user_id(), method)


@mcp.tool(annotations=READ)
def prepayment_savings(loan_id: str, prepayment_amount: Rupees) -> debt.PrepaymentResult:
    """Interest and months saved by making a one-time prepayment on a loan now."""
    with _user_errors():
        return debt.interest_saved(loan_id, user_id(), prepayment_amount)


@mcp.tool(annotations=CALC)
def prepay_vs_invest(
    surplus_amount: Rupees,
    loan_interest_rate_pct: Pct,
    tenure_years: Annotated[int, Field(ge=1, le=40)] = 5,
    expected_equity_cagr_pct: Pct = 12.0,
    tax_bracket_pct: Pct = 30.0,
    is_home_loan: bool = True,
) -> debt.TradeoffComparison:
    """Compare prepaying a loan with investing the same surplus in equity, including tax effects and sensitivity scenarios."""
    return debt.prepay_vs_invest_tradeoff(surplus_amount, loan_interest_rate_pct, tenure_years, expected_equity_cagr_pct, tax_bracket_pct, is_home_loan)


@mcp.tool(annotations=READ)
def credit_utilisation(total_limit: Annotated[float, Field(gt=0)] = 500000.0) -> debt.CreditUtilisation:
    """Credit card utilisation against the given total credit limit."""
    return debt.credit_utilisation(user_id(), total_limit)


@mcp.tool(annotations=CALC)
def simulate_loan(
    principal: Annotated[float, Field(gt=0)],
    annual_rate_pct: Pct,
    tenure_months: Annotated[int, Field(ge=1, le=480)],
) -> dict[str, Any]:
    """EMI, total interest and total payable for a hypothetical loan."""
    return debt.simulate_loan(principal, annual_rate_pct, tenure_months)


# ----------------------------------------------------------------------- tax


@mcp.tool(annotations=READ)
def compare_tax_regimes(
    gross_income: Rupees,
    section_80c: Rupees | None = None,
    section_80d: Rupees = 25000.0,
    home_loan_interest_24b: Rupees = 0.0,
    nps_80ccd_1b: Rupees = 0.0,
) -> tax.RegimeComparison:
    """Old vs new income tax regime (FY 2024-25 slabs). section_80c defaults to the user's recorded 80C investments."""
    return tax.regime_compare(user_id(), gross_income, section_80c, section_80d, home_loan_interest_24b, nps_80ccd_1b)


@mcp.tool(annotations=READ)
def capital_gains(financial_year: FinancialYear = "2024-25") -> dict[str, tax.CapitalGains]:
    """Long-term and short-term capital gains tax on equity for a financial year."""
    uid = user_id()
    return {"ltcg": tax.compute_ltcg(uid, financial_year), "stcg": tax.compute_stcg(uid, financial_year)}


@mcp.tool(annotations=READ)
def section_80c_status(financial_year: FinancialYear = "2024-25") -> tax.Section80C:
    """How much of the ₹1.5L Section 80C limit is used and how much headroom remains."""
    return tax.check_80c(user_id(), financial_year)


@mcp.tool(annotations=READ)
def advance_tax_schedule(
    total_estimated_liability: Rupees,
    paid_so_far: Rupees = 0.0,
    current_date: Literal["June 15", "September 15", "December 15", "March 15"] = "March 15",
) -> tax.AdvanceTax:
    """Advance tax due by the given instalment deadline (Sections 208/211)."""
    return tax.advance_tax_due(user_id(), total_estimated_liability, paid_so_far, current_date)


@mcp.tool(annotations=READ)
def tax_loss_harvesting() -> list[tax.HarvestOpportunity]:
    """Holdings with unrealised losses that could be booked to offset capital gains."""
    return tax.harvest_scan(user_id())


# --------------------------------------------------------------------- goals


@mcp.tool(annotations=READ)
def get_goals() -> list[goals.Goal]:
    """List the user's financial goals."""
    return goals.get_goals(user_id())


@mcp.tool(annotations=READ)
def goal_progress() -> list[goals.GoalProgress]:
    """Progress percentage and on-track status for every goal."""
    return goals.track_progress(user_id())


@mcp.tool(annotations=READ)
def goal_gaps() -> list[goals.GoalGap]:
    """Shortfall for each goal on its current trajectory."""
    return goals.compute_gap(user_id())


@mcp.tool(annotations=READ)
def goal_monthly_required(goal_id: str, assumed_return_pct: Pct = 10.0) -> goals.MonthlyRequired:
    """Monthly SIP needed to reach a goal (goal_id from get_goals)."""
    with _user_errors():
        return goals.monthly_required(goal_id, user_id(), _dec(assumed_return_pct))


@mcp.tool(annotations=READ)
def purchase_goal_impact(goal_id: str, expense_amount: Rupees) -> goals.GoalImpact:
    """How a one-off expense delays a goal (goal_id from get_goals)."""
    with _user_errors():
        return goals.goal_impact(goal_id, user_id(), _dec(expense_amount))


@mcp.tool(annotations=CALC)
def plan_new_goal(
    target_amount: Annotated[float, Field(gt=0)],
    years: Annotated[int, Field(ge=1, le=60)],
    assumed_return_pct: Pct = 10.0,
) -> dict[str, Any]:
    """Monthly SIP needed for a hypothetical new goal."""
    return goals.simulate_new_goal(_dec(target_amount), years, _dec(assumed_return_pct))


# --------------------------------------------------------------------- spend


@mcp.tool(annotations=READ)
def get_transactions(days: Annotated[int, Field(ge=1, le=3650)] = 30) -> list[spend.Transaction]:
    """The user's transactions from the last N days."""
    return spend.get_transactions(user_id(), days)


@mcp.tool(annotations=READ)
def spend_by_category(month: Annotated[int, Field(ge=1, le=12)], year: Annotated[int, Field(ge=2000, le=2100)]) -> list[spend.CategoryBreakdown]:
    """Spending grouped by category for one month."""
    return spend.category_breakdown(user_id(), month, year)


@mcp.tool(annotations=READ)
def spending_anomalies() -> list[spend.AnomalyResult]:
    """Transactions that are unusually large for their category."""
    return spend.detect_anomaly(user_id())


@mcp.tool(annotations=READ)
def find_subscriptions() -> list[spend.Subscription]:
    """Recurring merchants that look like subscriptions, with monthly cost."""
    return spend.subscription_scan(user_id())


@mcp.tool(annotations=READ)
def lifestyle_creep() -> list[spend.LifestyleCreepResult]:
    """Categories whose trailing 3-month spend rose by more than 20%."""
    return spend.lifestyle_creep(user_id())


# ---------------------------------------------------------------- knowledge


@mcp.tool(annotations=READ)
def search_policy_docs(query: Annotated[str, Field(min_length=2, max_length=500)], n_results: Annotated[int, Field(ge=1, le=10)] = 3) -> list[dict[str, Any]]:
    """Hybrid (BM25 + vector) search over FinOS policy documents. Returns passages with citations."""
    return rag.query_documents(query, n_results)


# ----------------------------------------------------------------- companion


@mcp.tool(annotations=READ)
def daily_summary() -> dict[str, Any]:
    """Today's and this month's spend, upcoming reminders and habit streaks."""
    with _session() as s:
        return service.daily_summary(s, user_id())


@mcp.tool(annotations=WRITE)
def log_expense(
    amount: Annotated[float, Field(gt=0, le=10_000_000, description="Amount in INR")],
    merchant: Annotated[str, Field(min_length=1, max_length=200)],
    category: Annotated[str | None, Field(max_length=100, description="Leave empty to auto-categorise from the merchant")] = None,
    spent_at: Annotated[datetime | None, Field(description="ISO 8601 time of the expense (default now); no offset means local time")] = None,
) -> dict[str, Any]:
    """Record an expense for the user. It also becomes searchable by the FinOS agents."""
    if spent_at is not None and spent_at.tzinfo is None:
        spent_at = spent_at.replace(tzinfo=LOCAL_TZ)
    with _session() as s:
        txn = service.log_expense(s, user_id(), amount, merchant.strip(), category, spent_at)
        return {"id": txn.id, "amount": txn.amount, "merchant": txn.merchant, "category": txn.category, "date": service.as_utc(txn.date).isoformat()}


@mcp.tool(annotations=WRITE)
def create_reminder(
    text: Annotated[str, Field(min_length=1, max_length=500)],
    due_at: Annotated[datetime, Field(description="ISO 8601 due time. Times without an offset are read as local (FINOS_TIMEZONE).")],
) -> dict[str, Any]:
    """Schedule a reminder; the FinOS worker delivers it over Telegram or email when due."""
    with _session() as s:
        r = service.create_reminder(s, user_id(), text.strip(), due_at, source="mcp")
        return _reminder_dict(r)


@mcp.tool(annotations=READ)
def list_reminders(pending_only: bool = True) -> list[dict[str, Any]]:
    """The user's reminders, soonest first."""
    with _session() as s:
        return [_reminder_dict(r) for r in service.list_reminders(s, user_id(), pending_only)]


@mcp.tool(annotations=DELETE)
def cancel_reminder(reminder_id: int) -> dict[str, Any]:
    """Delete one of the user's reminders (reminder_id from list_reminders)."""
    with _session() as s:
        r = s.get(Reminder, reminder_id)
        if r is None or r.user_id != user_id():
            raise ToolError(f"Reminder {reminder_id} not found")
        s.delete(r)
        s.commit()
        return {"deleted": reminder_id}


@mcp.tool(annotations=WRITE)
def log_habit(name: Annotated[str, Field(min_length=1, max_length=100)]) -> dict[str, Any]:
    """Mark a habit as done today (idempotent) and return its current streak."""
    with _session() as s:
        habit, streak = service.log_habit(s, user_id(), name)
        return {"habit": habit.name, "streak_days": streak}


def _reminder_dict(r: Reminder) -> dict[str, Any]:
    due = service.as_utc(r.due_at)
    return {"id": r.id, "text": r.text, "due_at": due.isoformat(), "due_local": due.astimezone(LOCAL_TZ).isoformat(), "delivered": r.delivered}


# ---------------------------------------------------------------------- main


def main() -> None:
    """Entry point for ``finos-mcp`` (stdio). stdout carries the protocol, so everything else goes to stderr."""
    logging.basicConfig(level=os.getenv("FINOS_LOG_LEVEL", "WARNING"), stream=sys.stderr)
    with contextlib.redirect_stdout(sys.stderr):
        db.create_db_and_tables()
    mcp.run()


if __name__ == "__main__":
    main()
