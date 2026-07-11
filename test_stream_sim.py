import asyncio

from finos.agents.base import AgentState
from finos.agents.graph import build_graph
from langchain_core.messages import HumanMessage


async def main():
    graph = build_graph()
    state = AgentState(user_id="demo@finos.ai", messages=[HumanMessage(content="do I have the finances to buy an iphone?")], memory_context=[], agents_fired=[])

    async for event in graph.astream_events(state, version="v1"):
        kind = event["event"]
        name = event["name"]

        if kind == "on_chain_end" and name == "LangGraph":
            output = event["data"].get("output", {})
            if "messages" in output and len(output["messages"]) > 0:
                last_msg = output["messages"][-1]
                if last_msg.content:
                    print(f"Final output: {last_msg.content}")


if __name__ == "__main__":
    asyncio.run(main())
