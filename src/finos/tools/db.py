"""Common database infrastructure for FinOS tools."""

import os
import time
from typing import Any

import boto3
from botocore.exceptions import BotoCoreError, ClientError

class DbConfig:
    def __init__(self):
        self.workgroup_name = os.getenv("REDSHIFT_WORKGROUP_NAME", "default")
        self.database = os.getenv("REDSHIFT_DATABASE", "finos")
        self.secret_arn = os.getenv("REDSHIFT_SECRET_ARN", "")
        self._client = None

    @property
    def client(self):
        if self._client is None:
            self._client = boto3.client("redshift-data")
        return self._client

db_config = DbConfig()

def execute_sql(sql: str, parameters: list[dict[str, Any]] | None = None) -> list[dict[str, Any]]:
    """Execute a SQL query against Redshift and return the results."""
    try:
        kwargs = {
            "WorkgroupName": db_config.workgroup_name,
            "Database": db_config.database,
            "Sql": sql,
        }
        if db_config.secret_arn:
            kwargs["SecretArn"] = db_config.secret_arn
        if parameters:
            kwargs["Parameters"] = parameters

        response = db_config.client.execute_statement(**kwargs)
        statement_id = response["Id"]

        # Wait for completion
        while True:
            description = db_config.client.describe_statement(Id=statement_id)
            status = description["Status"]
            if status == "FINISHED":
                break
            if status in {"FAILED", "ABORTED"}:
                error_msg = description.get("Error", f"Redshift statement {status}")
                raise RuntimeError(error_msg)
            time.sleep(0.5)

        if not description.get("HasResultSet"):
            return []

        # Fetch results
        result = db_config.client.get_statement_result(Id=statement_id)
        records = result.get("Records", [])
        column_metadata = result.get("ColumnMetadata", [])
        columns = [col["name"] for col in column_metadata]

        output = []
        for row in records:
            row_dict = {}
            for col_name, value_dict in zip(columns, row, strict=False):
                # Extract value from {"stringValue": "..."} or {"longValue": 123} etc.
                val = next(iter(value_dict.values())) if value_dict else None
                row_dict[col_name] = val
            output.append(row_dict)
        return output

    except (BotoCoreError, ClientError) as exc:
        raise RuntimeError(f"Database query failed: {exc}") from exc
