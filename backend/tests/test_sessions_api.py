import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.main import app
from app.models.session import Session  # noqa: F401
from app.models.message import Message  # noqa: F401
from app.schemas.message import MessageCreate
from app.repositories import message as message_repo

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


# AC1: GET vacío → [] con HTTP 200
def test_list_sessions_empty(client):
    response = client.get("/api/v1/sessions/")
    assert response.status_code == 200
    assert response.json() == []


# AC2: POST con name → 201 + campos requeridos
def test_create_session_with_name(client):
    response = client.post("/api/v1/sessions/", json={"name": "Análisis Q1"})
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Análisis Q1"
    assert "id" in data
    assert "created_at" in data
    assert "updated_at" in data


# AC2 edge: name es opcional
def test_create_session_without_name(client):
    response = client.post("/api/v1/sessions/", json={})
    assert response.status_code == 201
    assert response.json()["name"] is None


# AC3: GET /{id} incluye messages ordenados por created_at ASC
def test_get_session_with_messages(client, db):
    create_resp = client.post("/api/v1/sessions/", json={"name": "chat"})
    session_id = create_resp.json()["id"]
    message_repo.create(db, MessageCreate(session_id=session_id, role="user", content="msg1"))
    message_repo.create(db, MessageCreate(session_id=session_id, role="assistant", content="msg2"))
    message_repo.create(db, MessageCreate(session_id=session_id, role="user", content="msg3"))
    db.expire_all()

    response = client.get(f"/api/v1/sessions/{session_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == session_id
    assert len(data["messages"]) == 3
    ids = [m["id"] for m in data["messages"]]
    assert ids == sorted(ids)


# AC4: GET /{id} inexistente → 404
def test_get_session_not_found(client):
    response = client.get("/api/v1/sessions/999")
    assert response.status_code == 404


# AC5: DELETE → 204, session y messages eliminados
def test_delete_session(client, db):
    create_resp = client.post("/api/v1/sessions/", json={"name": "to delete"})
    session_id = create_resp.json()["id"]
    message_repo.create(db, MessageCreate(session_id=session_id, role="user", content="bye"))
    db.expire_all()

    delete_resp = client.delete(f"/api/v1/sessions/{session_id}")
    assert delete_resp.status_code == 204

    assert client.get(f"/api/v1/sessions/{session_id}").status_code == 404
    assert message_repo.get_by_session(db, session_id) == []


# AC5 edge: DELETE inexistente → 404
def test_delete_session_not_found(client):
    response = client.delete("/api/v1/sessions/999")
    assert response.status_code == 404


# AC6: GET list con múltiples sessions → retorna todas
def test_list_sessions_multiple(client):
    client.post("/api/v1/sessions/", json={"name": "first"})
    client.post("/api/v1/sessions/", json={"name": "second"})
    client.post("/api/v1/sessions/", json={"name": "third"})

    response = client.get("/api/v1/sessions/")
    assert response.status_code == 200
    assert len(response.json()) == 3
