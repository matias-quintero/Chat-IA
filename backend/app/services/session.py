import logging

from fastapi import HTTPException, status
from sqlalchemy.orm import Session as DBSession

from app.models.session import Session
from app.repositories import session as repo
from app.schemas.session import SessionCreate, SessionRead

logger = logging.getLogger("api.services.session")


def _get_or_404(db: DBSession, session_id: int) -> Session:
    session = repo.get_by_id(db, session_id)
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Session con id {session_id} no encontrada",
        )
    return session


def list_sessions(db: DBSession) -> list[SessionRead]:
    logger.debug("list_sessions")
    return [SessionRead.model_validate(s) for s in repo.get_all(db)]


def get_session(db: DBSession, session_id: int) -> SessionRead:
    logger.debug("get_session id=%d", session_id)
    return SessionRead.model_validate(_get_or_404(db, session_id))


def create_session(db: DBSession, data: SessionCreate) -> SessionRead:
    logger.info("create_session name=%s", data.name)
    return SessionRead.model_validate(repo.create(db, data))


def delete_session(db: DBSession, session_id: int) -> None:
    logger.info("delete_session id=%d", session_id)
    repo.delete(db, _get_or_404(db, session_id))
