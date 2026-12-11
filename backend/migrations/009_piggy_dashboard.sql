-- Piggy Feature 01: Financial Dashboard Schema
-- Isolated module tables prefixed with piggy_ (no cross-module foreign keys)
-- Monetary amounts stored as exact decimal TEXT strings with explicit currency and decimal_places.

CREATE TABLE IF NOT EXISTS piggy_accounts (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    name TEXT NOT NULL,
    account_type TEXT NOT NULL DEFAULT 'CHECKING', -- CHECKING | SAVINGS | WALLET | EMERGENCY_FUND | CASH
    opening_balance TEXT NOT NULL DEFAULT '0.00',
    currency TEXT NOT NULL DEFAULT 'INR',
    decimal_places INTEGER NOT NULL DEFAULT 2,
    is_emergency_fund INTEGER NOT NULL DEFAULT 0,
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_piggy_accounts_user
    ON piggy_accounts(user_id, is_active);

CREATE TABLE IF NOT EXISTS piggy_transactions (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    account_id TEXT,
    target_account_id TEXT,
    title TEXT NOT NULL,
    amount TEXT NOT NULL,
    currency TEXT NOT NULL DEFAULT 'INR',
    decimal_places INTEGER NOT NULL DEFAULT 2,
    transaction_type TEXT NOT NULL, -- INCOME | EXPENSE | SAVINGS_ALLOCATION | INTERNAL_TRANSFER
    category TEXT NOT NULL,
    payment_method TEXT,
    transaction_date TEXT NOT NULL, -- YYYY-MM-DD
    notes TEXT,
    is_simulated INTEGER NOT NULL DEFAULT 0,
    is_reversed INTEGER NOT NULL DEFAULT 0,
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_piggy_tx_user_date
    ON piggy_transactions(user_id, transaction_date DESC);

CREATE INDEX IF NOT EXISTS idx_piggy_tx_user_flags
    ON piggy_transactions(user_id, is_deleted, is_reversed, is_simulated);

CREATE TABLE IF NOT EXISTS piggy_savings_jars (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    name TEXT NOT NULL,
    target_amount TEXT NOT NULL,
    saved_amount TEXT NOT NULL DEFAULT '0.00',
    currency TEXT NOT NULL DEFAULT 'INR',
    decimal_places INTEGER NOT NULL DEFAULT 2,
    target_date TEXT,
    color_hex TEXT,
    icon_name TEXT,
    status TEXT NOT NULL DEFAULT 'ACTIVE', -- ACTIVE | COMPLETED | PAUSED
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_piggy_jars_user_status
    ON piggy_savings_jars(user_id, status);

CREATE TABLE IF NOT EXISTS piggy_budgets (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    period_month TEXT NOT NULL, -- YYYY-MM
    category TEXT NOT NULL, -- OVERALL or specific category name
    budget_amount TEXT NOT NULL,
    currency TEXT NOT NULL DEFAULT 'INR',
    decimal_places INTEGER NOT NULL DEFAULT 2,
    warning_threshold_pct INTEGER NOT NULL DEFAULT 80,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_piggy_budgets_user_period_cat
    ON piggy_budgets(user_id, period_month, category);

CREATE TABLE IF NOT EXISTS piggy_bills (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    name TEXT NOT NULL,
    amount TEXT NOT NULL,
    currency TEXT NOT NULL DEFAULT 'INR',
    decimal_places INTEGER NOT NULL DEFAULT 2,
    due_date TEXT NOT NULL, -- YYYY-MM-DD
    status TEXT NOT NULL DEFAULT 'SCHEDULED', -- SCHEDULED | CONFIRMED | PAID | CANCELLED
    category TEXT,
    notes TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_piggy_bills_user_due
    ON piggy_bills(user_id, due_date ASC);

