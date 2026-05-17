
from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import asyncio
from langgraph.types import Command

from graphs.main_graph import ResearchGraph

research_graph: ResearchGraph | None = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    global research_graph
    research_graph = await asyncio.get_event_loop().run_in_executor(
        None, ResearchGraph
    )
    yield

app = FastAPI(lifespan= lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.post("/research")
async def research(query: str, thread_id: str):

    config = {"configurable": {"thread_id": thread_id}}

    async def event_stream():

        async for event in research_graph.app.astream_events(
            {"query": query},
            config=config,
            version="v2"
        ):

            print("EVENT:", event)

            kind = event["event"]
            if kind == "on_chain_stream":
                chunk = event["data"].get("chunk", {})
                if "__interrupt__" in chunk:

                    interrupt_obj = chunk["__interrupt__"][0]

                    payload = interrupt_obj.value

                    yield (
                        f"data: [INTERRUPT] "
                        f"{payload['message']} "
                        f"| query={payload['query']}\n\n"
                    )

                else:
                    yield f"data: {chunk}\n\n"

            elif (
                kind == "on_chain_end"
                and event.get("name") == "LangGraph"
            ):

                output = event["data"].get("output", {})

                if output:
                    yield f"data: [FINAL] {output}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream"
    )

@app.post("/approve/{thread_id}")
async def approve(thread_id: str, decision: str):
    config = {"configurable": {"thread_id": thread_id}}

    async def event_stream():
        async for event in research_graph.app.astream_events(
            Command(resume=decision),
            config,
            version="v2"
        ):
            kind = event["event"]

            if kind == "on_chat_model_stream":
                chunk = event["data"]["chunk"].content
                if chunk:
                    yield f"data: {chunk}\n\n"

            elif kind == "on_tool_end":
                yield f"data: [TOOL: {event['name']}]\n\n"

            elif kind == "on_chain_end" and event.get("name") == "aggregator":
                output = event["data"].get("output", {})
                if output.get("final_answer"):
                    yield f"data: [FINAL] {output['final_answer']}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")

if __name__ == "__main__":
    import uvicorn
import utils.transport
import utils.session
    uvicorn.run(app, host="localhost", port=8000)
