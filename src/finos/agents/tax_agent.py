"""Tax Agent."""

from decimal import Decimal

from langchain_core.messages import SystemMessage
from langchain_core.tools import tool

from finos.agents.base import AgentState, get_llm
from finos.tools import tax


@tool
def compute_ltcg(user_id: str, financial_year: str) -> dict:
    """Calculate long-term capital gains tax for the given FY (e.g., '2023-24')."""
    return tax.compute_ltcg(user_id, financial_year).model_dump()


@tool
def compute_stcg(user_id: str, financial_year: str) -> dict:
    """Calculate short-term capital gains tax for the given FY."""
    return tax.compute_stcg(user_id, financial_year).model_dump()


@tool
def check_80c(user_id: str, financial_year: str) -> dict:
    """Computes total 80C utilisation against the ₹1.5L limit."""
    return tax.check_80c(user_id, financial_year).model_dump()


@tool
def advance_tax_due(user_id: str, total_estimated_liability: float = 0.0, paid_so_far: float = 0.0) -> dict:
    """Calculate advance tax due given an estimated total liability and tax already paid."""
    return tax.advance_tax_due(user_id, total_estimated_liability, paid_so_far).model_dump()


@tool
def regime_compare(user_id: str, gross_income: float) -> dict:
    """Compare tax liability between old vs new regimes."""
    return tax.regime_compare(user_id, Decimal(str(gross_income))).model_dump()


@tool
def harvest_scan(user_id: str) -> list[dict]:
    """Identify unrealised losses to offset gains."""
    return [h.model_dump() for h in tax.harvest_scan(user_id)]


TAX_TOOLS = [
    compute_ltcg,
    compute_stcg,
    check_80c,
    advance_tax_due,
    regime_compare,
    harvest_scan,
]

tax_llm = get_llm().bind_tools(TAX_TOOLS)


def tax_node(state: AgentState) -> dict:
    """LangGraph node for the Tax Agent."""
    system_msg = SystemMessage(
        content=(
            "You are the FinOS Tax Agent. Your job is to help the user optimize taxes, "
            "track 80C limits, warn about advance tax deadlines, and harvest losses. "
            f"The current user's ID is {state.user_id}. Always use this user_id when calling tools. "
            "Explain in Indian context (₹, Lakhs, Crores, Old/New Regime)."
        )
    )

    context_msgs = []
    if state.memory_context:
        context_msgs = [SystemMessage(content=f"User Memory/Context:\n{'- ' + chr(10).join(state.memory_context)}")]

    messages = [system_msg] + context_msgs + state.messages
    response = tax_llm.invoke(messages)

    return {"messages": [response], "agents_fired": ["tax_agent"]}
