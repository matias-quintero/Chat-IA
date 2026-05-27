from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.schemas.message import MessageRead


class SessionBase(BaseModel):
    name: str | None = None


class SessionCreate(SessionBase):
    pass


class SessionRead(SessionBase):
    id: int
    created_at: datetime
    updated_at: datetime
    messages: list[MessageRead] = []

    model_config = ConfigDict(from_attributes=True)
