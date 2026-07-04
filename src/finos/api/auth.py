"""Authentication routes and JWT handling for FinOS."""

from datetime import UTC, datetime, timedelta
from typing import Annotated

import jwt
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from pydantic import BaseModel
from pydantic_settings import BaseSettings


# Dummy config for now; later we might fetch this from AWS Secrets Manager
class AuthSettings(BaseSettings):
    secret_key: str = "change_this_in_production_extremely_secret"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 1440  # 24 hours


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
    encoded_jwt = jwt.encode(to_encode, settings.secret_key, algorithm=settings.algorithm)
    return encoded_jwt


async def get_current_user(token: Annotated[str, Depends(oauth2_scheme)]) -> str:
    """Dependency to validate JWT and return the current user ID."""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
        user_id: str | None = payload.get("sub")
        if user_id is None:
            raise credentials_exception
    except jwt.InvalidTokenError:
        raise credentials_exception from None
    return user_id


@router.post("/token", response_model=Token)
async def login_for_access_token(login: LoginRequest):
    """Authenticate a user and return a JWT."""
    if not login.password:
        raise HTTPException(status_code=400, detail="Password is required")

    access_token_expires = timedelta(minutes=settings.access_token_expire_minutes)
    access_token = create_access_token(data={"sub": login.user_id}, expires_delta=access_token_expires)
    return Token(access_token=access_token, token_type="bearer")


# --- WEBAUTHN (PASSKEYS) ---
from webauthn import (
    generate_registration_options,
    verify_registration_response,
    generate_authentication_options,
    verify_authentication_response,
    options_to_json,
    base64url_to_bytes,
)
from webauthn.helpers.structs import RegistrationCredential, AuthenticationCredential
from fastapi import Request

RP_ID = "localhost"
RP_NAME = "FinOS"
ORIGIN = "http://localhost:5173"

# Mock DB for WebAuthn
# In production, this goes into Postgres.
mock_webauthn_db = {} # user_id -> {"challenge": str, "credentials": []}

@router.get("/webauthn/generate-registration-options")
async def get_registration_options(user_id: str):
    if user_id not in mock_webauthn_db:
        mock_webauthn_db[user_id] = {"challenge": None, "credentials": []}
        
    options = generate_registration_options(
        rp_id=RP_ID,
        rp_name=RP_NAME,
        user_id=user_id.encode('utf-8'),
        user_name=user_id,
        user_display_name=user_id,
    )
    
    # Store challenge
    mock_webauthn_db[user_id]["challenge"] = options.challenge
    return options_to_json(options)


@router.post("/webauthn/verify-registration")
async def verify_registration(user_id: str, request: Request):
    body = await request.json()
    challenge = mock_webauthn_db.get(user_id, {}).get("challenge")
    if not challenge:
        raise HTTPException(status_code=400, detail="No challenge found")
        
    try:
        verification = verify_registration_response(
            credential=body,
            expected_challenge=challenge,
            expected_origin=ORIGIN,
            expected_rp_id=RP_ID,
            require_user_verification=True
        )
        
        # Save credential
        mock_webauthn_db[user_id]["credentials"].append({
            "id": verification.credential_id,
            "public_key": verification.credential_public_key,
            "sign_count": verification.sign_count,
        })
        return {"status": "ok"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/webauthn/generate-authentication-options")
async def get_authentication_options(user_id: str):
    user_data = mock_webauthn_db.get(user_id)
    if not user_data or not user_data["credentials"]:
        raise HTTPException(status_code=404, detail="No passkeys registered for this user")
        
    options = generate_authentication_options(
        rp_id=RP_ID,
        allow_credentials=[
            {"type": "public-key", "id": cred["id"]} 
            for cred in user_data["credentials"]
        ]
    )
    
    mock_webauthn_db[user_id]["challenge"] = options.challenge
    return options_to_json(options)


@router.post("/webauthn/verify-authentication")
async def verify_authentication(user_id: str, request: Request):
    body = await request.json()
    user_data = mock_webauthn_db.get(user_id)
    if not user_data:
        raise HTTPException(status_code=400, detail="User not found")
        
    challenge = user_data.get("challenge")
    if not challenge:
        raise HTTPException(status_code=400, detail="No challenge found")
        
    # Find matching credential
    credential_id = base64url_to_bytes(body["id"])
    matching_cred = next((c for c in user_data["credentials"] if c["id"] == credential_id), None)
    
    if not matching_cred:
        raise HTTPException(status_code=400, detail="Credential not found")
        
    try:
        verification = verify_authentication_response(
            credential=body,
            expected_challenge=challenge,
            expected_origin=ORIGIN,
            expected_rp_id=RP_ID,
            credential_public_key=matching_cred["public_key"],
            credential_current_sign_count=matching_cred["sign_count"],
            require_user_verification=True
        )
        
        # Update sign count
        matching_cred["sign_count"] = verification.new_sign_count
        
        # Issue JWT
        access_token_expires = timedelta(minutes=settings.access_token_expire_minutes)
        access_token = create_access_token(data={"sub": user_id}, expires_delta=access_token_expires)
        return {"access_token": access_token, "token_type": "bearer"}
        
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
