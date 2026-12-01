"""End-to-end tests for the FinOS MCP server: every tool is called through the MCP layer against a seeded SQLite DB."""

from datetime import UTC, datetime, timedelta

import jwt
import pytest
from mcp.server.auth.middleware.auth_context import auth_context_var
from mcp.server.auth.middleware.bearer_auth import AuthenticatedUser
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import CallToolResult
from sqlmodel import Session, SQLModel, create_engine, select

import finos.db.models  # noqa: F401  (register tables)
from finos.db.models import Goal, Holding, Loan, Reminder, Transaction
from finos.mcp import server

pytestmark = pytest.mark.anyio

USER = "mcp-test@finos.ai"
NOW = datetime.now(UTC)


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
def db(monkeypatch, tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'mcp.db'}")
    SQLModel.metadata.create_all(engine)
    monkeypatch.setattr("finos.db.engine.engine", engine)
    monkeypatch.setattr("finos.tools.db.engine", engine)
    monkeypatch.setenv("FINOS_USER_ID", USER)
    with Session(engine) as s:
        s.add_all(
            [
                Holding(user_id=USER, ticker="HDFCBANK", exchange="NSE", quantity=10, avg_cost=1500, current_price=1650, unrealised_pnl=1500, weight_pct=60),
                Holding(user_id=USER, ticker="TCS", exchange="NSE", quantity=3, avg_cost=4000, current_price=3700, unrealised_pnl=-900, weight_pct=40),
                Holding(user_id="someone-else", ticker="INFY", exchange="NSE", quantity=1, avg_cost=1, current_price=1, unrealised_pnl=0),
                Loan(user_id=USER, lender="SBI", balance=3_000_000, emi=30_000, rate=8.65, next_due=NOW + timedelta(days=10)),
                Goal(user_id=USER, name="House", target_amount=2_000_000, current_amount=500_000, target_date=NOW + timedelta(days=5 * 365)),
                *[Transaction(user_id=USER, date=NOW - timedelta(days=i), merchant="Swiggy", category="Food Delivery", amount=400 + i) for i in range(1, 6)],
            ]
        )
        s.commit()
    return engine


async def call(tool: str, **args):
    result = await server.mcp.call_tool(tool, args)
    assert isinstance(result, CallToolResult)
    assert not result.is_error, result.content
    return result.structured_content


async def test_registers_all_tools_without_raw_sql():
    names = {t.name for t in await server.mcp.list_tools()}
    assert len(names) >= 35
    assert {"get_holdings", "compare_tax_regimes", "log_expense", "create_reminder", "cancel_reminder"} <= names
    assert not any("sql" in n for n in names)


async def test_write_tools_are_annotated():
    tools = {t.name: t for t in await server.mcp.list_tools()}
    assert tools["get_holdings"].annotations.read_only_hint is True
    assert tools["log_expense"].annotations.read_only_hint is False
    assert tools["cancel_reminder"].annotations.destructive_hint is True


async def test_user_defaults_to_demo(monkeypatch):
    monkeypatch.delenv("FINOS_USER_ID", raising=False)
    assert server.user_id() == "demo@finos.ai"


async def test_holdings_are_scoped_to_configured_user(db):
    out = await call("get_holdings")
    assert sorted(h["ticker"] for h in out["result"]) == ["HDFCBANK", "TCS"]


@pytest.mark.parametrize(
    ("name", "args"),
    [
        ("get_portfolio_xirr", {}),
        ("compare_to_benchmark", {}),
        ("portfolio_drift", {"target_allocations": {"HDFCBANK": 50, "TCS": 50}}),
        ("rebalance_plan", {"target_allocations": {"HDFCBANK": 50, "TCS": 50}}),
        ("project_sip", {"monthly_investment": 10000, "step_up_pct": 10}),
        ("calculate_cagr", {"beginning_value": 100, "ending_value": 200, "years": 5}),
        ("debt_payoff_order", {"method": "snowball"}),
        ("prepay_vs_invest", {"surplus_amount": 200000, "loan_interest_rate_pct": 9}),
        ("credit_utilisation", {}),
        ("simulate_loan", {"principal": 500000, "annual_rate_pct": 10, "tenure_months": 60}),
        ("compare_tax_regimes", {"gross_income": 1800000}),
        ("capital_gains", {}),
        ("section_80c_status", {}),
        ("advance_tax_schedule", {"total_estimated_liability": 200000, "current_date": "December 15"}),
        ("tax_loss_harvesting", {}),
        ("goal_progress", {}),
        ("goal_gaps", {}),
        ("plan_new_goal", {"target_amount": 1000000, "years": 5}),
        ("get_transactions", {"days": 30}),
        ("spend_by_category", {"month": NOW.month, "year": NOW.year}),
        ("spending_anomalies", {}),
        ("find_subscriptions", {}),
        ("lifestyle_creep", {}),
        ("daily_summary", {}),
    ],
)
async def test_read_tools(db, name, args):
    assert await call(name, **args) is not None


async def test_loan_tools_by_id(db):
    loan_id = (await call("get_loans"))["result"][0]["id"]
    assert (await call("loan_amortisation", loan_id=str(loan_id)))["result"]
    saved = await call("prepayment_savings", loan_id=str(loan_id), prepayment_amount=100000)
    assert float(saved["interest_saved"]) > 0


