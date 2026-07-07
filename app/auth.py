from typing import Optional
from fastapi import Request
from itsdangerous import URLSafeSerializer, BadSignature
from passlib.context import CryptContext
from sqlmodel import Session, select

from app.config import settings
from app.models import User

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
serializer = URLSafeSerializer(settings.SECRET_KEY, salt="khushiness-session")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return pwd_context.verify(password, password_hash)


def create_session_cookie(user_id: str) -> str:
    return serializer.dumps({"user_id": user_id})


def read_session_cookie(cookie_value: str) -> Optional[str]:
    try:
        data = serializer.loads(cookie_value)
        return data.get("user_id")
    except BadSignature:
        return None


def get_current_user(request: Request, session: Session) -> Optional[User]:
    cookie_value = request.cookies.get(settings.SESSION_COOKIE_NAME)
    if not cookie_value:
        return None
    user_id = read_session_cookie(cookie_value)
    if not user_id:
        return None
    return session.get(User, user_id)
