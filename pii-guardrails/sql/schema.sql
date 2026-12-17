CREATE TABLE IF NOT EXISTS sanitized_ai_inputs (
    pseudo_user_id TEXT NOT NULL,
    sanitized_prompt TEXT NOT NULL,
    basis_label TEXT NOT NULL,
    ingested_at_utc TEXT NOT NULL
);
