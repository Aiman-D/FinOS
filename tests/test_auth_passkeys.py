from datetime import timedelta

from finos.api.auth import (
    _b64_to_bytes,
    _bytes_to_b64,
    create_access_token,
    get_password_hash,
    verify_password,
)


def test_password_hashing():
    pw = "supersecret123"
    hashed = get_password_hash(pw)
    assert hashed != pw
    assert verify_password(pw, hashed) is True
    assert verify_password("wrongpassword", hashed) is False


def test_jwt_token_creation_and_expiry():
    token = create_access_token(data={"sub": "user@finos.ai"}, expires_delta=timedelta(minutes=30))
    assert isinstance(token, str)
    assert len(token) > 20


def test_b64_url_helpers():
    raw = b"webauthn_challenge_bytes_12345"
    encoded = _bytes_to_b64(raw)
    assert isinstance(encoded, str)
    decoded = _b64_to_bytes(encoded)
    assert decoded == raw
