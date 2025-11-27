from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_mcp_adapters.tools import load_mcp_tools

async def multiply(client: MultiServerMCPClient):
    """Multiply two numbers"""
    async with client.session("math") as session:
        tools = await load_mcp_tools(session)
    return tools

