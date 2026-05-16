# LangGraph Multi-Agent Practice

> **Note:** This is a practice project.

A practical implementation of multi-agent workflows using LangGraph, featuring:
- **RAG Subgraph**: Vector-based information retrieval.
- **MCP Subgraph**: Tool-use via the Model Context Protocol (FastMCP) with `create_react_agent`.
- **Router**: Directs user queries to the appropriate subgraph (or both) using a structured LLM output.
- **Human-in-the-Loop (HITL)**: Persists state and pauses execution for manual approval before external tool execution.
- **Aggregator**: Synthesizes results from the invoked subgraphs into a unified final answer.

## Quick Start

### Prerequisites
- Python 3.9+
- `uv` package manager (recommended)
- `OPENAI_API_KEY` for the LLM
- `TAVILY_API_KEY` for MCP web search functionality

### Installation
```bash
uv sync
```
*(Or use `pip install -r requirements.txt` if available)*

### Running the Application
Execute the main graph:
```bash
uv run -m graphs.main_graph
```

### MCP Server Integration
The MCP server is defined in `mcp_server/server.py` and exposes external tools like web search. It is automatically spawned by the MCP Subgraph as a subprocess communicating over `stdio` transport during initialization.

### System Workflow
The graph follows this execution sequence:
1. **Router**: Analyzes the query and routes it to RAG, MCP tools, or both.
2. **RAG Subgraph**: Retrieves relevant documents from a local vector store.
3. **HITL Node**: If the router selects tools, the graph pauses, presenting the pending tool calls for human approval.
4. **MCP Subgraph**: Upon approval, executes tools asynchronously via `create_react_agent` and captures the result.
5. **Aggregator**: Combines context from the RAG store and the MCP tool outputs into a coherent final response.
