import os

from langchain.chat_models import init_chat_model
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain.agents import create_agent

client = MultiServerMCPClient(
    {
        'math':{
            'transport': 'stdio',
            'command': 'python',
            'args': ['mcp/math_server.py'],
        },
        'transport': 'streamable_http',
        'url': 'http://127.0.0.1:8000/mcp',
    }
)

async def main():
    llm = init_chat_model(
        model="gemini-2.5-flash",
        model_provider="google_genai",
        api_key=os.environ["GOOGLE_API_KEY"],
    )

    tools = await client.get_tools()

    agent = create_agent(
        model=llm,
        tools=tools,
    )

