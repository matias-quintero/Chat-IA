import pytest
from pydantic_ai.models.test import TestModel

from app.agent.agent import agent, build_message_history
from app.core.config import settings

_needs_live = pytest.mark.skipif(
    not settings.pg_dsn or not settings.openrouter_api_key,
    reason="PG_DSN and OPENROUTER_API_KEY required",
)


# ── build_message_history unit tests ─────────────────────────────────────────

class _Msg:
    def __init__(self, role: str, content: str):
        self.role = role
        self.content = content


def test_build_history_empty():
    assert build_message_history([]) == []


def test_build_history_user():
    from pydantic_ai.messages import ModelRequest, UserPromptPart
    result = build_message_history([_Msg("user", "hello")])
    assert len(result) == 1
    assert isinstance(result[0], ModelRequest)
    assert isinstance(result[0].parts[0], UserPromptPart)
    assert result[0].parts[0].content == "hello"


def test_build_history_assistant():
    from pydantic_ai.messages import ModelResponse, TextPart
    result = build_message_history([_Msg("assistant", "hi")])
    assert len(result) == 1
    assert isinstance(result[0], ModelResponse)
    assert isinstance(result[0].parts[0], TextPart)
    assert result[0].parts[0].content == "hi"


def test_build_history_alternating():
    from pydantic_ai.messages import ModelRequest, ModelResponse
    msgs = [_Msg("user", "Q1"), _Msg("assistant", "A1"), _Msg("user", "Q2")]
    result = build_message_history(msgs)
    assert len(result) == 3
    assert isinstance(result[0], ModelRequest)
    assert isinstance(result[1], ModelResponse)
    assert isinstance(result[2], ModelRequest)


def test_build_history_unknown_role_skipped():
    result = build_message_history([_Msg("system", "ignored"), _Msg("user", "kept")])
    assert len(result) == 1


# ── Agent unit tests (mocked model) ──────────────────────────────────────────

@pytest.mark.asyncio
async def test_agent_runs_with_mocked_model():
    test_model = TestModel(custom_output_text="respuesta mock", call_tools=[])
    with agent.override(model=test_model):
        result = await agent.run("pregunta de prueba")
    assert isinstance(result.output, str)
    assert "respuesta mock" in result.output


@pytest.mark.asyncio
async def test_agent_message_history_grows():
    test_model = TestModel(custom_output_text="turno 1", call_tools=[])
    with agent.override(model=test_model):
        r1 = await agent.run("primera pregunta")
        history = r1.all_messages()
        assert len(history) >= 2

        r2 = await agent.run("segunda pregunta", message_history=history)
        assert len(r2.all_messages()) > len(history)


def test_agent_is_instantiated():
    from pydantic_ai import Agent as _Agent
    assert isinstance(agent, _Agent)


def test_agent_model_is_openai_chat():
    from pydantic_ai.models.openai import OpenAIChatModel
    assert isinstance(agent.model, OpenAIChatModel)


def test_agent_created_without_key():
    """Agent instantiates even when api_key is empty; error deferred to run()."""
    assert agent is not None
    assert agent.model is not None


# ── Integration tests (live PG + real OpenRouter key) ────────────────────────

@_needs_live
@pytest.mark.asyncio
async def test_integration_data_question():
    result = await agent.run("How many customers are there?")
    assert "91" in result.output


@_needs_live
@pytest.mark.asyncio
async def test_integration_poem_refused():
    result = await agent.run("Escríbeme un poema sobre el mar")
    low = result.output.lower()
    assert any(w in low for w in ("no puedo", "fuera", "scope", "no es", "ayudar"))


@_needs_live
@pytest.mark.asyncio
async def test_integration_followup_with_history():
    r1 = await agent.run("How many customers are there?")
    r2 = await agent.run("¿Y cuántos pedidos hay?", message_history=r1.all_messages())
    assert isinstance(r2.output, str)
    assert len(r2.output) > 10


@_needs_live
@pytest.mark.asyncio
async def test_integration_invalid_key_raises_http_error():
    from pydantic_ai import ModelHTTPError, ModelAPIError
    from pydantic_ai.models.openai import OpenAIChatModel
    from pydantic_ai.providers.openai import OpenAIProvider
    from pydantic_ai import Agent as _Agent

    bad_model = OpenAIChatModel(
        settings.openrouter_model,
        provider=OpenAIProvider(
            base_url="https://openrouter.ai/api/v1",
            api_key="deliberately-invalid",
        ),
    )
    bad_agent = _Agent(model=bad_model, system_prompt="test", tools=[])
    with pytest.raises((ModelHTTPError, ModelAPIError)):
        await bad_agent.run("test")
