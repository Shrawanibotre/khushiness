from datetime import datetime
from fastapi import APIRouter, Request, Depends, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlmodel import Session, select

from app.database import get_session
from app.templating import templates
from app.models import User, Couple, Letter
from app.deps import current_user, current_couple
from app.ai import assistant

router = APIRouter()


@router.get("/letters", response_class=HTMLResponse)
def letters_page(
    request: Request,
    user: User = Depends(current_user),
    couple: Couple = Depends(current_couple),
    session: Session = Depends(get_session),
):
    letters = session.exec(
        select(Letter).where(Letter.couple_id == couple.id).order_by(Letter.created_at.desc())
    ).all()
    return templates.TemplateResponse(
        "letters.html", {"request": request, "user": user, "couple": couple, "letters": letters}
    )


@router.post("/letters")
def letters_create(
    trigger_label: str = Form(...),
    body: str = Form(...),
    user: User = Depends(current_user),
    couple: Couple = Depends(current_couple),
    session: Session = Depends(get_session),
):
    letter = Letter(couple_id=couple.id, author_id=user.id, trigger_label=trigger_label, body=body)
    session.add(letter)
    session.commit()
    return RedirectResponse(url="/letters", status_code=303)


@router.post("/letters/{letter_id}/open")
def letters_open(
    letter_id: str,
    couple: Couple = Depends(current_couple),
    session: Session = Depends(get_session),
):
    letter = session.get(Letter, letter_id)
    if letter and letter.couple_id == couple.id and letter.is_sealed:
        letter.is_sealed = False
        letter.opened_at = datetime.utcnow()
        session.add(letter)
        session.commit()
        try:
            assistant.index_text(session, couple.id, "letter", letter.id, f"{letter.trigger_label}: {letter.body}")
        except Exception:
            pass
    return RedirectResponse(url="/letters", status_code=303)


@router.post("/letters/{letter_id}/edit")
def letters_edit(
    letter_id: str,
    trigger_label: str = Form(...),
    body: str = Form(...),
    couple: Couple = Depends(current_couple),
    session: Session = Depends(get_session),
):
    letter = session.get(Letter, letter_id)
    if letter and letter.couple_id == couple.id:
        letter.trigger_label = trigger_label
        letter.body = body
        session.add(letter)
        session.commit()
    return RedirectResponse(url="/letters", status_code=303)


@router.post("/letters/{letter_id}/delete")
def letters_delete(
    letter_id: str,
    couple: Couple = Depends(current_couple),
    session: Session = Depends(get_session),
):
    letter = session.get(Letter, letter_id)
    if letter and letter.couple_id == couple.id:
        session.delete(letter)
        session.commit()
    return RedirectResponse(url="/letters", status_code=303)
