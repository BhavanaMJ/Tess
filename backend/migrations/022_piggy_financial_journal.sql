-- Piggy Feature 16: Financial Journal Schema
-- Private, local-first user reflections; never modifies linked financial records.

CREATE TABLE IF NOT EXISTS piggy_journal_entries (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    title TEXT NOT NULL,
    body TEXT NOT NULL,
    entry_type TEXT NOT NULL DEFAULT 'FREE_FORM', -- DAILY_REFLECTION | PURCHASE_REFLECTION | SAVINGS_REFLECTION | MONTHLY_REVIEW | GOAL_REFLECTION | FINANCIAL_DECISION | FREE_FORM
    entry_date TEXT NOT NULL, -- YYYY-MM-DD
    tags_json TEXT NOT NULL DEFAULT '[]',
    mood TEXT, -- Confident | Happy | Motivated | Neutral | Concerned | Regretful | Stressed | Uncertain
    amount TEXT,
    category TEXT,
    linked_record_type TEXT,
    linked_record_id TEXT,
    is_archived INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_piggy_journal_user_date
    ON piggy_journal_entries(user_id, is_archived, entry_date DESC, created_at DESC);

