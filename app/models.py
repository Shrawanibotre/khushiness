import uuid
from datetime import datetime, date
from typing import Optional
from sqlmodel import SQLModel, Field


def new_id() -> str:
    return uuid.uuid4().hex


class Couple(SQLModel, table=True):
    id: str = Field(default_factory=new_id, primary_key=True)
    name: str = "Our Home"
    invite_code: str = Field(default_factory=lambda: uuid.uuid4().hex[:8].upper(), index=True)
    anniversary_date: Optional[date] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


class User(SQLModel, table=True):
    id: str = Field(default_factory=new_id, primary_key=True)
    name: str
    email: str = Field(index=True, unique=True)
    password_hash: str
    couple_id: Optional[str] = Field(default=None, foreign_key="couple.id", index=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class MoodLog(SQLModel, table=True):
    id: str = Field(default_factory=new_id, primary_key=True)
    user_id: str = Field(foreign_key="user.id", index=True)
    couple_id: str = Field(foreign_key="couple.id", index=True)
    mood: str  # emoji or short label
    note: Optional[str] = None
    logged_on: date = Field(default_factory=date.today, index=True)


class JournalEntry(SQLModel, table=True):
    id: str = Field(default_factory=new_id, primary_key=True)
    couple_id: str = Field(foreign_key="couple.id", index=True)
    author_id: str = Field(foreign_key="user.id")
    title: str
    body: str
    ai_summary: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


class Memory(SQLModel, table=True):
    """A pin on the shared memory map."""
    id: str = Field(default_factory=new_id, primary_key=True)
    couple_id: str = Field(foreign_key="couple.id", index=True)
    author_id: str = Field(foreign_key="user.id")
    place_name: str
    lat: float
    lng: float
    note: Optional[str] = None
    photo_url: Optional[str] = None
    visited_on: Optional[date] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


class Challenge(SQLModel, table=True):
    """Used for both couple challenges and bucket-list items (kind distinguishes them)."""
    id: str = Field(default_factory=new_id, primary_key=True)
    couple_id: str = Field(foreign_key="couple.id", index=True)
    kind: str = Field(default="challenge")  # "challenge" | "bucket"
    title: str
    description: Optional[str] = None
    is_completed: bool = False
    completed_at: Optional[datetime] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


class Letter(SQLModel, table=True):
    """An 'Open When...' letter."""
    id: str = Field(default_factory=new_id, primary_key=True)
    couple_id: str = Field(foreign_key="couple.id", index=True)
    author_id: str = Field(foreign_key="user.id")
    trigger_label: str  # e.g. "Open when you miss me"
    body: str
    is_sealed: bool = True
    opened_at: Optional[datetime] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


class SurpriseIdea(SQLModel, table=True):
    id: str = Field(default_factory=new_id, primary_key=True)
    couple_id: str = Field(foreign_key="couple.id", index=True)
    title: str
    description: Optional[str] = None
    source: str = "ai"  # "ai" | "manual"
    is_used: bool = False
    week_of: date = Field(default_factory=date.today)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class ChatMessage(SQLModel, table=True):
    """History for the AI assistant, per couple."""
    id: str = Field(default_factory=new_id, primary_key=True)
    couple_id: str = Field(foreign_key="couple.id", index=True)
    role: str  # "user" | "assistant"
    content: str
    created_at: datetime = Field(default_factory=datetime.utcnow)


class MemoryEmbedding(SQLModel, table=True):
    """
    Lightweight RAG index: one row per embeddable piece of couple content
    (journal entry, memory, letter). Vector stored as comma-joined floats
    so this works on plain SQLite/Postgres with no extra extensions.
    Swap for pgvector later if you outgrow cosine-in-Python.
    """
    id: str = Field(default_factory=new_id, primary_key=True)
    couple_id: str = Field(foreign_key="couple.id", index=True)
    source_type: str  # "journal" | "memory" | "letter"
    source_id: str
    text: str
    vector: str  # comma-separated floats
    created_at: datetime = Field(default_factory=datetime.utcnow)
