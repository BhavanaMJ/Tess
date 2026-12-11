-- Piggy Feature 02: Expense Manager Schema Extension
-- Extends piggy_transactions without duplicating the ledger.

CREATE TABLE IF NOT EXISTS piggy_categories (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL, -- '__BUILTIN__' for system categories, or user_id
    name TEXT NOT NULL,
    transaction_type TEXT NOT NULL, -- INCOME | EXPENSE
    icon_name TEXT NOT NULL DEFAULT 'category',
    color_hex TEXT NOT NULL DEFAULT '#F4A6B7',
    is_builtin INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_piggy_categories_user_type
    ON piggy_categories(user_id, transaction_type);

CREATE TABLE IF NOT EXISTS piggy_subcategories (
    id TEXT PRIMARY KEY,
    category_id TEXT NOT NULL,
    user_id TEXT NOT NULL,
    name TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_piggy_subcategories_cat
    ON piggy_subcategories(category_id, user_id);

CREATE TABLE IF NOT EXISTS piggy_transaction_attachments (
    id TEXT PRIMARY KEY,
    transaction_id TEXT NOT NULL,
    user_id TEXT NOT NULL,
    storage_key TEXT NOT NULL,
    filename TEXT NOT NULL,
    content_type TEXT NOT NULL,
    size_bytes INTEGER NOT NULL,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_piggy_attachments_tx
    ON piggy_transaction_attachments(transaction_id, user_id);

