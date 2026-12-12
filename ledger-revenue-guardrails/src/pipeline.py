from datetime import date
import sqlite3


def init_transactions_table(conn: sqlite3.Connection) -> None:
    """Create the transactions ledger table if it does not already exist."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS transactions (
            amount_cents INTEGER,
            status TEXT NOT NULL,
            tx_date TEXT NOT NULL
        )
        """
    )


def _normalize_iso_date(value: str, name: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{name} must be an ISO-8601 date string (YYYY-MM-DD)")
    try:
        normalized = date.fromisoformat(value).isoformat()
    except ValueError as exc:
        raise ValueError(
            f"{name} must be an ISO-8601 date string (YYYY-MM-DD)"
        ) from exc
    if normalized != value:
        raise ValueError(f"{name} must be an ISO-8601 date string (YYYY-MM-DD)")
    return normalized


def get_completed_revenue_cents(
    conn: sqlite3.Connection,
    min_date: str,
    max_date: str | None = None,
) -> int:
    """Return completed transaction revenue in cents within an inclusive date range."""
    normalized_min = _normalize_iso_date(min_date, "min_date")

    if max_date is None:
        cursor = conn.execute(
            """
            SELECT COALESCE(SUM(amount_cents), 0)
            FROM transactions
            WHERE status = 'completed'
              AND tx_date >= ?
            """,
            (normalized_min,),
        )
    else:
        normalized_max = _normalize_iso_date(max_date, "max_date")
        if normalized_max < normalized_min:
            raise ValueError("max_date cannot be earlier than min_date")

        cursor = conn.execute(
            """
            SELECT COALESCE(SUM(amount_cents), 0)
            FROM transactions
            WHERE status = 'completed'
              AND tx_date >= ?
              AND tx_date <= ?
            """,
            (normalized_min, normalized_max),
        )

    row = cursor.fetchone()
    return int(row[0]) if row and row[0] is not None else 0
