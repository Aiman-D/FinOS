#!/usr/bin/env python3
"""Generate deterministic mock Indian financial data for one FinOS test user."""

from __future__ import annotations

import csv
import json
from dataclasses import asdict, dataclass
from datetime import UTC, date, datetime, time, timedelta
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from random import Random
from uuid import UUID, uuid5

ROOT_DIR = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT_DIR / "data" / "mock"
NAMESPACE = UUID("7d6be8ac-9f72-4f9b-9ee4-5c8e1a4fd1d5")
USER_ID = "11111111-1111-4111-8111-111111111111"
NOW = datetime(2026, 6, 26, 9, 0, tzinfo=UTC)
TODAY = NOW.date()
INR = "INR"


def money(value: Decimal | float | int | str) -> Decimal:
    return Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def price(value: Decimal | float | int | str) -> Decimal:
    return Decimal(str(value)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)


def quantity(value: Decimal | float | int | str) -> Decimal:
    return Decimal(str(value)).quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)


def pct(value: Decimal | float | int | str) -> Decimal:
    return Decimal(str(value)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)


def stable_id(prefix: str, *parts: object) -> str:
    return str(uuid5(NAMESPACE, ":".join([prefix, *[str(part) for part in parts]])))


def iso_dt(day: date, hour: int, minute: int = 0) -> str:
    return datetime.combine(day, time(hour, minute), tzinfo=UTC).isoformat()


@dataclass(frozen=True)
class Account:
    id: str
    user_id: str
    type: str
    institution: str
    balance: Decimal
    currency: str
    synced_at: str


@dataclass(frozen=True)
class Transaction:
    id: str
    account_id: str
    amount: Decimal
    merchant: str
    category: str
    upi_ref: str | None
    ts: str
    is_recurring: bool
    is_anomaly: bool
    anomaly_score: Decimal


@dataclass(frozen=True)
class Holding:
    user_id: str
    ticker: str
    exchange: str
    quantity: Decimal
    avg_cost: Decimal
    current_price: Decimal
    unrealised_pnl: Decimal
    weight_pct: Decimal
    updated_at: str


@dataclass(frozen=True)
class Loan:
    id: str
    user_id: str
    type: str
    principal: Decimal
    rate: Decimal
    tenure_months: int
    emi: Decimal
    outstanding: Decimal
    next_due: str
    lender: str


@dataclass(frozen=True)
class Goal:
    id: str
    user_id: str
    name: str
    target_amount: Decimal
    target_date: str
    current_saved: Decimal
    monthly_contribution: Decimal
    priority: int
    status: str


@dataclass(frozen=True)
class TaxEvent:
    id: str
    user_id: str
    ticker: str
    buy_date: str
    sell_date: str
    buy_price: Decimal
    sell_price: Decimal
    quantity: Decimal
    gain_loss: Decimal
    type: str


def build_accounts() -> list[Account]:
    return [
        Account(
            stable_id("account", "hdfc-savings"),
            USER_ID,
            "bank",
            "HDFC Bank Savings",
            money("246750.35"),
            INR,
            NOW.isoformat(),
        ),
        Account(
            stable_id("account", "icici-salary"),
            USER_ID,
            "bank",
            "ICICI Salary Account",
            money("98420.10"),
            INR,
            NOW.isoformat(),
        ),
        Account(
            stable_id("account", "zerodha"),
            USER_ID,
            "investment",
            "Zerodha",
            money("1362600.00"),
            INR,
            NOW.isoformat(),
        ),
        Account(
            stable_id("account", "sbi-home-loan"),
            USER_ID,
            "loan",
            "SBI Home Loan",
            money("-3825000.00"),
            INR,
            NOW.isoformat(),
        ),
        Account(
            stable_id("account", "hdfc-credit-card"),
            USER_ID,
            "credit_card",
            "HDFC Regalia Credit Card",
            money("-68420.00"),
            INR,
            NOW.isoformat(),
        ),
    ]


