from sqlmodel import SQLModel, create_engine, Session
from app.config import settings

connect_args = {"check_same_thread": False} if settings.DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(settings.DATABASE_URL, echo=False, connect_args=connect_args)


def init_db() -> None:
    """Create tables if they don't exist yet. Call once on startup."""
    try:
        SQLModel.metadata.create_all(engine)
    except Exception as exc:
        # Provide a clearer, actionable error message in logs for common
        # serverless misconfiguration (attempting to use SQLite on Vercel).
        import logging

        logger = logging.getLogger("khushiness.database")
        logger.exception("Failed to initialize database: %s", exc)

        if settings.DATABASE_URL.startswith("sqlite"):
            raise RuntimeError(
                "Failed to initialize SQLite database. "
                "On serverless platforms (Vercel) the filesystem is ephemeral or read-only. "
                "Set `DATABASE_URL` to a hosted Postgres (Vercel Postgres / Neon / Supabase) "
                "in your environment variables and redeploy."
            ) from exc
        raise


def get_session():
    with Session(engine) as session:
        yield session
