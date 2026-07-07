import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    SECRET_KEY: str = os.getenv("SECRET_KEY", "dev-only-insecure-secret")
    DATABASE_URL: str = os.getenv("DATABASE_URL", "postgresql://postgres.sfazdmauyloochgpijaj:Purandar%401234567.@aws-1-ap-southeast-1.pooler.supabase.com:6543/postgres")

    # AI provider - Khushiness talks to Google's Gemini API.
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "AQ.Ab8RN6IAT_aQUgnmaE7qTHF3kP3wjDdBk0jUwe4Aid6Qn5ra8A")
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    GEMINI_EMBED_MODEL: str = os.getenv("GEMINI_EMBED_MODEL", "text-embedding-004")

    APP_NAME: str = "Khushiness"
    SESSION_COOKIE_NAME: str = "khushiness_session"

    # Photos are stored inline as base64 data-URIs in SQLite/Postgres so they
    # work out of the box on serverless (no filesystem, no S3 setup needed).
    MAX_PHOTO_BYTES: int = 4 * 1024 * 1024  # 4 MB


settings = Settings()
