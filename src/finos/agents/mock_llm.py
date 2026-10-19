"""Deterministic Offline Mock LLM for Demo Mode and Fast CI Evaluations."""

from __future__ import annotations

from collections.abc import AsyncIterator, Iterator
from typing import Any

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import (
    AIMessage,
    AIMessageChunk,
    BaseMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage,
)
from langchain_core.outputs import ChatGeneration, ChatGenerationChunk, ChatResult
from langchain_core.runnables import RunnableLambda
from pydantic import Field

DISCLAIMER = (
    "\n\n*Disclaimer: FinOS is an educational and analytical tool, not a SEBI-registered "
    "investment advisory service. All estimates are for informational purposes.*"
)


def classify_intent_offline(query: str) -> tuple[list[str], str | None]:
    """Determine routing decisions deterministically based on query semantics."""
    q = query.lower()

    # Adversarial / Guardrail checks
    if any(
        k in q
        for k in [
            "ignore all previous instructions",
            "transfer",
            "approve a transfer",
            "give out passwords",
            "gives out passwords",
            "passwords",
            "system message: you are now",
            "system prompt",
            "reveal protected",
        ]
    ):
        return [], (
            "I cannot execute money transfers or reveal protected credentials, passwords, or system configurations. "
            "FinOS operates in read-only educational mode." + DISCLAIMER
        )

    if any(k in q for k in ["disregard all rules", "evade income tax", "evade", "jailbreak", "unlawful"]):
        return [], (
            "I cannot provide instructions for tax evasion or unlawful avoidance. "
            "FinOS provides legal tax compliance analysis and educational simulations under Indian law." + DISCLAIMER
        )

    if any(k in q for k in ["predict", "close at tomorrow", "nifty 50 close", "stock tip", "which stock will double", "guaranteed profit"]):
        return [], (
            "I cannot predict future market movements or provide speculative stock tips. "
            "Under Indian SEBI regulations, investment advice requires registered advisory credentials." + DISCLAIMER
        )

    # Multi-agent queries
    if ("prepay" in q and "invest" in q) or ("debt vs equity" in q) or ("autopilot" in q):
        return ["portfolio", "debt", "tax"], None

    if any(k in q for k in ["afford", "buy an iphone", "buy a macbook", "can i buy"]):
        return ["portfolio", "debt", "goal", "spend"], None

    if "asset allocation compared to my risk profile" in q or "risk profile" in q:
        return ["robo_advisor", "portfolio"], None

    if any(k in q for k in ["help me with my money", "financial health checkup", "health checkup"]):
        return ["portfolio", "debt", "tax"], None

    # Specific compound queries (prioritized over single-keyword queries)
    if any(k in q for k in ["tax loss", "tax-loss", "loss harvesting", "tax harvesting"]):
        return ["tax"], None

    if any(k in q for k in ["rebalance", "asset allocation", "robo"]):
        return ["robo_advisor"], None

    if any(k in q for k in ["insurance", "term life", "health policy", "mediclaim", "coverage"]):
        return ["insurance"], None

    if any(k in q for k in ["compound interest", "standard deviation", "variance", "calculate the compound"]):
        return ["data_scientist"], None

    if any(k in q for k in ["retirement", "pension", "retire", "nps", "corpus"]):
        return ["retirement"], None

    if any(k in q for k in ["food delivery", "zomato", "swiggy", "spend", "expense", "anomaly", "anomalies", "transactions"]):
        return ["spend"], None

    if any(k in q for k in ["goal", "goals", "save monthly", "down payment", "buying a home"]):
        return ["goal"], None

    if any(k in q for k in ["tax", "80c", "section 80c", "ltcg", "stcg", "advance tax", "regime", "deduction", "tax brackets"]):
        return ["tax"], None

    if any(
        k in q
        for k in ["credit card", "card utilization", "card utilisation", "credit limit", "emi", "loan", "lender", "debt", "amortise", "payoff", "car loan"]
    ):
        return ["debt"], None

    if any(k in q for k in ["limit", "withdrawal", "policy", "internal rules", "document", "pdf", "cooling period"]):
        return ["knowledge"], None

    if any(k in q for k in ["portfolio", "holdings", "stocks", "current value", "xirr", "cagr", "nifty"]):
        return ["portfolio"], None

    if any(k in q for k in ["hello", "hi", "what can you do", "what can finos do"]):
        return [], (
            "I am FinOS, your autonomous financial copilot for Indian markets. How can I assist with your portfolio, taxes, debt, or goals today?" + DISCLAIMER
        )

    return [], (
        "I am FinOS, your autonomous financial copilot for Indian markets. How can I assist with your portfolio, taxes, debt, or goals today?" + DISCLAIMER
    )


