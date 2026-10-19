"""Common database infrastructure for FinOS tools."""

import logging
from typing import Any

from sqlmodel import Session, text

from finos.db.engine import engine

logger = logging.getLogger(__name__)


def execute_sql(sql: str, parameters: Any = None) -> list[dict[str, Any]]:
    """Execute a SQL query using SQLModel engine and return the results."""
    # Strip the finos. schema prefix for SQLite compatibility
    sql = sql.replace("finos.", "")

    # Parse AWS RDS Data API param format if used
    flat_params = {}
    if isinstance(parameters, list):
        for p in parameters:
            if "name" in p and "value" in p:
                val = list(p["value"].values())[0]
                flat_params[p["name"]] = val
    elif isinstance(parameters, dict):
        flat_params = parameters

    try:
        with Session(engine) as session:
            result = session.exec(text(sql), params=flat_params)

            # If the query does not return a result set (e.g. INSERT/UPDATE)
            if not result.returns_rows:
                session.commit()
                return []

            records = result.mappings().all()
            return [dict(row) for row in records]
    except Exception as exc:
        # If the database goes to sleep (e.g. Neon free tier) or table doesn't exist,
        # gracefully return empty so the AI agents report no data instead of throwing 500.
        logger.warning(f"Database query failed, returning empty list. Error: {exc} | Query: {sql}")
        return []
