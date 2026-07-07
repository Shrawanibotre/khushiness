from fastapi import APIRouter, Request, Depends, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlmodel import Session, select

from app.database import get_session
from app.templating import templates
from app.models import User, Couple, SurpriseIdea
from app.deps import current_user, current_couple
from app.ai import assistant

router = APIRouter()


@router.get("/surprises", response_class=HTMLResponse)
def surprises_page(
    request: Request,
    user: User = Depends(current_user),
    couple: Couple = Depends(current_couple),
    session: Session = Depends(get_session),
):
    ideas = session.exec(
        select(SurpriseIdea).where(SurpriseIdea.couple_id == couple.id).order_by(SurpriseIdea.created_at.desc())
    ).all()
    return templates.TemplateResponse(
        "surprises.html", {"request": request, "user": user, "couple": couple, "ideas": ideas}
    )


@router.post("/surprises/generate")
def surprises_generate(
    couple: Couple = Depends(current_couple),
    session: Session = Depends(get_session),
):
    try:
        ideas = assistant.generate_surprise_ideas(session, couple.id, count=3)
    except Exception:
        ideas = ["Cook each other's comfort food and swap playlists for the evening."]
    for title in ideas:
        session.add(SurpriseIdea(couple_id=couple.id, title=title, source="ai"))
    session.commit()
    return RedirectResponse(url="/surprises", status_code=303)


@router.post("/surprises/manual")
def surprises_add_manual(
    title: str = Form(...),
    description: str = Form(""),
    couple: Couple = Depends(current_couple),
    session: Session = Depends(get_session),
):
    session.add(SurpriseIdea(couple_id=couple.id, title=title, description=description or None, source="manual"))
    session.commit()
    return RedirectResponse(url="/surprises", status_code=303)


@router.post("/surprises/{idea_id}/use")
def surprises_mark_used(
    idea_id: str,
    couple: Couple = Depends(current_couple),
    session: Session = Depends(get_session),
):
    idea = session.get(SurpriseIdea, idea_id)
    if idea and idea.couple_id == couple.id:
        idea.is_used = not idea.is_used
        session.add(idea)
        session.commit()
    return RedirectResponse(url="/surprises", status_code=303)


@router.post("/surprises/{idea_id}/edit")
def surprises_edit(
    idea_id: str,
    title: str = Form(...),
    description: str = Form(""),
    couple: Couple = Depends(current_couple),
    session: Session = Depends(get_session),
):
    idea = session.get(SurpriseIdea, idea_id)
    if idea and idea.couple_id == couple.id:
        idea.title = title
        idea.description = description or None
        session.add(idea)
        session.commit()
    return RedirectResponse(url="/surprises", status_code=303)


@router.post("/surprises/{idea_id}/delete")
def surprises_delete(
    idea_id: str,
    couple: Couple = Depends(current_couple),
    session: Session = Depends(get_session),
):
    idea = session.get(SurpriseIdea, idea_id)
    if idea and idea.couple_id == couple.id:
        session.delete(idea)
        session.commit()
    return RedirectResponse(url="/surprises", status_code=303)