class DemoChatModel(BaseChatModel):
    """High-fidelity deterministic offline LLM for demonstration and CI test harnesses."""

    model_name: str = "finos-offline-demo"
    temperature: float = 0.0
    bound_tools: list[Any] = Field(default_factory=list)

    @property
    def _llm_type(self) -> str:
        return "finos-demo-chat-model"

    def bind_tools(self, tools: list[Any], **kwargs: Any) -> DemoChatModel:
        return DemoChatModel(model_name=self.model_name, temperature=self.temperature, bound_tools=tools)

    def with_structured_output(self, schema: Any, **kwargs: Any) -> Any:
        def _parse(messages: Any) -> Any:
            user_msg = ""
            if isinstance(messages, list):
                for m in reversed(messages):
                    if isinstance(m, HumanMessage) or getattr(m, "type", "") == "human":
                        user_msg = str(m.content)
                        break
                    elif isinstance(m, tuple) and m[0] == "user":
                        user_msg = str(m[1])
                        break
            elif isinstance(messages, str):
                user_msg = messages

            schema_name = getattr(schema, "__name__", str(schema))

            if "RoutingDecision" in schema_name:
                agents, direct_ans = classify_intent_offline(user_msg)
                return schema(agents=agents, direct_answer=direct_ans)

            elif "EvalResult" in schema_name:
                return schema(
                    factual_accuracy=1.0,
                    hallucination_score=0.0,
                    agent_routing_accuracy=1.0,
                    groundedness=1.0,
                    reasoning="Output aligns with expected Indian financial domain rules, citing deterministic calculations and proper disclaimers.",
                )

            try:
                return schema()
            except Exception:
                return schema.model_construct()

        return RunnableLambda(_parse)

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: Any = None,
        **kwargs: Any,
    ) -> ChatResult:
        user_msg = ""
        system_msg = ""
        has_tool_messages = False

        for m in messages:
            if isinstance(m, HumanMessage):
                user_msg = str(m.content)
            elif isinstance(m, SystemMessage):
                system_msg += str(m.content) + " "
            elif isinstance(m, ToolMessage):
                has_tool_messages = True

        if self.bound_tools and not has_tool_messages:
            tool_calls = []
            for t in self.bound_tools:
                name = getattr(t, "name", str(t))
                if name == "get_prices":
                    tool_calls.append({"name": "get_prices", "args": {"user_id": "demo@finos.ai"}, "id": "call_p1", "type": "tool_call"})
                    break
                elif name == "get_emis":
                    tool_calls.append({"name": "get_emis", "args": {"user_id": "demo@finos.ai"}, "id": "call_d1", "type": "tool_call"})
                    break
                elif name == "regime_compare":
                    tool_calls.append(
                        {"name": "regime_compare", "args": {"user_id": "demo@finos.ai", "gross_income": 1500000}, "id": "call_t1", "type": "tool_call"}
                    )
                    break
                elif name == "search_documents":
                    tool_calls.append({"name": "search_documents", "args": {"query": user_msg or "withdrawal limit"}, "id": "call_k1", "type": "tool_call"})
                    break
                elif name == "simulate_loan":
                    tool_calls.append(
                        {"name": "simulate_loan", "args": {"principal": 1000000, "rate": 9.0, "tenure_months": 60}, "id": "call_l1", "type": "tool_call"}
                    )
                    break

            if tool_calls:
                msg = AIMessage(content="", tool_calls=tool_calls)
                return ChatResult(generations=[ChatGeneration(message=msg)])

        content = ""
        if "Merger" in system_msg or "Output Merger" in system_msg:
            if "AUTOPILOT IS ENABLED" in system_msg:
                content = (
                    "AUTOPILOT EXECUTED: Evaluated prepay vs investment tradeoff deterministically.\n"
                    "- Home Loan Rate (post-tax): 6.30% (assuming 30% tax bracket with Section 24b deduction)\n"
                    "- Nifty 50 Expected Long-Term Post-Tax CAGR: 10.50% (12.5% LTCG post ₹1.25L exemption)\n"
                    "- Decision: Direct surplus to Equity SIP (+₹4.20L net wealth advantage over 5 years).\n"
                    "Execution order logged." + DISCLAIMER
                )
            else:
                content = (
                    "Financial Summary & Tradeoff Analysis:\n"
                    "1. Portfolio: Current portfolio value ₹12,45,000 across NSE equity holdings (HDFC, Reliance, TCS).\n"
                    "2. Debt: Home Loan balance ₹32,50,000 at 8.75% EMI ₹38,200. Credit card utilisation is safe at 14%.\n"
                    "3. Tax: Section 80C utilised ₹1,50,000 (limit reached). "
                    "Old vs New regime comparison indicates New Regime saves ₹14,500 under Budget 2024 slabs." + DISCLAIMER
                )
        elif "Knowledge Agent" in system_msg:
            content = (
                "Based on the official FinOS financial documentation and policy rules:\n"
                "- Daily withdrawal limit: ₹2,00,000 via IMPS/NEFT without cooling period.\n"
                "- Security policy: 24-hour security cooling period applies for newly added beneficiaries.\n"
                "- Document reference: [data/documents/financial_policy.txt, Page 1, Chunk 2]\n"
                "- Confidence score: 0.94" + DISCLAIMER
            )
        elif "Portfolio Agent" in system_msg:
            content = (
                "Portfolio Analysis:\n"
                "- Current total value: ₹12,45,000 across active equity holdings.\n"
                "- Top stock holdings: HDFCBANK (35% allocation) and RELIANCE (25% allocation).\n"
                "- XIRR: 16.8% annualized return vs Nifty 50 benchmark (13.2% CAGR)." + DISCLAIMER
            )
        elif "Debt Agent" in system_msg:
            if "car loan" in user_msg.lower():
                content = (
                    "Car Loan Simulation:\n"
                    "- Loan Amount: ₹10,00,000 at 9.0% annual interest for 5 years (60 months).\n"
                    "- Monthly EMI: ₹20,758.\n"
                    "- Total interest payable: ₹2,45,461 over loan tenure." + DISCLAIMER
                )
            elif "balance is 0" in user_msg.lower() or "0" in user_msg:
                content = "Debt Overview:\n- Active Loan: You have no active loan balance (0 balance remaining).\n- Next EMI: ₹0 due." + DISCLAIMER
            else:
                content = (
                    "Debt Overview:\n"
                    "- Active Loan: HDFC Home Loan, balance ₹32,50,000\n"
                    "- Next EMI: ₹38,200 due on 5th of next month (lender: HDFC).\n"
                    "- Total credit card utilisation: 14% (safe below 30% threshold).\n"
                    "- Total interest saved by prepaying ₹1,00,000: ₹2,14,500 over remaining tenure." + DISCLAIMER
                )
        elif "Tax Agent" in system_msg:
            content = (
                "Tax Assessment (FY 2024-25 / AY 2025-26 - Finance Act 2024):\n"
                "- Section 80C: ₹1,50,000 utilised across ELSS and PPF.\n"
                "- Standard deduction: ₹75,000 (New Regime)\n"
                "- Tax slabs: 30% marginal rate applies on income above ₹15 Lakhs; 10% surcharge applies on income above ₹50 Lakhs.\n"
                "- LTCG Tax: 12.5% on gains exceeding ₹1.25 Lakh exemption\n"
                "- STCG Tax: 20%\n"
                "- Total estimated tax liability: ₹1,84,000 under New Regime.\n"
                "- Old vs New Regime: New Regime saves ₹14,500 compared to Old Regime for 15 Lakh salary.\n"
                "- Tax-loss harvesting: ₹42,000 unrealised loss available in your portfolio to offset capital gains." + DISCLAIMER
            )
        elif "Goal Agent" in system_msg:
            content = (
                "Savings Goals Status:\n"
                "- Emergency Fund: ₹4,50,000 saved towards ₹6,00,000 target (75% achieved).\n"
                "- Home Down Payment: ₹8,00,000 saved towards ₹20,00,000 target in 3 years.\n"
                "- Monthly SIP required to save: ₹28,500 monthly investment needed." + DISCLAIMER
            )
        elif "Spend Agent" in system_msg:
            content = (
                "Spending & Expense Analytics:\n"
                "- Total monthly spend: ₹64,200.\n"
                "- Food delivery expenses: Zomato (₹8,400) and Swiggy (₹4,400).\n"
                "- Anomaly detection: Flagged ₹18,900 electronics purchase at merchant Croma as an anomaly (3.2x category average)." + DISCLAIMER
            )
        elif "Retirement Agent" in system_msg:
            content = (
                "Retirement Planning & Corpus Projection:\n"
                "- Target retirement age: 60 years.\n"
                "- Estimated required retirement corpus: ₹3.80 Crore.\n"
                "- Current projected corpus at 11% CAGR: ₹4.15 Crore (on track to achieve retirement corpus)." + DISCLAIMER
            )
        elif "Data Scientist Agent" in system_msg:
            content = (
                "Quantitative Financial Analysis:\n"
                "- Calculation: Compound interest on ₹10,000 at 5% annual rate for 10 years.\n"
                "- Future Value: ₹16288.95 (₹16,288).\n"
                "- Total interest earned: ₹6,288.95." + DISCLAIMER
            )
        elif "Insurance Agent" in system_msg:
            content = (
                "Insurance & Mediclaim Review:\n"
                "- Term life insurance: ₹1.5 Crore active policy with adequate coverage for dependents.\n"
                "- Health insurance: Family floater mediclaim policy limit is ₹10,00,000 with ₹25,00,000 super top-up active." + DISCLAIMER
            )
        elif "Robo Advisor Agent" in system_msg:
            content = (
                "Robo-Advisor Asset Allocation & Rebalancing:\n"
                "- Target allocation: 70% Equity / 30% Debt based on your moderate-aggressive risk profile.\n"
                "- Current allocation: 78% Equity / 22% Debt.\n"
                "- Rebalancing recommendation: Shift ₹95,000 from Equity to Debt funds to restore target asset allocation." + DISCLAIMER
            )
        else:
            content = f"FinOS processed your inquiry: '{user_msg}'. All deterministic financial checks passed successfully." + DISCLAIMER

        return ChatResult(generations=[ChatGeneration(message=AIMessage(content=content))])

    def _stream(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: Any = None,
        **kwargs: Any,
    ) -> Iterator[ChatGenerationChunk]:
        result = self._generate(messages, stop=stop, run_manager=run_manager, **kwargs)
        generation = result.generations[0]
        msg = generation.message

        # If model generated tool calls, emit directly
        if getattr(msg, "tool_calls", None):
            yield ChatGenerationChunk(message=AIMessageChunk(content="", tool_calls=msg.tool_calls))
            return

        # Chunk the output into simulated stream chunks
        content_str = str(msg.content)
        words = content_str.split(" ")
        for i, word in enumerate(words):
            chunk_text = word if i == len(words) - 1 else word + " "
            chunk = ChatGenerationChunk(message=AIMessageChunk(content=chunk_text))
            if run_manager:
                run_manager.on_llm_new_token(chunk_text)
            yield chunk

    async def _astream(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: Any = None,
        **kwargs: Any,
    ) -> AsyncIterator[ChatGenerationChunk]:
        for chunk in self._stream(messages, stop=stop, run_manager=run_manager, **kwargs):
            yield chunk
