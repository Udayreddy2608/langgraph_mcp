from datetime import datetime
from langchain_core.utils import json
import os
import duckdb
import numpy as np
from openai import OpenAI
from pypdf import PdfReader
from dotenv import load_dotenv
import uuid
import json

load_dotenv()


class Ingestor:
    def __init__(self):
        self.client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        self.db = duckdb.connect("rag_data.duckdb")
        self.db.execute(
            """
            CREATE TABLE IF NOT EXISTS documents (
                id TEXT,
                source TEXT,
                chunk_text TEXT,
                embedding FLOAT[],
                metadata JSON
            )
            """
        )
        print(
            self.db.execute("DESCRIBE documents").fetchall()
        )
    
    def load_pdf(self,file_path: str):
        try:
            reader = PdfReader(file_path)
            texts = []

            for page in reader.pages:
                extracted = page.extract_text()
                if extracted:
                    texts.append(extracted)

            return "\n".join(texts)
            
        except Exception as e:
            print(f"Error loading PDF: {e}")
            return None
    
    def chunk_text(self, text, chunk_size = 500, overlap = 50):
        chunks = []
        
        start = 0
        while start < len(text):
            end = start + chunk_size
            chunks.append(text[start:end])
            start += chunk_size - overlap
            
        return chunks
    
    def get_embeddings(self, chunks: list[str], batch_size: int = 32):
        try:
            embeddings = []

            for i in range(0, len(chunks), batch_size):
                print(f"Processing batch {i//batch_size + 1} out of {len(chunks)//batch_size + 1}")
                batch = chunks[i:i+batch_size]
                
                response = self.client.embeddings.create(
                    input = batch,
                    model = "text-embedding-3-small"
                )
                
                embeddings.extend([item.embedding for item in response.data])
                
            return embeddings
            
        except Exception as e:
            print(f"Error getting embeddings: {e}")
            return None
    
    def ingest_pdf(self, file_path):
        print(f"Ingesting {file_path}")

        text = self.load_pdf(file_path)

        if not text:
            print("No text extracted")
            return

        chunks = self.chunk_text(text)

        embeddings = self.get_embeddings(chunks)

        if not embeddings:
            print("Failed to generate embeddings")
            return

        doc_id = str(uuid.uuid4())

        metadata = {
            "chunk_count":len(chunks),
            "doc_id":doc_id,
            "source": file_path,
            "created_at": str(datetime.now())
        }

        rows = []

        for i, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
            metadata["chunk_number"] = i
            rows.append((
                f"{doc_id}_{i}",
                file_path,
                chunk,
                embedding,
                json.dumps(metadata)
            ))

        self.db.executemany(
            """
            INSERT INTO documents
            (id, source, chunk_text, embedding, metadata)
            VALUES (?, ?, ?, ?, ?)
            """,
            rows
        )

        self.db.commit()

        print(f"Inserted {len(rows)} chunks")


if __name__ == "__main__":
    ingestor = Ingestor()
    ingestor.ingest_pdf(file_path= "files/Hyderabad.pdf")
    
    





