import sqlite3

import pytest

from privacy_pipeline import (
    ingest_minimized_record,
    init_sanitized_events_table,
    minimize_record,
    pseudonymize_identifier,
    redact_free_text_pii,
)


TEST_SALT = b"synthetic-test-salt-2026"


@pytest.fixture
def db_conn():
    conn = sqlite3.connect(":memory:")
    init_sanitized_events_table(conn)
    try:
        yield conn
    finally:
        conn.close()


def test_redacts_kenyan_phone_email_and_id():
    raw = "Call 0712345678 or +254798765432, email jane@example.com, ID 31415926."

    sanitized = redact_free_text_pii(raw)

    assert "0712345678" not in sanitized
    assert "+254798765432" not in sanitized
    assert "jane@example.com" not in sanitized
    assert "31415926" not in sanitized
    assert sanitized.count("[REDACTED_PHONE]") == 2
    assert "[REDACTED_EMAIL]" in sanitized
    assert "[REDACTED_ID]" in sanitized


def test_redaction_does_not_match_phone_number_inside_longer_number():
    assert redact_free_text_pii("99907123456789") == "99907123456789"


def test_minimize_record_keeps_only_requested_fields():
    record = {"user_id": "synthetic-1", "prompt": "hello", "ip_address": "192.0.2.1"}

    assert minimize_record(record, ["prompt"]) == {"prompt": "hello"}


def test_minimize_record_rejects_missing_required_field():
    with pytest.raises(KeyError, match="prompt"):
        minimize_record({"user_id": "synthetic-1"}, ["prompt"])


def test_ingest_rejects_unrecognized_basis_label(db_conn):
    with pytest.raises(ValueError, match="Invalid basis_label"):
        ingest_minimized_record(
            db_conn,
            raw_user_id="synthetic-user-101",
            raw_prompt="Hello world",
            basis_label="scraped_without_permission",
            salt=TEST_SALT,
        )


def test_ingest_stores_only_pseudonymized_and_redacted_fields(db_conn):
    ingest_minimized_record(
        db_conn,
        raw_user_id="synthetic-user-101",
        raw_prompt="My number is 0700111222",
        basis_label="consent",
        salt=TEST_SALT,
    )

    row = db_conn.execute(
        """
        SELECT pseudo_user_id, sanitized_prompt, basis_label, ingested_at_utc
        FROM sanitized_ai_inputs
        """
    ).fetchone()

    assert row[0].startswith("usr_")
    assert "synthetic-user-101" not in row[0]
    assert row[1] == "My number is [REDACTED_PHONE]"
    assert row[2] == "consent"
    assert row[3].endswith("+00:00")


def test_pseudonymize_rejects_empty_id_and_weak_salt():
    with pytest.raises(ValueError, match="raw_id"):
        pseudonymize_identifier("  ", TEST_SALT)
    with pytest.raises(ValueError, match="salt"):
        pseudonymize_identifier("synthetic-user-101", b"short")
