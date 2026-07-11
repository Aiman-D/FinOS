import asyncio

from finos.agents.base import AgentState
from finos.agents.graph import build_graph
from langchain_core.messages import HumanMessage


async def main():
    graph = build_graph()
    state = AgentState(user_id="demo@finos.ai", messages=[HumanMessage(content="hello")], memory_context=[], agents_fired=[])

    print("Starting stream...")
    async for event in graph.astream_events(state, version="v1"):
        kind = event["event"]
        name = event["name"]

        if kind == "on_chat_model_stream":
            chunk = event["data"]["chunk"]
            print(f"[STREAM] {name}: '{chunk.content}'")
        elif kind == "on_chain_end" and name == "supervisor":
            output = event["data"].get("output", {})
            if "messages" in output:
                for msg in output["messages"]:
                    if getattr(msg, "name", None) != "supervisor_routing" and msg.content:
                        print(f"[END] {msg.content}")


if __name__ == "__main__":
    asyncio.run(main())
