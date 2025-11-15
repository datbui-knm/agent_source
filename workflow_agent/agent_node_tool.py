from langchain.agents import create_agent
from langchain.tools import tool
from langgraph.constants import START, END
from langgraph.graph import StateGraph
from pydantic import BaseModel
from typing import Literal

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


# Create tools list
tools = [add, multiply, divide]


# Define State
class State(BaseModel):
    text: str
    result: str = ""
    next_node: str = ""


# Node 1: Phân loại câu hỏi (Classifier)
def classifier_node(state: State):
    """Phân loại xem câu hỏi có cần tính toán hay không"""
    print(f"[Classifier] Đang phân loại: {state.text}")

    # Kiểm tra xem có phải câu hỏi tính toán không
    prompt = f"""
    Phân loại câu hỏi sau đây:
    - Nếu câu hỏi liên quan đến tính toán (cộng, trừ, nhân, chia), trả lời 'calculation'
    - Nếu là câu hỏi thông thường khác, trả lời 'general'

    Câu hỏi: {state.text}

    Chỉ trả lời một từ: calculation hoặc general
    """

    response = llm.invoke(prompt)
    classification = response.content.strip().lower()

    if 'calculation' in classification or 'tính' in state.text.lower():
        next_node = "agent"
    else:
        next_node = "general_qa"

    print(f"[Classifier] Phân loại: {next_node}")
    return {"next_node": next_node}


# Node 2: Agent với tools để tính toán
def agent_node(state: State):
    """Node sử dụng agent với tools để tính toán"""
    print(f"[Agent] Đang xử lý tính toán: {state.text}")

    # Tạo agent
    system_prompt = "Bạn là trợ lý chuyên tính toán. Sử dụng các tool để tính toán chính xác."
    agent = create_agent(llm, tools, system_prompt=system_prompt)

    # Invoke agent
    result = agent.invoke({"messages": [("user", state.text)]})
    final_answer = result["messages"][-1].content

    print(f"[Agent] Kết quả: {final_answer}")
    return {"result": final_answer}


# Node 3: Trả lời câu hỏi thông thường
def general_qa_node(state: State):
    """Node trả lời câu hỏi thông thường không cần tools"""
    print(f"[General QA] Đang trả lời: {state.text}")

    prompt = f"""
    Bạn là trợ lý AI thân thiện. Trả lời câu hỏi sau một cách ngắn gọn và hữu ích:

    {state.text}
    """

    response = llm.invoke(prompt)
    print(f"[General QA] Kết quả: {response.content}")
    return {"result": response.content}


# Conditional edge function
def route_question(state: State) -> Literal["agent", "general_qa"]:
    """Định tuyến đến node tiếp theo dựa trên phân loại"""
    return state.next_node


# Build graph
workflow = StateGraph(State)

# Add nodes
workflow.add_node("classifier", classifier_node)
workflow.add_node("agent", agent_node)
workflow.add_node("general_qa", general_qa_node)

# Add edges
workflow.add_edge(START, "classifier")
workflow.add_conditional_edges(
    "classifier",
    route_question,
    {
        "agent": "agent",
        "general_qa": "general_qa"
    }
)
workflow.add_edge("agent", END)
workflow.add_edge("general_qa", END)

# Compile
graph = workflow.compile()
