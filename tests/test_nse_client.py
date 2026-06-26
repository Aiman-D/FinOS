from decimal import Decimal

from finos.data.nse_client import HoldingPriceUpdate, parse_nse_quote


def test_parse_nse_quote_extracts_price_fields() -> None:
    quote = parse_nse_quote(
        "hdfcbank",
        {
            "priceInfo": {
                "lastPrice": "1,688.50",
                "previousClose": "1,672.10",
                "pChange": "0.981",
                "intraDayHighLow": {"max": "1,701.00", "min": "1,662.50"},
            },
            "securityInfo": {"tradedVolume": "12,34,567"},
        },
    )

    assert quote.symbol == "HDFCBANK"
    assert quote.exchange == "NSE"
    assert quote.last_price == Decimal("1688.50")
    assert quote.previous_close == Decimal("1672.10")
    assert quote.day_high == Decimal("1701.00")
    assert quote.day_low == Decimal("1662.50")
    assert quote.change_pct == Decimal("0.981")
    assert quote.traded_volume == 1234567


def test_holding_price_update_normalizes_symbols() -> None:
    quote = parse_nse_quote("reliance", {"priceInfo": {"lastPrice": "2864.20"}})
    update = HoldingPriceUpdate(
        user_id="11111111-1111-4111-8111-111111111111",
        ticker=quote.symbol.lower(),
        current_price=quote.last_price,
        fetched_at=quote.fetched_at,
    )

    assert update.ticker == "RELIANCE"
    assert update.exchange == "NSE"
