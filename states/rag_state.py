from langgraph.graph import StateGraph
from typing import Annotated, TypedDict


class RagState(TypedDict):
    query: str
    retrieved_docs: list[dict]
    graded_docs: list[dict]
    final_answer: str
    retry_count: int
    passed: bool
    judge_score: int
    judge_reason: str




