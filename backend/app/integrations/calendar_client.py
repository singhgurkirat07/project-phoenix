"""
Phoenix AI — Calendar Integration  (Phase 7)
Supports CalDAV (iCloud, Google Calendar, Nextcloud) and local .ics files.
AI-powered scheduling suggestions and conflict detection.
"""
from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Literal

from app.utils import logger


@dataclass
class CalendarEvent:
    """A single calendar event."""
    id: str
    title: str
    start: datetime
    end: datetime
    description: str = ""
    location: str = ""
    is_all_day: bool = False
    calendar_name: str = ""
    status: Literal["confirmed", "tentative", "cancelled"] = "confirmed"
    recurrence: str = ""

    @property
    def duration_minutes(self) -> int:
        return int((self.end - self.start).total_seconds() / 60)

    @property
    def is_upcoming(self) -> bool:
        return self.start > datetime.now(timezone.utc)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "start": self.start.isoformat(),
            "end": self.end.isoformat(),
            "description": self.description,
            "location": self.location,
            "is_all_day": self.is_all_day,
            "calendar_name": self.calendar_name,
            "duration_minutes": self.duration_minutes,
            "status": self.status,
        }


@dataclass
class CalDAVConfig:
    """Configuration for a CalDAV server."""
    url: str
    username: str
    password: str
    calendar_name: str = ""


class CalendarClient:
    """Calendar client supporting CalDAV and local .ics files."""

    def __init__(self, config: CalDAVConfig | None = None, ics_path: str | None = None):
        self.config = config
        self.ics_path = ics_path
        self._caldav_client = None

    # ── CalDAV ────────────────────────────────────────────────────────

    async def fetch_events(
        self,
        start: datetime | None = None,
        end: datetime | None = None,
        limit: int = 50,
    ) -> list[CalendarEvent]:
        """Fetch calendar events from CalDAV server or .ics file."""
        if start is None:
            start = datetime.now(timezone.utc) - timedelta(days=1)
        if end is None:
            end = datetime.now(timezone.utc) + timedelta(days=30)

        if self.config:
            loop = asyncio.get_event_loop()
            return await loop.run_in_executor(
                None, self._fetch_caldav_sync, start, end, limit
            )
        elif self.ics_path:
            return await self._fetch_ics(self.ics_path, start, end, limit)
        else:
            return []

    def _fetch_caldav_sync(self, start: datetime, end: datetime, limit: int) -> list[CalendarEvent]:
        try:
            import caldav
            client = caldav.DAVClient(
                url=self.config.url,
                username=self.config.username,
                password=self.config.password,
            )
            principal = client.principal()
            calendars = principal.calendars()

            if self.config.calendar_name:
                calendars = [c for c in calendars if self.config.calendar_name.lower() in str(c.name).lower()]

            events = []
            for cal in calendars[:3]:  # max 3 calendars
                try:
                    cal_events = cal.date_search(start=start, end=end, expand=True)
                    for ev in cal_events[:limit]:
                        parsed = self._parse_caldav_event(ev, str(cal.name))
                        if parsed:
                            events.append(parsed)
                except Exception as e:
                    logger.warning(f"Calendar fetch failed for {cal.name}: {e}")

            events.sort(key=lambda e: e.start)
            logger.info(f"Calendar: fetched {len(events)} events")
            return events[:limit]
        except Exception as e:
            logger.error(f"CalDAV fetch failed: {e}")
            raise

    def _parse_caldav_event(self, caldav_event, calendar_name: str) -> CalendarEvent | None:
        try:
            from icalendar import Calendar as iCal
            ical = iCal.from_ical(caldav_event.data)
            for component in ical.walk():
                if component.name == "VEVENT":
                    return self._parse_vevent(component, calendar_name)
        except Exception:
            return None

    async def _fetch_ics(self, path: str, start: datetime, end: datetime, limit: int) -> list[CalendarEvent]:
        """Parse a local .ics file."""
        try:
            from icalendar import Calendar as iCal
            with open(path, "rb") as f:
                cal = iCal.from_ical(f.read())

            events = []
            for component in cal.walk():
                if component.name == "VEVENT":
                    ev = self._parse_vevent(component, "Local")
                    if ev and start <= ev.start <= end:
                        events.append(ev)

            events.sort(key=lambda e: e.start)
            return events[:limit]
        except Exception as e:
            logger.error(f"ICS parse failed: {e}")
            return []

    def _parse_vevent(self, component, calendar_name: str) -> CalendarEvent | None:
        try:
            title = str(component.get("SUMMARY", "No title"))
            uid = str(component.get("UID", f"event-{title[:20]}"))
            description = str(component.get("DESCRIPTION", ""))
            location = str(component.get("LOCATION", ""))

            dtstart = component.get("DTSTART")
            dtend = component.get("DTEND")

            if not dtstart:
                return None

            start_dt = dtstart.dt
            end_dt = dtend.dt if dtend else start_dt

            # Handle date vs datetime
            if not isinstance(start_dt, datetime):
                from datetime import date
                start_dt = datetime.combine(start_dt, datetime.min.time()).replace(tzinfo=timezone.utc)
                is_all_day = True
            else:
                is_all_day = False
                if start_dt.tzinfo is None:
                    start_dt = start_dt.replace(tzinfo=timezone.utc)

            if not isinstance(end_dt, datetime):
                end_dt = datetime.combine(end_dt, datetime.min.time()).replace(tzinfo=timezone.utc)
            elif end_dt.tzinfo is None:
                end_dt = end_dt.replace(tzinfo=timezone.utc)

            return CalendarEvent(
                id=uid, title=title, start=start_dt, end=end_dt,
                description=description[:500], location=location,
                is_all_day=is_all_day, calendar_name=calendar_name,
            )
        except Exception:
            return None

    # ── Scheduling helpers ────────────────────────────────────────────

    def find_free_slots(
        self,
        events: list[CalendarEvent],
        duration_minutes: int = 60,
        days_ahead: int = 7,
        work_hours: tuple[int, int] = (9, 17),
    ) -> list[tuple[datetime, datetime]]:
        """Find available time slots in the next N days."""
        slots = []
        now = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
        start_h, end_h = work_hours

        busy = [(e.start, e.end) for e in events if not e.is_all_day]

        for day_offset in range(days_ahead):
            day_start = (now + timedelta(days=day_offset)).replace(hour=start_h, minute=0)
            day_end = day_start.replace(hour=end_h)

            candidate = day_start
            while candidate + timedelta(minutes=duration_minutes) <= day_end:
                candidate_end = candidate + timedelta(minutes=duration_minutes)
                # Check for conflicts
                conflict = any(
                    not (candidate_end <= b_start or candidate >= b_end)
                    for b_start, b_end in busy
                )
                if not conflict:
                    slots.append((candidate, candidate_end))
                candidate += timedelta(minutes=30)  # 30-min grid

        return slots[:10]  # Return top 10 slots


