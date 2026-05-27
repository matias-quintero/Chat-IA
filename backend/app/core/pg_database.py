from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from app.core.config import settings

pg_engine: AsyncEngine = create_async_engine(
    settings.pg_dsn or "postgresql+psycopg://",
    pool_pre_ping=False,
    echo=False,
)


@event.listens_for(pg_engine.sync_engine, "connect")
def _set_read_only(dbapi_conn, connection_record):
    with dbapi_conn.cursor() as cur:
        cur.execute("SET SESSION CHARACTERISTICS AS TRANSACTION READ ONLY")
