import logging
from collections.abc import Sequence

from pydantic_ai import Agent
from pydantic_ai.messages import ModelMessage, ModelRequest, ModelResponse, TextPart, UserPromptPart
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openai import OpenAIProvider

from app.agent.tools import NORTHWIND_TOOLS
from app.core.config import settings

logger = logging.getLogger(__name__)

_SYSTEM_PROMPT = (
    "Eres un asistente de análisis de datos. Solo respondes preguntas sobre los datos\n"
    "disponibles en la base de datos. No ejecutas escrituras, modificaciones ni DDL.\n"
    "Si el usuario pide algo fuera de este scope, responde cortésmente que no puedes ayudar con eso.\n"
    "Cuando respondas, indica qué query ejecutaste para obtener los datos."
)

_provider = OpenAIProvider(
    base_url="https://openrouter.ai/api/v1",
    api_key=settings.openrouter_api_key or "no-key",
)

_model = OpenAIChatModel(settings.openrouter_model, provider=_provider)

agent: Agent[None, str] = Agent(
    model=_model,
    system_prompt=_SYSTEM_PROMPT,
    tools=NORTHWIND_TOOLS,
)


def build_message_history(messages: Sequence) -> list[ModelMessage]:
    """Convert DB Message ORM rows to pydantic-ai ModelMessage list."""
    history: list[ModelMessage] = []
    for msg in messages:
        if msg.role == "user":
            history.append(ModelRequest(parts=[UserPromptPart(content=msg.content)]))
        elif msg.role == "assistant":
            history.append(ModelResponse(parts=[TextPart(content=msg.content)]))
        else:
            logger.warning("build_message_history: skipping unknown role %r", msg.role)
    return history
