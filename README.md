# AI Data Science Evaluation & Rubric Portfolio

Reference implementations and deterministic checks for rolling conversion
metrics and weekly cohort retention.

## Files

- **`rolling_conversion_7d.py`** — Builds a complete daily date index and
  computes a trailing seven-calendar-day conversion rate from event-level
  data. It handles unordered timestamps, duplicate user/day/type logs, sparse
  dates, and zero-click windows. The metric uses distinct users with both a
  click and conversion in the window, divided by distinct clickers. Dates are
  interpreted in UTC.
- **`cohort_retention_stem.sql`** — PostgreSQL query for Monday-starting
  signup cohorts and activity weeks in `user_activity(user_id, event_time,
  event_type)`. It deduplicates user-week activity, generates periods 0–4
  (including inactive gaps), uses the inclusive cutoff `2026-12-07`, and
  returns `NULL` retention counts and rates for incomplete right-censored
  periods.
- **`verify_cohort_retention.py`** — Python/pandas assertions for duplicate
  activity, inactive gap weeks, right-censored periods, and post-cutoff
  filtering. Run it with `python verify_cohort_retention.py`.

## Rolling conversion input

Pass a pandas `DataFrame` with `event_ts`, `user_id`, and `event_type`
columns. `event_type` values are `click` or `conversion`. For example:

```python
import pandas as pd
from rolling_conversion_7d import rolling_conversion_7d

events = pd.read_csv("events.csv")
daily = rolling_conversion_7d(events)
```

Requires Python 3.9+, pandas, and NumPy. The cohort verifier accepts events
with `user_id`, `event_time`, and `event_type` columns. The SQL query's
`user_activity` table uses the same columns.
