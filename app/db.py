"""One shared connection pool, so requests reuse database connections."""

from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from app.config import settings

pool = ConnectionPool(
    settings.database_url,
    min_size=1,
    max_size=5,
    open=False,  # opened when the API or the loader starts
    timeout=5,  # seconds a request waits for a connection
    kwargs={"row_factory": dict_row},
)
