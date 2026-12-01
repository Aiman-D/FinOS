"""Authentication routes and JWT handling for FinOS."""

import base64
import json
import os
from datetime import UTC, datetime, timedelta
from typing import Annotated

import bcrypt
import jwt
from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from pydantic import BaseModel
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlmodel import Session, select
from webauthn import (
    base64url_to_bytes,
    generate_authentication_options,
    generate_registration_options,
    options_to_json,
    verify_authentication_response,
    verify_registration_response,
)

from finos.db.engine import get_session
from finos.db.models import PasskeyChallenge, PasskeyCredential, User


def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))
    except ValueError:
        return False


def get_password_hash(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


class AuthSettings(BaseSettings):
    jwt_secret: str = "dev-only-secret-change-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 1440  # 24 hours

    model_config = SettingsConfigDict(env_file=".env.local", env_file_encoding="utf-8", extra="ignore")


settings = AuthSettings()
router = APIRouter(prefix="/auth", tags=["auth"])
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/token")


class Token(BaseModel):
    access_token: str
    token_type: str


class LoginRequest(BaseModel):
    user_id: str
    password: str


def create_access_token(data: dict, expires_delta: timedelta | None = None) -> str:
    """Create a signed JWT access token."""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(UTC) + expires_delta
    else:
        expire = datetime.now(UTC) + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.jwt_secret, algorithm=settings.algorithm)
    return encoded_jwt


async def get_current_user(token: Annotated[str, Depends(oauth2_scheme)]) -> str:
    """Dependency to validate JWT and return the current user ID."""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.algorithm])
        user_id: str | None = payload.get("sub")
        if user_id is None:
            raise credentials_exception
    except jwt.InvalidTokenError:
        raise credentials_exception from None
    return user_id


@router.post("/token", response_model=Token)
async def login_for_access_token(login: LoginRequest, session: Annotated[Session, Depends(get_session)]):
    """Authenticate a user and return a JWT."""
    if not login.password:
        raise HTTPException(status_code=400, detail="Password is required")

    user = session.exec(select(User).where(User.email == login.user_id)).first()

    if not user:
        raise HTTPException(status_code=401, detail="User not found")

    if not verify_password(login.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Incorrect username or password")

    access_token_expires = timedelta(minutes=settings.access_token_expire_minutes)
    access_token = create_access_token(data={"sub": login.user_id}, expires_delta=access_token_expires)
    return Token(access_token=access_token, token_type="bearer")


@router.post("/register", response_model=Token)
async def register_user(login: LoginRequest, session: Annotated[Session, Depends(get_session)]):
    """Register a new user and return a JWT."""
    if not login.password:
        raise HTTPException(status_code=400, detail="Password is required")

    existing_user = session.exec(select(User).where(User.email == login.user_id)).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="User already exists")

    hashed_password = get_password_hash(login.password)
    new_user = User(email=login.user_id, webauthn_id=login.user_id, password_hash=hashed_password)
    session.add(new_user)
    session.commit()

    access_token_expires = timedelta(minutes=settings.access_token_expire_minutes)
    access_token = create_access_token(data={"sub": login.user_id}, expires_delta=access_token_expires)
    return Token(access_token=access_token, token_type="bearer")


RP_ID = os.getenv("WEBAUTHN_RP_ID", "localhost")
RP_NAME = os.getenv("WEBAUTHN_RP_NAME", "FinOS")
ORIGIN = os.getenv("WEBAUTHN_ORIGIN", "http://localhost:5173")
CHALLENGE_TTL_MINUTES = 5


def _is_challenge_expired(created_at: datetime | None) -> bool:
    if not created_at:
        return False
    now = datetime.now(UTC)
    dt = created_at if created_at.tzinfo else created_at.replace(tzinfo=UTC)
    return (now - dt) > timedelta(minutes=CHALLENGE_TTL_MINUTES)


