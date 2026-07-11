"""Portfolio Agent."""

from langchain_core.messages import SystemMessage
from langchain_core.tools import tool

from finos.agents.base import AgentState, get_llm
from finos.tools import crypto, portfolio


@tool
def get_prices(user_id: str) -> list[dict]:
    """Fetch current portfolio holdings and prices for a user."""
    return [h.model_dump() for h in portfolio.get_prices(user_id)]


@tool
def compute_drift(user_id: str, target_allocations: dict[str, float]) -> list[dict]:
    """Compare current allocation versus target allocation."""
    return [d.model_dump() for d in portfolio.compute_drift(user_id, target_allocations)]


@tool
def rebalance_calc(user_id: str, target_allocations: dict[str, float]) -> list[dict]:
    """Calculate buy/sell quantities to reset allocation to targets."""
    return [r.model_dump() for r in portfolio.rebalance_calc(user_id, target_allocations)]


@tool
def get_xirr(user_id: str) -> float:
    """Calculate the Extended Internal Rate of Return (XIRR) for the portfolio."""
    return portfolio.get_xirr(user_id)


@tool
def compare_benchmark(user_id: str, benchmark_return_pct: float = 12.5) -> dict:
    """Compare portfolio return against a benchmark (e.g., Nifty 50 defaults to 12.5%)."""
    return portfolio.compare_benchmark(user_id, benchmark_return_pct).model_dump()


@tool
def get_crypto_wallet_balance(wallet_address: str) -> dict:
    """Check the on-chain ETH balance and USD value for a given wallet address."""
    return crypto.get_wallet_balance(wallet_address).model_dump()


PORTFOLIO_TOOLS = [
    get_prices,
    compute_drift,
    rebalance_calc,
    get_xirr,
    compare_benchmark,
    get_crypto_wallet_balance,
]

portfolio_llm = get_llm().bind_tools(PORTFOLIO_TOOLS)


def portfolio_node(state: AgentState) -> dict:
    """LangGraph node for the Portfolio Agent."""
    system_msg = SystemMessage(
        content=(
            "You are the FinOS Portfolio Agent. Your job is to analyze the user's asset allocation, "
            "calculate drift, and suggest rebalancing trades. "
            "If the user asks about a hypothetical portfolio or hypothetical allocation (e.g., 'What if I had 50% Equity?'), "
            "do NOT attempt to use tools like `compute_drift` or `rebalance_calc` which rely on existing database records. "
            "Instead, use your own reasoning to answer their hypothetical query directly. "
            "You are also Crypto-aware. If the user provides an Ethereum wallet address, you can fetch their on-chain balance "
            "and include it as a high-risk asset in their portfolio diversification strategy. "
            f"The current user's ID is {state.user_id}. Always use this user_id when calling tools that require it. "
            "Never execute actual trades. Explain financial concepts in Indian context (₹, Lakhs, Crores, NSE)."
        )
    )

    # We pass the system message + memory context + existing messages
    context_msgs = []
    if state.memory_context:
        context_msgs = [SystemMessage(content=f"User Memory/Context:\n{'- ' + chr(10).join(state.memory_context)}")]

    messages = [system_msg] + context_msgs + state.messages
    response = portfolio_llm.invoke(messages)

    # Return updated state
    return {"messages": [response], "agents_fired": ["portfolio_agent"]}
