from pydantic import BaseModel
from typing import Literal


class RouterResponse(BaseModel):
    route: Literal["rag", "tools", "both"]
    reason: str
