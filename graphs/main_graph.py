import os
import asyncio

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import interrupt, Command
from langchain_core.messages import HumanMessage

from openai import OpenAI
from dotenv import load_dotenv


from states.graph_state import ResearchState
from graphs.sub_graph import RAGGraph
from graphs.mcp_subgraph import build_mcp_subgraph
from states.models import RouterResponse
from graphs.prompts import ROUTER_PROMPT, AGGREGATOR_PROMPT




load_dotenv()

class ResearchGraph:
    def __init__(self):
        self.graph = StateGraph(ResearchState)
        self.client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        self.rag_subgraph = RAGGraph()
        self.checkpointer = MemorySaver()

        self.mcp_agent = asyncio.get_event_loop().run_until_complete(build_mcp_subgraph())

        self._build_graph()
    
    def _router_node(self, state: ResearchState):
        try:
            query = state['query']
            print("====== ROUTER NODE ======")
            response = self.client.responses.parse(
                model = "gpt-4.1-mini",
                input= [
                    {"role": "system", "content": ROUTER_PROMPT.format(query=query)}
                ],
                text_format = RouterResponse
            )
            print("router response: ", response.output_parsed.route)
            return {"router": response.output_parsed.route, "reason": response.output_parsed.reason}
        except Exception as e:
            print(e)
            return {"router": "rag", "reason": "fallback to rag"} 
    
    def _hitl_node(self,state:ResearchState):
        print("====== HITL NODE ======")
        decision = interrupt({
            "message": "Agent wants to call external tools",
            "pending_calls": state.get("tool_calls_pending", []),
            "query": state.get("query", "")
        })

        return {"hitl_approved": decision == "approve"}
    
    def _aggregator_node(self, state: ResearchState):
        parts = []

        if state.get("retrieved_docs"):
            parts.append(f"RAG: {state.get('final_answer', '')}")
        if state.get("tool_results"):
            parts.append(f"TOOLS: {state['tool_results']}")

        user_content = "\n".join(parts) if parts else "No sources available."
        
        synthesis = self.client.responses.create(
            model = "gpt-4.1-mini",
            input= [
                {"role": "system", "content": AGGREGATOR_PROMPT.format(query=state["query"], sources=parts)},
                {"role": "user", "content": user_content}
            ]
        )
        return {"final_answer": synthesis.output_text}

    def _router_decision(self, state: ResearchState):
        router = state["router"]
        if router == "rag":
            return "rag_subgraph"

        elif router == "tools":
            return "hitl_approval"

        else:
            return "rag_subgraph"
    
    async def _mcp_node_async(self, state: ResearchState):
        """
        Async helper: invokes the create_react_agent (which uses async-only MCP tools).
        """
        agent_input = {"messages": [HumanMessage(content=state["query"])]}
        agent_output = await self.mcp_agent.ainvoke(agent_input)
        return agent_output

    def _mcp_node(self, state: ResearchState):
        """
        Runs only when hitl_approved == True.
        Invokes the create_react_agent subgraph with the query,
        then extracts the final AI message and stores it in tool_results.

        MCP tools are async-only (StructuredTool with _arun), so we bridge
        the sync LangGraph node to async via asyncio.run().
        """
        print("====== MCP NODE ======")

        if not state.get("hitl_approved"):
            print("[MCP] Skipped — not approved.")
            return {"tool_results": "Tool execution was not approved by the user."}

        agent_output = asyncio.run(self._mcp_node_async(state))

        final_message = agent_output["messages"][-1].content
        print(f"[MCP] Agent result: {final_message[:200]}...")

        return {
            "tool_results": final_message,
            "messages": agent_output["messages"],
        }

    def _build_graph(self):
        rag_node = self.rag_subgraph.app

        self.graph.add_node("router", self._router_node)
        self.graph.add_node("rag_subgraph", rag_node)
        self.graph.add_node("hitl_approval", self._hitl_node)
        self.graph.add_node("mcp_agent", self._mcp_node)
        self.graph.add_node("aggregator", self._aggregator_node)

        self.graph.add_edge(START, "router")
        self.graph.add_conditional_edges("router", self._router_decision)
        self.graph.add_edge("rag_subgraph", "aggregator")
        self.graph.add_edge("hitl_approval", "mcp_agent")
        self.graph.add_edge("mcp_agent", "aggregator")
        self.graph.add_edge("aggregator", END)

        self.app = self.graph.compile(checkpointer=self.checkpointer)
    
    def run(self, query: str, thread_id: str = "default"):
        config = {"configurable": {"thread_id": thread_id}}
        result = self.app.invoke({"query": query}, config=config)

        if "__interrupt__" in result:
            interrupt_payload = result["__interrupt__"][0].value
            print("\n[HITL] Graph paused for human approval.")
            print(f"  Message : {interrupt_payload.get('message')}")
            print(f"  Query   : {interrupt_payload.get('query')}")
            decision = input("  Approve tool call? (approve/reject): ").strip().lower()

            result = self.app.invoke(
                Command(resume=decision),
                config=config
            )

        return result.get("final_answer", "No answer produced.")

if __name__ == "__main__":
    research_graph = ResearchGraph()
    print(research_graph.run("gold price today in hyderabad"))