def _bytes_to_b64(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode("ascii")


def _b64_to_bytes(s: str) -> bytes:
    padded = s + "=" * (4 - len(s) % 4)
    return base64.urlsafe_b64decode(padded)


@router.get("/webauthn/generate-registration-options")
async def get_registration_options(user_id: str, session: Annotated[Session, Depends(get_session)]):
    options = generate_registration_options(
        rp_id=RP_ID,
        rp_name=RP_NAME,
        user_id=user_id.encode("utf-8"),
        user_name=user_id,
        user_display_name=user_id,
    )

    # Store challenge as base64url string with current UTC timestamp
    challenge_b64 = _bytes_to_b64(options.challenge)
    challenge_record = session.get(PasskeyChallenge, user_id)
    if challenge_record:
        challenge_record.challenge_b64 = challenge_b64
        challenge_record.created_at = datetime.now(UTC)
    else:
        challenge_record = PasskeyChallenge(user_id=user_id, challenge_b64=challenge_b64, created_at=datetime.now(UTC))
        session.add(challenge_record)
    session.commit()

    return json.loads(options_to_json(options))


@router.post("/webauthn/verify-registration")
async def verify_registration(user_id: str, request: Request, session: Annotated[Session, Depends(get_session)]):
    body = await request.json()
    challenge_record = session.get(PasskeyChallenge, user_id)
    if not challenge_record or not challenge_record.challenge_b64:
        raise HTTPException(status_code=400, detail="No challenge found")

    if _is_challenge_expired(challenge_record.created_at):
        session.delete(challenge_record)
        session.commit()
        raise HTTPException(status_code=400, detail="Passkey challenge expired")

    expected_challenge = _b64_to_bytes(challenge_record.challenge_b64)

    # Delete challenge immediately to prevent replay attacks
    session.delete(challenge_record)
    session.commit()

    try:
        verification = verify_registration_response(
            credential=body,
            expected_challenge=expected_challenge,
            expected_origin=ORIGIN,
            expected_rp_id=RP_ID,
            require_user_verification=True,
        )

        # Save credential as base64url strings
        cred = PasskeyCredential(
            user_id=user_id,
            credential_id_b64=_bytes_to_b64(verification.credential_id),
            public_key_b64=_bytes_to_b64(verification.credential_public_key),
            sign_count=verification.sign_count,
        )
        session.add(cred)
        session.commit()
        return {"status": "ok"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


@router.get("/webauthn/generate-authentication-options")
async def get_authentication_options(user_id: str, session: Annotated[Session, Depends(get_session)]):
    statement = select(PasskeyCredential).where(PasskeyCredential.user_id == user_id)
    credentials = session.exec(statement).all()

    if not credentials:
        raise HTTPException(status_code=404, detail="No passkeys registered for this user")

    from webauthn.helpers.structs import PublicKeyCredentialDescriptor

    options = generate_authentication_options(
        rp_id=RP_ID,
        allow_credentials=[PublicKeyCredentialDescriptor(id=_b64_to_bytes(cred.credential_id_b64)) for cred in credentials],
    )

    challenge_b64 = _bytes_to_b64(options.challenge)
    challenge_record = session.get(PasskeyChallenge, user_id)
    if challenge_record:
        challenge_record.challenge_b64 = challenge_b64
        challenge_record.created_at = datetime.now(UTC)
    else:
        challenge_record = PasskeyChallenge(user_id=user_id, challenge_b64=challenge_b64, created_at=datetime.now(UTC))
        session.add(challenge_record)
    session.commit()

    return json.loads(options_to_json(options))


@router.post("/webauthn/verify-authentication")
async def verify_authentication(user_id: str, request: Request, session: Annotated[Session, Depends(get_session)]):
    body = await request.json()

    challenge_record = session.get(PasskeyChallenge, user_id)
    if not challenge_record or not challenge_record.challenge_b64:
        raise HTTPException(status_code=400, detail="No challenge found")

    if _is_challenge_expired(challenge_record.created_at):
        session.delete(challenge_record)
        session.commit()
        raise HTTPException(status_code=400, detail="Passkey challenge expired")

    expected_challenge = _b64_to_bytes(challenge_record.challenge_b64)

    # Delete challenge immediately to prevent replay attacks
    session.delete(challenge_record)
    session.commit()

    statement = select(PasskeyCredential).where(PasskeyCredential.user_id == user_id)
    credentials = session.exec(statement).all()

    credential_id = base64url_to_bytes(body["id"])
    credential_id_b64 = _bytes_to_b64(credential_id)
    matching_cred = next((c for c in credentials if c.credential_id_b64 == credential_id_b64), None)

    if not matching_cred:
        raise HTTPException(status_code=400, detail="Credential not found")

    try:
        verification = verify_authentication_response(
            credential=body,
            expected_challenge=expected_challenge,
            expected_origin=ORIGIN,
            expected_rp_id=RP_ID,
            credential_public_key=_b64_to_bytes(matching_cred.public_key_b64),
            credential_current_sign_count=matching_cred.sign_count,
            require_user_verification=True,
        )

        # Update sign count
        matching_cred.sign_count = verification.new_sign_count
        session.add(matching_cred)
        session.commit()

        # Issue JWT
        access_token_expires = timedelta(minutes=settings.access_token_expire_minutes)
        access_token = create_access_token(data={"sub": user_id}, expires_delta=access_token_expires)
        return {"access_token": access_token, "token_type": "bearer"}

    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


class DeviceTokenRequest(BaseModel):
    device_name: str
    days_valid: int = 90


@router.post("/device-token", response_model=Token)
async def issue_device_token(req: DeviceTokenRequest, current_user: Annotated[str, Depends(get_current_user)]):
    """Issue a long-lived token for a personal device client (Apple Watch app, Telegram bot).

    Must be called with an existing session token, so only a signed-in user can mint one.
    """
    days = max(1, min(req.days_valid, 365))
    token = create_access_token({"sub": current_user, "device": req.device_name[:64]}, expires_delta=timedelta(days=days))
    return {"access_token": token, "token_type": "bearer"}
