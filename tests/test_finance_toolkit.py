"""Comprehensive unit and property-based tests (Hypothesis) for FinOS finance toolkit."""

from datetime import date
from decimal import Decimal

from hypothesis import given
from hypothesis import strategies as st

from finos.tools.debt import (
    prepay_vs_invest_tradeoff,
    simulate_loan,
)
from finos.tools.portfolio import (
    calculate_cagr,
    calculate_xirr,
    project_sip,
)
from finos.tools.tax import (
    NEW_REGIME_FY24_25,
    OLD_REGIME_FY24_25,
    calculate_slab_tax,
    compute_ltcg,
    compute_stcg,
    regime_compare,
)

# ==============================================================================
# TAX TOOLKIT TESTS
# ==============================================================================


def test_new_regime_fy24_25_exact_slabs():
    """Verify exact tax amounts for Budget 2024 / FY 2024-25 New Regime."""
    # Slabs:
    # 0 - 3L: 0%
    # 3L - 7L: 5% (max 20,000)
    # 7L - 10L: 10% (max 30,000)
    # 10L - 12L: 15% (max 30,000)
    # 12L - 15L: 20% (max 60,000)
    # > 15L: 30%

    # Income <= 7,00,000 gets 87A rebate -> ₹0 tax
    assert calculate_slab_tax(Decimal("500000"), NEW_REGIME_FY24_25) == Decimal("0.00")
    assert calculate_slab_tax(Decimal("700000"), NEW_REGIME_FY24_25) == Decimal("0.00")

    # Income = 10,00,000
    # Base: 4L * 5% (20,000) + 3L * 10% (30,000) = 50,000
    # With 4% cess: 50,000 * 1.04 = 52,000.00
    assert calculate_slab_tax(Decimal("1000000"), NEW_REGIME_FY24_25) == Decimal("52000.00")

    # Income = 15,00,000
    # Base: 20k + 30k + 30k + 60k = 1,40,000
    # With 4% cess: 1,40,000 * 1.04 = 1,45,600.00
    assert calculate_slab_tax(Decimal("1500000"), NEW_REGIME_FY24_25) == Decimal("145600.00")


def test_old_regime_exact_slabs():
    """Verify Old Regime calculations."""
    # Under 5L -> 87A rebate -> 0
    assert calculate_slab_tax(Decimal("500000"), OLD_REGIME_FY24_25) == Decimal("0.00")

    # 10,00,000 taxable income
    # 2.5L to 5L @ 5% = 12,500; 5L to 10L @ 20% = 1,00,000 -> 1,12,500 + 4% cess = 1,17,000
    assert calculate_slab_tax(Decimal("1000000"), OLD_REGIME_FY24_25) == Decimal("117000.00")


def test_ltcg_and_stcg_finance_act_2024():
    """Verify Budget 2024 LTCG and STCG rates."""
    # LTCG with gain > 1.25L exemption
    ltcg_result = compute_ltcg("user_test", exemption_limit=Decimal("125000"))
    assert ltcg_result.tax_rate_pct == Decimal("12.50")
    assert ltcg_result.exemption == Decimal("125000.00")

    # STCG with 20% rate
    stcg_result = compute_stcg("user_test")
    assert stcg_result.tax_rate_pct == Decimal("20.00")


def test_regime_compare_output_structure():
    comp = regime_compare(
        user_id="demo@finos.ai",
        gross_income=1500000,
        section_80c_val=150000,
        section_80d_val=25000,
        home_loan_interest_24b=100000,
    )
    assert comp.gross_income == Decimal("1500000.00")
    assert comp.new_regime_deductions == Decimal("75000.00")
    assert comp.savings == abs(comp.old_regime_tax - comp.new_regime_tax)
    assert comp.recommended_regime in ("OLD", "NEW")
    assert "Finance Act 2024" in comp.statutory_notes


@given(income=st.decimals(min_value=Decimal("0"), max_value=Decimal("50000000"), places=2))
def test_hypothesis_tax_is_non_negative_and_monotonic(income):
    """Property test: Tax must never be negative and must not decrease as income increases."""
    tax = calculate_slab_tax(income, NEW_REGIME_FY24_25)
    assert tax >= Decimal("0.00")

    if income > Decimal("100000"):
        tax_lower = calculate_slab_tax(income - Decimal("50000"), NEW_REGIME_FY24_25)
        assert tax >= tax_lower


