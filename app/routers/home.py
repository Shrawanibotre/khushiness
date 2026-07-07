from datetime import date
from fastapi import APIRouter, Request, Depends, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlmodel import Session, select

from app.database import get_session
from app.templating import templates
from app.models import User, Couple, MoodLog
from app.deps import current_user, current_couple
from app.ai import assistant

router = APIRouter()

MOODS = ["🥰", "😌", "🥲", "😴", "🎉", "😤", "🤒", "🤩"]


@router.get("/", response_class=HTMLResponse)
def dashboard(
    request: Request,
    user: User = Depends(current_user),
    couple: Couple = Depends(current_couple),
    session: Session = Depends(get_session),
):
    days_together = None
    if couple.anniversary_date:
        days_together = (date.today() - couple.anniversary_date).days

    todays_moods = session.exec(
        select(MoodLog).where(MoodLog.couple_id == couple.id, MoodLog.logged_on == date.today())
    ).all()

    note = None
    if couple.anniversary_date is not None or todays_moods:
        try:
            note = assistant.daily_note(session, couple.id)
        except Exception:
            note = "Add your anniversary date and a few journal entries, and I'll start leaving you daily notes here."
    else:
        note = "Welcome home. Set your anniversary date and write your first journal entry to wake me up."

    return templates.TemplateResponse(
        "home.html",
        {
            "request": request, "user": user, "couple": couple,
            "days_together": days_together, "moods": MOODS,
            "todays_moods": todays_moods, "ai_note": note,
        },
    )


@router.post("/mood")
def log_mood(
    mood: str = Form(...),
    user: User = Depends(current_user),
    couple: Couple = Depends(current_couple),
    session: Session = Depends(get_session),
):
    session.add(MoodLog(user_id=user.id, couple_id=couple.id, mood=mood))
    session.commit()
    return RedirectResponse(url="/", status_code=303)


@router.post("/anniversary")
def set_anniversary(
    anniversary_date: date = Form(...),
    couple: Couple = Depends(current_couple),
    session: Session = Depends(get_session),
):
    couple.anniversary_date = anniversary_date
    session.add(couple)
    session.commit()
    return RedirectResponse(url="/", status_code=303)
