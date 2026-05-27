from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient
from pydantic_ai.models.test import TestModel
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.agent.agent import agent
from app.core.database import Base, get_db
from app.main import app
from app.models.message import Message  # noqa: F401
from app.models.session import Session  # noqa: F401
from app.repositories import message as message_repo
from app.repositories import session as session_repo
from app.schemas.message import MessageCreate
from app.schemas.session import SessionCreate

TEST_ENGINE = create_engine(
    "sqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=TEST_ENGINE)


@pytest.fixture(autouse=True)
def setup_db():
    Base.metadata.create_all(bind=TEST_ENGINE)
    yield
    Base.metadata.drop_all(bind=TEST_ENGINE)


@pytest.fixture
def db():
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client(db):
    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()


# AC1: valid session + message → 200, user + assistant messages persisted, response returned
def test_chat_valid_session_returns_200(client, db):
    session = session_repo.create(db, SessionCreate(name="test"))
    db.expire_all()

    with agent.override(model=TestModel(custom_output_text="Hay 91 clientes.", call_tools=[])):
        response = client.post("/api/v1/chat/", json={
            "session_id": session.id,
            "message": "cuántos clientes hay?",
        })

    assert response.status_code == 200
    data = response.json()
    assert data["session_id"] == session.id
    assert data["response"] == "Hay 91 clientes."

    db.expire_all()
    messages = message_repo.get_by_session(db, session.id)
    assert len(messages) == 2
    assert messages[0].role == "user"
    assert messages[0].content == "cuántos clientes hay?"
    assert messages[1].role == "assistant"
    assert messages[1].content == "Hay 91 clientes."


# AC2: session with 3 prior messages → full history loaded; total = 3 + 2 after call
def test_chat_passes_full_history(client, db):
    session = session_repo.create(db, SessionCreate(name="history-test"))
    message_repo.create(db, MessageCreate(session_id=session.id, role="user", content="msg1"))
    message_repo.create(db, MessageCreate(session_id=session.id, role="assistant", content="resp1"))
    message_repo.create(db, MessageCreate(session_id=session.id, role="user", content="msg2"))
    db.expire_all()

    with agent.override(model=TestModel(custom_output_text="resp2", call_tools=[])):
        response = client.post("/api/v1/chat/", json={
            "session_id": session.id,
            "message": "msg3",
        })

    assert response.status_code == 200
    db.expire_all()
    messages = message_repo.get_by_session(db, session.id)
    assert len(messages) == 5


# AC3: invalid session_id → 404
def test_chat_invalid_session_returns_404(client):
    with agent.override(model=TestModel(custom_output_text="irrelevant", call_tools=[])):
        response = client.post("/api/v1/chat/", json={
            "session_id": 99999,
            "message": "test",
        })
    assert response.status_code == 404


# AC4: agent raises error → 500 with user-friendly message, no stack trace
def test_chat_agent_error_returns_500(client, db):
    session = session_repo.create(db, SessionCreate(name="error-test"))
    db.expire_all()

    with patch("app.services.agent.agent.run", new_callable=AsyncMock) as mock_run:
        mock_run.side_effect = RuntimeError("simulated failure")
        response = client.post("/api/v1/chat/", json={
            "session_id": session.id,
            "message": "test",
        })

    assert response.status_code == 500
    assert response.json()["detail"] == "El agente no pudo procesar la solicitud."


# AC5: response includes session_id, response, query_executed (null when no SQL block)
def test_chat_response_fields_no_sql(client, db):
    session = session_repo.create(db, SessionCreate(name="fields-test"))
    db.expire_all()

    with agent.override(model=TestModel(custom_output_text="No hay datos.", call_tools=[])):
        response = client.post("/api/v1/chat/", json={
            "session_id": session.id,
            "message": "test",
        })

    assert response.status_code == 200
    data = response.json()
    assert "session_id" in data
    assert "response" in data
    assert "query_executed" in data
    assert data["query_executed"] is None


# AC5: query_executed extracted from last ```sql ... ``` block
def test_chat_response_fields_with_sql(client, db):
    session = session_repo.create(db, SessionCreate(name="sql-test"))
    db.expire_all()

    sql_response = "Los resultados son:\n```sql\nSELECT * FROM customers LIMIT 10\n```\n"
    with agent.override(model=TestModel(custom_output_text=sql_response, call_tools=[])):
        response = client.post("/api/v1/chat/", json={
            "session_id": session.id,
            "message": "show customers",
        })

    assert response.status_code == 200
    data = response.json()
    assert data["query_executed"] == "SELECT * FROM customers LIMIT 10"
