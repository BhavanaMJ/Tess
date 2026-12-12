-- Piggy Feature 10: Challenges Schema
-- Read-only with respect to piggy_transactions; progress is computed deterministically from source records.

CREATE TABLE IF NOT EXISTS piggy_challenges (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    template_key TEXT,
    title TEXT NOT NULL,
    description TEXT,
    challenge_type TEXT NOT NULL, -- SAVINGS_TARGET | NO_SPEND | CATEGORY_SPENDING | BUDGET_ADHERENCE | JAR_CONTRIBUTION
    target_amount TEXT NOT NULL DEFAULT '0.00',
    category TEXT,
    excluded_categories_json TEXT,
    linked_jar_id TEXT,
    linked_budget_plan_id TEXT,
    start_date TEXT NOT NULL, -- YYYY-MM-DD
    end_date TEXT NOT NULL, -- YYYY-MM-DD
    status TEXT NOT NULL DEFAULT 'ACTIVE', -- ACTIVE | PAUSED | COMPLETED | EXPIRED | ABANDONED
    completed_at TEXT,
    paused_at TEXT,
    abandoned_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_piggy_challenges_user_status
    ON piggy_challenges(user_id, status, end_date ASC);

CREATE TABLE IF NOT EXISTS piggy_challenge_milestones (
    id TEXT PRIMARY KEY,
    challenge_id TEXT NOT NULL,
    user_id TEXT NOT NULL,
    milestone_pct INTEGER NOT NULL, -- 25 | 50 | 75 | 100
    achieved_at TEXT NOT NULL
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_piggy_challenge_milestones_unique
    ON piggy_challenge_milestones(challenge_id, milestone_pct);

