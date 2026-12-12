-- Piggy Feature 12: Financial Health Score Snapshots Schema
-- Stores user-scoped deterministic wellness snapshots with explicit period and formula_version.

CREATE TABLE IF NOT EXISTS piggy_financial_health_snapshots (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    period_label TEXT NOT NULL, -- e.g. YYYY-MM
    formula_version TEXT NOT NULL DEFAULT 'v1.0',
    overall_score INTEGER NOT NULL, -- 0..100
    band TEXT NOT NULL, -- Needs Attention | Developing | Fair | Good | Excellent | Insufficient Data
    is_provisional INTEGER NOT NULL DEFAULT 1,
    confidence_level TEXT NOT NULL, -- HIGH | MEDIUM | LOW | INSUFFICIENT
    data_coverage_pct INTEGER NOT NULL, -- 0..100
    dimensions_json TEXT NOT NULL,
    recommendations_json TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_piggy_health_user_period_ver
    ON piggy_financial_health_snapshots(user_id, period_label, formula_version);

CREATE INDEX IF NOT EXISTS idx_piggy_health_user_created
    ON piggy_financial_health_snapshots(user_id, created_at DESC);

