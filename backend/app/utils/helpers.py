"""
Phoenix AI — General Helpers
"""
import uuid
from datetime import datetime, timezone


def new_id() -> str:
    """Generate a new UUID string."""
    return str(uuid.uuid4())


def utcnow() -> datetime:
    """Return current UTC datetime (timezone-aware)."""
    return datetime.now(timezone.utc)


def truncate(text: str, max_len: int = 100) -> str:
    """Truncate text with ellipsis."""
    if len(text) <= max_len:
        return text
    return text[: max_len - 3] + "..."


def count_tokens_approx(text: str) -> int:
    """Rough token count estimate (4 chars ≈ 1 token)."""
    return len(text) // 4
