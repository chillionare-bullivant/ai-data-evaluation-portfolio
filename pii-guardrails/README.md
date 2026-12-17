# pii-guardrails

A dependency-free Python and SQLite example that minimizes selected fields,
pseudonymizes an identifier with HMAC-SHA256, and heuristically redacts common
PII patterns before storing text for analytics or evaluation.

## Run

```bash
cd pii-guardrails
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
python -m pip install pytest
PYTHONPATH=src pytest -q
```

The tests use only synthetic values and an in-memory SQLite database. The
standalone table definition is in `sql/schema.sql`; the Python helper creates
the same table with `init_sanitized_events_table`.

## Example

```python
import sqlite3
from privacy_pipeline import (
    ingest_minimized_record,
    init_sanitized_events_table,
    minimize_record,
)

conn = sqlite3.connect(":memory:")
init_sanitized_events_table(conn)

# Keep only fields needed by this operation; do not forward the whole record.
needed = minimize_record(
    {"user_id": "synthetic-user-1", "prompt": "Call 0712345678", "debug": "omit"},
    ["user_id", "prompt"],
)
ingest_minimized_record(
    conn,
    raw_user_id=needed["user_id"],
    raw_prompt=needed["prompt"],
    basis_label="consent",
    salt=b"load-a-secret-salt-of-at-least-16-bytes",
)
conn.commit()
```

For production, provision the HMAC salt from a secret manager, restrict its
access, rotate it according to your threat model, and protect the database and
any logs. Pseudonymized identifiers remain linkable personal data when they can
be associated with a person; this example is not anonymization.

The regex redactor is a best-effort filter, not a complete PII detector. It can
miss variants and may redact unrelated 7–8 digit values. Inspect high-risk
inputs with an appropriate review process and do not send sensitive content to
an external service solely because this filter ran.

`basis_label` is metadata asserted by the caller; validating a label does not
establish a lawful basis, consent, transfer safeguard, ODPC registration
obligation, or compliance with Kenyan law. Seek qualified legal advice for
specific processing activities.

## Operational cleanup checklist

- Replace real names, phone numbers, emails, identity numbers, payment records,
  and client data in repositories, logs, prompts, and fixtures with synthetic
  examples. Public availability alone does not establish permission to reuse
  personal data.
- Keep credentials, database URLs, and `.env` files out of commits; rotate any
  credential that was exposed and review repository history when needed.
- Minimize fields before storage or model/API calls. Review the sanitized
  output, vendor terms, transfer safeguards, and any required user notice or
  authorization before sending data to an external service.
- Document retention and deletion expectations, restrict access, and include
  human review where automated outputs can materially affect people.
- For client processing, determine applicable controller/processor, transfer,
  and ODPC registration obligations for the specific activity; do not infer
  them from this demo.

**Optional profile bullet:** Implemented privacy-focused data minimization,
HMAC pseudonymization, and pytest-verified heuristic PII redaction before
SQLite ingestion and external AI evaluation.
