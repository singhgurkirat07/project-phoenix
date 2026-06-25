"""
Phoenix AI — Calendar API  (Phase 7)
POST /api/v1/calendar/connect       — configure CalDAV or upload .ics
GET  /api/v1/calendar/events        — fetch events
GET  /api/v1/calendar/today         — today's schedule + AI summary
GET  /api/v1/calendar/free-slots    — find available time slots
POST /api/v1/calendar/suggest       — AI meeting time suggestion
GET  /api/v1/calendar/status        — connection status
"""
from datetime import datetime, timezone, timedelta
from typing import Literal

from fastapi import APIRouter, File, HTTPException, Query, UploadFile
from pydantic import BaseModel

from app.integrations.calendar_client import (
    CalendarClient, CalDAVConfig, suggest_meeting_time, summarize_day
)
from app.utils import logger

router = APIRouter(prefix="/calendar", tags=["calendar"])

# In-memory state
_cal_client: CalendarClient | None = None
_cal_config_info: dict = {}


class ConnectCalDAVRequest(BaseModel):
    url: str
    username: str
    password: str
    calendar_name: str = ""
    provider: Literal["icloud", "google", "nextcloud", "custom"] = "custom"


class MeetingSuggestRequest(BaseModel):
    request: str
    duration_minutes: int = 60


@router.post("/connect")
async def connect_caldav(req: ConnectCalDAVRequest):
    global _cal_client, _cal_config_info

    # Provider URL shortcuts
    url = req.url
    if req.provider == "icloud" and not url:
        url = "https://caldav.icloud.com"
    elif req.provider == "google" and not url:
        url = "https://www.google.com/calendar/dav"

    config = CalDAVConfig(
        url=url, username=req.username,
        password=req.password, calendar_name=req.calendar_name,
    )
    _cal_client = CalendarClient(config=config)

    # Test connection
    try:
        now = datetime.now(timezone.utc)
        await _cal_client.fetch_events(start=now, end=now + timedelta(days=1), limit=1)
        _cal_config_info = {"provider": req.provider, "username": req.username, "type": "caldav"}
        return {"connected": True, "provider": req.provider}
    except Exception as e:
        _cal_client = None
        raise HTTPException(400, f"Calendar connection failed: {e}")


@router.post("/upload-ics")
async def upload_ics(file: UploadFile = File(...)):
    """Upload a local .ics file as calendar source."""
    global _cal_client, _cal_config_info
    import tempfile
    from pathlib import Path

    if not file.filename.endswith(".ics"):
        raise HTTPException(400, "Must be an .ics file")

    content = await file.read()
    # Save to temp location
    tmp = tempfile.NamedTemporaryFile(suffix=".ics", delete=False, dir="./data")
    tmp.write(content)
    tmp.close()

    _cal_client = CalendarClient(ics_path=tmp.name)
    _cal_config_info = {"type": "ics", "filename": file.filename}

    try:
        events = await _cal_client.fetch_events(limit=5)
        return {"connected": True, "filename": file.filename, "preview_count": len(events)}
    except Exception as e:
        raise HTTPException(400, f"ICS parse failed: {e}")


@router.get("/status")
async def status():
    return {
        "connected": _cal_client is not None,
        **_cal_config_info,
    }


@router.get("/events")
async def get_events(
    days_ahead: int = Query(7, le=90),
    days_behind: int = Query(1, le=30),
    limit: int = Query(50, le=200),
):
    if not _cal_client:
        raise HTTPException(400, "Calendar not connected.")
    now = datetime.now(timezone.utc)
    events = await _cal_client.fetch_events(
        start=now - timedelta(days=days_behind),
        end=now + timedelta(days=days_ahead),
        limit=limit,
    )
    return {
        "events": [e.to_dict() for e in events],
        "count": len(events),
    }


@router.get("/today")
async def get_today():
    if not _cal_client:
        raise HTTPException(400, "Calendar not connected.")
    now = datetime.now(timezone.utc)
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    today_end = today_start + timedelta(days=1)

    events = await _cal_client.fetch_events(start=today_start, end=today_end, limit=20)
    summary = await summarize_day(events)

    return {
        "events": [e.to_dict() for e in events],
        "count": len(events),
        "ai_summary": summary,
        "date": now.strftime("%A, %B %d"),
    }


@router.get("/free-slots")
async def get_free_slots(
    duration_minutes: int = Query(60, ge=15, le=480),
    days_ahead: int = Query(7, le=30),
):
    if not _cal_client:
        raise HTTPException(400, "Calendar not connected.")
    now = datetime.now(timezone.utc)
    events = await _cal_client.fetch_events(
        start=now, end=now + timedelta(days=days_ahead), limit=100
    )
    slots = _cal_client.find_free_slots(events, duration_minutes, days_ahead)
    return {
        "free_slots": [
            {"start": s[0].isoformat(), "end": s[1].isoformat(),
             "label": s[0].strftime("%A, %b %d at %I:%M %p")}
            for s in slots
        ],
        "duration_minutes": duration_minutes,
        "count": len(slots),
    }


@router.post("/suggest")
async def suggest_time(req: MeetingSuggestRequest):
    if not _cal_client:
        raise HTTPException(400, "Calendar not connected.")
    now = datetime.now(timezone.utc)
    events = await _cal_client.fetch_events(
        start=now, end=now + timedelta(days=14), limit=100
    )
    suggestion = await suggest_meeting_time(events, req.request, req.duration_minutes)
    return {"suggestion": suggestion, "request": req.request}
