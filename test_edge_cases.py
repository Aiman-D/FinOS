import asyncio

from finos.agents.base import AgentState
from finos.agents.debt_agent import debt_node
from finos.agents.goal_agent import goal_node
from langchain_core.messages import HumanMessage


async def main():
    print("--- Testing Debt Agent Edge Case ---")
    state = AgentState(
        user_id="demo@finos.ai", messages=[HumanMessage(content="What if I take a 10 Lakh car loan at 9% for 5 years?")], memory_context=[], agents_fired=[]
    )
    res = debt_node(state)
    msg = res["messages"][0]
    print("Tool Calls:\n", getattr(msg, "tool_calls", None))
    print("Agent Response:\n", msg.content)

    print("\n--- Testing Goal Agent Edge Case ---")
    state2 = AgentState(
        user_id="demo@finos.ai",
        messages=[HumanMessage(content="I wanna buy a home worth 50 Lakhs in the next 5 years. How much do I need to save monthly?")],
        memory_context=[],
        agents_fired=[],
    )
    res2 = goal_node(state2)
    msg2 = res2["messages"][0]
    print("Tool Calls:\n", getattr(msg2, "tool_calls", None))
    print("Agent Response:\n", msg2.content)


if __name__ == "__main__":
    asyncio.run(main())
