import pytest
from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import sessionmaker

from app.core.database import Base
from app.models.session import Session  # noqa: F401 — registers table
from app.models.message import Message  # noqa: F401 — registers table
from app.schemas.session import SessionCreate
from app.schemas.message import MessageCreate
from app.repositories import session as session_repo
from app.repositories import message as message_repo

TEST_ENGINE = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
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


def test_sessions_table_exists():
    inspector = inspect(TEST_ENGINE)
    assert "sessions" in inspector.get_table_names()


def test_messages_table_exists():
    inspector = inspect(TEST_ENGINE)
    assert "messages" in inspector.get_table_names()


def test_sessions_columns():
    inspector = inspect(TEST_ENGINE)
    cols = {c["name"] for c in inspector.get_columns("sessions")}
    assert {"id", "name", "created_at", "updated_at"}.issubset(cols)


def test_messages_columns():
    inspector = inspect(TEST_ENGINE)
    cols = {c["name"] for c in inspector.get_columns("messages")}
    assert {"id", "session_id", "role", "content", "created_at"}.issubset(cols)


def test_create_and_get_session_by_id(db):
    created = session_repo.create(db, SessionCreate(name="Test Session"))
    assert created.id is not None
    assert created.name == "Test Session"
    assert created.created_at is not None
    fetched = session_repo.get_by_id(db, created.id)
    assert fetched is not None
    assert fetched.name == "Test Session"


def test_create_session_without_name(db):
    created = session_repo.create(db, SessionCreate())
    assert created.name is None


def test_create_message_linked_to_session(db):
    session = session_repo.create(db, SessionCreate(name="chat"))
    msg = message_repo.create(db, MessageCreate(session_id=session.id, role="user", content="Hello"))
    assert msg.id is not None
    assert msg.session_id == session.id
    assert msg.role == "user"


def test_get_by_id_nonexistent_returns_none(db):
    assert session_repo.get_by_id(db, 99999) is None


def test_delete_session_cascades_messages(db):
    session = session_repo.create(db, SessionCreate(name="to delete"))
    message_repo.create(db, MessageCreate(session_id=session.id, role="user", content="hi"))
    message_repo.create(db, MessageCreate(session_id=session.id, role="assistant", content="hello"))
    assert len(message_repo.get_by_session(db, session.id)) == 2
    session_repo.delete(db, session)
    assert len(message_repo.get_by_session(db, session.id)) == 0


def test_get_by_session_ordered_asc(db):
    session = session_repo.create(db, SessionCreate())
    m1 = message_repo.create(db, MessageCreate(session_id=session.id, role="user", content="first"))
    m2 = message_repo.create(db, MessageCreate(session_id=session.id, role="assistant", content="second"))
    messages = message_repo.get_by_session(db, session.id)
    assert messages[0].id == m1.id
    assert messages[1].id == m2.id