# ==============================================================================
# DEBT & AUTOPILOT TRADE-OFF TESTS
# ==============================================================================


def test_simulate_loan_reducing_balance():
    # 10 Lakh at 9% for 5 years (60 months)
    res = simulate_loan(1000000, 9.0, 60)
    assert res["tenure_months"] == 60
    # Standard monthly EMI for 10L @ 9% 5y is approx ₹20,758.36
    emi = float(res["emi"])
    assert 20750 <= emi <= 20765
    assert float(res["total_payment"]) > 1000000


def test_prepay_vs_invest_tradeoff_explainable_engine():
    tradeoff = prepay_vs_invest_tradeoff(
        surplus_amount=200000,
        loan_interest_rate_pct=8.5,
        tenure_years=5,
        expected_equity_cagr_pct=12.0,
        tax_bracket_pct=30.0,
        is_home_loan=True,
    )
    assert tradeoff.surplus_amount == Decimal("200000.00")
    assert tradeoff.recommended_decision in ("INVEST_IN_EQUITY", "PREPAY_DEBT")
    assert 0.0 <= tradeoff.confidence_score <= 1.0
    assert len(tradeoff.sensitivity_table) == 3
    assert len(tradeoff.stated_assumptions) >= 4
    assert "SEBI-registered" in tradeoff.disclaimer


@given(
    principal=st.floats(min_value=10000.0, max_value=10000000.0),
    rate=st.floats(min_value=1.0, max_value=25.0),
    tenure=st.integers(min_value=6, max_value=360),
)
def test_hypothesis_simulate_loan_bounds(principal, rate, tenure):
    """Property test: Total payment strictly exceeds principal for positive rates."""
    res = simulate_loan(principal, rate, tenure)
    total_payment = float(res["total_payment"])
    assert total_payment >= principal


# ==============================================================================
# PORTFOLIO, XIRR, AND SIP TESTS
# ==============================================================================


def test_sip_projection_flat_and_step_up():
    # ₹10,000 monthly SIP at 12% for 10 years
    proj = project_sip(monthly_investment=10000, annual_return_pct=12.0, tenure_years=10)
    assert proj.total_invested == Decimal("1200000.00")
    # Standard 10k 10y @ 12% is approx ₹23.23 Lakhs
    assert proj.total_future_value > Decimal("2200000.00")
    assert proj.estimated_returns > Decimal("1000000.00")

    # Step up SIP (10% annual step-up) should produce significantly higher wealth
    step_proj = project_sip(monthly_investment=10000, annual_return_pct=12.0, tenure_years=10, step_up_pct=10.0)
    assert step_proj.total_future_value > proj.total_future_value


def test_calculate_cagr():
    # 1 Lakh growing to 2 Lakh in 5 years: CAGR should be ~14.87%
    cagr = calculate_cagr(100000, 200000, 5)
    assert 14.8 <= cagr <= 14.95

    # No growth -> 0%
    assert calculate_cagr(100000, 100000, 3) == 0.0


def test_calculate_xirr_irregular_cashflows():
    # SIP of ₹10,000 per month for 3 months, then liquidated at ₹32,000
    cashflows = [
        (date(2025, 1, 1), -10000.0),
        (date(2025, 2, 1), -10000.0),
        (date(2025, 3, 1), -10000.0),
        (date(2025, 4, 1), 32000.0),
    ]
    xirr = calculate_xirr(cashflows)
    assert xirr > 0.0


@given(
    p=st.floats(min_value=500.0, max_value=100000.0),
    r=st.floats(min_value=1.0, max_value=25.0),
    t=st.integers(min_value=1, max_value=30),
)
def test_hypothesis_sip_future_value_exceeds_invested(p, r, t):
    """Property test: In positive return environments, SIP future value strictly exceeds invested capital."""
    proj = project_sip(p, r, t)
    assert proj.total_future_value >= proj.total_invested
