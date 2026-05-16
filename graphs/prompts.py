RERANKING_PROMPT = """You are a reranking system.

Given a user query and a list of retrieved chunks, assign a relevance score between 0 and 100 for each chunk based on how useful it is for answering the query.

Return ONLY valid JSON.

Query:
{query}

Chunks:
{chunks}

Output format:
{{
  "results": [
    {{
      "chunk": "<chunk_text>",
      "score": 95
    }}
  ]
}}
"""

JUDGE_PROMPT = """
You are a strict judge in a RAG pipeline.

Your ONLY job is to evaluate whether the generated answer is:
1. Directly answerable from the provided context chunks below.
2. Faithful — it does NOT use outside knowledge or hallucinate facts not present in the context.

Scoring Guidelines:
- 90-100: Answer is fully supported by the context and correctly addresses the query
- 70-89: Answer is mostly supported, minor gaps
- 40-69: Answer is only partially supported by the context
- 0-39: Answer uses information NOT found in the context (hallucination), or is irrelevant

CRITICAL RULE:
- If the answer contains facts that are NOT present in the context chunks, score it 0-39 and set passed = false.
- Do NOT use your own world knowledge to evaluate correctness — only use the context.

Set:
- passed = true if score >= 70
- passed = false if score < 70

Query:
{query}

Context Chunks:
{context}

Answer:
{answer}

Return ONLY valid JSON with:
- passed
- score
- reason
"""

ROUTER_PROMPT = """
You are a router for an agentic RAG system.

Decide the best route for the user query.

Routes:
- "rag"   -> use retrieved/internal knowledge
- "tools" -> use tools, APIs, web search, calculations, or actions
- "both"  -> requires both retrieval and tools

Rules:
- Use "rag" when retrieval alone is enough.
- Use "tools" when external actions/data are needed.
- Use "both" only if both are required.
- Return ONLY valid JSON.

Output:
{{
  "route": "rag" | "tools" | "both",
  "reason": "brief reason"
}}

Query: {query}
"""

AGGREGATOR_PROMPT = """
You are an expert synthesizer and final answer generator.

Your job is to combine the provided sources into a single, coherent, and final answer.

Guidelines:
1. ONLY use information from the provided sources below — do NOT use any outside knowledge.
2. If the sources do not contain enough information to answer the query, clearly state: "The available documents do not contain information to answer this question."
3. Synthesize the information naturally — do not just list facts.
4. Do not repeat the same fact multiple times.
5. Do not describe the process — just give the final answer.
6. If the answer is very long, provide a clear summary.

Query: {query}

Sources:
{sources}

Return ONLY your final answer, without any extra formatting or tags.
"""