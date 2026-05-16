## This is a RAG sub-graph for the main graph
from langgraph.graph import StateGraph, START, END
from openai import OpenAI
import os
from dotenv import load_dotenv

from states.rag_state import RagState
from rag.retriever import Retriever
from graphs.rerank_models import RerankResponse, JudgeResponse
from graphs.prompts import RERANKING_PROMPT, JUDGE_PROMPT


load_dotenv()

class RAGGraph:
    def __init__(self):
        self.retriever = Retriever()
        self.graph = StateGraph(RagState)
        self.client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        self._build_graph()

    def _build_graph(self):
        self.graph.add_node("retrieval_node", self._retrieval_node)
        self.graph.add_node("judge_node", self._judge_node)
        self.graph.add_node("re_rank_node", self._re_rank_node)
        self.graph.add_node("gen_ans_node", self._gen_ans_node)

        self.graph.add_edge(START, "retrieval_node")
        self.graph.add_edge("retrieval_node", "re_rank_node")
        self.graph.add_edge("re_rank_node","gen_ans_node")
        self.graph.add_edge("gen_ans_node", "judge_node")

        self.graph.add_conditional_edges("judge_node", self._judge_condition)

        self.app = self.graph.compile()

    def _retrieval_node(self,state:RagState):
        print("==== RETRIEVAL NODE ======")
        query = state["query"]
        embedding = self.retriever.get_embedding(query)
        documents = self.retriever.retrieve(embedding)
        print("retrieved docs: ", len(documents))
        return {
            "retrieved_docs": documents,
            "retry_count": state.get("retry_count", 0) + 1
        }

    def _judge_condition(self, state: RagState):
        if state.get("passed", False):
            return END

        if state.get("retry_count", 0) >= 2:
            return END

        return "retrieval_node"

    def _judge_node(self,state:RagState):
        try:
            query = state["query"]
            answer = state["final_answer"]
            retrieved_docs = state.get("retrieved_docs", [])
            context = "\n\n".join([
                doc if isinstance(doc, str) else doc.get("chunk_text", "")
                for doc in retrieved_docs
            ])
            response = self.client.responses.parse(
                model = "gpt-4.1-mini",
                input= [{
                    "role": "system", "content": JUDGE_PROMPT.format(query=query, answer=answer, context=context)
                }],
                text_format = JudgeResponse
            )
            parsed = response.output_parsed
            return {
                "passed": parsed.passed,
                "judge_score": parsed.score,
                "judge_reason": parsed.reason
            }

        except Exception as e:
            print(e)
            return {"passed": False}

    def _re_rank_node(self,state:RagState):
        try:
            print("====== RERANK NODE ======")
            query = state["query"]        
            retrieved_docs = state["retrieved_docs"]
            response = self.client.responses.parse(
                model = "gpt-4.1-mini",
                input= [{
                    "role": "system", "content": RERANKING_PROMPT.format(query=query, chunks=retrieved_docs)
                }],
            text_format = RerankResponse
            )
            reranked = sorted(
                response.output_parsed.results,
                key=lambda x: x.score,
                reverse=True
            )[:5]

            return {"retrieved_docs": [doc.chunk for doc in reranked]}
        except Exception as e:
            print(e)
            return {"retrieved_docs": []}

    def _gen_ans_node(self,state:RagState):
        try:
            print("====== GENERATE ANSWER NODE ======")
            query = state["query"]
            retrieved_chunks = state["retrieved_docs"]
            response = self.retriever.generate_answer(query,retrieved_chunks)
            return {"final_answer": response}
        except:
            return {"final_answer": "Failed to generate answer"}
    
    def run(self,query:str):
        result = self.app.invoke({"query": query})
        return result["final_answer"]


if __name__ == "__main__":
    rag_graph = RAGGraph()
    questions = [
    "Who founded Hyderabad and in which year was it established?"
    ]
    for q in questions:
        print(rag_graph.run(q))
        print("\n")