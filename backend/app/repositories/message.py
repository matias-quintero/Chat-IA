from sqlalchemy.orm import Session as DBSession

from app.models.message import Message
from app.schemas.message import MessageCreate


def get_by_session(db: DBSession, session_id: int) -> list[Message]:
    return (
        db.query(Message)
        .filter(Message.session_id == session_id)
        .order_by(Message.created_at.asc())
        .all()
    )


def create(db: DBSession, data: MessageCreate) -> Message:
    message = Message(**data.model_dump())
    db.add(message)
    db.commit()
    db.refresh(message)
    return message
