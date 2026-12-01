import csv
import os
from datetime import UTC, datetime

from sqlmodel import Session, select

from finos.db.engine import create_db_and_tables, engine
from finos.db.models import Goal, Holding, Loan, Transaction


def parse_dt(value: str | None) -> datetime:
    """Parse an ISO date/datetime from the CSVs as timezone-aware UTC (the models reject naive datetimes)."""
    if not value:
        return datetime.now(UTC)
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt.astimezone(UTC)


def parse_bool(value: str | None) -> bool:
    return (value or "").strip().lower() == "true"


def load_data():
    create_db_and_tables()
    csv_dir = "data/mock"
    user_id = "demo@finos.ai"

    with Session(engine) as session:
        # 1. Load Holdings
        existing_holdings = session.exec(select(Holding).where(Holding.user_id == user_id)).first()
        if not existing_holdings and os.path.exists(f"{csv_dir}/holdings.csv"):
            with open(f"{csv_dir}/holdings.csv") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    holding = Holding(
                        user_id=user_id,
                        ticker=row["ticker"].upper(),
                        exchange=row.get("exchange", "NSE").upper(),
                        quantity=float(row["quantity"]),
                        avg_cost=float(row["avg_cost"]),
                        current_price=float(row["current_price"]),
                        unrealised_pnl=float(row["unrealised_pnl"]),
                        weight_pct=float(row["weight_pct"]) if row.get("weight_pct") else 0.0,
                    )
                    session.add(holding)
            print("Loaded holdings.")

        # 2. Load Loans
        existing_loans = session.exec(select(Loan).where(Loan.user_id == user_id)).first()
        if not existing_loans and os.path.exists(f"{csv_dir}/loans.csv"):
            with open(f"{csv_dir}/loans.csv") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    loan = Loan(
                        user_id=user_id,
                        lender=row["lender"],
                        balance=float(row["outstanding"]),
                        emi=float(row["emi"]),
                        rate=float(row["rate"]),
                        next_due=parse_dt(row.get("next_due")),
                    )
                    session.add(loan)
            print("Loaded loans.")

        # 3. Load Goals
        existing_goals = session.exec(select(Goal).where(Goal.user_id == user_id)).first()
        if not existing_goals and os.path.exists(f"{csv_dir}/goals.csv"):
            with open(f"{csv_dir}/goals.csv") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    goal = Goal(
                        user_id=user_id,
                        name=row["name"],
                        target_amount=float(row["target_amount"]),
                        current_amount=float(row["current_saved"]),
                        target_date=parse_dt(row.get("target_date")),
                    )
                    session.add(goal)
            print("Loaded goals.")

        # 4. Load Transactions
        existing_txns = session.exec(select(Transaction).where(Transaction.user_id == user_id)).first()
        if not existing_txns and os.path.exists(f"{csv_dir}/transactions.csv"):
            with open(f"{csv_dir}/transactions.csv") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    amount = float(row["amount"])
                    # The CSV is a bank feed: debits are negative, credits (salary) positive. The transactions
                    # table holds spend as positive amounts, like expenses logged through the companion.
                    if amount >= 0:
                        continue
                    txn = Transaction(
                        user_id=user_id,
                        date=parse_dt(row["ts"]),
                        merchant=row["merchant"],
                        category=row["category"],
                        amount=-amount,
                        is_recurring=parse_bool(row.get("is_recurring")),
                        is_anomaly=parse_bool(row.get("is_anomaly")),
                        anomaly_score=float(row["anomaly_score"]) if row.get("anomaly_score") else None,
                    )
                    session.add(txn)
            print("Loaded transactions.")

        session.commit()
    print("Database mock data loaded successfully.")

    # Embed the loaded records into pgvector so agents can retrieve them (no-op without Postgres)
    from finos.agents.memory import index_financial_records

    print(f"Indexed {index_financial_records(user_id)} financial records into pgvector memory.")


if __name__ == "__main__":
    load_data()
