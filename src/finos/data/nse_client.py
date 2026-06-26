"""Typed NSE market data client.

NSE website quote endpoints are session-cookie protected and not a formal paid market-data
feed. This client is suitable for demos and internal refresh jobs; production trading-grade
data should use an exchange-authorised vendor feed.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Iterable
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

import httpx
from pydantic import BaseModel, ConfigDict, Field, field_validator

logger = logging.getLogger(__name__)


class NseClientError(RuntimeError):
    """Raised when NSE data cannot be fetched or parsed."""


class NseQuote(BaseModel):
    """Validated quote fields used to refresh FinOS holdings."""

    model_config = ConfigDict(frozen=True)

    symbol: str = Field(min_length=1, max_length=32)
    exchange: str = Field(default="NSE")
    last_price: Decimal = Field(gt=Decimal("0"))
    previous_close: Decimal | None = Field(default=None, ge=Decimal("0"))
    day_high: Decimal | None = Field(default=None, ge=Decimal("0"))
    day_low: Decimal | None = Field(default=None, ge=Decimal("0"))
    change_pct: Decimal | None = None
    traded_volume: int | None = Field(default=None, ge=0)
    fetched_at: datetime

    @field_validator("symbol")
    @classmethod
    def normalize_symbol(cls, value: str) -> str:
        return value.strip().upper()


class HoldingPriceUpdate(BaseModel):
    """Price update payload for one Redshift holding row."""

    model_config = ConfigDict(frozen=True)

    user_id: str = Field(min_length=1)
    ticker: str = Field(min_length=1, max_length=32)
    exchange: str = Field(default="NSE")
    current_price: Decimal = Field(gt=Decimal("0"))
    fetched_at: datetime

    @field_validator("ticker", "exchange")
    @classmethod
    def normalize_upper(cls, value: str) -> str:
        return value.strip().upper()


class NseQuoteResponse(BaseModel):
    """Batch quote response with partial-failure details."""

    model_config = ConfigDict(frozen=True)

    quotes: list[NseQuote]
    failed_symbols: dict[str, str]


class NseClient:
    """Small resilient client for NSE quote-equity JSON responses."""

    BASE_URL = "https://www.nseindia.com"
    QUOTE_ENDPOINT = "/api/quote-equity"

    def __init__(
        self,
        *,
        timeout_seconds: float = 10,
        max_retries: int = 3,
        backoff_seconds: float = 0.75,
        client: httpx.Client | None = None,
    ) -> None:
        self._owns_client = client is None
        self._client = client or httpx.Client(
            base_url=self.BASE_URL,
            timeout=httpx.Timeout(timeout_seconds),
            headers={
                "accept": "application/json,text/plain,*/*",
                "accept-language": "en-IN,en;q=0.9",
                "referer": f"{self.BASE_URL}/get-quotes/equity",
                "user-agent": (
                    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/126.0 Safari/537.36"
                ),
            },
            follow_redirects=True,
        )
        self._max_retries = max_retries
        self._backoff_seconds = backoff_seconds
        self._cookies_ready = False

    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    def __enter__(self) -> NseClient:
        return self

    def __exit__(self, *_exc_info: object) -> None:
        self.close()

    def get_quote(self, symbol: str) -> NseQuote:
        normalized_symbol = symbol.strip().upper()
        if not normalized_symbol:
            raise ValueError("symbol must not be blank")

        payload = self._request_json(self.QUOTE_ENDPOINT, params={"symbol": normalized_symbol})
        return parse_nse_quote(normalized_symbol, payload)

    def get_quotes(self, symbols: Iterable[str]) -> NseQuoteResponse:
        quotes: list[NseQuote] = []
        failed_symbols: dict[str, str] = {}

        for symbol in symbols:
            normalized_symbol = symbol.strip().upper()
            try:
                quotes.append(self.get_quote(normalized_symbol))
            except Exception as exc:  # noqa: BLE001 - batch mode records per-symbol failures.
                logger.warning(
                    "nse_quote_failed",
                    extra={"symbol": normalized_symbol, "error": str(exc)},
                )
                failed_symbols[normalized_symbol] = str(exc)

        return NseQuoteResponse(quotes=quotes, failed_symbols=failed_symbols)

    def _request_json(self, path: str, *, params: dict[str, str]) -> dict[str, Any]:
        self._ensure_session_cookies()
        last_error: Exception | None = None

        for attempt in range(1, self._max_retries + 1):
            try:
                response = self._client.get(path, params=params)
                if response.status_code in {401, 403}:
                    self._cookies_ready = False
                    self._ensure_session_cookies(force=True)
                    response = self._client.get(path, params=params)
                response.raise_for_status()
                payload = response.json()
                if not isinstance(payload, dict):
                    raise NseClientError("NSE returned a non-object JSON payload")
                return payload
            except (httpx.HTTPError, ValueError, NseClientError) as exc:
                last_error = exc
                if attempt == self._max_retries:
                    break
                time.sleep(self._backoff_seconds * attempt)

        raise NseClientError(f"NSE request failed after {self._max_retries} attempts: {last_error}")

    def _ensure_session_cookies(self, *, force: bool = False) -> None:
        if self._cookies_ready and not force:
            return

        response = self._client.get("/")
        response.raise_for_status()
        self._cookies_ready = True


def parse_nse_quote(symbol: str, payload: dict[str, Any]) -> NseQuote:
    """Extract the quote fields FinOS needs from an NSE quote-equity payload."""
    price_info = _object_at(payload, "priceInfo")
    metadata = _object_at(payload, "metadata")
    security_info = _object_at(payload, "securityInfo")

    last_price = _decimal_from(price_info.get("lastPrice"), field_name="priceInfo.lastPrice")
    previous_close = _optional_decimal_from(price_info.get("previousClose"))
    change_pct = _optional_decimal_from(price_info.get("pChange"))
    day_high = _optional_decimal_from(price_info.get("intraDayHighLow", {}).get("max"))
    day_low = _optional_decimal_from(price_info.get("intraDayHighLow", {}).get("min"))
    traded_volume = _optional_int_from(
        security_info.get("tradedVolume") or metadata.get("totalTradedVolume")
    )

    return NseQuote(
        symbol=symbol,
        last_price=last_price,
        previous_close=previous_close,
        day_high=day_high,
        day_low=day_low,
        change_pct=change_pct,
        traded_volume=traded_volume,
        fetched_at=datetime.now(UTC),
    )


def _object_at(payload: dict[str, Any], key: str) -> dict[str, Any]:
    value = payload.get(key)
    if not isinstance(value, dict):
        return {}
    return value


def _decimal_from(value: object, *, field_name: str) -> Decimal:
    parsed = _optional_decimal_from(value)
    if parsed is None:
        raise NseClientError(f"missing decimal value at {field_name}")
    return parsed


def _optional_decimal_from(value: object) -> Decimal | None:
    if value in {None, ""}:
        return None
    cleaned = str(value).replace(",", "").strip()
    return Decimal(cleaned)


def _optional_int_from(value: object) -> int | None:
    if value in {None, ""}:
        return None
    return int(str(value).replace(",", "").strip())
