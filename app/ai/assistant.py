from typing import List, Optional
import httpx
from sqlmodel import Session, select

from app.config import settings
from app.models import MemoryEmbedding, ChatMessage, JournalEntry, Memory, Letter
from app.ai.embeddings import get_embedding, cosine_similarity, vector_to_str, str_to_vector

GEMINI_BASE = "https://generativelanguage.googleapis.com/v1beta/models"


class GeminiError(RuntimeError):
    pass


def _generate(system_prompt: str, contents: List[dict], max_tokens: int = 500, temperature: float = 0.9) -> str:
    """Call Gemini's generateContent endpoint and return the plain text reply."""
    if not settings.GEMINI_API_KEY:
        raise GeminiError(
            "GEMINI_API_KEY is not set. "
            "Set GEMINI_API_KEY in your .env file or environment variables and restart the app."
        )

    url = f"{GEMINI_BASE}/{settings.GEMINI_MODEL}:generateContent"
    payload = {
        "system_instruction": {"parts": [{"text": system_prompt}]},
        "contents": contents,
        "generationConfig": {"maxOutputTokens": max_tokens, "temperature": temperature},
    }
    resp = httpx.post(
        url,
        params={"key": settings.GEMINI_API_KEY},
        json=payload,
        timeout=30,
    )
    resp.raise_for_status()
    data = resp.json()

    candidates = data.get("candidates") or []
    if not candidates:
        # Most likely blocked by a safety filter - surface something honest.
        reason = data.get("promptFeedback", {}).get("blockReason", "no response")
        raise GeminiError(f"Gemini returned no candidates ({reason})")

    parts = candidates[0].get("content", {}).get("parts", [])
    text = "".join(p.get("text", "") for p in parts).strip()
    if not text:
        raise GeminiError("Gemini returned an empty response")
    return text


def index_text(session: Session, couple_id: str, source_type: str, source_id: str, text: str) -> None:
    """Embed a piece of couple content and store it for later retrieval."""
    vec = get_embedding(text)
    row = MemoryEmbedding(
        couple_id=couple_id,
        source_type=source_type,
        source_id=source_id,
        text=text,
        vector=vector_to_str(vec),
    )
    session.add(row)
    session.commit()


def retrieve_context(session: Session, couple_id: str, query: str, top_k: int = 5) -> List[str]:
    """Naive but effective RAG: embed the query, cosine-rank stored memories."""
    query_vec = get_embedding(query)
    rows = session.exec(
        select(MemoryEmbedding).where(MemoryEmbedding.couple_id == couple_id)
    ).all()
    scored = []
    for row in rows:
        score = cosine_similarity(query_vec, str_to_vector(row.vector))
        scored.append((score, row))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [f"[{r.source_type}] {r.text}" for _, r in scored[:top_k]]


ASSISTANT_SYSTEM_PROMPT = """You are the AI who lives inside Khushiness, a couple's shared \
private home. You have access to snippets pulled from their journal, memory map, and \
letters below - use them to sound like you actually know this relationship, but never \
invent details that weren't given to you. Be warm, specific, a little playful, and brief \
(2-5 sentences unless asked for more). You are not a therapist and you don't diagnose \
anything; if something sounds like real distress, gently suggest they talk to each other \
or a professional, and keep the rest of your tone light and caring."""


def chat(session: Session, couple_id: str, user_message: str) -> str:
    context_snippets = retrieve_context(session, couple_id, user_message)
    context_block = "\n".join(context_snippets) if context_snippets else "(no shared memories stored yet)"

    history = session.exec(
        select(ChatMessage)
        .where(ChatMessage.couple_id == couple_id)
        .order_by(ChatMessage.created_at.desc())
        .limit(10)
    ).all()
    history = list(reversed(history))

    # Gemini uses "model" instead of "assistant" for the AI turn role.
    contents = [
        {"role": "model" if m.role == "assistant" else "user", "parts": [{"text": m.content}]}
        for m in history
    ]
    contents.append({
        "role": "user",
        "parts": [{"text": f"Relevant shared memories:\n{context_block}\n\nMessage: {user_message}"}],
    })

    reply = _generate(ASSISTANT_SYSTEM_PROMPT, contents, max_tokens=500)

    session.add(ChatMessage(couple_id=couple_id, role="user", content=user_message))
    session.add(ChatMessage(couple_id=couple_id, role="assistant", content=reply))
    session.commit()
    return reply


def summarize_journal_entry(text: str) -> str:
    return _generate(
        "Summarize this couple's journal entry in one warm, specific sentence. "
        "No preamble, just the sentence.",
        [{"role": "user", "parts": [{"text": text}]}],
        max_tokens=100,
        temperature=0.6,
    )


def daily_note(session: Session, couple_id: str) -> str:
    """A short AI note for the home screen, grounded in recent shared memories."""
    context_snippets = retrieve_context(session, couple_id, "recent relationship highlights", top_k=4)
    context_block = "\n".join(context_snippets) if context_snippets else "(no shared memories stored yet)"
    return _generate(
        "Write one short, warm 'note for today' (max 2 sentences) for a couple, "
        "based on the memory snippets given. If there are none, write something "
        "gentle and general about starting their shared journal. No preamble.",
        [{"role": "user", "parts": [{"text": context_block}]}],
        max_tokens=120,
        temperature=0.8,
    )


def generate_surprise_ideas(session: Session, couple_id: str, count: int = 3) -> List[str]:
    context_snippets = retrieve_context(session, couple_id, "things we both enjoy doing together", top_k=5)
    context_block = "\n".join(context_snippets) if context_snippets else "(no shared memories stored yet)"
    text = _generate(
        f"Suggest exactly {count} small, specific surprise/date ideas for this couple, "
        "grounded in the memory snippets if any are given. One idea per line, no numbering, "
        "no preamble, each under 20 words.",
        [{"role": "user", "parts": [{"text": context_block}]}],
        max_tokens=300,
        temperature=1.0,
    )
    return [line.strip("-• ").strip() for line in text.splitlines() if line.strip()][:count]
