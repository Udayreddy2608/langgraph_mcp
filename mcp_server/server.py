from httpcore import __name
import httpx
import asyncio
from mcp.server.fastmcp import FastMCP
import os
from tavily import TavilyClient
from bs4 import BeautifulSoup
from dotenv import load_dotenv

import utils.transport
import utils.session
load_dotenv()

mcp = FastMCP(
    "research-tools"
)

tavily_client = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))

@mcp.tool()
async def web_search(query: str, max_results: int = 5) -> str:
    response = tavily_client.search(
        query=query,
        max_results=max_results,
        search_depth= "advanced",
        topic= "general"
    )
    results = []
    for item in response.get("results", []):
        results.append(
            f"Title: {item['title']}\n"
            f"URL: {item['url']}\n"
            f"Snippet: {item['content']}\n"
        )
    return "\n---\n".join(results) if results else "No results found."

@mcp.tool()
async def scrape_url(url: str) -> str:
    async with httpx.AsyncClient(timeout=15.0) as client:
        try:
            response = await client.get(url, headers= {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"})
            response.raise_for_status()
            return response.text
        except httpx.HTTPStatusError as e:
            return f"HTTP error occurred: {e}"
        except Exception as e:
            return f"Error fetching URL: {e}"
    
    soup = BeautifulSoup(response.text, "html.parser")
    for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
        tag.decompose()

    text = soup.get_text(separator="\n", strip=True)
    return text[:4000] if len(text) > 4000 else text

if __name__ == "__main__":
    mcp.run(transport= "stdio")
        