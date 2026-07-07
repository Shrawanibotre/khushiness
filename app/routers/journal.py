from fastapi import APIRouter, Request, Depends, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlmodel import Session, select

from app.database import get_session
from app.templating import templates
from app.models import User, Couple, JournalEntry
from app.deps import current_user, current_couple
from app.ai import assistant

router = APIRouter()


@router.get("/journal", response_class=HTMLResponse)
def journal_list(
    request: Request,
    user: User = Depends(current_user),
    couple: Couple = Depends(current_couple),
    session: Session = Depends(get_session),
):
    entries = session.exec(
        select(JournalEntry).where(JournalEntry.couple_id == couple.id).order_by(JournalEntry.created_at.desc())
    ).all()
    return templates.TemplateResponse(
        "journal.html", {"request": request, "user": user, "couple": couple, "entries": entries}
    )


@router.post("/journal")
def journal_create(
    title: str = Form(...),
    body: str = Form(...),
    user: User = Depends(current_user),
    couple: Couple = Depends(current_couple),
    session: Session = Depends(get_session),
):
    entry = JournalEntry(couple_id=couple.id, author_id=user.id, title=title, body=body)
    try:
        entry.ai_summary = assistant.summarize_journal_entry(f"{title}\n{body}")
    except Exception:
        entry.ai_summary = None
    session.add(entry)
    session.commit()
    session.refresh(entry)

    try:
        assistant.index_text(session, couple.id, "journal", entry.id, f"{title}: {body}")
    except Exception:
        pass

    return RedirectResponse(url="/journal", status_code=303)


@router.post("/journal/{entry_id}/edit")
def journal_edit(
    entry_id: str,
    title: str = Form(...),
    body: str = Form(...),
    couple: Couple = Depends(current_couple),
    session: Session = Depends(get_session),
):
    entry = session.get(JournalEntry, entry_id)
    if not entry or entry.couple_id != couple.id:
        return RedirectResponse(url="/journal", status_code=303)

    entry.title = title
    entry.body = body
    try:
        entry.ai_summary = assistant.summarize_journal_entry(f"{title}\n{body}")
    except Exception:
        pass
    session.add(entry)
    session.commit()
    return RedirectResponse(url="/journal", status_code=303)


@router.post("/journal/{entry_id}/delete")
def journal_delete(
    entry_id: str,
    couple: Couple = Depends(current_couple),
    session: Session = Depends(get_session),
):
    entry = session.get(JournalEntry, entry_id)
    if entry and entry.couple_id == couple.id:
        session.delete(entry)
        session.commit()
    return RedirectResponse(url="/journal", status_code=303)
