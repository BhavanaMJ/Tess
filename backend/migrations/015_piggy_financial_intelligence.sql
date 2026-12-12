-- Piggy Feature 08: Financial Intelligence Schema
-- Stores user-scoped deterministic insights, dismissal/read lifecycle, and deduplication keys.

CREATE TABLE IF NOT EXISTS piggy_intelligence_insights (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    dedup_key TEXT NOT NULL,
    insight_type TEXT NOT NULL,
    category TEXT NOT NULL, -- SPENDING | UNUSUAL | INCOME_SAVINGS | BUDGET | RECURRING | CASH_FLOW
    severity TEXT NOT NULL, -- INFO | POSITIVE | WARNING | CRITICAL
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    supporting_metrics_json TEXT NOT NULL,
    recommendation TEXT NOT NULL,
    period_label TEXT NOT NULL,
    confidence TEXT NOT NULL DEFAULT 'HIGH',
    status TEXT NOT NULL DEFAULT 'ACTIVE', -- ACTIVE | DISMISSED
    is_read INTEGER NOT NULL DEFAULT 0,
    dismissed_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_piggy_intel_user_dedup
    ON piggy_intelligence_insights(user_id, dedup_key);

CREATE INDEX IF NOT EXISTS idx_piggy_intel_user_status
    ON piggy_intelligence_insights(user_id, status, created_at DESC);

