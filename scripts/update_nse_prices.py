#!/usr/bin/env python3
"""Fetch live NSE prices and update Redshift holdings via the Redshift Data API."""

from __future__ import annotations

import argparse
import json
import logging
import os
import sys
import time
from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

import boto3
from botocore.exceptions import BotoCoreError, ClientError

from finos.data.nse_client import HoldingPriceUpdate, NseClient

logger = logging.getLogger("finos.update_nse_prices")


@dataclass(frozen=True)
class RedshiftConfig:
    workgroup_name: str
    database: str
    secret_arn: str


def parse_args(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--user-id", required=True, help="FinOS user_id whose NSE holdings should be refreshed."
    )
    parser.add_argument(
        "--symbols",
        nargs="*",
        help="Optional NSE symbols. If omitted, symbols are read from the user's holdings table.",
    )
    parser.add_argument("--database", default=os.getenv("REDSHIFT_DATABASE", "finos"))
    parser.add_argument("--workgroup-name", default=os.getenv("REDSHIFT_WORKGROUP_NAME"))
    parser.add_argument("--secret-arn", default=os.getenv("REDSHIFT_SECRET_ARN"))
    parser.add_argument(
        "--dry-run", action="store_true", help="Fetch and print updates without writing Redshift."
    )
    return parser.parse_args(argv)


def main(argv: Sequence[str]) -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")
    args = parse_args(argv)

    redshift = None
    config = None
    if args.symbols:
        symbols = [symbol.upper() for symbol in args.symbols]
    else:
        config = build_redshift_config(args)
        redshift = boto3.client("redshift-data")
        symbols = fetch_holding_symbols(redshift, config, args.user_id)

    if not symbols:
        logger.info("no_nse_holdings_found", extra={"user_id": args.user_id})
        return 0

    with NseClient() as nse_client:
        quote_response = nse_client.get_quotes(symbols)

    updates = [
        HoldingPriceUpdate(
            user_id=args.user_id,
            ticker=quote.symbol,
            exchange=quote.exchange,
            current_price=quote.last_price,
            fetched_at=quote.fetched_at,
        )
        for quote in quote_response.quotes
    ]

    if args.dry_run:
        print(json.dumps([update.model_dump(mode="json") for update in updates], indent=2))
        if quote_response.failed_symbols:
            logger.warning(
                "partial_nse_failures", extra={"failed_symbols": quote_response.failed_symbols}
        )
        return 0 if not quote_response.failed_symbols else 2

    if redshift is None or config is None:
        config = build_redshift_config(args)
        redshift = boto3.client("redshift-data")

    for update in updates:
        update_holding_price(redshift, config, update)

    logger.info(
        "nse_price_refresh_complete",
        extra={
            "user_id": args.user_id,
            "updated": len(updates),
            "failed": len(quote_response.failed_symbols),
        },
    )
    return 0 if not quote_response.failed_symbols else 2


def build_redshift_config(args: argparse.Namespace) -> RedshiftConfig:
    if not args.workgroup_name:
        raise ValueError("missing --workgroup-name or REDSHIFT_WORKGROUP_NAME")
    if not args.secret_arn:
        raise ValueError("missing --secret-arn or REDSHIFT_SECRET_ARN")
    return RedshiftConfig(args.workgroup_name, args.database, args.secret_arn)


def fetch_holding_symbols(redshift: Any, config: RedshiftConfig, user_id: str) -> list[str]:
    sql = """
        SELECT ticker
        FROM finos.holdings
        WHERE user_id = :user_id
          AND exchange = 'NSE'
        ORDER BY ticker
    """
    result = execute_statement(
        redshift,
        config,
        sql,
        parameters=[{"name": "user_id", "value": {"stringValue": user_id}}],
        expect_result=True,
    )
    records = result.get("Records", [])
    return [record[0]["stringValue"] for record in records if record and "stringValue" in record[0]]


def update_holding_price(redshift: Any, config: RedshiftConfig, update: HoldingPriceUpdate) -> None:
    sql = """
        UPDATE finos.holdings
        SET current_price = :current_price,
            unrealised_pnl = ROUND((:current_price - avg_cost) * quantity, 2),
            updated_at = :updated_at
        WHERE user_id = :user_id
          AND ticker = :ticker
          AND exchange = :exchange
    """
    execute_statement(
        redshift,
        config,
        sql,
        parameters=[
            {
                "name": "current_price",
                "value": {"stringValue": decimal_to_sql(update.current_price)},
            },
            {"name": "updated_at", "value": {"stringValue": update.fetched_at.isoformat()}},
            {"name": "user_id", "value": {"stringValue": update.user_id}},
            {"name": "ticker", "value": {"stringValue": update.ticker}},
            {"name": "exchange", "value": {"stringValue": update.exchange}},
        ],
        expect_result=False,
    )


def execute_statement(
    redshift: Any,
    config: RedshiftConfig,
    sql: str,
    *,
    parameters: list[dict[str, Any]],
    expect_result: bool,
) -> dict[str, Any]:
    try:
        response = redshift.execute_statement(
            WorkgroupName=config.workgroup_name,
            Database=config.database,
            SecretArn=config.secret_arn,
            Sql=sql,
            Parameters=parameters,
        )
        statement_id = response["Id"]
        wait_for_statement(redshift, statement_id)
        if expect_result:
            return redshift.get_statement_result(Id=statement_id)
        return {}
    except (BotoCoreError, ClientError, KeyError) as exc:
        raise RuntimeError(f"Redshift statement failed: {exc}") from exc


def wait_for_statement(redshift: Any, statement_id: str) -> None:
    while True:
        description = redshift.describe_statement(Id=statement_id)
        status = description["Status"]
        if status == "FINISHED":
            return
        if status in {"FAILED", "ABORTED"}:
            raise RuntimeError(
                description.get("Error", f"Redshift statement {statement_id} {status}")
            )
        time.sleep(0.5)


def decimal_to_sql(value: Decimal) -> str:
    return format(value, "f")


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
