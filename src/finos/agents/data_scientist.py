"""Data Scientist Agent."""

from langchain_core.messages import SystemMessage
from langchain_core.tools import tool

from finos.agents.base import AgentState, get_llm


@tool
def calculate_math(expression: str) -> str:
    """Evaluate simple mathematical expressions.
    Do NOT pass python code, only math expressions like '100 * 1.05 ** 10'.
    """
    import ast
    import operator

    # Safe eval for basic math
    def _eval(node):
        # ast.Constant replaces ast.Num in modern python
        if isinstance(node, ast.Constant):
            return node.value
        elif isinstance(node, ast.Num):
            return node.n
        elif isinstance(node, ast.BinOp):
            return ops[type(node.op)](_eval(node.left), _eval(node.right))
        elif isinstance(node, ast.UnaryOp):
            return ops[type(node.op)](_eval(node.operand))
        else:
            raise TypeError(f"Unsupported operation: {type(node)}")

    ops = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv, ast.Pow: operator.pow, ast.USub: operator.neg}

    try:
        return str(_eval(ast.parse(expression, mode="eval").body))
    except Exception as e:
        return f"Error evaluating math: {e}. Provide only basic math operators."


DATA_SCIENTIST_TOOLS = [calculate_math]

ds_llm = get_llm().bind_tools(DATA_SCIENTIST_TOOLS)


def data_scientist_node(state: AgentState) -> dict:
    """LangGraph node for the Data Scientist Agent."""
    system_msg = SystemMessage(
        content=(
            "You are the FinOS Data Scientist Agent. Your job is to execute mathematical calculations to solve "
            "quantitative financial metrics. "
            "You have access to a calculate_math tool. Provide basic math expressions without variables."
        )
    )

    context_msgs = []
    if state.memory_context:
        context_msgs = [SystemMessage(content=f"User Memory/Context:\n{'- ' + chr(10).join(state.memory_context)}")]

    messages = [system_msg] + context_msgs + state.messages
    response = ds_llm.invoke(messages)

    return {"messages": [response], "agents_fired": ["data_scientist"]}
