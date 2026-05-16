from openai import OpenAI
from dotenv import load_dotenv
import os
import duckdb
import numpy as np

from rag.prompts import GENERATION_PROMPT



load_dotenv()


class Retriever:
    def __init__(self):
        self.client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        self.db = duckdb.connect("rag_data.duckdb")
    
    def cosine_similarity(self, vec1, vec2):
        similarity = np.dot(vec1, vec2) / (np.linalg.norm(vec1) * np.linalg.norm(vec2))
        return similarity
    
    def get_embedding(self, text: str):
        try:
            response = self.client.embeddings.create(
                input= text,
                model= "text-embedding-3-small"
            )
            return response.data[0].embedding
        except Exception as e:
            print(f"Error generating embeddings: {e}")
            return None
    
    def retrieve(self, query_embedding: list[float], k: int = 30):
        try:
            print("Retrieving documents...")

            rows = self.db.execute("""
            SELECT chunk_text, embedding
            FROM documents
            """, []).fetchall()
            print(f"Retrieved {len(rows)} documents")

            scored_results = []
            for row in rows:
                chunk_text = row[0]
                embedding = row[1]
                score = float(self.cosine_similarity(query_embedding, embedding))
                scored_results.append({
                    "chunk_text": chunk_text,
                    "score": score
                })
            scored_results = sorted(scored_results, key=lambda x: x["score"], reverse=True)
            return scored_results[:k]

        except Exception as e:
            print(f"Error retrieving: {e}")
            return []
    
    def generate_answer(self, query_text, retrieved_chunks):
        try:
            print("Generating answer...")
            if not retrieved_chunks:
                return "No relevant information found"
            
            context = "\n\n".join([
                chunk if isinstance(chunk, str) else chunk["chunk_text"]
                for chunk in retrieved_chunks
            ])
            
            response = self.client.chat.completions.create(
                model="gpt-4.1-mini",
                messages=[
                    {"role": "system", "content": GENERATION_PROMPT.format(context=context, query=query_text)}
                ]
            )
            return response.choices[0].message.content
        except Exception as e:
            print(f"Error generating answer: {e}")
            return "Failed to generate answer"
            
        