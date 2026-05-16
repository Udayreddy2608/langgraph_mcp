from dis import dis
from typing import Annotated, TypedDict, Literal
from langgraph.graph.message import add_messages


class ResearchState(TypedDict):
    messages: Annotated[list, add_messages]
    query: str
    router: Literal["rag", "tools", "both"] | None
    reason: str
    retrieved_docs: list[dict] | None
    tool_calls_pending: list[dict] | None
    hitl_approved: bool | None
    tool_results: list[dict] | None
    final_answer: str
    thread_id: str


