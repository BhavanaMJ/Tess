-- Piggy Feature 11: Savings Streaks Schema
-- Read-only with respect to piggy_transactions and piggy_jar_activities;
-- streaks, periods, and longest/current counts are recalculated deterministically from source records.

CREATE TABLE IF NOT EXISTS piggy_savings_streaks (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    name TEXT NOT NULL,
    cadence TEXT NOT NULL, -- DAILY | WEEKLY | MONTHLY
    min_amount TEXT NOT NULL,
    start_date TEXT NOT NULL, -- YYYY-MM-DD
    linked_jar_id TEXT,
    status TEXT NOT NULL DEFAULT 'ACTIVE', -- ACTIVE | PAUSED | ENDED
    paused_at TEXT,
    ended_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_piggy_streaks_user_status
    ON piggy_savings_streaks(user_id, status, start_date ASC);

CREATE TABLE IF NOT EXISTS piggy_savings_streak_milestones (
    id TEXT PRIMARY KEY,
    streak_id TEXT NOT NULL,
    user_id TEXT NOT NULL,
    milestone_count INTEGER NOT NULL, -- 3 | 7 | 14 | 30 | 50 | 100 | 365
    achieved_at TEXT NOT NULL
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_piggy_streak_milestones_unique
    ON piggy_savings_streak_milestones(streak_id, milestone_count);

