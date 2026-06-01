from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from app.core.config import settings

def _async_dsn(dsn: str) -> str:
    for scheme in ("postgresql://", "postgres://"):
        if dsn.startswith(scheme):
            return "postgresql+psycopg" + dsn[len(scheme) - 3 :]
    return dsn


pg_engine: AsyncEngine = create_async_engine(
    _async_dsn(settings.pg_dsn) if settings.pg_dsn else "postgresql+psycopg://",
    pool_pre_ping=False,
    echo=False,
)


@event.listens_for(pg_engine.sync_engine, "connect")
def _set_read_only(dbapi_conn, connection_record):
    cur = dbapi_conn.cursor()
    cur.execute("SET SESSION CHARACTERISTICS AS TRANSACTION READ ONLY")
    cur.close()
