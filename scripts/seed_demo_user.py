from sqlmodel import select

from finos.api.auth import get_password_hash
from finos.db.engine import create_db_and_tables, get_session
from finos.db.models import User


def seed():
    create_db_and_tables()
    session = next(get_session())
    email = "demo@finos.ai"

    user = session.exec(select(User).where(User.email == email)).first()
    if not user:
        print(f"Creating demo user {email}...")
        user = User(email=email, webauthn_id=email, password_hash=get_password_hash("password123"))
        session.add(user)
        session.commit()
        print("Demo user created! You can log in with:")
        print("Username: demo@finos.ai")
        print("Password: password123")
    else:
        print("Demo user already exists.")


if __name__ == "__main__":
    seed()
