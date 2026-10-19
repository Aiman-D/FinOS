"""Database connection engine."""

import os

from sqlmodel import Session, SQLModel, create_engine, text

database_url = os.getenv("DATABASE_URL", "").strip()

sqlite_file_name = "finos.db"
sqlite_url = f"sqlite:///{sqlite_file_name}"
connect_args = {"check_same_thread": False}

if database_url and "://" in database_url and not database_url.startswith("mock"):
    # SQLAlchemy requires postgresql:// instead of postgres://
    if database_url.startswith("postgres://"):
        database_url = database_url.replace("postgres://", "postgresql://", 1)
    try:
        engine = create_engine(database_url)
    except Exception:
        engine = create_engine(sqlite_url, connect_args=connect_args)
else:
    engine = create_engine(sqlite_url, connect_args=connect_args)


def create_db_and_tables():
    # Import all models so SQLModel registers them before create_all
    import finos.db.models  # noqa: F401

    try:
        SQLModel.metadata.create_all(engine)
        # Safe backward-compatible SQLite migration check
        with Session(engine) as session:
            try:
                session.exec(text("ALTER TABLE passkeychallenge ADD COLUMN created_at TIMESTAMP"))
                session.commit()
            except Exception:
                pass
    except Exception as e:
        print(f"Warning: Could not create tables. Database might be sleeping or unreachable: {e}")


def get_session():
    with Session(engine) as session:
        yield session
