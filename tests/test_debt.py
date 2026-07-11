from decimal import Decimal
from unittest.mock import patch

from finos.tools.debt import Loan, payoff_rank


@patch("finos.tools.debt.get_emis")
def test_payoff_rank(mock_get_emis):
    mock_get_emis.return_value = [
        Loan(
            id="loan_1",
            user_id="user_1",
            rate=Decimal("8.5"),
            emi=Decimal("43000"),
            balance=Decimal("4500000"),
            lender="HDFC",
        ),
        Loan(
            id="loan_2",
            user_id="user_1",
            rate=Decimal("36.0"),
            emi=Decimal("10000"),
            balance=Decimal("80000"),
            lender="SBI",
        ),
        Loan(
            id="loan_3",
            user_id="user_1",
            rate=Decimal("10.0"),
            emi=Decimal("17000"),
            balance=Decimal("600000"),
            lender="ICICI",
        ),
    ]

    ranks = payoff_rank("user_1")

    # SBI should be rank 1 (highest rate)
    assert ranks[0].lender == "SBI"
    assert ranks[0].rate == Decimal("36.0")

    # ICICI should be rank 2
    assert ranks[1].lender == "ICICI"

    # HDFC should be rank 3
    assert ranks[2].lender == "HDFC"
