-- Piggy Feature 07: Recurring Transactions Schema
-- Reuses piggy_transactions as the single source-of-truth ledger.

CREATE TABLE IF NOT EXISTS piggy_recurring_schedules (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    title TEXT NOT NULL,
    transaction_type TEXT NOT NULL, -- INCOME | EXPENSE
    amount TEXT NOT NULL,
    currency TEXT NOT NULL DEFAULT 'INR',
    decimal_places INTEGER NOT NULL DEFAULT 2,
    category TEXT NOT NULL,
    category_id TEXT,
    subcategory TEXT,
    account_id TEXT,
    payment_method TEXT,
    notes TEXT,
    frequency TEXT NOT NULL, -- DAILY | WEEKLY | BIWEEKLY | MONTHLY | QUARTERLY | YEARLY
    start_date TEXT NOT NULL, -- YYYY-MM-DD
    anchor_day INTEGER NOT NULL, -- 1..31 to prevent month-end drift
    next_occurrence_date TEXT NOT NULL, -- YYYY-MM-DD
    end_date TEXT, -- optional YYYY-MM-DD
    max_occurrences INTEGER,
    generated_count INTEGER NOT NULL DEFAULT 0,
    posting_mode TEXT NOT NULL DEFAULT 'REQUIRE_CONFIRMATION', -- REQUIRE_CONFIRMATION | AUTOMATIC
    status TEXT NOT NULL DEFAULT 'ACTIVE', -- ACTIVE | PAUSED | CANCELLED
    paused_at TEXT,
    cancelled_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_piggy_rec_sched_user_next
    ON piggy_recurring_schedules(user_id, status, next_occurrence_date ASC);

CREATE TABLE IF NOT EXISTS piggy_recurring_occurrences (
    id TEXT PRIMARY KEY,
    schedule_id TEXT NOT NULL,
    user_id TEXT NOT NULL,
    occurrence_date TEXT NOT NULL, -- YYYY-MM-DD
    amount TEXT NOT NULL,
    status TEXT NOT NULL, -- PENDING_APPROVAL | POSTED | SKIPPED | FAILED
    linked_transaction_id TEXT,
    error_message TEXT,
    posted_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_piggy_rec_occ_unique
    ON piggy_recurring_occurrences(schedule_id, occurrence_date);

CREATE INDEX IF NOT EXISTS idx_piggy_rec_occ_user_status
    ON piggy_recurring_occurrences(user_id, status, occurrence_date ASC);