def build_transactions(accounts: list[Account]) -> list[Transaction]:
    random = Random(20260626)
    bank_account_id = next(
        account.id for account in accounts if account.institution == "HDFC Bank Savings"
    )
    credit_card_id = next(account.id for account in accounts if account.type == "credit_card")
    transactions: list[Transaction] = []
    merchants = [
        ("Swiggy", "food", -Decimal("420"), 10),
        ("Zomato", "food", -Decimal("520"), 11),
        ("Blinkit", "groceries", -Decimal("1150"), 19),
        ("BigBasket", "groceries", -Decimal("1850"), 20),
        ("Uber", "transport", -Decimal("340"), 18),
        ("Namma Yatri", "transport", -Decimal("210"), 9),
        ("Apollo Pharmacy", "health", -Decimal("780"), 15),
        ("BookMyShow", "entertainment", -Decimal("950"), 21),
        ("Amazon India", "shopping", -Decimal("2350"), 16),
        ("Myntra", "shopping", -Decimal("3100"), 17),
    ]

    for days_ago in range(89, -1, -1):
        day = TODAY - timedelta(days=days_ago)
        weekday = day.weekday()
        if day.day == 1:
            transactions.append(
                Transaction(
                    stable_id("txn", "salary", day),
                    bank_account_id,
                    money("185000.00"),
                    "Acme Fintech Pvt Ltd",
                    "salary",
                    None,
                    iso_dt(day, 5, 30),
                    True,
                    False,
                    pct("0"),
                )
            )
        if day.day in {3, 8, 12}:
            sip_amount = Decimal("25000") if day.day != 12 else Decimal("15000")
            transactions.append(
                Transaction(
                    stable_id("txn", "sip", day),
                    bank_account_id,
                    money(-sip_amount),
                    "Zerodha Coin SIP",
                    "investment",
                    f"UPI{day:%Y%m%d}SIP",
                    iso_dt(day, 6, 45),
                    True,
                    False,
                    pct("0"),
                )
            )
        if day.day == 5:
            transactions.append(
                Transaction(
                    stable_id("txn", "home-emi", day),
                    bank_account_id,
                    money("-42350.00"),
                    "SBI Home Loan EMI",
                    "emi",
                    f"NACH{day:%Y%m%d}SBI",
                    iso_dt(day, 4, 30),
                    True,
                    False,
                    pct("0"),
                )
            )
        if day.day == 7:
            transactions.append(
                Transaction(
                    stable_id("txn", "rent-parent", day),
                    bank_account_id,
                    money("-18000.00"),
                    "Parents Monthly Transfer",
                    "family",
                    f"UPI{day:%Y%m%d}FAM",
                    iso_dt(day, 7, 15),
                    True,
                    False,
                    pct("0"),
                )
            )
        if weekday < 5 and random.random() < 0.78:
            merchant, category, base_amount, hour = random.choice(merchants)
            jitter = Decimal(str(random.uniform(0.65, 1.55)))
            amount = money(base_amount * jitter)
            account_id = (
                credit_card_id
                if category in {"food", "shopping", "entertainment"}
                else bank_account_id
            )
            transactions.append(
                Transaction(
                    stable_id("txn", merchant, day, len(transactions)),
                    account_id,
                    amount,
                    merchant,
                    category,
                    f"UPI{day:%Y%m%d}{random.randint(100000, 999999)}",
                    iso_dt(day, hour, random.choice([5, 15, 25, 40, 50])),
                    False,
                    False,
                    pct("0"),
                )
            )
        if weekday >= 5 and random.random() < 0.92:
            merchant, category, base_amount, hour = random.choice(merchants)
            amount = money(base_amount * Decimal(str(random.uniform(1.0, 2.2))))
            transactions.append(
                Transaction(
                    stable_id("txn", "weekend", merchant, day, len(transactions)),
                    credit_card_id,
                    amount,
                    merchant,
                    category,
                    f"UPI{day:%Y%m%d}{random.randint(100000, 999999)}",
                    iso_dt(day, hour, random.choice([0, 20, 35, 55])),
                    False,
                    False,
                    pct("0"),
                )
            )

    anomaly_day = date(2026, 6, 25)
    transactions.append(
        Transaction(
            stable_id("txn", "scenario-zomato-2am", anomaly_day),
            credit_card_id,
            money("-12400.00"),
            "Zomato",
            "food",
            "UPI20260625ZOMATO12400",
            iso_dt(anomaly_day, 20, 30),
            False,
            True,
            pct("0.97000"),
        )
    )
    transactions.append(
        Transaction(
            stable_id("txn", "swiggy-one", date(2026, 6, 18)),
            credit_card_id,
            money("-299.00"),
            "Swiggy One",
            "subscription",
            "UPI20260618SWIGGYONE",
            iso_dt(date(2026, 6, 18), 6, 0),
            True,
            False,
            pct("0"),
        )
    )
    transactions.append(
        Transaction(
            stable_id("txn", "netflix", date(2026, 6, 20)),
            credit_card_id,
            money("-649.00"),
            "Netflix India",
            "subscription",
            "UPI20260620NETFLIX",
            iso_dt(date(2026, 6, 20), 7, 0),
            True,
            False,
            pct("0"),
        )
    )

    return sorted(transactions, key=lambda txn: txn.ts)


def build_holdings() -> list[Holding]:
    raw_holdings = [
        ("HDFCBANK", "NSE", "165", "1420.00", "1688.50"),
        ("RELIANCE", "NSE", "82", "2380.00", "2864.20"),
        ("INFY", "NSE", "110", "1330.00", "1489.75"),
        ("TCS", "NSE", "36", "3420.00", "3895.40"),
        ("SBIN", "NSE", "220", "565.00", "782.10"),
        ("NIFTYBEES", "NSE", "900", "218.00", "256.80"),
        ("JUNIORBEES", "NSE", "420", "515.00", "624.25"),
    ]
    market_values = [
        quantity(qty) * price(current_price) for _, _, qty, _, current_price in raw_holdings
    ]
    total_value = sum(market_values, Decimal("0"))
    holdings: list[Holding] = []

    for (ticker, exchange, raw_qty, raw_avg_cost, raw_current_price), market_value in zip(
        raw_holdings, market_values, strict=True
    ):
        qty = quantity(raw_qty)
        avg_cost = price(raw_avg_cost)
        current_price = price(raw_current_price)
        unrealised_pnl = money((current_price - avg_cost) * qty)
        weight = pct((market_value / total_value) * Decimal("100"))
        holdings.append(
            Holding(
                USER_ID,
                ticker,
                exchange,
                qty,
                avg_cost,
                current_price,
                unrealised_pnl,
                weight,
                NOW.isoformat(),
            )
        )

    return holdings


