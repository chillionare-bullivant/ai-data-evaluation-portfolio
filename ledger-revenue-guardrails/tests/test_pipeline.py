import sqlite3

import pytest

from pipeline import get_completed_revenue_cents, init_transactions_table


@pytest.fixture
def db_conn():
    conn = sqlite3.connect(":memory:")
    init_transactions_table(conn)
    try:
        yield conn
    finally:
        conn.close()


def test_revenue_filters_refunds_old_dates_and_nulls(db_conn):
    db_conn.executemany(
        "INSERT INTO transactions VALUES (?, ?, ?)",
        [
            (10000, "completed", "2026-02-01"),
            (5025, "completed", "2026-02-10"),
            (None, "completed", "2026-02-11"),
            (7500, "refunded", "2026-02-05"),
            (20000, "completed", "2025-12-31"),
        ],
    )

    assert get_completed_revenue_cents(db_conn, "2026-02-01") == 15025


def test_revenue_respects_inclusive_date_window(db_conn):
    db_conn.executemany(
        "INSERT INTO transactions VALUES (?, ?, ?)",
        [
            (1000, "completed", "2026-02-01"),
            (2500, "completed", "2026-02-15"),
            (9999, "completed", "2026-02-16"),
        ],
    )

    assert get_completed_revenue_cents(db_conn, "2026-02-01", "2026-02-15") == 3500


def test_revenue_returns_zero_when_no_rows_match(db_conn):
    assert get_completed_revenue_cents(db_conn, "2026-02-01") == 0


def test_revenue_handles_all_null_completed_amounts(db_conn):
    db_conn.executemany(
        "INSERT INTO transactions VALUES (?, ?, ?)",
        [
            (None, "completed", "2026-02-02"),
            (None, "completed", "2026-02-03"),
        ],
    )

    assert get_completed_revenue_cents(db_conn, "2026-02-01") == 0


@pytest.mark.parametrize(
    "bad_date",
    ["2026-2-1", "20260201", "2026-W05-1", "2026/02/01", "not-a-date", ""],
)
def test_revenue_rejects_malformed_dates(db_conn, bad_date):
    with pytest.raises(ValueError):
        get_completed_revenue_cents(db_conn, bad_date)


def test_revenue_rejects_malformed_max_date(db_conn):
    with pytest.raises(ValueError):
        get_completed_revenue_cents(db_conn, "2026-02-01", "20260215")


def test_revenue_rejects_inverted_date_range(db_conn):
    with pytest.raises(ValueError):
        get_completed_revenue_cents(db_conn, "2026-02-15", "2026-02-01")
