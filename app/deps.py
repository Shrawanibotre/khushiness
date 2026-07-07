from fastapi import Request, Depends, HTTPException
from fastapi.responses import RedirectResponse
from sqlmodel import Session

from app.database import get_session
from app.auth import get_current_user
from app.models import User, Couple


class RedirectException(Exception):
    """Raised to bail out of a route into a redirect (e.g. not logged in)."""
    def __init__(self, url: str):
        self.url = url


def current_user(request: Request, session: Session = Depends(get_session)) -> User:
    user = get_current_user(request, session)
    if not user:
        raise RedirectException("/login")
    return user


def current_couple(user: User = Depends(current_user), session: Session = Depends(get_session)) -> Couple:
    if not user.couple_id:
        raise RedirectException("/pair")
    couple = session.get(Couple, user.couple_id)
    if not couple:
        raise RedirectException("/pair")
    return couple
