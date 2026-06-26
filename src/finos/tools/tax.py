"""Tax agent tools."""

from decimal import Decimal
from typing import Literal

from pydantic import BaseModel

from finos.tools.db import execute_sql


class CapitalGains(BaseModel):
    total_gain: Decimal
    taxable_gain: Decimal
    tax_liability: Decimal


def compute_ltcg(user_id: str, financial_year: str) -> CapitalGains:
    """Calculate long-term capital gains tax for the given FY (e.g., '2023-24')."""
    # Assuming type = 'LTCG' is pre-calculated in tax_events, or we compute by dates.
    sql = """
        SELECT SUM(gain_loss) as total_ltcg
        FROM finos.tax_events
        WHERE user_id = :user_id 
          AND type = 'LTCG'
          AND gain_loss > 0
    """
    params = [{"name": "user_id", "value": {"stringValue": user_id}}]
    records = execute_sql(sql, params)
    
    total_gain = Decimal(str(records[0].get("total_ltcg") or 0)) if records else Decimal("0")
    
    # Exemption limit is 1.25 Lakhs
    exemption = Decimal("125000")
    taxable_gain = max(Decimal("0"), total_gain - exemption)
    
    # 12.5% tax rate
    tax_liability = taxable_gain * Decimal("0.125")
    
    return CapitalGains(
        total_gain=round(total_gain, 2),
        taxable_gain=round(taxable_gain, 2),
        tax_liability=round(tax_liability, 2)
    )


def compute_stcg(user_id: str, financial_year: str) -> CapitalGains:
    """Calculate short-term capital gains tax for the given FY."""
    sql = """
        SELECT SUM(gain_loss) as total_stcg
        FROM finos.tax_events
        WHERE user_id = :user_id 
          AND type = 'STCG'
          AND gain_loss > 0
    """
    params = [{"name": "user_id", "value": {"stringValue": user_id}}]
    records = execute_sql(sql, params)
    
    total_gain = Decimal(str(records[0].get("total_stcg") or 0)) if records else Decimal("0")
    
    # No exemption for STCG
    taxable_gain = total_gain
    
    # 20% tax rate
    tax_liability = taxable_gain * Decimal("0.20")
    
    return CapitalGains(
        total_gain=round(total_gain, 2),
        taxable_gain=round(taxable_gain, 2),
        tax_liability=round(tax_liability, 2)
    )


class Section80C(BaseModel):
    limit: Decimal = Decimal("150000")
    utilised: Decimal
    gap: Decimal


def check_80c(user_id: str, financial_year: str) -> Section80C:
    """Computes total 80C utilisation against the ₹1.5L limit."""
    # We look for transactions in categories like 'ELSS', 'PPF', 'EPF', 'Life Insurance'
    sql = """
        SELECT SUM(amount) as utilised
        FROM finos.transactions
        WHERE account_id IN (SELECT id FROM finos.accounts WHERE user_id = :user_id)
          AND category IN ('ELSS', 'PPF', 'EPF', 'Life Insurance', 'Home Loan Principal')
    """
    params = [{"name": "user_id", "value": {"stringValue": user_id}}]
    records = execute_sql(sql, params)
    
    utilised = Decimal(str(records[0].get("utilised") or 0)) if records else Decimal("0")
    limit = Decimal("150000")
    
    # Cap utilised at limit
    effective_utilised = min(utilised, limit)
    gap = limit - effective_utilised
    
    return Section80C(
        utilised=round(utilised, 2),
        gap=round(gap, 2)
    )


class AdvanceTax(BaseModel):
    total_estimated_liability: Decimal
    paid_so_far: Decimal
    next_deadline: str
    amount_due: Decimal


def advance_tax_due(user_id: str) -> AdvanceTax:
    """Calculate advance tax due."""
    # This is a simplification. We need estimated total income.
    # We will mock the estimated liability for the skeleton.
    total_estimated_liability = Decimal("184000") 
    paid_so_far = Decimal("45000")
    
    # Find next deadline based on current date (mocked to March 15 for this demo)
    next_deadline = "March 15"
    required_pct = Decimal("1.00") # 100% by March 15
    
    target_paid = total_estimated_liability * required_pct
    amount_due = max(Decimal("0"), target_paid - paid_so_far)
    
    return AdvanceTax(
        total_estimated_liability=total_estimated_liability,
        paid_so_far=paid_so_far,
        next_deadline=next_deadline,
        amount_due=round(amount_due, 2)
    )


