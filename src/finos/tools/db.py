"""Common database infrastructure for FinOS tools."""

import os
from typing import Any

import psycopg2
from psycopg2.extras import RealDictCursor


class DbConfig:
    def __init__(self):
        self.host = os.getenv("RDS_HOST", "localhost")
        self.database = os.getenv("RDS_DB", "finos")
        self.user = os.getenv("RDS_USER", "postgres")
        self.password = os.getenv("RDS_PASSWORD", "postgres")
        self.port = os.getenv("RDS_PORT", "5432")

    def get_connection(self):
        return psycopg2.connect(
            host=self.host,
            database=self.database,
            user=self.user,
            password=self.password,
            port=self.port
        )

db_config = DbConfig()

def execute_sql(sql: str, parameters: tuple | dict[str, Any] | None = None) -> list[dict[str, Any]]:
    """Execute a SQL query against Postgres and return the results."""
    try:
        with db_config.get_connection() as conn:
            # Use RealDictCursor to return rows as dictionaries automatically
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(sql, parameters)
                
                # If the query does not return a result set (e.g. INSERT/UPDATE)
                if cur.description is None:
                    conn.commit()
                    return []
                    
                records = cur.fetchall()
                # Convert RealDictRow objects to standard python dictionaries
                return [dict(row) for row in records]
                
    except Exception as exc:
        raise RuntimeError(f"Database query failed: {exc}") from exc

