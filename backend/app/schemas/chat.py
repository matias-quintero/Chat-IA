from pydantic import BaseModel


class ChatRequest(BaseModel):
    session_id: int
    message: str


class ChatResponse(BaseModel):
    session_id: int
    response: str
    query_executed: str | None