class RegimeComparison(BaseModel):
    gross_income: Decimal
    deductions: Decimal
    old_regime_tax: Decimal
    new_regime_tax: Decimal
    recommended_regime: Literal["OLD", "NEW"]
    savings: Decimal


def regime_compare(user_id: str, gross_income: Decimal) -> RegimeComparison:
    """Compare tax liability between old vs new regimes."""
    # Standard deduction
    std_deduction = Decimal("50000")
    
    # Get 80C
    section_80c = check_80c(user_id, "current")
    total_deductions = std_deduction + section_80c.utilised
    
    # Old Regime calculation (simplified brackets)
    old_taxable = max(Decimal("0"), gross_income - total_deductions)
    old_tax = Decimal("0")
    if old_taxable > Decimal("1000000"):
        old_tax += (old_taxable - Decimal("1000000")) * Decimal("0.30")
        old_tax += Decimal("112500") # Tax up to 10L
    elif old_taxable > Decimal("500000"):
        old_tax += (old_taxable - Decimal("500000")) * Decimal("0.20")
        old_tax += Decimal("12500") # Tax up to 5L
    elif old_taxable > Decimal("250000"):
        old_tax += (old_taxable - Decimal("250000")) * Decimal("0.05")
        
    # Rebate 87A logic (simplification)
    if old_taxable <= Decimal("500000"):
        old_tax = Decimal("0")
        
    # New Regime calculation (simplified brackets, 2023 onwards)
    new_taxable = max(Decimal("0"), gross_income - std_deduction) # Std deduction available in new regime now
    new_tax = Decimal("0")
    if new_taxable > Decimal("1500000"):
        new_tax += (new_taxable - Decimal("1500000")) * Decimal("0.30")
        new_tax += Decimal("150000")
    elif new_taxable > Decimal("1200000"):
        new_tax += (new_taxable - Decimal("1200000")) * Decimal("0.20")
        new_tax += Decimal("90000")
    elif new_taxable > Decimal("900000"):
        new_tax += (new_taxable - Decimal("900000")) * Decimal("0.15")
        new_tax += Decimal("45000")
    elif new_taxable > Decimal("600000"):
        new_tax += (new_taxable - Decimal("600000")) * Decimal("0.10")
        new_tax += Decimal("15000")
    elif new_taxable > Decimal("300000"):
        new_tax += (new_taxable - Decimal("300000")) * Decimal("0.05")
        
    if new_taxable <= Decimal("700000"):
        new_tax = Decimal("0")

    recommended = "NEW" if new_tax <= old_tax else "OLD"
    savings = abs(old_tax - new_tax)
    
    return RegimeComparison(
        gross_income=gross_income,
        deductions=total_deductions,
        old_regime_tax=old_tax,
        new_regime_tax=new_tax,
        recommended_regime=recommended,
        savings=savings
    )


class HarvestOpportunity(BaseModel):
    ticker: str
    unrealised_loss: Decimal
    potential_tax_saved: Decimal


def harvest_scan(user_id: str) -> list[HarvestOpportunity]:
    """Identify unrealised losses to offset gains."""
    sql = """
        SELECT ticker, unrealised_pnl
        FROM finos.holdings
        WHERE user_id = :user_id AND unrealised_pnl < 0
    """
    params = [{"name": "user_id", "value": {"stringValue": user_id}}]
    records = execute_sql(sql, params)
    
    opportunities = []
    for row in records:
        loss = abs(Decimal(str(row["unrealised_pnl"])))
        # Assuming loss offsets STCG at 20%
        tax_saved = loss * Decimal("0.20")
        
        opportunities.append(
            HarvestOpportunity(
                ticker=row["ticker"],
                unrealised_loss=loss,
                potential_tax_saved=round(tax_saved, 2)
            )
        )
    return sorted(opportunities, key=lambda x: x.potential_tax_saved, reverse=True)
