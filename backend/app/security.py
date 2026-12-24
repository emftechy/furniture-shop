import hashlib
from datetime import datetime, timedelta, timezone
from typing import Optional

import bcrypt
import jwt

from .config import get_settings


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))
    except ValueError:
        return False


def create_access_token(subject: str) -> str:
    settings = get_settings()
    expires = datetime.now(timezone.utc) + timedelta(minutes=settings.access_token_expire_minutes)
    payload = {"sub": subject, "exp": expires}
    return jwt.encode(payload, settings.secret_key, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> Optional[str]:
    """Return the user id stored in the token, or None if it is invalid or expired."""
    settings = get_settings()
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[settings.jwt_algorithm])
    except jwt.PyJWTError:
        return None
    subject = payload.get("sub")
    return subject if isinstance(subject, str) else None


# ---------- Password reset tokens ----------
# These are signed with a different key from login tokens, so a reset token can never be used to log in
# (and a login token can never reset a password).
def _reset_key() -> str:
    return get_settings().secret_key + ":password-reset"


def _password_fingerprint(hashed_password: str) -> str:
    return hashlib.sha256(hashed_password.encode("utf-8")).hexdigest()[:16]


def create_password_reset_token(user_id: int, hashed_password: str) -> str:
    settings = get_settings()
    expires = datetime.now(timezone.utc) + timedelta(minutes=settings.password_reset_expire_minutes)
    # The fingerprint changes as soon as the password changes, which makes every link single-use.
    payload = {"sub": str(user_id), "fp": _password_fingerprint(hashed_password), "exp": expires}
    return jwt.encode(payload, _reset_key(), algorithm=get_settings().jwt_algorithm)


def read_password_reset_token(token: str) -> Optional[tuple]:
    """Return (user_id, fingerprint) from a valid, unexpired reset token, otherwise None."""
    try:
        payload = jwt.decode(token, _reset_key(), algorithms=[get_settings().jwt_algorithm])
    except jwt.PyJWTError:
        return None
    subject, fingerprint = payload.get("sub"), payload.get("fp")
    if not isinstance(subject, str) or not subject.isdigit() or not isinstance(fingerprint, str):
        return None
    return int(subject), fingerprint


def password_matches_fingerprint(hashed_password: str, fingerprint: str) -> bool:
    return _password_fingerprint(hashed_password) == fingerprint