# ── AI scheduling assistant ───────────────────────────────────────────

async def suggest_meeting_time(
    events: list[CalendarEvent],
    request: str,
    duration_minutes: int = 60,
    model: str = "qwen3:8b",
) -> str:
    """Use AI to suggest the best meeting time from free slots."""
    from app.llm.client import get_ollama_client

    client = get_ollama_client()

    # Find free slots
    cal_client = CalendarClient()
    free_slots = cal_client.find_free_slots(events, duration_minutes)

    slots_text = "\n".join(
        f"- {s[0].strftime('%A, %b %d at %I:%M %p')} – {s[1].strftime('%I:%M %p')}"
        for s in free_slots[:5]
    )

    upcoming = "\n".join(
        f"- {e.title}: {e.start.strftime('%a %b %d, %I:%M %p')}"
        for e in events[:5]
    )

    if not await client.health_check():
        return f"Available slots:\n{slots_text}"

    response = await client.chat(
        model=model,
        messages=[{
            "role": "user",
            "content": (
                f"Request: {request}\n\n"
                f"Upcoming events:\n{upcoming or 'None'}\n\n"
                f"Available slots:\n{slots_text or 'No slots found'}\n\n"
                f"Recommend the best time slot and explain why."
            )
        }],
        stream=False,
    )
    return response.strip()


async def summarize_day(events: list[CalendarEvent], model: str = "qwen3:8b") -> str:
    """Summarize today's schedule."""
    from app.llm.client import get_ollama_client
    from datetime import date

    today = date.today()
    today_events = [
        e for e in events
        if e.start.date() == today
    ]

    if not today_events:
        return "You have no events scheduled for today."

    event_list = "\n".join(
        f"- {e.start.strftime('%I:%M %p')}: {e.title}"
        + (f" @ {e.location}" if e.location else "")
        for e in sorted(today_events, key=lambda e: e.start)
    )

    client = get_ollama_client()
    if not await client.health_check():
        return f"Today's schedule:\n{event_list}"

    response = await client.chat(
        model=model,
        messages=[{
            "role": "user",
            "content": f"Briefly summarize today's schedule and highlight any important things to prepare for:\n\n{event_list}"
        }],
        stream=False,
    )
    return response.strip()
