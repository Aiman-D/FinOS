"""Deterministic Debt Management & Loan Amortization Engine.

Calculates:
- Precise Equated Monthly Installment (EMI) using reducing balance method
- Comprehensive month-by-month loan amortization schedules
- Debt avalanche and snowball repayment ranking
- Exact interest and tenure saved through lump-sum prepayment
- Explainable Autopilot Prepay vs Invest decision comparison with post-tax modeling and sensitivity analysis
"""

from __future__ import annotations

from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import Any, Literal

from pydantic import BaseModel, Field

from finos.tools.db import execute_sql


def d(val: Any) -> Decimal:
    return Decimal(str(val))


def quant(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


class Loan(BaseModel):
    id: str
    user_id: str
    lender: str
    balance: Decimal
    emi: Decimal
    rate: Decimal
    next_due: date | None = None


def get_emis(user_id: str) -> list[Loan]:
    """Fetch all active loans and upcoming EMI schedules for a user."""
    sql = """
        SELECT id, user_id, lender, balance, emi, rate, next_due
        FROM loans
        WHERE user_id = :user_id AND balance > 0
        ORDER BY next_due ASC
    """
    params = {"user_id": user_id}
    records = execute_sql(sql, params)

    loans = []
    for row in records:
        next_due_str = str(row.get("next_due") or "")
        if " " in next_due_str:
            next_due_str = next_due_str.split(" ")[0]
        elif "T" in next_due_str:
            next_due_str = next_due_str.split("T")[0]

        loans.append(
            Loan(
                id=str(row["id"]),
                user_id=str(row["user_id"]),
                lender=str(row["lender"]),
                balance=quant(d(row["balance"])),
                emi=quant(d(row["emi"])),
                rate=quant(d(row["rate"])),
                next_due=date.fromisoformat(next_due_str) if next_due_str else None,
            )
        )
    return loans


class AmortizationRow(BaseModel):
    month: int
    opening_balance: Decimal
    emi: Decimal
    interest_payment: Decimal
    principal_payment: Decimal
    closing_balance: Decimal


def amortise(loan_id: str, user_id: str) -> list[AmortizationRow]:
    """Generate a reducing balance amortization schedule for a specific loan."""
    loans = get_emis(user_id)
    target_loan = next((loan for loan in loans if loan.id == loan_id), None)
    if not target_loan:
        raise ValueError(f"Loan {loan_id} not found for user {user_id}")

    balance = target_loan.balance
    rate = target_loan.rate
    monthly_rate = (rate / Decimal("100")) / Decimal("12")
    emi = target_loan.emi

    schedule: list[AmortizationRow] = []
    month = 1

    while balance > Decimal("0.01") and month <= 360:
        interest = balance * monthly_rate
        principal = emi - interest

        if principal > balance or principal <= Decimal("0"):
            principal = balance
            emi = principal + interest

        closing = max(Decimal("0.00"), balance - principal)

        schedule.append(
            AmortizationRow(
                month=month,
                opening_balance=quant(balance),
                emi=quant(emi),
                interest_payment=quant(interest),
                principal_payment=quant(principal),
                closing_balance=quant(closing),
            )
        )
        balance = closing
        month += 1

    return schedule


class PayoffRank(BaseModel):
    loan_id: str
    lender: str
    rate: Decimal
    balance: Decimal
    rank: int


def payoff_rank(user_id: str, method: Literal["avalanche", "snowball"] = "avalanche") -> list[PayoffRank]:
    """Rank debts by avalanche (highest interest rate first) or snowball (smallest balance first)."""
    loans = get_emis(user_id)
    if method == "snowball":
        sorted_loans = sorted(loans, key=lambda x: (x.balance, -x.rate))
    else:
        sorted_loans = sorted(loans, key=lambda x: (-x.rate, x.balance))

    return [
        PayoffRank(
            loan_id=loan.id,
            lender=loan.lender,
            rate=loan.rate,
            balance=loan.balance,
            rank=i + 1,
        )
        for i, loan in enumerate(sorted_loans)
    ]


class PrepaymentResult(BaseModel):
    loan_id: str
    prepayment_amount: Decimal
    original_interest: Decimal
    new_interest: Decimal
    interest_saved: Decimal
    months_saved: int


def interest_saved(loan_id: str, user_id: str, prepayment_amount: Decimal | float) -> PrepaymentResult:
    """Calculate total interest and time saved by an immediate one-time prepayment."""
    prepay_dec = d(prepayment_amount)
    loans = get_emis(user_id)
    target_loan = next((loan for loan in loans if loan.id == loan_id), None)
    if not target_loan:
        raise ValueError(f"Loan {loan_id} not found for user {user_id}")

    monthly_rate = (target_loan.rate / Decimal("100")) / Decimal("12")
    emi = target_loan.emi

    def _simulate(init_balance: Decimal) -> tuple[Decimal, int]:
        bal = init_balance
        tot_interest = Decimal("0")
        months = 0
        while bal > Decimal("0.01") and months <= 360:
            intr = bal * monthly_rate
            prnc = emi - intr
            if prnc > bal or prnc <= Decimal("0"):
                prnc = bal
            bal -= prnc
            tot_interest += intr
            months += 1
        return tot_interest, months

    orig_interest, orig_months = _simulate(target_loan.balance)
    new_balance = max(Decimal("0.00"), target_loan.balance - prepay_dec)
    new_interest, new_months = _simulate(new_balance)

    return PrepaymentResult(
        loan_id=loan_id,
        prepayment_amount=quant(prepay_dec),
        original_interest=quant(orig_interest),
        new_interest=quant(new_interest),
        interest_saved=quant(orig_interest - new_interest),
        months_saved=max(0, orig_months - new_months),
    )


class SensitivityScenario(BaseModel):
    equity_cagr_pct: Decimal
    equity_future_value: Decimal
    prepay_savings_value: Decimal
    net_advantage: Decimal  # Positive means invest wins; negative means prepay wins
    recommended_action: str


class TradeoffComparison(BaseModel):
    surplus_amount: Decimal
    tenure_years: int
    loan_rate_nominal_pct: Decimal
    loan_rate_effective_post_tax_pct: Decimal
    tax_bracket_pct: Decimal
    equity_expected_cagr_pct: Decimal
    equity_post_tax_cagr_pct: Decimal
    prepay_guaranteed_return_inr: Decimal
    invest_expected_future_value_inr: Decimal
    net_monetary_difference_inr: Decimal
    recommended_decision: Literal["INVEST_IN_EQUITY", "PREPAY_DEBT"]
    confidence_score: float = Field(..., ge=0.0, le=1.0)
    sensitivity_table: list[SensitivityScenario]
    stated_assumptions: list[str]
    disclaimer: str


def prepay_vs_invest_tradeoff(
    surplus_amount: Decimal | float,
    loan_interest_rate_pct: Decimal | float,
    tenure_years: int = 5,
    expected_equity_cagr_pct: Decimal | float = 12.0,
    tax_bracket_pct: Decimal | float = 30.0,
    is_home_loan: bool = True,
) -> TradeoffComparison:
    """Explainable decision engine comparing Loan Prepayment vs Equity SIP / Investment.

    Models:
    - Post-tax cost of debt: If home loan eligible for Section 24b deduction, effective interest is discounted by tax bracket.
    - Post-tax equity return: Budget 2024 LTCG rules (12.5% on gains exceeding ₹1.25L).
    - Sensitivity analysis testing returns at -2%, base, and +2%.
    """
    surplus = d(surplus_amount)
    loan_rate = d(loan_interest_rate_pct)
    t_years = tenure_years
    tax_rate = d(tax_bracket_pct) / Decimal("100")
    eq_cagr = d(expected_equity_cagr_pct)

    # 1. Effective cost of debt
    if is_home_loan:
        effective_loan_rate = loan_rate * (Decimal("1.00") - tax_rate)
    else:
        effective_loan_rate = loan_rate

    # Guaranteed savings value from prepayment: FV = P * (1 + r)^t
    prepay_multiplier = Decimal(str(pow(float(Decimal("1.00") + (effective_loan_rate / Decimal("100"))), t_years)))
    prepay_terminal_value = surplus * prepay_multiplier
    prepay_interest_saved = prepay_terminal_value - surplus

    # 2. Equity return post-tax
    # LTCG is 12.5% with 4% cess = 13.0% effective tax on capital gains
    ltcg_tax_rate = Decimal("0.125") * Decimal("1.04")
    equity_nominal_multiplier = Decimal(str(pow(float(Decimal("1.00") + (eq_cagr / Decimal("100"))), t_years)))
    equity_nominal_fv = surplus * equity_nominal_multiplier
    nominal_gain = equity_nominal_fv - surplus
    tax_on_gain = max(Decimal("0"), nominal_gain - Decimal("125000")) * ltcg_tax_rate
    equity_post_tax_fv = equity_nominal_fv - tax_on_gain
    equity_effective_cagr = ((equity_post_tax_fv / surplus) ** (Decimal("1") / Decimal(str(t_years))) - Decimal("1")) * Decimal("100")

    net_diff = equity_post_tax_fv - prepay_terminal_value
    recommendation = "INVEST_IN_EQUITY" if net_diff > Decimal("0") else "PREPAY_DEBT"

    # Confidence score based on margin of outperformance
    spread = abs(equity_effective_cagr - effective_loan_rate)
    confidence = min(0.95, max(0.60, float(spread) / 10.0 + 0.60))

    # Sensitivity table
    sensitivity_table = []
    for offset in [-2.0, 0.0, 2.0]:
        test_cagr = eq_cagr + Decimal(str(offset))
        mult = Decimal(str(pow(float(Decimal("1.00") + (test_cagr / Decimal("100"))), t_years)))
        nom_fv = surplus * mult
        gain = nom_fv - surplus
        tax = max(Decimal("0"), gain - Decimal("125000")) * ltcg_tax_rate
        post_fv = nom_fv - tax
        diff = post_fv - prepay_terminal_value
        action = "Invest in Equity" if diff > 0 else "Prepay Loan"
        sensitivity_table.append(
            SensitivityScenario(
                equity_cagr_pct=quant(test_cagr),
                equity_future_value=quant(post_fv),
                prepay_savings_value=quant(prepay_terminal_value),
                net_advantage=quant(diff),
                recommended_action=action,
            )
        )

    assumptions = [
        f"Loan nominal interest rate: {loan_rate}% p.a.",
        f"Effective post-tax debt cost: {quant(effective_loan_rate)}% p.a. (accounting for Sec 24b tax rebate in {tax_bracket_pct}% bracket).",
        f"Equity long-term nominal CAGR expectation: {eq_cagr}% p.a.",
        "Equity taxation: 12.5% Long-Term Capital Gains tax with 4% cess as per Finance Act 2024.",
        f"Analysis horizon: {t_years} years compounding.",
        "Prepayment return is risk-free and guaranteed; equity return is subject to market volatility.",
    ]

    disclaimer = "Educational comparison only. Not SEBI-registered investment advice. Past equity returns do not guarantee future performance."

    return TradeoffComparison(
        surplus_amount=quant(surplus),
        tenure_years=t_years,
        loan_rate_nominal_pct=quant(loan_rate),
        loan_rate_effective_post_tax_pct=quant(effective_loan_rate),
        tax_bracket_pct=quant(d(tax_bracket_pct)),
        equity_expected_cagr_pct=quant(eq_cagr),
        equity_post_tax_cagr_pct=quant(equity_effective_cagr),
        prepay_guaranteed_return_inr=quant(prepay_interest_saved),
        invest_expected_future_value_inr=quant(equity_post_tax_fv),
        net_monetary_difference_inr=quant(net_diff),
        recommended_decision=recommendation,
        confidence_score=round(confidence, 2),
        sensitivity_table=sensitivity_table,
        stated_assumptions=assumptions,
        disclaimer=disclaimer,
    )


class CreditUtilisation(BaseModel):
    total_limit: Decimal
    total_outstanding: Decimal
    utilisation_pct: Decimal


def credit_utilisation(user_id: str, total_limit: float = 500000.0) -> CreditUtilisation:
    """Calculate overall credit card utilisation percentage."""
    sql = """
        SELECT COALESCE(SUM(balance), 0) as outstanding
        FROM loans
        WHERE user_id = :user_id AND lender LIKE '%Credit Card%'
    """
    params = {"user_id": user_id}
    records = execute_sql(sql, params)

    outstanding = d(records[0].get("outstanding", 0)) if records else Decimal("0")
    total_limit_dec = d(total_limit)
    pct = (outstanding / total_limit_dec) * Decimal("100") if total_limit_dec > 0 else Decimal("0")

    return CreditUtilisation(
        total_limit=quant(total_limit_dec),
        total_outstanding=quant(outstanding),
        utilisation_pct=quant(pct),
    )


def simulate_loan(principal: float, rate: float, tenure_months: int) -> dict:
    """Simulate loan terms, computing exact monthly EMI, total interest, and total payable."""
    if tenure_months <= 0 or principal <= 0 or rate < 0:
        return {"error": "Invalid loan parameters: principal and tenure must be positive"}

    p = d(principal)
    r = (d(rate) / Decimal("100")) / Decimal("12")
    n = tenure_months

    if r > Decimal("0"):
        num = p * r * Decimal(str(pow(float(1 + r), n)))
        den = Decimal(str(pow(float(1 + r), n))) - 1
        emi = num / den
    else:
        emi = p / Decimal(n)

    total_payment = emi * n
    total_interest = total_payment - p

    return {
        "principal": str(quant(p)),
        "rate_pct": str(quant(d(rate))),
        "tenure_months": n,
        "emi": str(quant(emi)),
        "total_interest": str(quant(total_interest)),
        "total_payment": str(quant(total_payment)),
    }
