# AI Data Science Evaluation & Rubric Portfolio

Small, deterministic reference implementations for analytics and evaluation tasks: a trailing seven-calendar-day conversion metric at **UTC date** grain, weekly signup-cohort retention at **cohort week x age week** grain, and a privacy guardrail example for data minimization and PII redaction. They are intended for data-science and SQL evaluation review, not as a scheduled ingestion platform.

## Architecture

- **Sources:** The Python functions accept pandas DataFrames of event rows. The cohort SQL reads a PostgreSQL `user_activity` table with `user_id`, `event_time`, and `event_type` columns.
- **SQL transformation:** `cohort_retention_stem.sql` finds each user's first signup week, deduplicates activity to user-week, and returns periods 0–4 for each cohort. It marks periods incomplete at the inclusive `2026-12-07` cutoff as right-censored.
- **Python processing:** `rolling_conversion_7d.py` builds a complete daily index between the first and last event dates and calculates distinct clickers and converters in each trailing seven-calendar-day window. `verify_cohort_retention.py` implements the cohort calculation in pandas and checks selected edge cases.
- **Privacy example:** `pii-guardrails/` contains a dependency-free Python and SQLite example with synthetic-only tests for field minimization, HMAC pseudonymization, and heuristic text redaction.
- **Outputs:** The conversion function returns one row per UTC date with `clickers`, `converters`, and `conversion_rate`. The cohort query and verifier return one row per cohort week and period week, with cohort size, retained users, retention rate, and censoring status.
- **Reruns:** The analytics examples are deterministic calculations with no orchestration. The cohort SQL is read-only; the privacy example intentionally writes sanitized rows when its ingestion function is called.

### Repository Structure

```text
├── cohort_retention_stem.sql
├── rolling_conversion_7d.py
├── verify_cohort_retention.py
├── pii-guardrails/
│   ├── src/privacy_pipeline.py
│   ├── sql/schema.sql
│   ├── tests/test_privacy_pipeline.py
│   └── README.md
└── README.md
```

## Quickstart

Clone the repository and create an isolated environment:

```bash
git clone https://github.com/chillionare-bullivant/ai-data-evaluation-portfolio.git
cd ai-data-evaluation-portfolio
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
python -m pip install pandas numpy
```

Run the deterministic cohort checks:

```bash
python verify_cohort_retention.py
```

Try the rolling conversion function with sample events:

```bash
python - <<'PY'
import pandas as pd
from rolling_conversion_7d import rolling_conversion_7d

events = pd.DataFrame([
    {"event_ts": "2026-01-01T10:00:00Z", "user_id": "u1", "event_type": "click"},
    {"event_ts": "2026-01-03T10:00:00Z", "user_id": "u1", "event_type": "conversion"},
    {"event_ts": "2026-01-03T12:00:00Z", "user_id": "u2", "event_type": "click"},
])
print(rolling_conversion_7d(events).to_string())
PY
```

The SQL is PostgreSQL-specific and expects `user_activity` to be loaded before execution; it does not create or populate that table. Its cutoff date is currently defined in the query.

Run the privacy example separately:

```bash
cd pii-guardrails
python -m pip install pytest
PYTHONPATH=src pytest -q
```

The privacy example demonstrates technical safeguards, not legal compliance.
Its regex redaction is heuristic and its pseudonymous identifiers remain
potentially linkable personal data.

## Testing & Data Quality

`verify_cohort_retention.py` runs on a small in-file fixture without database credentials or external data. It asserts a known retention result, a right-censored period, and exclusion of activity after the cutoff:

```bash
python verify_cohort_retention.py
```

The implementation and query also address duplicate user-week activity, inactive gaps in the cohort-period grid, incomplete periods, and zero-denominator protection. There is no separate pytest suite or automated SQL execution in this repository.

## Design Trade-Offs

| Decision | Chosen Approach | Alternative Considered | Why |
|---|---|---|---|
| Execution engine | pandas for the reference verifier and PostgreSQL SQL for the cohort query | A distributed processing framework | Keeps examples small, local, and easy to compare against evaluation cases. |
| Metric grain | Distinct users per UTC date/window or cohort-week/period-week | Event-row counts | Avoids counting repeated user events as separate users and makes output grain explicit. |
| Incomplete retention periods | Return `NULL` counts and rates for right-censored weeks | Treat incomplete weeks as zero retention | Distinguishes unavailable observation time from observed inactivity. |
| Conversion definition | Count users with both a click and a conversion somewhere in the same trailing window | Attribute conversions to individual clicks | Provides a simple rolling-window metric; it is not event-level attribution. |

## Limitations & Future Improvements

- **Current limitations:** The conversion metric treats click and conversion as set membership within the same window, regardless of event order. The cohort SQL uses a fixed cutoff and a fixed five-period horizon. The repository has no dependency manifest, external fixture files, or automated SQL test runner.
- **Planned improvements:** Parameterize the cutoff and period horizon, add focused pytest coverage for both metrics, and add reproducible SQL fixtures and execution checks for PostgreSQL.
