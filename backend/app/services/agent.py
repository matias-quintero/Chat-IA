import logging
import re
import traceback
from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy.orm import Session as DBSession

from app.agent.agent import agent, build_message_history
from app.repositories import message as message_repo
from app.schemas.chat import ChatRequest, ChatResponse
from app.schemas.message import MessageCreate
from app.services.session import _get_or_404

logger = logging.getLogger("api.services.agent")

_SQL_BLOCK_RE = re.compile(r"```sql\s*(.*?)\s*```", re.DOTALL)


def _extract_last_sql(text: str) -> str | None:
    matches = _SQL_BLOCK_RE.findall(text)
    return matches[-1] if matches else None


async def chat(db: DBSession, data: ChatRequest) -> ChatResponse:
    try:
        session_obj = _get_or_404(db, data.session_id)

        prior = message_repo.get_by_session(db, data.session_id)
        history = build_message_history(prior)

        message_repo.create(
            db,
            MessageCreate(session_id=data.session_id, role="user", content=data.message),
        )

        result = await agent.run(user_prompt=data.message, message_history=history)

        message_repo.create(
            db,
            MessageCreate(session_id=data.session_id, role="assistant", content=result.output),
        )

        session_obj.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
        db.commit()

        return ChatResponse(
            session_id=data.session_id,
            response=result.output,
            query_executed=_extract_last_sql(result.output),
        )

    except HTTPException:
        raise

    except Exception:
        logger.error(
            "chat service error for session_id=%d:\n%s",
            data.session_id,
            traceback.format_exc(),
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="El agente no pudo procesar la solicitud.",
        )
