from decimal import Decimal
from unittest.mock import patch

from finos.tools.debt import Loan, payoff_rank


@patch("finos.tools.debt.get_emis")
def test_payoff_rank(mock_get_emis):
    mock_get_emis.return_value = [
        Loan(
            id="loan_1",
            user_id="user_1",
            loan_type="Home",
            principal=Decimal("5000000"),
            rate=Decimal("8.5"),
            tenure_months=240,
            emi=Decimal("43000"),
            outstanding=Decimal("4500000"),
            lender="HDFC",
        ),
        Loan(
            id="loan_2",
            user_id="user_1",
            loan_type="Credit Card",
            principal=Decimal("100000"),
            rate=Decimal("36.0"),
            tenure_months=12,
            emi=Decimal("10000"),
            outstanding=Decimal("80000"),
            lender="SBI",
        ),
        Loan(
            id="loan_3",
            user_id="user_1",
            loan_type="Car",
            principal=Decimal("800000"),
            rate=Decimal("10.0"),
            tenure_months=60,
            emi=Decimal("17000"),
            outstanding=Decimal("600000"),
            lender="ICICI",
        ),
    ]

    ranks = payoff_rank("user_1")

    # Credit Card should be rank 1 (highest rate)
    assert ranks[0].loan_type == "Credit Card"
    assert ranks[0].rate == Decimal("36.0")

    # Car should be rank 2
    assert ranks[1].loan_type == "Car"

    # Home should be rank 3
    assert ranks[2].loan_type == "Home"
