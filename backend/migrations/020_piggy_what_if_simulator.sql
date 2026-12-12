-- Piggy Feature 13: What-if Simulator Schema
-- Strictly isolated from actual financial ledgers (piggy_transactions, piggy_accounts, piggy_savings_jars).

CREATE TABLE IF NOT EXISTS piggy_simulations (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    name TEXT NOT NULL,
    scenario_type TEXT NOT NULL, -- SAVINGS_PROJECTION | EXPENSE_CHANGE | INCOME_CHANGE | PURCHASE_IMPACT | GOAL_PROJECTION | COMBINED
    duration_months INTEGER NOT NULL DEFAULT 12,
    assumptions_json TEXT NOT NULL,
    results_json TEXT NOT NULL,
    baseline_date TEXT NOT NULL, -- YYYY-MM-DD
    calculation_version TEXT NOT NULL DEFAULT 'sim-v1.0',
    is_archived INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_piggy_simulations_user_archived
    ON piggy_simulations(user_id, is_archived, created_at DESC);

