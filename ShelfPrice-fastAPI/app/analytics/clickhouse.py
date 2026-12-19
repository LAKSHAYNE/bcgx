"""ClickHouse connections.

reader(): used for every prompt-generated query. The ClickHouse user itself is
read-only with execution/row limits (clickhouse/users.d/shelfprice.xml), so the
SQL guard in sql_guard.py is a second line of defence, not the only one.
writer(): used only by the loader script.
"""
import clickhouse_connect

from app.config import settings


def _client(user: str, password: str, database: str = None):
    return clickhouse_connect.get_client(
        host=settings.CLICKHOUSE_HOST,
        port=settings.CLICKHOUSE_PORT,
        username=user,
        password=password,
        database=database or settings.CLICKHOUSE_DB,
    )


def reader():
    return _client(settings.CLICKHOUSE_READER_USER, settings.CLICKHOUSE_READER_PASSWORD)


def writer(database: str = "default"):
    return _client(settings.CLICKHOUSE_WRITER_USER, settings.CLICKHOUSE_WRITER_PASSWORD, database)
