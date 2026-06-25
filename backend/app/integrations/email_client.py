"""
Phoenix AI — Email Integration  (Phase 7)
IMAP for reading, SMTP for sending. Fully local — no cloud APIs.
Works with Gmail (app passwords), Outlook, and any IMAP provider.

Privacy: emails are fetched locally and never stored in the cloud.
"""
from __future__ import annotations

import asyncio
import email as email_lib
import imaplib
import smtplib
import ssl
from dataclasses import dataclass
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Literal

from app.config import get_settings
from app.utils import logger

settings = get_settings()


@dataclass
class EmailMessage:
    """A parsed email message."""
    id: str
    subject: str
    sender: str
    recipients: list[str]
    date: str
    body: str
    is_read: bool
    has_attachments: bool
    folder: str = "INBOX"


@dataclass
class EmailConfig:
    """IMAP/SMTP configuration for an email account."""
    email_address: str
    password: str                     # App password for Gmail/Outlook
    imap_host: str = ""
    imap_port: int = 993
    smtp_host: str = ""
    smtp_port: int = 587
    provider: Literal["gmail", "outlook", "custom"] = "gmail"

    def __post_init__(self):
        if self.provider == "gmail" and not self.imap_host:
            self.imap_host = "imap.gmail.com"
            self.smtp_host = "smtp.gmail.com"
        elif self.provider == "outlook" and not self.imap_host:
            self.imap_host = "imap-mail.outlook.com"
            self.smtp_host = "smtp-mail.outlook.com"


class EmailClient:
    """Local IMAP/SMTP email client."""

    def __init__(self, config: EmailConfig):
        self.config = config

    # ── IMAP Reading ──────────────────────────────────────────────────

    async def fetch_inbox(self, limit: int = 20, unread_only: bool = False) -> list[EmailMessage]:
        """Fetch recent emails from inbox asynchronously."""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None, self._fetch_inbox_sync, limit, unread_only
        )

    def _fetch_inbox_sync(self, limit: int, unread_only: bool) -> list[EmailMessage]:
        try:
            ctx = ssl.create_default_context()
            with imaplib.IMAP4_SSL(self.config.imap_host, self.config.imap_port, ssl_context=ctx) as imap:
                imap.login(self.config.email_address, self.config.password)
                imap.select("INBOX")

                criterion = "UNSEEN" if unread_only else "ALL"
                _, msg_ids = imap.search(None, criterion)
                ids = msg_ids[0].split()
                # Most recent first
                ids = ids[-limit:][::-1] if ids else []

                messages = []
                for msg_id in ids:
                    _, data = imap.fetch(msg_id, "(RFC822 FLAGS)")
                    raw = data[0][1]
                    flags = data[0][0].decode()
                    parsed = self._parse_email(raw, msg_id.decode(), flags)
                    if parsed:
                        messages.append(parsed)

                logger.info(f"Email: fetched {len(messages)} messages from INBOX")
                return messages
        except Exception as e:
            logger.error(f"Email fetch failed: {e}")
            raise

    def _parse_email(self, raw: bytes, msg_id: str, flags: str) -> EmailMessage | None:
        try:
            msg = email_lib.message_from_bytes(raw)

            subject = email_lib.header.decode_header(msg.get("Subject", ""))[0]
            subject = subject[0].decode(subject[1] or "utf-8") if isinstance(subject[0], bytes) else str(subject[0])

            sender = msg.get("From", "")
            date_str = msg.get("Date", "")
            is_read = "\\Seen" in flags
            has_attachments = any(
                part.get_content_disposition() == "attachment"
                for part in msg.walk()
            )

            # Extract body
            body = ""
            if msg.is_multipart():
                for part in msg.walk():
                    if part.get_content_type() == "text/plain" and part.get_content_disposition() != "attachment":
                        payload = part.get_payload(decode=True)
                        if payload:
                            charset = part.get_content_charset() or "utf-8"
                            body = payload.decode(charset, errors="replace")
                            break
            else:
                payload = msg.get_payload(decode=True)
                if payload:
                    charset = msg.get_content_charset() or "utf-8"
                    body = payload.decode(charset, errors="replace")

            # Cap body length
            body = body.strip()[:3000]

            return EmailMessage(
                id=msg_id,
                subject=subject,
                sender=sender,
                recipients=[msg.get("To", "")],
                date=date_str,
                body=body,
                is_read=is_read,
                has_attachments=has_attachments,
            )
        except Exception as e:
            logger.warning(f"Email parse failed for {msg_id}: {e}")
            return None

    # ── SMTP Sending ──────────────────────────────────────────────────

    async def send_email(
        self,
        to: str | list[str],
        subject: str,
        body: str,
        reply_to_id: str | None = None,
    ) -> bool:
        """Send an email via SMTP."""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, self._send_sync, to, subject, body)

    def _send_sync(self, to: str | list[str], subject: str, body: str) -> bool:
        try:
            msg = MIMEMultipart("alternative")
            msg["From"] = self.config.email_address
            msg["To"] = to if isinstance(to, str) else ", ".join(to)
            msg["Subject"] = subject
            msg.attach(MIMEText(body, "plain"))

            ctx = ssl.create_default_context()
            with smtplib.SMTP(self.config.smtp_host, self.config.smtp_port) as smtp:
                smtp.ehlo()
                smtp.starttls(context=ctx)
                smtp.login(self.config.email_address, self.config.password)
                recipients = [to] if isinstance(to, str) else to
                smtp.sendmail(self.config.email_address, recipients, msg.as_string())

            logger.info(f"Email sent to {to}: {subject}")
            return True
        except Exception as e:
            logger.error(f"Email send failed: {e}")
            raise

    async def mark_read(self, msg_id: str) -> bool:
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, self._mark_read_sync, msg_id)

    def _mark_read_sync(self, msg_id: str) -> bool:
        try:
            ctx = ssl.create_default_context()
            with imaplib.IMAP4_SSL(self.config.imap_host, self.config.imap_port, ssl_context=ctx) as imap:
                imap.login(self.config.email_address, self.config.password)
                imap.select("INBOX")
                imap.store(msg_id, "+FLAGS", "\\Seen")
            return True
        except Exception:
            return False


