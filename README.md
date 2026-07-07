# Khushiness 🏠

A shared digital home for two people — not a social app, a cozy apartment you both visit every day.

Pure Python end to end. No Node, no build step, no JS you have to write yourself.

## What's inside

| Room | Route | What it does |
|---|---|---|
| 🏠 Home | `/` | Countdown since your anniversary, today's AI note, mood check-in |
| 📖 Journal | `/journal` | Shared entries, auto-summarized by Gemini |
| 🗺️ Memory Map | `/map` | Pins for every place you've been (with photos), plotted with pure CSS (no map JS library) |
| 🎯 Challenges & Bucket List | `/challenges` | Weekly dares + someday dreams, checkable |
| 💌 Open When... | `/letters` | Sealed letters, opened on your terms |
| 🤖 Assistant | `/assistant` | Chats with you, grounded in your journal/map/letters via RAG |
| 🎁 Surprises | `/surprises` | Gemini generates date ideas from what you two actually like |

## How it's built (and why there's no Node/JS to write)

- **Backend + frontend in one**: FastAPI serves server-rendered Jinja2 HTML templates. Every page is real HTML from Python — no separate frontend build.
- **Interactivity without writing JS**: [HTMX](https://htmx.org) and [Alpine.js](https://alpinejs.dev) are loaded from a CDN as plain `<script>` tags in `base.html`. You drive them with HTML attributes (`hx-post`, `hx-target`, etc.) — that's the only "JavaScript" in the whole project, and you never touch a `.js` file.
- **Database**: [SQLModel](https://sqlmodel.tiangolo.com) (SQLAlchemy + Pydantic) — models in `app/models.py`, plain Python classes.
- **Auth**: cookie-based sessions, `passlib`/`bcrypt` for password hashing. No third-party auth provider needed to start.
- **AI**: Google's Gemini API powers the assistant, daily notes, journal summaries, and surprise ideas (`app/ai/assistant.py`), called directly over REST via `httpx` — no extra SDK needed. Get a key at https://aistudio.google.com/apikey.
- **Semantic search / RAG**: journal entries, memories, and opened letters get embedded and stored in `MemoryEmbedding` (`app/ai/embeddings.py`). The assistant retrieves the most relevant snippets by cosine similarity before answering — a from-scratch RAG pipeline in plain Python, no vector DB required to start. Uses Gemini's `text-embedding-004` (same `GEMINI_API_KEY`); otherwise falls back to a small deterministic local embedding so search works immediately with zero extra signups.
- **Photos**: Memory Map pins can carry a photo. Uploads are converted to a base64 data-URI and stored straight in the database (`Memory.photo_url`) — works out of the box, including on stateless serverless deployments, no S3/R2 setup required to get going.
- **Edit & delete everywhere**: journal entries, memory pins, challenges/bucket items, letters, and surprise ideas can all be edited in place or deleted, not just created.
- **Deployment**: Vercel's Python runtime (`@vercel/python`) via `vercel.json` and `api/index.py` — no Node build step at all.

## File structure

```
khushiness/
├── api/
│   └── index.py            # Vercel entrypoint (re-exports the FastAPI app)
├── app/
│   ├── main.py              # FastAPI app, router wiring, startup
│   ├── config.py             # Settings from environment variables
│   ├── database.py           # SQLModel engine/session
│   ├── models.py              # User, Couple, JournalEntry, Memory, Challenge, Letter, SurpriseIdea, ChatMessage, MemoryEmbedding
│   ├── auth.py                 # Password hashing + session cookies
│   ├── deps.py                  # current_user / current_couple FastAPI dependencies
│   ├── templating.py             # Shared Jinja2Templates instance
│   ├── ai/
│   │   ├── assistant.py           # Gemini chat, daily notes, summaries, surprise ideas
│   │   └── embeddings.py           # Embedding + cosine similarity for RAG
│   ├── routers/
│   │   ├── auth.py                 # register / login / logout / pair
│   │   ├── home.py                  # dashboard, mood, anniversary
│   │   ├── journal.py                # journal CRUD
│   │   ├── memory_map.py              # memory map CRUD
│   │   ├── challenges.py               # challenges + bucket list
│   │   ├── letters.py                   # open-when letters
│   │   ├── surprises.py                  # AI surprise ideas
│   │   └── chat.py                        # assistant chat endpoint (HTMX)
│   ├── templates/
│   │   ├── base.html                       # layout, nav "hallway", fonts, htmx/alpine includes
│   │   ├── home.html, journal.html, memory_map.html,
│   │   │   challenges.html, letters.html, surprises.html, assistant.html
│   │   ├── auth/ (login.html, register.html, pair.html)
│   │   └── partials/chat_messages.html      # HTMX-swapped chat bubbles
│   └── static/
│       └── css/style.css                     # full design system
├── requirements.txt
├── vercel.json
├── .env.example
└── README.md
```

## Run it locally

```bash
cd khushiness
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # then fill in SECRET_KEY and GEMINI_API_KEY
uvicorn app.main:app --reload
```

Visit `http://localhost:8000/register` to create your home, then share the invite code (find it at `/pair` or ask your partner to grab it) with your partner so they can join the same couple.

## Deploying to Vercel

1. Push this folder to a GitHub repo.
2. Import it in Vercel — it will detect `vercel.json` and use the Python runtime automatically. No build command needed.
3. Set environment variables in Vercel's project settings: `SECRET_KEY`, `GEMINI_API_KEY`, and `DATABASE_URL`.
4. **Important**: Vercel's Python functions are serverless and stateless — a local SQLite file will not persist between requests. For production, point `DATABASE_URL` at a hosted Postgres database (Vercel Postgres, Neon, or Supabase all work with SQLModel/SQLAlchemy unchanged — just swap the connection string). Photos are stored as base64 in the same database, so they persist right along with everything else.

## Where to add complexity next

This is intentionally a clean, working scaffold, not a finished product. Natural next steps once you're ready:
- Swap SQLite for Postgres + add Alembic migrations
- Real cloud storage for photos (S3/R2) instead of base64-in-DB, once photo volume grows
- A real weather call for the home screen (Open-Meteo needs no API key)
- Push notifications for "open when" letters and weekly surprises
- Rate-limit the AI assistant per couple to control API costs
