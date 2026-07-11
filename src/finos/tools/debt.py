"""Debt agent tools."""

from datetime import date
from decimal import Decimal

from finos.tools.db import execute_sql
from pydantic import BaseModel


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
    params = [{"name": "user_id", "value": {"stringValue": user_id}}]
    records = execute_sql(sql, params)

    loans = []
    for row in records:
        next_due_str = row.get("next_due")
        # Handle datetime strings like '2026-06-25 10:00:00' by taking just the date part
        if next_due_str and " " in next_due_str:
            next_due_str = next_due_str.split(" ")[0]
        elif next_due_str and "T" in next_due_str:
            next_due_str = next_due_str.split("T")[0]

        loans.append(
            Loan(
                id=str(row["id"]),
                user_id=row["user_id"],
                lender=row["lender"],
                balance=Decimal(str(row["balance"])),
                emi=Decimal(str(row["emi"])),
                rate=Decimal(str(row["rate"])),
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
    """Generate an amortization schedule for a specific loan."""
    loans = get_emis(user_id)
    target_loan = next((loan for loan in loans if loan.id == loan_id), None)
    if not target_loan:
        raise ValueError(f"Loan {loan_id} not found for user {user_id}")

    balance = target_loan.balance
    monthly_rate = (target_loan.rate / Decimal("100")) / Decimal("12")
    emi = target_loan.emi

    schedule = []
    month = 1

    # Safety cap at 360 months (30 years) to prevent infinite loops
    while balance > 0 and month <= 360:
        interest = balance * monthly_rate
        principal = emi - interest

        # Adjust last payment
        if principal > balance:
            principal = balance
            emi = principal + interest

        closing = balance - principal

        schedule.append(
            AmortizationRow(
                month=month,
                opening_balance=round(balance, 2),
                emi=round(emi, 2),
                interest_payment=round(interest, 2),
                principal_payment=round(principal, 2),
                closing_balance=round(closing, 2),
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


def payoff_rank(user_id: str) -> list[PayoffRank]:
    """Rank debts by interest rate descending (avalanche method)."""
    loans = get_emis(user_id)
    # Sort by rate descending, then balance ascending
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


def interest_saved(loan_id: str, user_id: str, prepayment_amount: Decimal) -> PrepaymentResult:
    """Calculate total interest and time saved by a one-time prepayment."""
    loans = get_emis(user_id)
    target_loan = next((loan for loan in loans if loan.id == loan_id), None)
    if not target_loan:
        raise ValueError(f"Loan {loan_id} not found for user {user_id}")

    monthly_rate = (target_loan.rate / Decimal("100")) / Decimal("12")
    emi = target_loan.emi

    # Calculate original schedule
    balance = target_loan.balance
    original_interest = Decimal("0")
    original_months = 0
    while balance > 0 and original_months <= 360:
        interest = balance * monthly_rate
        principal = emi - interest
        if principal > balance:
            principal = balance
        balance -= principal
        original_interest += interest
        original_months += 1

    # Calculate new schedule
    balance = target_loan.balance - prepayment_amount
    if balance < 0:
        balance = Decimal("0")

    new_interest = Decimal("0")
    new_months = 0
    while balance > 0 and new_months <= 360:
        interest = balance * monthly_rate
        principal = emi - interest
        if principal > balance:
            principal = balance
        balance -= principal
        new_interest += interest
        new_months += 1

    return PrepaymentResult(
        loan_id=loan_id,
        prepayment_amount=prepayment_amount,
        original_interest=round(original_interest, 2),
        new_interest=round(new_interest, 2),
        interest_saved=round(original_interest - new_interest, 2),
        months_saved=original_months - new_months,
    )


class CreditUtilisation(BaseModel):
    total_limit: Decimal
    total_outstanding: Decimal
    utilisation_pct: Decimal


def credit_utilisation(user_id: str, total_limit: float = 500000.0) -> CreditUtilisation:
    """Calculate overall credit card utilisation percentage."""
    sql = """
        SELECT SUM(balance) as outstanding
        FROM loans
        WHERE user_id = :user_id AND lender LIKE '%Credit Card%'
    """
    params = [{"name": "user_id", "value": {"stringValue": user_id}}]
    records = execute_sql(sql, params)

    outstanding = Decimal(str(records[0].get("outstanding") or 0)) if records else Decimal("0")
    total_limit_dec = Decimal(str(total_limit))

    pct = (outstanding / total_limit_dec) * Decimal("100") if total_limit_dec > 0 else Decimal("0")

    return CreditUtilisation(total_limit=total_limit_dec, total_outstanding=outstanding, utilisation_pct=round(pct, 2))


def simulate_loan(principal: float, rate: float, tenure_months: int) -> dict:
    """Simulate a hypothetical loan to determine the EMI and total interest payable."""
    if tenure_months <= 0 or principal <= 0:
        return {"error": "Invalid loan parameters"}

    p = Decimal(str(principal))
    r = (Decimal(str(rate)) / Decimal("100")) / Decimal("12")
    n = tenure_months

    if r > 0:
        # EMI = P * r * (1+r)^n / ((1+r)^n - 1)
        num = p * r * Decimal(pow(float(1 + r), n))
        den = Decimal(pow(float(1 + r), n)) - 1
        emi = num / den
    else:
        emi = p / Decimal(n)

    total_payment = emi * n
    total_interest = total_payment - p

    return {
        "principal": str(p),
        "rate_pct": str(rate),
        "tenure_months": n,
        "emi": str(round(emi, 2)),
        "total_interest": str(round(total_interest, 2)),
        "total_payment": str(round(total_payment, 2)),
    }
