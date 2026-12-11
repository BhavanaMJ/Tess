-- Piggy Feature 03: Interactive Savings Jars Schema Extension
-- Extends piggy_savings_jars and adds permanent piggy_jar_activities audit log.

CREATE TABLE IF NOT EXISTS piggy_jar_activities (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    jar_id TEXT NOT NULL,
    activity_type TEXT NOT NULL, -- CONTRIBUTION | WITHDRAWAL | TRANSFER_IN | TRANSFER_OUT | REVERSAL | PURCHASE_SPENDING
    amount TEXT NOT NULL,
    currency TEXT NOT NULL DEFAULT 'INR',
    decimal_places INTEGER NOT NULL DEFAULT 2,
    note TEXT,
    source_account_id TEXT,
    linked_transaction_id TEXT,
    linked_transfer_id TEXT,
    reversal_of_id TEXT,
    is_reversed INTEGER NOT NULL DEFAULT 0,
    idempotency_key TEXT,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_piggy_jar_act_jar
    ON piggy_jar_activities(jar_id, user_id, created_at DESC);

CREATE UNIQUE INDEX IF NOT EXISTS idx_piggy_jar_act_idemp
    ON piggy_jar_activities(user_id, idempotency_key)
    WHERE idempotency_key IS NOT NULL;

