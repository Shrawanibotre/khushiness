import os
from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.database import init_db
from app.deps import RedirectException
from app.routers import auth, home, journal, memory_map, challenges, letters, surprises, chat

app = FastAPI(title="Khushiness")

STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.on_event("startup")
def on_startup():
    init_db()


@app.exception_handler(RedirectException)
async def redirect_exception_handler(request: Request, exc: RedirectException):
    return RedirectResponse(url=exc.url, status_code=303)


app.include_router(auth.router)
app.include_router(home.router)
app.include_router(journal.router)
app.include_router(memory_map.router)
app.include_router(challenges.router)
app.include_router(letters.router)
app.include_router(surprises.router)
app.include_router(chat.router)


@app.get("/health")
def health():
    """Lightweight health endpoint to help verify environment on Vercel.

    Returns presence booleans for critical env vars and a hint about the DB.
    This is safe to expose in production as it does not reveal secret values.
    """
    from app.config import settings

    gemini_present = bool(settings.GEMINI_API_KEY)
    secret_present = bool(settings.SECRET_KEY and settings.SECRET_KEY != "dev-only-insecure-secret")
    db_url = settings.DATABASE_URL or ""
    db_type = "sqlite" if db_url.startswith("sqlite") else ("postgres" if db_url.startswith("postgres") else "unknown")

    return JSONResponse({
        "gemini_key_present": gemini_present,
        "secret_key_present": secret_present,
        "database_type": db_type,
        "advice": (
            "Set GEMINI_API_KEY in Vercel project settings and use a hosted Postgres \n"
            "(Vercel Postgres/Neon/Supabase) instead of SQLite for production."
        ),
    })
