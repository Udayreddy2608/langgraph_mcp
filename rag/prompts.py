

GENERATION_PROMPT = """
You are a helpful assistant. Use the following context to answer the given query.

Instrucions:
    - Do not use any external knowledge.
    - If the answer is not in the context, say the question cannot be answered from the context.
    - Answer in a concise and clear manner.
    
Context:
{context}

Query:
{query}

"""