import logging

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.session import SessionCreate, SessionRead
from app.services import session as svc

logger = logging.getLogger("api.router.sessions")

router = APIRouter(prefix="/sessions", tags=["sessions"])


@router.get("/", response_model=list[SessionRead])
def list_sessions(db: Session = Depends(get_db)):
    logger.info("GET /sessions")
    return svc.list_sessions(db)


@router.get("/{session_id}", response_model=SessionRead)
def get_session(session_id: int, db: Session = Depends(get_db)):
    logger.info("GET /sessions/%d", session_id)
    return svc.get_session(db, session_id)


@router.post("/", response_model=SessionRead, status_code=status.HTTP_201_CREATED)
def create_session(data: SessionCreate, db: Session = Depends(get_db)):
    logger.info("POST /sessions name=%s", data.name)
    return svc.create_session(db, data)


@router.delete("/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_session(session_id: int, db: Session = Depends(get_db)):
    logger.info("DELETE /sessions/%d", session_id)
    svc.delete_session(db, session_id)
