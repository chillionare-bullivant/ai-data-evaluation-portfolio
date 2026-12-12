# ledger-revenue-guardrails

Deterministic Python and SQLite revenue aggregation built around integer-cent accounting, validated ISO date inputs, and null-safe SQL aggregation. The query returns the sum of completed transaction amounts in an inclusive date range, or from a minimum date onward.

## Architecture

- **Input validation (`src/pipeline.py`):** Accepts `YYYY-MM-DD` dates and rejects malformed or inverted ranges before querying.
- **SQL aggregation:** Uses parameterized SQLite queries and `COALESCE(SUM(amount_cents), 0)` to handle empty results and nullable amounts without floating-point arithmetic.
- **Test harness (`tests/test_pipeline.py`):** Uses an in-memory SQLite fixture with guaranteed connection teardown to test statuses, nulls, date boundaries, and malformed inputs.

## Quickstart

From the repository root:

```bash
cd ledger-revenue-guardrails
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
python -m pip install -e ".[dev]"
pytest -v
```

The function expects a SQLite connection with the `transactions` table. Create the table with `init_transactions_table(conn)`, then add or load transaction rows.

## Design Trade-Offs

| Decision | Chosen Approach | Alternative Considered | Why |
|---|---|---|---|
| Currency precision | Integer cents (`INTEGER`) | Floating-point (`REAL` / `float`) | Avoids binary floating-point representation drift for ordinary currency amounts. |
| Aggregation location | SQL `COALESCE(SUM(...), 0)` | Fetch rows and sum in Python | Lets SQLite aggregate rows and gives empty/all-null results a defined zero. |
| Date filtering | Parse and round-trip exact `YYYY-MM-DD` strings | Implicit lexicographic comparison | Prevents noncanonical date strings from silently producing incorrect text comparisons. |

## Limitations & Next Steps

- **Write-side normalization:** Stored `tx_date` values are assumed to use `YYYY-MM-DD`; production ingestion should validate and constrain this format. The example schema does not enforce uniqueness or a transaction identifier.
- **Integer range:** SQLite integer `SUM` can raise an overflow error if the total exceeds its signed 64-bit integer range.
- **Future improvements:** Add a transaction ID for deduplication and a currency code for multi-currency ledgers.
