from sqlalchemy.orm import Session as DBSession

from app.models.session import Session
from app.schemas.session import SessionCreate


def get_all(db: DBSession) -> list[Session]:
    return db.query(Session).order_by(Session.updated_at.desc()).all()


def get_by_id(db: DBSession, session_id: int) -> Session | None:
    return db.get(Session, session_id)


def create(db: DBSession, data: SessionCreate) -> Session:
    session = Session(**data.model_dump())
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


def delete(db: DBSession, session: Session) -> None:
    db.delete(session)
    db.commit()
