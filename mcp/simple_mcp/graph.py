# import asyncio
# import os
#
# from fastmcp import Client
# from langchain.chat_models import init_chat_model
# from langgraph.constants import END
# from langgraph.graph import StateGraph
#
#
# from fastmcp.client import Client
# from fastmcp.client.transports import StdioClientTransport
#
# async def load_tools():
#     transport = StdioClientTransport(
#         command=["python", "mcp_server.py"]  # Chạy server theo stdio
#     )
#     client = Client(transport)
#     tools = await client.get_tools()
#     return client, tools
#
# async def build_graph():
#     client, tools = await load_tools()
#     llm = init_chat_model(
#         model="gemini-2.5-flash",
#         model_provider="google_genai",
#         api_key=os.environ["GOOGLE_API_KEY"],
#     )
#
#     # Tạo graph đơn giản xử lý tin nhắn
#     def run_agent(state):
#         msg = state["input"]
#         res = llm.invoke(msg)
#         return {"output": res}
#
#     workflow = StateGraph(dict)
#     workflow.add_node("agent", run_agent)
#     workflow.set_entry_point("agent")
#     workflow.add_edge("agent", END)
#
#     return workflow.compile()
#
# async def main():
#     graph = await build_graph()
#     print(graph.invoke({"input": "Lấy thông tin user 1 giúp tôi"}))
#
# asyncio.run(main())
