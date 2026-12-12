-- Piggy Feature 09: Wishlist & Purchase Planner Schema
-- Reuses piggy_transactions as the single source-of-truth ledger.

CREATE TABLE IF NOT EXISTS piggy_wishlist_items (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    name TEXT NOT NULL,
    description TEXT,
    product_url TEXT,
    image_url TEXT,
    estimated_price TEXT NOT NULL,
    currency TEXT NOT NULL DEFAULT 'INR',
    decimal_places INTEGER NOT NULL DEFAULT 2,
    category TEXT NOT NULL DEFAULT 'Shopping',
    priority TEXT NOT NULL DEFAULT 'MEDIUM', -- LOW | MEDIUM | HIGH | ESSENTIAL
    desired_purchase_date TEXT, -- optional YYYY-MM-DD
    notes TEXT,
    status TEXT NOT NULL DEFAULT 'WISHLIST', -- WISHLIST | PLANNED | SAVING | READY_TO_PURCHASE | PURCHASED | CANCELLED
    actual_price TEXT,
    linked_transaction_id TEXT,
    purchased_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_piggy_wishlist_user_status
    ON piggy_wishlist_items(user_id, status, created_at DESC);

CREATE UNIQUE INDEX IF NOT EXISTS idx_piggy_wishlist_unique_tx
    ON piggy_wishlist_items(linked_transaction_id)
    WHERE linked_transaction_id IS NOT NULL;

CREATE TABLE IF NOT EXISTS piggy_purchase_plans (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    wishlist_item_id TEXT NOT NULL,
    target_amount TEXT NOT NULL,
    planned_date TEXT, -- optional YYYY-MM-DD
    priority TEXT NOT NULL DEFAULT 'MEDIUM',
    linked_jar_id TEXT,
    notes TEXT,
    status TEXT NOT NULL DEFAULT 'ACTIVE', -- ACTIVE | PAUSED | COMPLETED | CANCELLED
    linked_transaction_id TEXT,
    completed_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_piggy_purchase_plans_user_status
    ON piggy_purchase_plans(user_id, status, planned_date ASC);

