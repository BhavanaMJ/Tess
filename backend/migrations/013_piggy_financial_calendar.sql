-- Piggy Feature 05: Financial Calendar Schema Extension
-- Adds user-scoped piggy_reminders; all other calendar events are aggregated from existing tables.

CREATE TABLE IF NOT EXISTS piggy_reminders (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    title TEXT NOT NULL,
    description TEXT,
    reminder_date TEXT NOT NULL, -- YYYY-MM-DD
    reminder_time TEXT, -- HH:MM
    reminder_type TEXT NOT NULL DEFAULT 'CUSTOM', -- BILL | BUDGET | SAVINGS | CUSTOM
    related_entity_type TEXT, -- BILL | BUDGET | JAR
    related_entity_id TEXT,
    notify_enabled INTEGER NOT NULL DEFAULT 1,
    status TEXT NOT NULL DEFAULT 'PENDING', -- PENDING | COMPLETED | DISMISSED
    completed_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_piggy_reminders_user_date
    ON piggy_reminders(user_id, reminder_date ASC, status);

