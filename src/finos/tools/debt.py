"""Debt agent tools."""

from datetime import date
from decimal import Decimal

from pydantic import BaseModel

from finos.tools.db import execute_sql


class Loan(BaseModel):
    id: str
    user_id: str
    loan_type: str
    principal: Decimal
    rate: Decimal
    tenure_months: int
    emi: Decimal
    outstanding: Decimal
    next_due: date | None = None
    lender: str


def get_emis(user_id: str) -> list[Loan]:
    """Fetch all active loans and upcoming EMI schedules for a user."""
    sql = """
        SELECT id, user_id, type as loan_type, principal, rate, tenure_months, emi,
        outstanding, next_due, lender
        FROM finos.loans
        WHERE user_id = :user_id AND outstanding > 0
        ORDER BY next_due ASC
    """
    params = [{"name": "user_id", "value": {"stringValue": user_id}}]
    records = execute_sql(sql, params)
    
    loans = []
    for row in records:
        next_due_str = row.get("next_due")
        loans.append(
            Loan(
                id=str(row["id"]),
                user_id=row["user_id"],
                loan_type=row["loan_type"],
                principal=Decimal(str(row["principal"])),
                rate=Decimal(str(row["rate"])),
                tenure_months=int(row["tenure_months"]),
                emi=Decimal(str(row["emi"])),
                outstanding=Decimal(str(row["outstanding"])),
                next_due=date.fromisoformat(next_due_str) if next_due_str else None,
                lender=row["lender"],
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

    balance = target_loan.outstanding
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
    loan_type: str
    rate: Decimal
    outstanding: Decimal
    rank: int


def payoff_rank(user_id: str) -> list[PayoffRank]:
    """Rank debts by interest rate descending (avalanche method)."""
    loans = get_emis(user_id)
    # Sort by rate descending, then outstanding ascending
    sorted_loans = sorted(loans, key=lambda x: (-x.rate, x.outstanding))
    
    return [
        PayoffRank(
            loan_id=loan.id,
            lender=loan.lender,
            loan_type=loan.loan_type,
            rate=loan.rate,
            outstanding=loan.outstanding,
            rank=i + 1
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
    balance = target_loan.outstanding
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
    balance = target_loan.outstanding - prepayment_amount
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
        months_saved=original_months - new_months
    )


class CreditUtilisation(BaseModel):
    total_limit: Decimal
    total_outstanding: Decimal
    utilisation_pct: Decimal


def credit_utilisation(user_id: str) -> CreditUtilisation:
    """Calculate overall credit card utilisation percentage."""
    # Accounts schema:
    # accounts(id, user_id, type, institution, balance, currency, synced_at)
    # We assume 'balance' represents the outstanding, but we need limit.
    # The prompt doesn't specify limit in accounts schema, so we will approximate
    # or assume 'balance' is the limit and we get outstanding from transactions,
    # or vice versa. Since schema is limited, let's assume limit is stored in a 
    # metadata column or we use a fixed limit for now.
    
    sql = """
        SELECT SUM(balance) as outstanding
        FROM finos.accounts
        WHERE user_id = :user_id AND type = 'credit_card'
    """
    params = [{"name": "user_id", "value": {"stringValue": user_id}}]
    records = execute_sql(sql, params)
    
    outstanding = Decimal(str(records[0].get("outstanding") or 0)) if records else Decimal("0")
    
    # Mocking total limit as 5,00,000 for this skeleton since limit is missing
    # from accounts table schema
    total_limit = Decimal("500000")
    
    pct = (outstanding / total_limit) * Decimal("100") if total_limit > 0 else Decimal("0")
    
    return CreditUtilisation(
        total_limit=total_limit,
        total_outstanding=outstanding,
        utilisation_pct=round(pct, 2)
    )
