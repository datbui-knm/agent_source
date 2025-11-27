import asyncio
import os

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.chat_models import init_chat_model
from langchain_mcp_adapters.client import MultiServerMCPClient
load_dotenv()
from langchain.messages import HumanMessage
async def main():
    client = MultiServerMCPClient(
        {
            # "math": {
            #     "transport": "stdio",
            #     "command": "python",
            #     "args": ["./math_server.py"],
            # },
            "weather": {
                "transport": "streamable_http",
                "url": "http://localhost:8000/mcp",
            }
        }
    )

    # Lấy tools
    tools = await client.get_tools()
    llm = init_chat_model(
        model="gemini-2.0-flash",
        model_provider="google_genai",
        api_key=os.environ["GOOGLE_API_KEY"],
    )
    # Tạo agent (ví dụ dùng OpenAI GPT‑4.0)
    agent = create_agent(model=llm, tools = tools)

    # Gọi tool toán học
    math_response = await agent.ainvoke({"messages": "what's (3 + 5) x 12?"})
    print("Math response:", math_response)

    # Gọi tool thời tiết
    # weather_response = await agent.ainvoke({"messages": "what is the weather in nyc?"})
    # print("Weather response:", weather_response)

    # # Nếu client cần đóng:
    # await client.close()

if __name__ == "__main__":
    asyncio.run(main())
