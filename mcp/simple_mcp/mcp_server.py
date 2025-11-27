from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.tools import Tool
app = FastMCP('demo-server')

@app.tool()
def get_user(user_id: str):
    fake_db = {
        '1': {'name':'dat','age':27},
        '2': {'name':'lan','age':30},
    }
    return fake_db.get(user_id,{"error":"user not found"})

if __name__ == '__main__':
    app.run(transport="streamable-http")