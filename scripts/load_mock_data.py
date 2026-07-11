import csv
import os
from datetime import datetime

from sqlmodel import Session, create_engine, text

engine = create_engine("sqlite:///finos.db")


def load_data():
    csv_dir = "data/mock"
    user_id = "demo@finos.ai"

    with Session(engine) as session:
        # Load transactions
        if os.path.exists(f"{csv_dir}/transactions.csv"):
            with open(f"{csv_dir}/transactions.csv") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    date_val = datetime.fromisoformat(row["ts"].replace("Z", "+00:00"))
                    session.execute(
                        text(
                            "INSERT INTO transactions (user_id, date, merchant, category, amount, is_recurring, is_anomaly, anomaly_score, created_at) "
                            "VALUES (:user_id, :date, :merchant, :category, :amount, :is_recurring, :is_anomaly, :anomaly_score, :created_at)"
                        ),
                        {
                            "user_id": user_id,
                            "date": date_val,
                            "merchant": row["merchant"],
                            "category": row["category"],
                            "amount": float(row["amount"]),
                            "is_recurring": row["is_recurring"] == "True",
                            "is_anomaly": row["is_anomaly"] == "True",
                            "anomaly_score": float(row["anomaly_score"]) if row["anomaly_score"] else None,
                            "created_at": datetime.utcnow(),
                        },
                    )
            print("Loaded transactions.")

        # Load loans
        if os.path.exists(f"{csv_dir}/loans.csv"):
            with open(f"{csv_dir}/loans.csv") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    date_val = datetime.fromisoformat(row["next_due"].replace("Z", "+00:00")) if row["next_due"] else None
                    session.execute(
                        text(
                            "INSERT INTO loans (user_id, lender, balance, emi, rate, next_due, created_at) "
                            "VALUES (:user_id, :lender, :balance, :emi, :rate, :next_due, :created_at)"
                        ),
                        {
                            "user_id": user_id,
                            "lender": row["lender"],
                            "balance": float(row["outstanding"]),
                            "emi": float(row["emi"]),
                            "rate": float(row["rate"]),
                            "next_due": date_val,
                            "created_at": datetime.utcnow(),
                        },
                    )
            print("Loaded loans.")

        # Load goals
        if os.path.exists(f"{csv_dir}/goals.csv"):
            with open(f"{csv_dir}/goals.csv") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    date_val = datetime.fromisoformat(row["target_date"].replace("Z", "+00:00")) if row["target_date"] else None
                    session.execute(
                        text(
                            "INSERT INTO goals (user_id, name, target_amount, current_amount, target_date, created_at) "
                            "VALUES (:user_id, :name, :target_amount, :current_amount, :target_date, :created_at)"
                        ),
                        {
                            "user_id": user_id,
                            "name": row["name"],
                            "target_amount": float(row["target_amount"]),
                            "current_amount": float(row["current_saved"]),
                            "target_date": date_val,
                            "created_at": datetime.utcnow(),
                        },
                    )
            print("Loaded goals.")
        session.commit()


if __name__ == "__main__":
    load_data()
