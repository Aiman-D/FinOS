"""Database connection engine."""

import os

from sqlmodel import Session, SQLModel, create_engine

database_url = os.getenv("DATABASE_URL")

if database_url:
    # Use Postgres
    # SQLAlchemy requires postgresql:// instead of postgres://
    if database_url.startswith("postgres://"):
        database_url = database_url.replace("postgres://", "postgresql://", 1)
    engine = create_engine(database_url)
else:
    # Fallback to local SQLite
    sqlite_file_name = "finos.db"
    sqlite_url = f"sqlite:///{sqlite_file_name}"
    connect_args = {"check_same_thread": False}
    engine = create_engine(sqlite_url, connect_args=connect_args)


def create_db_and_tables():
    SQLModel.metadata.create_all(engine)


def get_session():
    with Session(engine) as session:
        yield session
