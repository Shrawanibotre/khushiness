import base64
from fastapi import APIRouter, Request, Depends, Form, File, UploadFile, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlmodel import Session, select
from typing import Optional
from datetime import date

from app.config import settings
from app.database import get_session
from app.templating import templates
from app.models import User, Couple, Memory
from app.deps import current_user, current_couple
from app.ai import assistant

router = APIRouter()


def project(lat: float, lng: float) -> tuple[float, float]:
    """Equirectangular projection of lat/lng onto a 0-100% panel for the CSS map."""
    x = (lng + 180) / 360 * 100
    y = (90 - lat) / 180 * 100
    return round(x, 2), round(y, 2)


async def _photo_data_uri(photo: Optional[UploadFile]) -> Optional[str]:
    """Read an uploaded image and turn it into a base64 data-URI so it can be
    stored straight in the database - no filesystem/S3 needed to get going,
    and it survives Vercel's stateless serverless functions."""
    if photo is None or not photo.filename:
        return None
    content_type = photo.content_type or "image/jpeg"
    if not content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="That file isn't an image.")
    raw = await photo.read()
    if len(raw) > settings.MAX_PHOTO_BYTES:
        raise HTTPException(status_code=400, detail="That photo is too large (max 4 MB).")
    encoded = base64.b64encode(raw).decode("ascii")
    return f"data:{content_type};base64,{encoded}"


@router.get("/map", response_class=HTMLResponse)
def map_page(
    request: Request,
    user: User = Depends(current_user),
    couple: Couple = Depends(current_couple),
    session: Session = Depends(get_session),
):
    memories = session.exec(
        select(Memory).where(Memory.couple_id == couple.id).order_by(Memory.created_at.desc())
    ).all()
    pins = [{"memory": m, "x": project(m.lat, m.lng)[0], "y": project(m.lat, m.lng)[1]} for m in memories]
    return templates.TemplateResponse(
        "memory_map.html", {"request": request, "user": user, "couple": couple, "pins": pins}
    )


@router.post("/map")
async def map_create(
    place_name: str = Form(...),
    lat: float = Form(...),
    lng: float = Form(...),
    note: str = Form(""),
    visited_on: Optional[date] = Form(None),
    photo: Optional[UploadFile] = File(None),
    user: User = Depends(current_user),
    couple: Couple = Depends(current_couple),
    session: Session = Depends(get_session),
):
    photo_url = await _photo_data_uri(photo)
    memory = Memory(
        couple_id=couple.id, author_id=user.id, place_name=place_name,
        lat=lat, lng=lng, note=note or None, visited_on=visited_on, photo_url=photo_url,
    )
    session.add(memory)
    session.commit()
    session.refresh(memory)
    try:
        assistant.index_text(session, couple.id, "memory", memory.id, f"{place_name}: {note}")
    except Exception:
        pass
    return RedirectResponse(url="/map", status_code=303)


@router.post("/map/{memory_id}/edit")
async def map_edit(
    memory_id: str,
    place_name: str = Form(...),
    lat: float = Form(...),
    lng: float = Form(...),
    note: str = Form(""),
    visited_on: Optional[date] = Form(None),
    remove_photo: Optional[str] = Form(None),
    photo: Optional[UploadFile] = File(None),
    couple: Couple = Depends(current_couple),
    session: Session = Depends(get_session),
):
    memory = session.get(Memory, memory_id)
    if not memory or memory.couple_id != couple.id:
        return RedirectResponse(url="/map", status_code=303)

    memory.place_name = place_name
    memory.lat = lat
    memory.lng = lng
    memory.note = note or None
    memory.visited_on = visited_on

    new_photo = await _photo_data_uri(photo)
    if new_photo:
        memory.photo_url = new_photo
    elif remove_photo:
        memory.photo_url = None

    session.add(memory)
    session.commit()
    return RedirectResponse(url="/map", status_code=303)


@router.post("/map/{memory_id}/delete")
def map_delete(
    memory_id: str,
    couple: Couple = Depends(current_couple),
    session: Session = Depends(get_session),
):
    memory = session.get(Memory, memory_id)
    if memory and memory.couple_id == couple.id:
        session.delete(memory)
        session.commit()
    return RedirectResponse(url="/map", status_code=303)