# ── AI-powered email drafting ─────────────────────────────────────────

async def draft_reply(
    original_email: EmailMessage,
    user_instruction: str,
    model: str = "qwen3:8b",
) -> str:
    """Use AI to draft a reply to an email."""
    from app.llm.client import get_ollama_client

    client = get_ollama_client()
    if not await client.health_check():
        return "Cannot draft reply: Ollama is not running."

    prompt = f"""Draft a professional email reply.

Original email from: {original_email.sender}
Subject: {original_email.subject}
Body: {original_email.body[:1000]}

User instruction: {user_instruction}

Write ONLY the email body text. No subject line, no "Dear" salutation needed unless the instruction asks for it.
Keep it concise and professional."""

    response = await client.chat(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        stream=False,
    )
    return response.strip()


async def summarize_inbox(emails: list[EmailMessage], model: str = "qwen3:8b") -> str:
    """Use AI to summarize recent inbox emails."""
    from app.llm.client import get_ollama_client

    client = get_ollama_client()
    if not await client.health_check():
        return "\n".join(f"• {e.subject} — from {e.sender}" for e in emails[:10])

    email_list = "\n".join(
        f"- From: {e.sender} | Subject: {e.subject} | {'Unread' if not e.is_read else 'Read'}"
        for e in emails[:15]
    )

    response = await client.chat(
        model=model,
        messages=[{
            "role": "user",
            "content": f"Briefly summarize these recent emails. Group by sender/topic if helpful:\n\n{email_list}\n\nBe concise — 3-5 sentences max."
        }],
        stream=False,
    )
    return response.strip()
