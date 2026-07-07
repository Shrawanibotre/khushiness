from datetime import datetime
from fastapi import APIRouter, Request, Depends, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlmodel import Session, select

from app.database import get_session
from app.templating import templates
from app.models import User, Couple, Challenge
from app.deps import current_user, current_couple

router = APIRouter()


@router.get("/challenges", response_class=HTMLResponse)
def challenges_page(
    request: Request,
    user: User = Depends(current_user),
    couple: Couple = Depends(current_couple),
    session: Session = Depends(get_session),
):
    all_items = session.exec(
        select(Challenge).where(Challenge.couple_id == couple.id).order_by(Challenge.created_at.desc())
    ).all()
    challenges = [c for c in all_items if c.kind == "challenge"]
    bucket = [c for c in all_items if c.kind == "bucket"]
    return templates.TemplateResponse(
        "challenges.html",
        {"request": request, "user": user, "couple": couple, "challenges": challenges, "bucket": bucket},
    )


@router.post("/challenges")
def challenges_create(
    kind: str = Form(...),
    title: str = Form(...),
    description: str = Form(""),
    couple: Couple = Depends(current_couple),
    session: Session = Depends(get_session),
):
    item = Challenge(couple_id=couple.id, kind=kind, title=title, description=description or None)
    session.add(item)
    session.commit()
    return RedirectResponse(url="/challenges", status_code=303)


@router.post("/challenges/{item_id}/toggle")
def challenges_toggle(
    item_id: str,
    couple: Couple = Depends(current_couple),
    session: Session = Depends(get_session),
):
    item = session.get(Challenge, item_id)
    if item and item.couple_id == couple.id:
        item.is_completed = not item.is_completed
        item.completed_at = datetime.utcnow() if item.is_completed else None
        session.add(item)
        session.commit()
    return RedirectResponse(url="/challenges", status_code=303)


@router.post("/challenges/{item_id}/edit")
def challenges_edit(
    item_id: str,
    title: str = Form(...),
    description: str = Form(""),
    couple: Couple = Depends(current_couple),
    session: Session = Depends(get_session),
):
    item = session.get(Challenge, item_id)
    if item and item.couple_id == couple.id:
        item.title = title
        item.description = description or None
        session.add(item)
        session.commit()
    return RedirectResponse(url="/challenges", status_code=303)


@router.post("/challenges/{item_id}/delete")
def challenges_delete(
    item_id: str,
    couple: Couple = Depends(current_couple),
    session: Session = Depends(get_session),
):
    item = session.get(Challenge, item_id)
    if item and item.couple_id == couple.id:
        session.delete(item)
        session.commit()
    return RedirectResponse(url="/challenges", status_code=303)
