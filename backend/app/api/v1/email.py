"""
Phoenix AI — Email API  (Phase 7)
POST /api/v1/email/connect      — configure email account
GET  /api/v1/email/inbox        — fetch inbox
POST /api/v1/email/send         — send email
POST /api/v1/email/draft        — AI draft reply
POST /api/v1/email/summarize    — AI summarize inbox
GET  /api/v1/email/status       — connection status
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.integrations.email_client import (
    EmailClient, EmailConfig, draft_reply, summarize_inbox
)
from app.utils import logger

router = APIRouter(prefix="/email", tags=["email"])

# In-memory config store (Phase 8: move to encrypted SQLite)
_email_config: EmailConfig | None = None
_email_client: EmailClient | None = None


class ConnectRequest(BaseModel):
    email_address: str
    password: str                    # App password
    provider: str = "gmail"          # gmail | outlook | custom
    imap_host: str = ""
    smtp_host: str = ""
    imap_port: int = 993
    smtp_port: int = 587


class SendRequest(BaseModel):
    to: str | list[str]
    subject: str
    body: str


class DraftRequest(BaseModel):
    message_id: str
    instruction: str


class SummarizeRequest(BaseModel):
    limit: int = 15


@router.post("/connect")
async def connect(req: ConnectRequest):
    global _email_config, _email_client
    _email_config = EmailConfig(
        email_address=req.email_address,
        password=req.password,
        provider=req.provider,
        imap_host=req.imap_host,
        smtp_host=req.smtp_host,
        imap_port=req.imap_port,
        smtp_port=req.smtp_port,
    )
    _email_client = EmailClient(_email_config)

    # Test connection
    try:
        await _email_client.fetch_inbox(limit=1)
        return {"connected": True, "email": req.email_address}
    except Exception as e:
        _email_config = None
        _email_client = None
        raise HTTPException(400, f"Connection failed: {e}")


@router.get("/status")
async def status():
    return {
        "connected": _email_client is not None,
        "email": _email_config.email_address if _email_config else None,
        "provider": _email_config.provider if _email_config else None,
    }


@router.get("/inbox")
async def get_inbox(limit: int = 20, unread_only: bool = False):
    if not _email_client:
        raise HTTPException(400, "Email not connected. POST /email/connect first.")
    try:
        messages = await _email_client.fetch_inbox(limit=limit, unread_only=unread_only)
        return {
            "messages": [
                {
                    "id": m.id,
                    "subject": m.subject,
                    "sender": m.sender,
                    "date": m.date,
                    "body_preview": m.body[:200],
                    "is_read": m.is_read,
                    "has_attachments": m.has_attachments,
                }
                for m in messages
            ],
            "count": len(messages),
        }
    except Exception as e:
        raise HTTPException(500, f"Failed to fetch inbox: {e}")


@router.post("/send")
async def send_email(req: SendRequest):
    if not _email_client:
        raise HTTPException(400, "Email not connected.")
    try:
        ok = await _email_client.send_email(req.to, req.subject, req.body)
        return {"sent": ok, "to": req.to, "subject": req.subject}
    except Exception as e:
        raise HTTPException(500, f"Send failed: {e}")


@router.post("/draft")
async def draft_email_reply(req: DraftRequest):
    """AI-draft a reply to a specific email."""
    if not _email_client:
        raise HTTPException(400, "Email not connected.")
    try:
        messages = await _email_client.fetch_inbox(limit=50)
        target = next((m for m in messages if m.id == req.message_id), None)
        if not target:
            raise HTTPException(404, "Message not found")
        draft = await draft_reply(target, req.instruction)
        return {"draft": draft, "reply_to": target.sender, "subject": f"Re: {target.subject}"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, f"Draft failed: {e}")


@router.post("/summarize")
async def summarize_emails(req: SummarizeRequest):
    """AI summary of recent inbox."""
    if not _email_client:
        raise HTTPException(400, "Email not connected.")
    try:
        messages = await _email_client.fetch_inbox(limit=req.limit)
        summary = await summarize_inbox(messages)
        return {"summary": summary, "email_count": len(messages)}
    except Exception as e:
        raise HTTPException(500, f"Summarize failed: {e}")
