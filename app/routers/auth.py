from fastapi import APIRouter, Request, Depends, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlmodel import Session, select

from app.database import get_session
from app.config import settings
from app.templating import templates
from app.models import User, Couple
from app.auth import hash_password, verify_password, create_session_cookie
from app.deps import current_user

router = APIRouter()


@router.get("/register", response_class=HTMLResponse)
def register_page(request: Request):
    return templates.TemplateResponse("auth/register.html", {"request": request, "error": None})


@router.post("/register", response_class=HTMLResponse)
def register_submit(
    request: Request,
    name: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    invite_code: str = Form(""),
    session: Session = Depends(get_session),
):
    existing = session.exec(select(User).where(User.email == email)).first()
    if existing:
        return templates.TemplateResponse(
            "auth/register.html",
            {"request": request, "error": "That email already has a home here. Try logging in instead."},
        )

    couple = None
    if invite_code.strip():
        couple = session.exec(select(Couple).where(Couple.invite_code == invite_code.strip().upper())).first()
        if not couple:
            return templates.TemplateResponse(
                "auth/register.html",
                {"request": request, "error": "That invite code doesn't match any home yet."},
            )
    else:
        couple = Couple(name=f"{name}'s Home")
        session.add(couple)
        session.commit()
        session.refresh(couple)

    user = User(name=name, email=email, password_hash=hash_password(password), couple_id=couple.id)
    session.add(user)
    session.commit()
    session.refresh(user)

    response = RedirectResponse(url="/", status_code=303)
    response.set_cookie(
        settings.SESSION_COOKIE_NAME, create_session_cookie(user.id),
        httponly=True, samesite="lax", max_age=60 * 60 * 24 * 30,
    )
    return response


@router.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    return templates.TemplateResponse("auth/login.html", {"request": request, "error": None})


@router.post("/login", response_class=HTMLResponse)
def login_submit(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
    session: Session = Depends(get_session),
):
    user = session.exec(select(User).where(User.email == email)).first()
    if not user or not verify_password(password, user.password_hash):
        return templates.TemplateResponse(
            "auth/login.html", {"request": request, "error": "That email/password combination doesn't match."}
        )
    response = RedirectResponse(url="/", status_code=303)
    response.set_cookie(
        settings.SESSION_COOKIE_NAME, create_session_cookie(user.id),
        httponly=True, samesite="lax", max_age=60 * 60 * 24 * 30,
    )
    return response


@router.get("/logout")
def logout():
    response = RedirectResponse(url="/login", status_code=303)
    response.delete_cookie(settings.SESSION_COOKIE_NAME)
    return response


@router.get("/pair", response_class=HTMLResponse)
def pair_page(request: Request, user: User = Depends(current_user), session: Session = Depends(get_session)):
    couple = session.get(Couple, user.couple_id) if user.couple_id else None
    return templates.TemplateResponse("auth/pair.html", {"request": request, "user": user, "couple": couple})
