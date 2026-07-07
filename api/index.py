import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.main import app  # noqa: E402

# Vercel's @vercel/python builder looks for an ASGI-compatible `app` object.