def build_loans() -> list[Loan]:
    return [
        Loan(
            stable_id("loan", "sbi-home"),
            USER_ID,
            "home",
            money("5200000.00"),
            pct("8.6500"),
            240,
            money("42350.00"),
            money("3825000.00"),
            "2026-07-05",
            "SBI",
        ),
        Loan(
            stable_id("loan", "hdfc-car"),
            USER_ID,
            "vehicle",
            money("925000.00"),
            pct("9.2500"),
            60,
            money("19320.00"),
            money("386400.00"),
            "2026-07-10",
            "HDFC Bank",
        ),
    ]


def build_goals() -> list[Goal]:
    return [
        Goal(
            stable_id("goal", "goa-trip"),
            USER_ID,
            "Goa trip",
            money("180000.00"),
            "2026-09-30",
            money("96500.00"),
            money("25000.00"),
            3,
            "active",
        ),
        Goal(
            stable_id("goal", "house-down-payment"),
            USER_ID,
            "House down payment",
            money("2500000.00"),
            "2028-12-31",
            money("816000.00"),
            money("55000.00"),
            1,
            "active",
        ),
        Goal(
            stable_id("goal", "emergency-fund"),
            USER_ID,
            "Emergency fund",
            money("900000.00"),
            "2027-03-31",
            money("642000.00"),
            money("30000.00"),
            2,
            "active",
        ),
        Goal(
            stable_id("goal", "parents-health"),
            USER_ID,
            "Parents health buffer",
            money("500000.00"),
            "2027-12-31",
            money("145000.00"),
            money("12000.00"),
            2,
            "active",
        ),
    ]


def build_tax_events() -> list[TaxEvent]:
    rows = [
        ("HDFCBANK", "2023-02-14", "2026-04-18", "1324.00", "1662.50", "40", "LTCG"),
        ("INFY", "2025-09-10", "2026-05-22", "1435.00", "1498.00", "25", "STCG"),
        ("NIFTYBEES", "2022-11-04", "2026-06-03", "188.40", "252.20", "300", "LTCG"),
    ]
    events: list[TaxEvent] = []
    for ticker, buy_date, sell_date, buy_price_raw, sell_price_raw, qty_raw, tax_type in rows:
        qty = quantity(qty_raw)
        buy_price = price(buy_price_raw)
        sell_price = price(sell_price_raw)
        gain_loss = money((sell_price - buy_price) * qty)
        events.append(
            TaxEvent(
                stable_id("tax", ticker, buy_date, sell_date),
                USER_ID,
                ticker,
                buy_date,
                sell_date,
                buy_price,
                sell_price,
                qty,
                gain_loss,
                tax_type,
            )
        )
    return events


def serialize(value: object) -> str:
    if isinstance(value, Decimal):
        return format(value, "f")
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


def write_csv(filename: str, rows: list[object]) -> None:
    if not rows:
        raise ValueError(f"no rows generated for {filename}")

    path = OUTPUT_DIR / filename
    fields = list(asdict(rows[0]).keys())
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow({key: serialize(value) for key, value in asdict(row).items()})


def write_manifest(counts: dict[str, int]) -> None:
    manifest = {
        "generated_at": NOW.isoformat(),
        "user_id": USER_ID,
        "tables": counts,
        "copy_order": ["accounts", "transactions", "holdings", "loans", "goals", "tax_events"],
        "notes": [
            "All rupee-denominated values are INR.",
            "The 2026-06-25 Zomato transaction seeds the 2am unusual charge demo scenario.",
            "Data is deterministic; rerunning the script produces stable IDs and amounts.",
        ],
    }
    with (OUTPUT_DIR / "manifest.json").open("w", encoding="utf-8") as handle:
        json.dump(manifest, handle, indent=2)
        handle.write("\n")


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    accounts = build_accounts()
    transactions = build_transactions(accounts)
    holdings = build_holdings()
    loans = build_loans()
    goals = build_goals()
    tax_events = build_tax_events()

    datasets: dict[str, list[object]] = {
        "accounts": accounts,
        "transactions": transactions,
        "holdings": holdings,
        "loans": loans,
        "goals": goals,
        "tax_events": tax_events,
    }

    for table_name, rows in datasets.items():
        write_csv(f"{table_name}.csv", rows)

    write_manifest({table_name: len(rows) for table_name, rows in datasets.items()})
    print(f"Generated mock data for user {USER_ID} in {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
