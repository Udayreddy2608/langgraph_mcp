from pydantic import BaseModel

class ChunkScore(BaseModel):
    chunk: str
    score: int

class RerankResponse(BaseModel):
    results: list[ChunkScore]

class JudgeResponse(BaseModel):
    passed: bool
    reason: str
    score: int
