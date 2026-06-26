"""Authentication routes and JWT handling for FinOS."""

from datetime import datetime, timedelta, timezone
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
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=15)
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
        raise credentials_exception
    return user_id

@router.post("/token", response_model=Token)
async def login_for_access_token(login: LoginRequest):
    """Authenticate a user and return a JWT."""
    # In a real system, we'd hash the password and check against a DB.
    # For this skeleton, we just check if password is not empty.
    if not login.password:
        raise HTTPException(status_code=400, detail="Password is required")
        
    access_token_expires = timedelta(minutes=settings.access_token_expire_minutes)
    access_token = create_access_token(
        data={"sub": login.user_id}, expires_delta=access_token_expires
    )
    return Token(access_token=access_token, token_type="bearer")
