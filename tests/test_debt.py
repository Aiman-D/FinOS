from decimal import Decimal
from unittest.mock import patch

import pytest

from finos.tools.debt import (
    Loan,
    amortise,
    credit_utilisation,
    get_emis,
    interest_saved,
    payoff_rank,
    simulate_loan,
)


@patch("finos.tools.debt.get_emis")
def test_payoff_rank(mock_get_emis):
    mock_get_emis.return_value = [
        Loan(id="loan_1", user_id="user_1", rate=Decimal("8.5"), emi=Decimal("43000"), balance=Decimal("4500000"), lender="HDFC"),
        Loan(id="loan_2", user_id="user_1", rate=Decimal("36.0"), emi=Decimal("10000"), balance=Decimal("80000"), lender="SBI"),
        Loan(id="loan_3", user_id="user_1", rate=Decimal("10.0"), emi=Decimal("17000"), balance=Decimal("600000"), lender="ICICI"),
    ]

    # Avalanche (highest rate first)
    ranks = payoff_rank("user_1", method="avalanche")
    assert ranks[0].lender == "SBI"
    assert ranks[0].rate == Decimal("36.0")
    assert ranks[1].lender == "ICICI"
    assert ranks[2].lender == "HDFC"

    # Snowball (smallest balance first)
    snowball = payoff_rank("user_1", method="snowball")
    assert snowball[0].lender == "SBI"
    assert snowball[0].balance == Decimal("80000")
    assert snowball[1].lender == "ICICI"
    assert snowball[2].lender == "HDFC"


@patch("finos.tools.debt.get_emis")
def test_amortise_schedule(mock_get_emis):
    mock_get_emis.return_value = [Loan(id="loan_1", user_id="user_1", rate=Decimal("12.0"), emi=Decimal("20000"), balance=Decimal("100000"), lender="HDFC")]

    schedule = amortise("loan_1", "user_1")
    assert len(schedule) > 0
    # Month 1 interest = 100000 * 1% = 1000
    assert schedule[0].interest_payment == Decimal("1000.00")
    assert schedule[0].principal_payment == Decimal("19000.00")
    assert schedule[0].closing_balance == Decimal("81000.00")
    # Closing balance of final month should reach 0.00
    assert schedule[-1].closing_balance == Decimal("0.00")


@patch("finos.tools.debt.get_emis")
def test_amortise_not_found(mock_get_emis):
    mock_get_emis.return_value = []
    with pytest.raises(ValueError, match="not found"):
        amortise("non_existent", "user_1")


@patch("finos.tools.debt.get_emis")
def test_interest_saved_prepayment(mock_get_emis):
    mock_get_emis.return_value = [Loan(id="loan_1", user_id="user_1", rate=Decimal("10.0"), emi=Decimal("25000"), balance=Decimal("1000000"), lender="HDFC")]

    result = interest_saved("loan_1", "user_1", Decimal("200000"))
    assert result.loan_id == "loan_1"
    assert result.interest_saved > Decimal("0")
    assert result.months_saved > 0
    assert result.new_interest < result.original_interest


@patch("finos.tools.debt.execute_sql")
def test_credit_utilisation(mock_execute_sql):
    mock_execute_sql.return_value = [{"outstanding": 75000.0}]
    util = credit_utilisation("user_1", total_limit=500000.0)
    assert util.total_outstanding == Decimal("75000.00")
    assert util.utilisation_pct == Decimal("15.00")


def test_simulate_loan():
    sim = simulate_loan(principal=1000000, rate=9.0, tenure_months=60)
    assert sim["tenure_months"] == 60
    assert sim["emi"] == "20758.36"
    assert float(sim["total_interest"]) > 0

    err = simulate_loan(principal=-1000, rate=9.0, tenure_months=60)
    assert "error" in err


@patch("finos.tools.debt.execute_sql")
def test_get_emis_from_db(mock_execute_sql):
    mock_execute_sql.return_value = [
        {"id": "l1", "user_id": "u1", "lender": "HDFC", "balance": "100000", "emi": "10000", "rate": "8.5", "next_due": "2026-11-05T00:00:00"}
    ]
    loans = get_emis("u1")
    assert len(loans) == 1
    assert loans[0].lender == "HDFC"
    assert loans[0].balance == Decimal("100000.00")
