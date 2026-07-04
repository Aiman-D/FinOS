"""Data Scientist Agent using Python REPL."""

from langchain_core.messages import SystemMessage
from langchain_core.tools import tool
from langchain_experimental.tools import PythonREPLTool

from finos.agents.base import AgentState, get_llm

python_repl = PythonREPLTool()

# Wrap the tool to handle LangGraph requirements if needed, or just use it directly.
@tool
def execute_python_code(code: str) -> str:
    """Execute raw Python code in a sandboxed REPL.
    Useful for calculating compound interest, standard deviation, or doing pandas analysis on mock data.
    Provide the exact Python code to execute, and it will return the stdout.
    """
    return python_repl.run(code)

DATA_SCIENTIST_TOOLS = [execute_python_code]

ds_llm = get_llm().bind_tools(DATA_SCIENTIST_TOOLS)

def data_scientist_node(state: AgentState) -> dict:
    """LangGraph node for the Data Scientist Agent."""
    system_msg = SystemMessage(
        content=(
            "You are the FinOS Data Scientist Agent. Your job is to execute raw Python code to solve "
            "complex mathematical queries, parse arrays, or calculate quantitative financial metrics. "
            "You have access to a PythonREPLTool. Write the code, execute it using the tool, and interpret the output for the user. "
            "If asked to generate a chart, explain that you can compute the data but cannot display matplotlib charts directly in this text interface."
        )
    )
    
    context_msgs = []
    if state.memory_context:
        context_msgs = [
            SystemMessage(content=f"User Memory/Context:\n{'- ' + chr(10).join(state.memory_context)}")
        ]
        
    messages = [system_msg] + context_msgs + state.messages
    response = ds_llm.invoke(messages)
    
    return {
        "messages": [response],
        "agents_fired": ["data_scientist"]
    }
