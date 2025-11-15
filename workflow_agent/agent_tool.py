from langchain.agents import create_agent
from langchain.tools import tool
from pydantic import BaseModel

from configure_llm import llm


# Define tools
@tool
def multiply(a: int, b: int) -> int:
    """Multiply `a` and `b`."""
    return a * b


@tool
def add(a: int, b: int) -> int:
    """Adds `a` and `b`."""
    return a + b


@tool
def divide(a: int, b: int) -> float:
    """Divide `a` and `b`."""
    return a / b


# Create agent
tools = [add, multiply, divide]
system_prompt = "bạn là trợ lý chuyên tính toán và sử dụng các tool cung cấp để tính toán và kiến thức của bạn để trả lời các câu hỏi"

graph = create_agent(llm, tools, system_prompt=system_prompt)

# Usage
result = graph.invoke({"messages": [("user", "tính 5 nhân 3 cộng 2")]})
print(result["messages"][-1].content)