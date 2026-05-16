import asyncio
import os
from langchain_mcp_adapters.client import MultiServerMCPClient
from langgraph.prebuilt import create_react_agent
from langchain_openai import ChatOpenAI

_mcp_agent = None

async def build_mcp_subgraph():
    global _mcp_agent
    if _mcp_agent is not None:
        return _mcp_agent
    
    print("=== Building MCP Agent ===")
    client = MultiServerMCPClient(
        {
            "research": {
                "command": "python",
                "args": ["mcp_server/server.py"],
                "transport": "stdio",
                "env": {
                    "TAVILY_API_KEY": os.getenv("TAVILY_API_KEY")
                }
            }
        }
    )
    tools = await client.get_tools()
    print(f"Loaded {len(tools)} MCP tools:")
    for tool in tools:
        print(f"- {tool.name}: {tool.description[:60]}...")
    
    llm = ChatOpenAI(
        model="gpt-4.1-mini",
        api_key=os.getenv("OPENAI_API_KEY")
    )

    agent = create_react_agent(
        model=llm,
        tools=tools,
    )
    print("=== MCP Agent Built ===")
    return agent




