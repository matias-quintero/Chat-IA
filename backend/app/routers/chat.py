import logging

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.chat import ChatRequest, ChatResponse
from app.services import agent as svc

logger = logging.getLogger("api.routers.chat")

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("/", response_model=ChatResponse)
async def chat_endpoint(data: ChatRequest, db: Session = Depends(get_db)):
    logger.info("POST /chat session_id=%d", data.session_id)
    return await svc.chat(db, data)
