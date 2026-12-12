-- Piggy Feature 15: Emergency Fund Tracker Schema
-- Supports either a linked Savings Jar (single source of truth in piggy_savings_jars)
-- or an independently tracked protected reserve (without creating artificial income/expenses).

CREATE TABLE IF NOT EXISTS piggy_emergency_funds (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL DEFAULT 'Emergency Fund',
    target_coverage_months INTEGER NOT NULL DEFAULT 6,
    monthly_essential_expenses TEXT NOT NULL DEFAULT '0.00',
    target_amount TEXT NOT NULL DEFAULT '0.00',
    protected_balance TEXT NOT NULL DEFAULT '0.00',
    linked_jar_id TEXT,
    monthly_contribution_target TEXT,
    status TEXT NOT NULL DEFAULT 'ACTIVE', -- ACTIVE | PAUSED | ARCHIVED
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS piggy_emergency_fund_activities (
    id TEXT PRIMARY KEY,
    fund_id TEXT NOT NULL,
    user_id TEXT NOT NULL,
    activity_type TEXT NOT NULL, -- CONTRIBUTION | WITHDRAWAL
    amount TEXT NOT NULL,
    reason TEXT,
    notes TEXT,
    activity_date TEXT NOT NULL,
    is_reversed INTEGER NOT NULL DEFAULT 0,
    reversed_at TEXT,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_piggy_ef_act_fund_date
    ON piggy_emergency_fund_activities(fund_id, user_id, created_at DESC);

