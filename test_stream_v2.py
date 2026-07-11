import asyncio

from finos.agents.base import AgentState
from finos.agents.graph import build_graph
from langchain_core.messages import HumanMessage


async def main():
    graph = build_graph()
    state = AgentState(user_id="demo@finos.ai", messages=[HumanMessage(content="hello")], memory_context=[], agents_fired=[])

    print("Starting stream v2...")
    async for event in graph.astream_events(state, version="v2"):
        kind = event["event"]
        name = event["name"]

        if kind == "on_chat_model_stream":
            chunk = event["data"]["chunk"]
            print(f"[STREAM] {name}: '{chunk.content}'")


if __name__ == "__main__":
    asyncio.run(main())
