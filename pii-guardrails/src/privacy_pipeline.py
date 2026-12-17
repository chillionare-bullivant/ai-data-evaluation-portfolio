from collections.abc import Mapping, Sequence
from datetime import datetime, timezone
import hashlib
import hmac
import re
import sqlite3
from typing import Any


PHONE_PATTERN = re.compile(r"(?<!\w)(?:\+?254|0)[17]\d{8}(?!\d)")
EMAIL_PATTERN = re.compile(
    r"(?<![A-Za-z0-9._%+-])[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"
)
NATIONAL_ID_PATTERN = re.compile(r"(?<!\d)\d{7,8}(?!\d)")
ALLOWED_BASIS_LABELS = {
    "consent",
    "contract",
    "legal_obligation",
    "legitimate_interest",
}


def pseudonymize_identifier(raw_id: str, salt: bytes) -> str:
    """Return a stable HMAC token; keep the secret salt outside the database."""
    if not isinstance(raw_id, str) or not raw_id.strip():
        raise ValueError("raw_id must be a non-empty string")
    if not isinstance(salt, bytes) or len(salt) < 16:
        raise ValueError("salt must be at least 16 bytes")

    digest = hmac.new(
        salt, raw_id.strip().encode("utf-8"), hashlib.sha256
    ).hexdigest()
    return f"usr_{digest[:32]}"


def redact_free_text_pii(text: str | None) -> str:
    """Heuristically redact Kenyan phone numbers, emails, and ID-length numbers."""
    if text is None:
        return ""
    if not isinstance(text, str):
        raise TypeError("text must be a string or None")

    cleaned = PHONE_PATTERN.sub("[REDACTED_PHONE]", text)
    cleaned = EMAIL_PATTERN.sub("[REDACTED_EMAIL]", cleaned)
    return NATIONAL_ID_PATTERN.sub("[REDACTED_ID]", cleaned)


def minimize_record(
    record: Mapping[str, Any], required_fields: Sequence[str]
) -> dict[str, Any]:
    """Return only explicitly required fields, failing if any are absent."""
    if not isinstance(record, Mapping):
        raise TypeError("record must be a mapping")
    if isinstance(required_fields, (str, bytes)) or not required_fields:
        raise ValueError("required_fields must be a non-empty sequence of field names")
    if any(not isinstance(field, str) or not field for field in required_fields):
        raise ValueError("required_fields must contain non-empty strings")
    if len(set(required_fields)) != len(required_fields):
        raise ValueError("required_fields must not contain duplicates")

    missing = [field for field in required_fields if field not in record]
    if missing:
        raise KeyError(f"Missing required fields: {', '.join(missing)}")
    return {field: record[field] for field in required_fields}


def init_sanitized_events_table(conn: sqlite3.Connection) -> None:
    """Create the minimized analytics table; no raw identifier is stored."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS sanitized_ai_inputs (
            pseudo_user_id TEXT NOT NULL,
            sanitized_prompt TEXT NOT NULL,
            basis_label TEXT NOT NULL,
            ingested_at_utc TEXT NOT NULL
        )
        """
    )


def ingest_minimized_record(
    conn: sqlite3.Connection,
    raw_user_id: str,
    raw_prompt: str,
    basis_label: str,
    salt: bytes,
) -> None:
    """Pseudonymize and redact input before inserting it into SQLite.

    ``basis_label`` is caller-supplied metadata, not a legal-basis assessment.
    """
    if basis_label not in ALLOWED_BASIS_LABELS:
        raise ValueError(f"Invalid basis_label: {basis_label}")

    pseudo_id = pseudonymize_identifier(raw_user_id, salt)
    safe_prompt = redact_free_text_pii(raw_prompt)
    timestamp_utc = datetime.now(timezone.utc).isoformat()

    conn.execute(
        """
        INSERT INTO sanitized_ai_inputs (
            pseudo_user_id,
            sanitized_prompt,
            basis_label,
            ingested_at_utc
        )
        VALUES (?, ?, ?, ?)
        """,
        (pseudo_id, safe_prompt, basis_label, timestamp_utc),
    )
