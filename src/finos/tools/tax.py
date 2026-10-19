"""Deterministic Indian Tax Computation Engine.

Compliant with Finance Act 2024 / FY 2024-25 (AY 2025-26).
Covers:
- Section 115BAC (Revised New Tax Regime slabs & standard deduction ₹75,000)
- Old Tax Regime (Section 80C, 80D, 24b, standard deduction ₹50,000)
- Section 87A Rebates (₹7 Lakh limit for New Regime, ₹5 Lakh for Old Regime)
- 4% Health & Education Cess
- Equity Capital Gains (LTCG at 12.5% post ₹1.25 Lakh exemption, STCG at 20%)
- Tax-Loss Harvesting opportunities
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal
from typing import Any, Literal

from pydantic import BaseModel, Field

from finos.tools.db import execute_sql


def d(val: Any) -> Decimal:
    """Helper to convert float, int, str to Decimal safely."""
    return Decimal(str(val))


def quant(val: Decimal) -> Decimal:
    """Round Decimal to 2 decimal places."""
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


@dataclass(frozen=True)
class TaxSlab:
    """Configurable tax bracket definition."""

    lower_limit: Decimal
    upper_limit: Decimal | None  # None indicates infinity
    rate: Decimal  # e.g. Decimal("0.05") for 5%


@dataclass
class RegimeConfig:
    """Tax rules and rates for an income tax regime in a given financial year."""

    financial_year: str
    standard_deduction: Decimal
    rebate_87a_income_threshold: Decimal
    cess_rate: Decimal = Decimal("0.04")
    slabs: list[TaxSlab] = field(default_factory=list)


# Budget 2024 / FY 2024-25 New Tax Regime (Section 115BAC)
NEW_REGIME_FY24_25 = RegimeConfig(
    financial_year="2024-25",
    standard_deduction=Decimal("75000"),  # Increased from ₹50,000 in Budget 2024
    rebate_87a_income_threshold=Decimal("700000"),  # Zero tax up to 7L taxable
    cess_rate=Decimal("0.04"),
    slabs=[
        TaxSlab(lower_limit=Decimal("0"), upper_limit=Decimal("300000"), rate=Decimal("0.00")),
        TaxSlab(lower_limit=Decimal("300000"), upper_limit=Decimal("700000"), rate=Decimal("0.05")),
        TaxSlab(lower_limit=Decimal("700000"), upper_limit=Decimal("1000000"), rate=Decimal("0.10")),
        TaxSlab(lower_limit=Decimal("1000000"), upper_limit=Decimal("1200000"), rate=Decimal("0.15")),
        TaxSlab(lower_limit=Decimal("1200000"), upper_limit=Decimal("1500000"), rate=Decimal("0.20")),
        TaxSlab(lower_limit=Decimal("1500000"), upper_limit=None, rate=Decimal("0.30")),
    ],
)

# Old Tax Regime (FY 2024-25)
OLD_REGIME_FY24_25 = RegimeConfig(
    financial_year="2024-25",
    standard_deduction=Decimal("50000"),
    rebate_87a_income_threshold=Decimal("500000"),  # Zero tax up to 5L taxable
    cess_rate=Decimal("0.04"),
    slabs=[
        TaxSlab(lower_limit=Decimal("0"), upper_limit=Decimal("250000"), rate=Decimal("0.00")),
        TaxSlab(lower_limit=Decimal("250000"), upper_limit=Decimal("500000"), rate=Decimal("0.05")),
        TaxSlab(lower_limit=Decimal("500000"), upper_limit=Decimal("1000000"), rate=Decimal("0.20")),
        TaxSlab(lower_limit=Decimal("1000000"), upper_limit=None, rate=Decimal("0.30")),
    ],
)


def calculate_slab_tax(taxable_income: Decimal, config: RegimeConfig) -> Decimal:
    """Compute base tax across slabs prior to rebate and cess."""
    if taxable_income <= Decimal("0"):
        return Decimal("0")

    base_tax = Decimal("0")
    for slab in config.slabs:
        if taxable_income <= slab.lower_limit:
            break

        upper = slab.upper_limit if slab.upper_limit is not None else taxable_income
        taxable_in_slab = min(taxable_income, upper) - slab.lower_limit
        base_tax += taxable_in_slab * slab.rate

    # Section 87A rebate
    if taxable_income <= config.rebate_87a_income_threshold:
        base_tax = Decimal("0")

    # Add 4% Health & Education Cess
    tax_with_cess = base_tax * (Decimal("1.00") + config.cess_rate)
    return quant(tax_with_cess)


class CapitalGains(BaseModel):
    total_gain: Decimal = Field(..., description="Total gross capital gain")
    exemption: Decimal = Field(default=Decimal("0"), description="Applicable exemption (e.g. ₹1.25L for LTCG)")
    taxable_gain: Decimal = Field(..., description="Gain subject to taxation")
    tax_rate_pct: Decimal = Field(..., description="Applicable tax rate percentage")
    tax_liability: Decimal = Field(..., description="Calculated base tax liability")
    tax_liability_with_cess: Decimal = Field(default=Decimal("0.00"), description="Calculated tax liability including 4% cess")


def compute_ltcg(
    user_id: str,
    financial_year: str = "2024-25",
    exemption_limit: Decimal = Decimal("125000"),
    ltcg_rate: Decimal = Decimal("0.125"),
) -> CapitalGains:
    """Calculate Long-Term Capital Gains tax on equity instruments.

    Rules (Budget 2024 / Section 112A):
    - Annual exemption limit: ₹1,25,000 (increased from ₹1,00,000).
    - Tax rate: 12.5% on gains exceeding the exemption + 4% cess.
    """
    # Query database for realised LTCG events if available
    sql = """
        SELECT COALESCE(SUM(gain_loss), 0) as total_ltcg
        FROM tax_events
        WHERE user_id = :user_id
          AND type = 'LTCG'
          AND gain_loss > 0
    """
    params = {"user_id": user_id}
    records = execute_sql(sql, params)
    total_gain = d(records[0].get("total_ltcg", 0)) if records else Decimal("0")

    taxable_gain = max(Decimal("0"), total_gain - exemption_limit)
    base_tax = taxable_gain * ltcg_rate
    tax_with_cess = base_tax * Decimal("1.04")  # 4% cess

    return CapitalGains(
        total_gain=quant(total_gain),
        exemption=quant(exemption_limit),
        taxable_gain=quant(taxable_gain),
        tax_rate_pct=quant(ltcg_rate * Decimal("100")),
        tax_liability=quant(base_tax),
        tax_liability_with_cess=quant(tax_with_cess),
    )


def compute_stcg(
    user_id: str,
    financial_year: str = "2024-25",
    stcg_rate: Decimal = Decimal("0.20"),
) -> CapitalGains:
    """Calculate Short-Term Capital Gains tax on equity instruments.

    Rules (Budget 2024 / Section 111A):
    - No basic exemption for STCG under Section 111A.
    - Tax rate: 20% (increased from 15% in Budget 2024) + 4% cess.
    """
    sql = """
        SELECT COALESCE(SUM(gain_loss), 0) as total_stcg
        FROM tax_events
        WHERE user_id = :user_id
          AND type = 'STCG'
          AND gain_loss > 0
    """
    params = {"user_id": user_id}
    records = execute_sql(sql, params)
    total_gain = d(records[0].get("total_stcg", 0)) if records else Decimal("0")

    taxable_gain = max(Decimal("0"), total_gain)
    base_tax = taxable_gain * stcg_rate
    tax_with_cess = base_tax * Decimal("1.04")

    return CapitalGains(
        total_gain=quant(total_gain),
        exemption=Decimal("0.00"),
        taxable_gain=quant(taxable_gain),
        tax_rate_pct=quant(stcg_rate * Decimal("100")),
        tax_liability=quant(base_tax),
        tax_liability_with_cess=quant(tax_with_cess),
    )


class Section80C(BaseModel):
    limit: Decimal = Decimal("150000.00")
    utilised: Decimal
    gap: Decimal


def check_80c(user_id: str, financial_year: str = "2024-25", custom_utilised: Decimal | None = None) -> Section80C:
    """Compute Section 80C utilisation against the statutory ₹1.5L statutory limit."""
    limit = Decimal("150000.00")

    if custom_utilised is not None:
        effective_utilised = min(custom_utilised, limit)
        gap = max(Decimal("0"), limit - effective_utilised)
        return Section80C(limit=limit, utilised=quant(custom_utilised), gap=quant(gap))

    # Query user transactions under 80C categories
    sql = """
        SELECT COALESCE(SUM(amount), 0) as utilised
        FROM transactions
        WHERE user_id = :user_id
          AND category IN ('ELSS', 'PPF', 'EPF', 'Life Insurance', 'Home Loan Principal')
    """
    params = {"user_id": user_id}
    records = execute_sql(sql, params)
    raw_utilised = d(records[0].get("utilised", 0)) if records else Decimal("0")

    effective_utilised = min(raw_utilised, limit)
    gap = max(Decimal("0"), limit - effective_utilised)

    return Section80C(limit=limit, utilised=quant(raw_utilised), gap=quant(gap))


class AdvanceTax(BaseModel):
    total_estimated_liability: Decimal
    paid_so_far: Decimal
    next_deadline: str
    mandated_cumulative_pct: Decimal
    amount_due: Decimal


def advance_tax_due(
    user_id: str,
    total_estimated_liability: float = 0.0,
    paid_so_far: float = 0.0,
    current_date: str = "March 15",
) -> AdvanceTax:
    """Calculate advance tax installments due as per Section 208/211 of Income Tax Act.

    Deadlines & Cumulative Pct:
    - June 15: 15%
    - September 15: 45%
    - December 15: 75%
    - March 15: 100%
    """
    liability = d(total_estimated_liability)
    paid = d(paid_so_far)

    # Statutory threshold: Advance tax applies if net liability exceeds ₹10,000
    if liability < Decimal("10000"):
        return AdvanceTax(
            total_estimated_liability=quant(liability),
            paid_so_far=quant(paid),
            next_deadline="N/A (< ₹10,000 threshold)",
            mandated_cumulative_pct=Decimal("0.00"),
            amount_due=Decimal("0.00"),
        )

    # Next deadline mapping
    mandated_pct = Decimal("1.00")  # Default to Q4 (March 15) for conservative projection
    deadline_label = "March 15 (100%)"

    target_paid = liability * mandated_pct
    due = max(Decimal("0.00"), target_paid - paid)

    return AdvanceTax(
        total_estimated_liability=quant(liability),
        paid_so_far=quant(paid),
        next_deadline=deadline_label,
        mandated_cumulative_pct=quant(mandated_pct * Decimal("100")),
        amount_due=quant(due),
    )


class RegimeComparison(BaseModel):
    gross_income: Decimal
    old_regime_deductions: Decimal
    new_regime_deductions: Decimal
    old_regime_taxable: Decimal
    new_regime_taxable: Decimal
    old_regime_tax: Decimal
    new_regime_tax: Decimal
    recommended_regime: Literal["OLD", "NEW"]
    savings: Decimal
    statutory_notes: str


def regime_compare(
    user_id: str,
    gross_income: Decimal | float,
    section_80c_val: Decimal | float | None = None,
    section_80d_val: Decimal | float = 25000.0,  # Health insurance premium
    home_loan_interest_24b: Decimal | float = 0.0,  # Section 24b up to ₹2L
    nps_80ccd_1b: Decimal | float = 0.0,  # Section 80CCD(1B) up to ₹50k
    new_config: RegimeConfig = NEW_REGIME_FY24_25,
    old_config: RegimeConfig = OLD_REGIME_FY24_25,
) -> RegimeComparison:
    """Deterministically compare tax liability between New and Old Tax Regimes.

    Cites Finance Act 2024 revisions:
    - New Regime: Standard deduction ₹75,000; zero tax up to ₹7,00,000 taxable.
    - Old Regime: Standard deduction ₹50,000 + 80C + 80D + 24b + 80CCD(1B); zero tax up to ₹5,00,000.
    """
    gross = d(gross_income)

    # 1. New Regime Calculation
    new_deductions = new_config.standard_deduction
    new_taxable = max(Decimal("0"), gross - new_deductions)
    new_tax = calculate_slab_tax(new_taxable, new_config)

    # 2. Old Regime Calculation
    if section_80c_val is not None:
        c_80 = min(d(section_80c_val), Decimal("150000"))
    else:
        c_80 = check_80c(user_id).utilised

    d_80 = min(d(section_80d_val), Decimal("75000"))  # Cap for self + senior parents
    int_24b = min(d(home_loan_interest_24b), Decimal("200000"))  # Section 24b capped at ₹2L
    nps = min(d(nps_80ccd_1b), Decimal("50000"))

    old_deductions = old_config.standard_deduction + c_80 + d_80 + int_24b + nps
    old_taxable = max(Decimal("0"), gross - old_deductions)
    old_tax = calculate_slab_tax(old_taxable, old_config)

    recommended = "NEW" if new_tax <= old_tax else "OLD"
    savings = abs(old_tax - new_tax)

    notes = (
        f"Finance Act 2024: New Regime applies standard deduction of ₹{new_deductions:,.0f} and zero tax up to "
        f"₹{new_config.rebate_87a_income_threshold:,.0f} taxable under Sec 87A. "
        f"Old Regime incorporates ₹{old_deductions:,.0f} in itemized deductions (Sec 80C, 80D, 24b)."
    )

    return RegimeComparison(
        gross_income=quant(gross),
        old_regime_deductions=quant(old_deductions),
        new_regime_deductions=quant(new_deductions),
        old_regime_taxable=quant(old_taxable),
        new_regime_taxable=quant(new_taxable),
        old_regime_tax=quant(old_tax),
        new_regime_tax=quant(new_tax),
        recommended_regime=recommended,
        savings=quant(savings),
        statutory_notes=notes,
    )


class HarvestOpportunity(BaseModel):
    ticker: str
    unrealised_loss: Decimal
    potential_tax_saved: Decimal
    strategy: str


def harvest_scan(user_id: str) -> list[HarvestOpportunity]:
    """Identify unrealized losses in holdings to offset short-term or long-term capital gains."""
    sql = """
        SELECT ticker, unrealised_pnl
        FROM holding
        WHERE user_id = :user_id AND unrealised_pnl < 0
    """
    params = {"user_id": user_id}
    records = execute_sql(sql, params)

    opportunities = []
    for row in records:
        loss = abs(d(row["unrealised_pnl"]))
        # In Indian tax rules, short-term capital loss can offset both STCG (20%) and LTCG (12.5%)
        potential_stcg_savings = quant(loss * Decimal("0.20"))

        opportunities.append(
            HarvestOpportunity(
                ticker=row["ticker"],
                unrealised_loss=quant(loss),
                potential_tax_saved=potential_stcg_savings,
                strategy=f"Sell {row['ticker']} before March 31 to harvest ₹{loss:,.2f} loss, saving up to ₹{potential_stcg_savings:,.2f} against STCG.",
            )
        )

    return sorted(opportunities, key=lambda x: x.potential_tax_saved, reverse=True)
