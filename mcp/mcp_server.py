"""
MCP Server - Cung cấp các công cụ AI
Chạy: python
mcp_server.py
"""

from mcp.server.fastmcp import FastMCP

# Khởi tạo server
mcp = FastMCP("Simple-Server")


# Công cụ 1: Cộng 2 số
@mcp.tool()
def add(a: int, b: int) -> str:
    """Cộng 2 số"""
    result = a + b
    return f"{a} + {b} = {result}"


# Công cụ 2: Chào hỏi
@mcp.tool()
def greet(name: str) -> str:
    """Chào người dùng"""
    return f"Xin chào {name}! Rất vui được gặp bạn."


# Chạy server
if __name__ == "__main__":
    print("🚀 Server đang chạy...")
    mcp.run(transport="streamable-http")
