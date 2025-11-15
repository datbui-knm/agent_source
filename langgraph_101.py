import os

from dotenv import load_dotenv

from langchain.agents import create_agent
from langchain.agents.middleware import dynamic_prompt, ModelRequest, wrap_tool_call
from langchain.chat_models import init_chat_model
from langchain_core.messages import ToolMessage
from langchain.tools import tool
from langgraph.constants import START, END
from langgraph.graph import StateGraph

from pydantic import BaseModel, Field

load_dotenv()


class State(BaseModel):
    message: str = Field("", description="Message to display")


@dynamic_prompt
def user_role_prompt(request: ModelRequest) -> str:
    user_role = request.runtime.context.get("user_role", "user")
    base_prompt = "You are a helpful assistant."

    if user_role == "expert":
        return f"{base_prompt} Provide detailed technical responses."
    elif user_role == "beginner":
        return f"{base_prompt} Explain concepts simply and avoid jargon."
    return base_prompt


@wrap_tool_call
def handle_tool_errors(request, handler):
    try:
        return handler(request)
    except Exception as e:
        return ToolMessage(
            content=f"Tool error: Please check your input and try again. ({str(e)})",
            tool_call_id=request.tool_call["id"]
        )


@tool
def search(query: str) -> str:
    ''' search infor for query'''
    return f'search results for "{query}"'


@tool
def get_weather(location: str) -> str:
    '''get weather for location'''
    return f'weather for {location}: sunny, 30C'


llm = init_chat_model(
    model="gemini-2.5-flash",
    model_provider="google_genai",
    api_key=os.environ["GOOGLE_API_KEY"],
)

agent = create_agent(
    model=llm,
    tools=[search, get_weather],
    middleware=[user_role_prompt, handle_tool_errors],
    system_prompt="You are a helpful assistant. Be concise and accurate."
)


def chat_node(state: State):
    response = agent.invoke(state.message)

    # Nếu agent trả về AIMessage / ToolMessage
    if hasattr(response, "content"):
        return {"message": response.content}

    # Nếu agent trả về dict có key 'messages'
    if isinstance(response, dict) and "messages" in response:
        last_msg = response["messages"][-1]
        return {"message": last_msg.content}

    # fallback: convert về chuỗi
    return {"message": str(response)}


graph = StateGraph(State)
graph.add_node("chat_node", chat_node)
graph.add_edge(START, "chat_node")

graph = graph.compile()
# print(graph.invoke({"message": "hello"}))
