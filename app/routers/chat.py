import logging
import httpx
from fastapi import APIRouter, Request, Depends, Form
from fastapi.responses import HTMLResponse
from sqlmodel import Session, select

from app.database import get_session
from app.templating import templates
from app.models import User, Couple, ChatMessage
from app.deps import current_user, current_couple
from app.ai import assistant

router = APIRouter()
logger = logging.getLogger("khushiness.assistant")


@router.get("/assistant", response_class=HTMLResponse)
def assistant_page(
    request: Request,
    user: User = Depends(current_user),
    couple: Couple = Depends(current_couple),
    session: Session = Depends(get_session),
):
    history = session.exec(
        select(ChatMessage).where(ChatMessage.couple_id == couple.id).order_by(ChatMessage.created_at)
    ).all()
    return templates.TemplateResponse(
        "assistant.html", {"request": request, "user": user, "couple": couple, "history": history}
    )


@router.post("/assistant/message", response_class=HTMLResponse)
def assistant_message(
    request: Request,
    message: str = Form(...),
    couple: Couple = Depends(current_couple),
    session: Session = Depends(get_session),
):
    try:
        reply = assistant.chat(session, couple.id, message)
    except assistant.GeminiError as exc:
        logger.exception("Gemini call failed")
        reply = (
            "The AI assistant is not configured because GEMINI_API_KEY is missing. "
            "Add GEMINI_API_KEY to your .env file or environment variables and restart."
        )
        session.add(ChatMessage(couple_id=couple.id, role="user", content=message))
        session.add(ChatMessage(couple_id=couple.id, role="assistant", content=reply))
        session.commit()
    except Exception as exc:
        # Log the real cause to the server console - the generic message shown
        # in the chat bubble isn't enough to debug a bad/missing key, a wrong
        # model name, or a blocked response. Check your terminal for this line.
        logger.exception("Gemini call failed")

        detail = str(exc)
        if isinstance(exc, httpx.HTTPStatusError):
            # Gemini's error body usually explains exactly what's wrong
            # (invalid key, model not found, quota, etc).
            detail = f"HTTP {exc.response.status_code}: {exc.response.text[:300]}"

        reply = (
            "I couldn't reach my brain just now. Check the server terminal for the "
            f"real error - short version: {detail[:200]}"
        )
        session.add(ChatMessage(couple_id=couple.id, role="user", content=message))
        session.add(ChatMessage(couple_id=couple.id, role="assistant", content=reply))
        session.commit()

    history = session.exec(
        select(ChatMessage).where(ChatMessage.couple_id == couple.id).order_by(ChatMessage.created_at)
    ).all()
    # Return just the message list partial - HTMX swaps it into the page.
    return templates.TemplateResponse(
        "partials/chat_messages.html", {"request": request, "history": history}
    )