async def test_goal_tools_by_id(db):
    goal_id = (await call("get_goals"))["result"][0]["id"]
    assert float((await call("goal_monthly_required", goal_id=str(goal_id)))["required_monthly"]) > 0
    # goals have no recorded monthly contribution yet, so the impact tool explains why it can't answer
    with pytest.raises(ToolError, match="monthly contribution"):
        await server.mcp.call_tool("purchase_goal_impact", {"goal_id": str(goal_id), "expense_amount": 60000})


async def test_log_expense_writes_transaction(db):
    out = await call("log_expense", amount=450, merchant="Swiggy")
    assert out["category"] and out["amount"] == 450
    with Session(db) as s:
        assert s.get(Transaction, out["id"]).user_id == USER


async def test_reminder_lifecycle(db):
    created = await call("create_reminder", text="pay rent", due_at="2030-01-02T09:00:00")
    assert created["due_local"].startswith("2030-01-02T09:00:00")
    listed = (await call("list_reminders"))["result"]
    assert [r["id"] for r in listed] == [created["id"]]
    assert await call("cancel_reminder", reminder_id=created["id"]) == {"deleted": created["id"]}
    with Session(db) as s:
        assert s.exec(select(Reminder)).first() is None


async def test_cannot_cancel_another_users_reminder(db):
    with Session(db) as s:
        r = Reminder(user_id="someone-else", text="x", due_at=NOW)
        s.add(r)
        s.commit()
        rid = r.id
    with pytest.raises(ToolError, match="not found"):
        await server.mcp.call_tool("cancel_reminder", {"reminder_id": rid})
    with Session(db) as s:
        assert s.get(Reminder, rid) is not None


async def test_unknown_loan_id_is_reported(db):
    with pytest.raises(ToolError):
        await server.mcp.call_tool("loan_amortisation", {"loan_id": "999"})


async def test_log_habit_streak(db):
    assert await call("log_habit", name="Gym") == {"habit": "gym", "streak_days": 1}


async def test_invalid_arguments_are_rejected(db):
    with pytest.raises(ToolError, match="greater than 0"):
        await server.mcp.call_tool("log_expense", {"amount": -5, "merchant": "x"})


# ------------------------------------------------------------------ tool groups


async def test_tool_groups_limit_registered_tools():
    small = server.create_server("portfolio, spend")
    names = {t.name for t in await small.list_tools()}
    assert "get_holdings" in names and "find_subscriptions" in names
    assert not names & {"get_loans", "compare_tax_regimes", "log_expense", "search_policy_docs"}


async def test_every_tool_belongs_to_exactly_one_group():
    per_group = [len(await server.create_server(g).list_tools()) for g in server.TOOL_GROUPS]
    assert all(per_group) and sum(per_group) == len(await server.mcp.list_tools())


def test_parse_tool_groups():
    assert server.parse_tool_groups("") == server.TOOL_GROUPS
    assert server.parse_tool_groups("all") == server.TOOL_GROUPS
    assert server.parse_tool_groups(" Spend,portfolio ") == ("portfolio", "spend")
    with pytest.raises(ValueError, match="crypto"):
        server.parse_tool_groups("portfolio,crypto")


def test_cli_rejects_unknown_group():
    with pytest.raises(SystemExit):
        server.main(["--tools", "crypto"])


# ------------------------------------------------------------------- HTTP auth

SECRET = "test-secret-that-is-at-least-32-bytes-long"


def make_token(sub: str | None = USER, secret: str = SECRET, expires_in: int = 3600) -> str:
    claims = {"exp": NOW + timedelta(seconds=expires_in)}
    if sub is not None:
        claims["sub"] = sub
    return jwt.encode(claims, secret, algorithm="HS256")


async def test_verifier_accepts_finos_tokens():
    token = await server.FinOSTokenVerifier(SECRET).verify_token(make_token())
    assert token is not None and token.subject == USER


@pytest.mark.parametrize("bad", [make_token(secret="a-different-secret-also-32-bytes-long"), make_token(expires_in=-60), make_token(sub=None), "not-a-jwt"])
async def test_verifier_rejects_bad_tokens(bad):
    assert await server.FinOSTokenVerifier(SECRET).verify_token(bad) is None


async def test_user_comes_from_token_over_http(db, monkeypatch):
    monkeypatch.setattr(server, "_auth_required", True)
    token = await server.FinOSTokenVerifier(SECRET).verify_token(make_token("someone-else"))
    reset = auth_context_var.set(AuthenticatedUser(token))
    try:
        assert server.user_id() == "someone-else"
        out = await call("get_holdings")
        assert [h["ticker"] for h in out["result"]] == ["INFY"]
    finally:
        auth_context_var.reset(reset)


async def test_http_mode_without_token_is_refused(monkeypatch):
    monkeypatch.setattr(server, "_auth_required", True)
    with pytest.raises(ToolError, match="Not authenticated"):
        server.user_id()


def test_http_refuses_public_host_with_default_secret(monkeypatch):
    monkeypatch.setattr("finos.api.auth.settings.jwt_secret", server.DEV_JWT_SECRET)
    monkeypatch.setattr("finos.mcp.server.db.create_db_and_tables", lambda: None)
    with pytest.raises(SystemExit):
        server.main(["--http", "--host", "0.0.0.0"])
