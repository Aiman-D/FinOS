"""
FinOS V2 Extended Agent Network (Mock Schemas)
These schemas demonstrate the expanded domain logic for the V2 Resume build.
"""
from pydantic import BaseModel, Field


# --- INSURANCE AGENT ---
class TermLifeGapCalc(BaseModel):
    user_age: int = Field(..., description="User's current age")
    dependents: int = Field(..., description="Number of financial dependents")
    current_cover: float = Field(..., description="Current term life coverage in INR")
    annual_expense: float = Field(..., description="Current annual family expense")
    
    def calculate_gap(self) -> float:
        """Rule of thumb: 15x to 20x annual expense."""
        ideal_cover = self.annual_expense * 20
        return max(0.0, ideal_cover - self.current_cover)

# --- FOREX AGENT ---
class ForexHedger(BaseModel):
    target_currency: str = Field(..., description="E.g. USD, EUR")
    amount: float = Field(..., description="Amount required in target currency")
    months_until_due: int = Field(..., description="Months until payment is required")
    current_inr_rate: float = Field(..., description="Current exchange rate")
    
    def recommend_forward_contract(self) -> bool:
        """Mock logic: If INR is depreciating > 3% YoY and due > 3mo, recommend hedging."""
        return self.months_until_due > 3

# --- ROBO-ADVISOR AGENT ---
class RoboAllocationSuggestion(BaseModel):
    risk_profile: str = Field(..., description="conservative | moderate | aggressive")
    surplus_amount: float = Field(..., description="Cash surplus ready to deploy")
    market_drawdown_pct: float = Field(..., description="Current Nifty drawdown %")
    
    def suggest_deployment(self) -> dict:
        """If market is down significantly, deploy aggressively into equity."""
        if self.market_drawdown_pct > 5.0 and self.risk_profile != 'conservative':
            return {"action": "BUY", "asset": "Nifty BEES", "amount": self.surplus_amount * 0.8}
        return {"action": "SIP", "asset": "Liquid Fund", "amount": self.surplus_amount}

# --- RETIREMENT (FIRE) AGENT ---
class FIRECalculator(BaseModel):
    current_corpus: float = Field(..., description="Current invested net worth")
    monthly_burn: float = Field(..., description="Monthly expenses")
    safe_withdrawal_rate: float = Field(0.04, description="Standard 4% rule or custom")
    
    def get_fire_number(self) -> float:
        """Calculate total corpus needed to retire."""
        annual_burn = self.monthly_burn * 12
        return annual_burn / self.safe_withdrawal_rate

# --- SUPERVISOR AUTOPILOT MODE ---
def execute_autopilot_tradeoff(invest_yield_pct: float, debt_cost_pct: float, available_cash: float) -> str:
    """
    If Autopilot Level 2 is enabled, the Supervisor does not ask the user for permission.
    It simply evaluates the mathematical maximum and executes.
    """
    if invest_yield_pct > debt_cost_pct:
        # Example: Expected Nifty return is 12%, Home Loan is 8.5%
        return f"AUTOPILOT EXECUTED: Diverted ₹{available_cash} to Nifty ETF. (Yield {invest_yield_pct}% > Debt Cost {debt_cost_pct}%)"
    else:
        return f"AUTOPILOT EXECUTED: Prepaid ₹{available_cash} towards loan. (Debt Cost {debt_cost_pct}% > Yield {invest_yield_pct}%)"
