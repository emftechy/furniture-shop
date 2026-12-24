from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select

from .. import mailer
from ..ratelimit import limit, limiter
from ..config import get_settings
from ..deps import CurrentUser, DbSession
from ..models import User
from ..schemas import ForgotPassword, MessageOut, ResetPassword, Token, UserCreate, UserOut
from ..security import (
    create_access_token,
    create_password_reset_token,
    hash_password,
    password_matches_fingerprint,
    read_password_reset_token,
    verify_password,
)

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/register",
    response_model=UserOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(limit("register", 10, 3600))],
)
def register(payload: UserCreate, db: DbSession):
    email = payload.email.lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account with this email already exists")
    user = User(email=email, full_name=payload.full_name, hashed_password=hash_password(payload.password))
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.post("/login", response_model=Token, dependencies=[Depends(limit("login", 10, 60))])
def login(form: Annotated[OAuth2PasswordRequestForm, Depends()], db: DbSession):
    # The login form field is called "username", but we use it for the email address.
    user = db.scalar(select(User).where(User.email == form.username.lower()))
    if user is None or not user.is_active or not verify_password(form.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return Token(access_token=create_access_token(str(user.id)))


@router.get("/me", response_model=UserOut)
def me(user: CurrentUser):
    return user


@router.post(
    "/forgot-password",
    response_model=MessageOut,
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[Depends(limit("forgot", 5, 3600))],
)
def forgot_password(payload: ForgotPassword, background: BackgroundTasks, db: DbSession):
    """Email a reset link. The reply is identical whether or not the email has an account."""
    settings = get_settings()
    if settings.rate_limit_enabled:
        # Also limit per email address, so nobody can flood one person's inbox from many IP addresses.
        limiter.hit(f"forgot-email:{payload.email.lower()}", 3, 3600)
    user = db.scalar(select(User).where(User.email == payload.email.lower()))
    if user is not None and user.is_active:
        token = create_password_reset_token(user.id, user.hashed_password)
        link = f"{settings.frontend_url.rstrip('/')}/reset-password?token={token}"
        subject, html, text = mailer.password_reset_email(user.full_name, link, settings.password_reset_expire_minutes)
        # Sent after the reply, so the page does not wait for the email service.
        background.add_task(mailer.send_email, user.email, subject, html, text)
    return MessageOut(message="If that email has an account, we have sent a link to reset the password.")


@router.post("/reset-password", response_model=MessageOut, dependencies=[Depends(limit("reset", 10, 3600))])
def reset_password(payload: ResetPassword, db: DbSession):
    invalid = HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="This reset link is invalid or has expired")
    decoded = read_password_reset_token(payload.token)
    if decoded is None:
        raise invalid
    user_id, fingerprint = decoded
    user = db.get(User, user_id)
    if user is None or not user.is_active or not password_matches_fingerprint(user.hashed_password, fingerprint):
        raise invalid
    user.hashed_password = hash_password(payload.password)
    db.commit()
    return MessageOut(message="Your password has been changed. You can now log in.")
