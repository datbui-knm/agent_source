from langgraph.graph import StateGraph
from mcp_server import mcp

def create_graph():
    graph = StateGraph(name = "MyStateGraph")
    graph.add_node("calculator",mcp.tools["Calculator"])
    graph.add_node("Dictionary",mcp.tools["Dictionary"])
    graph.add_edge("calculator","chat_node")
