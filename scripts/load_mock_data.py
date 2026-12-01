import csv
import os
from datetime import datetime

from sqlmodel import Session, select

from finos.db.engine import create_db_and_tables, engine
from finos.db.models import Goal, Holding, Loan, Transaction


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
                    date_val = datetime.fromisoformat(row["next_due"].replace("Z", "+00:00")) if row.get("next_due") else None
                    loan = Loan(
                        user_id=user_id,
                        lender=row["lender"],
                        balance=float(row["outstanding"]),
                        emi=float(row["emi"]),
                        rate=float(row["rate"]),
                        next_due=date_val or datetime.utcnow(),
                    )
                    session.add(loan)
            print("Loaded loans.")

        # 3. Load Goals
        existing_goals = session.exec(select(Goal).where(Goal.user_id == user_id)).first()
        if not existing_goals and os.path.exists(f"{csv_dir}/goals.csv"):
            with open(f"{csv_dir}/goals.csv") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    date_val = datetime.fromisoformat(row["target_date"].replace("Z", "+00:00")) if row.get("target_date") else None
                    goal = Goal(
                        user_id=user_id,
                        name=row["name"],
                        target_amount=float(row["target_amount"]),
                        current_amount=float(row["current_saved"]),
                        target_date=date_val or datetime.utcnow(),
                    )
                    session.add(goal)
            print("Loaded goals.")

        # 4. Load Transactions
        existing_txns = session.exec(select(Transaction).where(Transaction.user_id == user_id)).first()
        if not existing_txns and os.path.exists(f"{csv_dir}/transactions.csv"):
            with open(f"{csv_dir}/transactions.csv") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    date_val = datetime.fromisoformat(row["ts"].replace("Z", "+00:00"))
                    txn = Transaction(
                        user_id=user_id,
                        date=date_val,
                        merchant=row["merchant"],
                        category=row["category"],
                        amount=float(row["amount"]),
                        is_recurring=row.get("is_recurring", "False") == "True",
                        is_anomaly=row.get("is_anomaly", "False") == "True",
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
