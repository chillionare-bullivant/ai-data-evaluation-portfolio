# ai-data-evaluation-portfolio

A practical portfolio of **defensive Python and SQL data pipelines**, **automated `pytest` verification**, and **AI evaluation examples** built with a focus on data integrity, edge-case safety, and privacy-by-design.

Designed for technical reviewers, data engineering teams, and AI/ML evaluation platforms looking for reproducible, well-documented code.

---

## Modules Overview

| Module | Focus | Key Guardrails |
| :--- | :--- | :--- |
| **`pii-guardrails`** | Privacy-by-design AI/data ingestion (Python + SQLite) | Lawful-basis label validation, salted HMAC-SHA256 pseudonymization, heuristic regex PII redaction (phones, emails, ID-length digits), and minimized storage schema. |
| **`ledger-revenue-guardrails`** | Deterministic revenue aggregation (Python + SQLite) | Integer-cent accounting (no float drift), strict ISO-8601 date validation, parameterized SQL, and `COALESCE` null safety. |
| **Cohort analysis & conversion** | Cohort retention and rolling conversion (PostgreSQL SQL + Python/pandas) | Weekly signup cohorts, right-censoring of incomplete periods, distinct-user aggregation, UTC-date conversion windows, and zero-denominator safety. |

---

## Engineering Principles

* **Zero Real PII:** Repositories, CSVs, and tests use synthetic values and in-memory SQLite fixtures.
* **Fail-Fast Validation:** Invalid dates, weak salts, missing or unsupported lawful-basis labels, and inverted ranges raise explicit exceptions rather than failing silently.
* **Reproducible Testing:** The ledger and privacy modules have isolated `pytest` suites and clean connection teardown (`yield` / `finally`). The cohort verifier uses an in-file synthetic fixture with assertions.
* **Transparent Limitations:** Regex redaction is heuristic and incomplete, pseudonymous tokens can remain linkable, and lawful-basis tags are engineering gates—not formal legal determinations.

---

## Quickstart

Clone the repository and prepare the Python environment:

```bash
git clone https://github.com/chillionare-bullivant/ai-data-evaluation-portfolio.git
cd ai-data-evaluation-portfolio
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
python -m pip install pandas numpy pytest
```

Run the cohort verifier and module test suites:

```bash
python verify_cohort_retention.py
(cd ledger-revenue-guardrails && python -m pip install -e ".[dev]" && pytest -v)
(cd pii-guardrails && PYTHONPATH=src pytest -v)
```

The cohort SQL is PostgreSQL-specific and expects a `user_activity` table. The Python cohort verifier depends on `pandas` and `numpy`.

## Verification Status

* **`pii-guardrails`:** 7 targeted pytest tests; dependency-free Python/SQLite module.
* **`ledger-revenue-guardrails`:** pytest coverage for integer-cent aggregation, null handling, date boundaries, malformed dates, and inverted ranges.
* **Cohort verifier:** In-file assertions cover known retention, right-censoring, and exclusion of activity after the configured cutoff.

## Compliance Note

These privacy examples demonstrate technical practices such as data minimization, pseudonymization, and pre-processing redaction. The code is not a legal determination, compliance certification, or legal advice. Regex redaction is incomplete, and pseudonymized data may remain personal data. Assess applicable obligations—including the Kenya Data Protection Act, 2019 and relevant ODPC guidance—with qualified counsel for each processing activity.
