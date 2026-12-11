-- Piggy Feature 04: Budget Planner Schema Extension
-- Extends Piggy budgeting without duplicating piggy_transactions or piggy_categories.

CREATE TABLE IF NOT EXISTS piggy_budget_plans (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    name TEXT NOT NULL,
    budget_type TEXT NOT NULL DEFAULT 'COMBINED', -- OVERALL | CATEGORY | COMBINED
    period_type TEXT NOT NULL DEFAULT 'MONTHLY', -- MONTHLY | WEEKLY | CUSTOM
    period_month TEXT, -- YYYY-MM for monthly budgets
    start_date TEXT NOT NULL, -- YYYY-MM-DD
    end_date TEXT NOT NULL, -- YYYY-MM-DD
    overall_limit TEXT NOT NULL DEFAULT '0.00',
    rollover_policy TEXT NOT NULL DEFAULT 'NONE', -- NONE | CARRY_UNUSED
    rollover_amount TEXT NOT NULL DEFAULT '0.00',
    alert_thresholds TEXT NOT NULL DEFAULT '[50, 75, 90, 100]',
    status TEXT NOT NULL DEFAULT 'ACTIVE', -- ACTIVE | PAUSED | ARCHIVED | COMPLETED
    paused_at TEXT,
    archived_at TEXT,
    finalized_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_piggy_budget_plans_user
    ON piggy_budget_plans(user_id, status, start_date DESC);

CREATE TABLE IF NOT EXISTS piggy_budget_category_limits (
    id TEXT PRIMARY KEY,
    budget_id TEXT NOT NULL,
    user_id TEXT NOT NULL,
    category_id TEXT,
    category TEXT NOT NULL,
    limit_amount TEXT NOT NULL,
    rollover_amount TEXT NOT NULL DEFAULT '0.00',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_piggy_budget_cat_limits_budget
    ON piggy_budget_category_limits(budget_id, user_id);

CREATE TABLE IF NOT EXISTS piggy_budget_alerts (
    id TEXT PRIMARY KEY,
    budget_id TEXT NOT NULL,
    user_id TEXT NOT NULL,
    category TEXT NOT NULL DEFAULT 'OVERALL',
    threshold_pct INTEGER NOT NULL,
    period_key TEXT NOT NULL,
    message TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_piggy_budget_alerts_dedup
    ON piggy_budget_alerts(budget_id, category, threshold_pct, period_key);

CREATE TABLE IF NOT EXISTS piggy_budget_history (
    id TEXT PRIMARY KEY,
    budget_id TEXT NOT NULL,
    user_id TEXT NOT NULL,
    period_key TEXT NOT NULL,
    start_date TEXT NOT NULL,
    end_date TEXT NOT NULL,
    original_limit TEXT NOT NULL,
    rollover_amount TEXT NOT NULL,
    effective_limit TEXT NOT NULL,
    actual_spending TEXT NOT NULL,
    remaining_amount TEXT NOT NULL,
    overspending TEXT NOT NULL DEFAULT '0.00',
    status TEXT NOT NULL,
    finalized_at TEXT NOT NULL
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_piggy_budget_history_unique
    ON piggy_budget_history(budget_id, period_key);

