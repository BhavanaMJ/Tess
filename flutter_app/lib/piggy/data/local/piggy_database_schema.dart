/// Versioned SQLite schema for Piggy local Android database.
///
/// Mirrors backend migrations 009 through 022 (versions 1..14).
class PiggyDatabaseSchema {
  PiggyDatabaseSchema._();

  static const int currentVersion = 14;

  static const Map<int, List<String>> migrations = {
    1: [
      '''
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
)
      ''',

      '''
CREATE INDEX IF NOT EXISTS idx_piggy_accounts_user
    ON piggy_accounts(user_id, is_active)
      ''',

      '''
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
)
      ''',

      '''
CREATE INDEX IF NOT EXISTS idx_piggy_tx_user_date
    ON piggy_transactions(user_id, transaction_date DESC)
      ''',

      '''
CREATE INDEX IF NOT EXISTS idx_piggy_tx_user_flags
    ON piggy_transactions(user_id, is_deleted, is_reversed, is_simulated)
      ''',

      '''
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
)
      ''',

      '''
CREATE INDEX IF NOT EXISTS idx_piggy_jars_user_status
    ON piggy_savings_jars(user_id, status)
      ''',

      '''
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
)
      ''',

      '''
CREATE UNIQUE INDEX IF NOT EXISTS idx_piggy_budgets_user_period_cat
    ON piggy_budgets(user_id, period_month, category)
      ''',

      '''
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
)
      ''',

      '''
CREATE INDEX IF NOT EXISTS idx_piggy_bills_user_due
    ON piggy_bills(user_id, due_date ASC)
      ''',

    ],
    2: [
      '''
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
)
      ''',

      '''
CREATE INDEX IF NOT EXISTS idx_piggy_categories_user_type
    ON piggy_categories(user_id, transaction_type)
      ''',

      '''
CREATE TABLE IF NOT EXISTS piggy_subcategories (
    id TEXT PRIMARY KEY,
    category_id TEXT NOT NULL,
    user_id TEXT NOT NULL,
    name TEXT NOT NULL,
    created_at TEXT NOT NULL
)
      ''',

      '''
CREATE INDEX IF NOT EXISTS idx_piggy_subcategories_cat
    ON piggy_subcategories(category_id, user_id)
      ''',

      '''
CREATE TABLE IF NOT EXISTS piggy_transaction_attachments (
    id TEXT PRIMARY KEY,
    transaction_id TEXT NOT NULL,
    user_id TEXT NOT NULL,
    storage_key TEXT NOT NULL,
    filename TEXT NOT NULL,
    content_type TEXT NOT NULL,
    size_bytes INTEGER NOT NULL,
    created_at TEXT NOT NULL
)
      ''',

      '''
CREATE INDEX IF NOT EXISTS idx_piggy_attachments_tx
    ON piggy_transaction_attachments(transaction_id, user_id)
      ''',

    ],
    3: [
      '''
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
)
      ''',

      '''
CREATE INDEX IF NOT EXISTS idx_piggy_jar_act_jar
    ON piggy_jar_activities(jar_id, user_id, created_at DESC)
      ''',

      '''
CREATE UNIQUE INDEX IF NOT EXISTS idx_piggy_jar_act_idemp
    ON piggy_jar_activities(user_id, idempotency_key)
    WHERE idempotency_key IS NOT NULL
      ''',

    ],
    4: [
      '''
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
)
      ''',

      '''
CREATE INDEX IF NOT EXISTS idx_piggy_budget_plans_user
    ON piggy_budget_plans(user_id, status, start_date DESC)
      ''',

      '''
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
)
      ''',

      '''
CREATE INDEX IF NOT EXISTS idx_piggy_budget_cat_limits_budget
    ON piggy_budget_category_limits(budget_id, user_id)
      ''',

      '''
CREATE TABLE IF NOT EXISTS piggy_budget_alerts (
    id TEXT PRIMARY KEY,
    budget_id TEXT NOT NULL,
    user_id TEXT NOT NULL,
    category TEXT NOT NULL DEFAULT 'OVERALL',
    threshold_pct INTEGER NOT NULL,
    period_key TEXT NOT NULL,
    message TEXT NOT NULL,
    created_at TEXT NOT NULL
)
      ''',

      '''
CREATE UNIQUE INDEX IF NOT EXISTS idx_piggy_budget_alerts_dedup
    ON piggy_budget_alerts(budget_id, category, threshold_pct, period_key)
      ''',

      '''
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
)
      ''',

      '''
CREATE UNIQUE INDEX IF NOT EXISTS idx_piggy_budget_history_unique
    ON piggy_budget_history(budget_id, period_key)
      ''',

    ],
    5: [
      '''
CREATE TABLE IF NOT EXISTS piggy_reminders (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    title TEXT NOT NULL,
    description TEXT,
    reminder_date TEXT NOT NULL, -- YYYY-MM-DD
    reminder_time TEXT, -- HH:MM
    reminder_type TEXT NOT NULL DEFAULT 'CUSTOM', -- BILL | BUDGET | SAVINGS | CUSTOM
    related_entity_type TEXT, -- BILL | BUDGET | JAR
    related_entity_id TEXT,
    notify_enabled INTEGER NOT NULL DEFAULT 1,
    status TEXT NOT NULL DEFAULT 'PENDING', -- PENDING | COMPLETED | DISMISSED
    completed_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
)
      ''',

      '''
CREATE INDEX IF NOT EXISTS idx_piggy_reminders_user_date
    ON piggy_reminders(user_id, reminder_date ASC, status)
      ''',

    ],
    6: [
      '''
CREATE TABLE IF NOT EXISTS piggy_recurring_schedules (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    title TEXT NOT NULL,
    transaction_type TEXT NOT NULL, -- INCOME | EXPENSE
    amount TEXT NOT NULL,
    currency TEXT NOT NULL DEFAULT 'INR',
    decimal_places INTEGER NOT NULL DEFAULT 2,
    category TEXT NOT NULL,
    category_id TEXT,
    subcategory TEXT,
    account_id TEXT,
    payment_method TEXT,
    notes TEXT,
    frequency TEXT NOT NULL, -- DAILY | WEEKLY | BIWEEKLY | MONTHLY | QUARTERLY | YEARLY
    start_date TEXT NOT NULL, -- YYYY-MM-DD
    anchor_day INTEGER NOT NULL, -- 1..31 to prevent month-end drift
    next_occurrence_date TEXT NOT NULL, -- YYYY-MM-DD
    end_date TEXT, -- optional YYYY-MM-DD
    max_occurrences INTEGER,
    generated_count INTEGER NOT NULL DEFAULT 0,
    posting_mode TEXT NOT NULL DEFAULT 'REQUIRE_CONFIRMATION', -- REQUIRE_CONFIRMATION | AUTOMATIC
    status TEXT NOT NULL DEFAULT 'ACTIVE', -- ACTIVE | PAUSED | CANCELLED
    paused_at TEXT,
    cancelled_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
)
      ''',

      '''
CREATE INDEX IF NOT EXISTS idx_piggy_rec_sched_user_next
    ON piggy_recurring_schedules(user_id, status, next_occurrence_date ASC)
      ''',

      '''
CREATE TABLE IF NOT EXISTS piggy_recurring_occurrences (
    id TEXT PRIMARY KEY,
    schedule_id TEXT NOT NULL,
    user_id TEXT NOT NULL,
    occurrence_date TEXT NOT NULL, -- YYYY-MM-DD
    amount TEXT NOT NULL,
    status TEXT NOT NULL, -- PENDING_APPROVAL | POSTED | SKIPPED | FAILED
    linked_transaction_id TEXT,
    error_message TEXT,
    posted_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
)
      ''',

      '''
CREATE UNIQUE INDEX IF NOT EXISTS idx_piggy_rec_occ_unique
    ON piggy_recurring_occurrences(schedule_id, occurrence_date)
      ''',

      '''
CREATE INDEX IF NOT EXISTS idx_piggy_rec_occ_user_status
    ON piggy_recurring_occurrences(user_id, status, occurrence_date ASC)
      ''',

    ],
    7: [
      '''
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
)
      ''',

      '''
CREATE UNIQUE INDEX IF NOT EXISTS idx_piggy_intel_user_dedup
    ON piggy_intelligence_insights(user_id, dedup_key)
      ''',

      '''
CREATE INDEX IF NOT EXISTS idx_piggy_intel_user_status
    ON piggy_intelligence_insights(user_id, status, created_at DESC)
      ''',

    ],
    8: [
      '''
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
)
      ''',

      '''
CREATE INDEX IF NOT EXISTS idx_piggy_wishlist_user_status
    ON piggy_wishlist_items(user_id, status, created_at DESC)
      ''',

      '''
CREATE UNIQUE INDEX IF NOT EXISTS idx_piggy_wishlist_unique_tx
    ON piggy_wishlist_items(linked_transaction_id)
    WHERE linked_transaction_id IS NOT NULL
      ''',

      '''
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
)
      ''',

      '''
CREATE INDEX IF NOT EXISTS idx_piggy_purchase_plans_user_status
    ON piggy_purchase_plans(user_id, status, planned_date ASC)
      ''',

    ],
    9: [
      '''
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
)
      ''',

      '''
CREATE INDEX IF NOT EXISTS idx_piggy_challenges_user_status
    ON piggy_challenges(user_id, status, end_date ASC)
      ''',

      '''
CREATE TABLE IF NOT EXISTS piggy_challenge_milestones (
    id TEXT PRIMARY KEY,
    challenge_id TEXT NOT NULL,
    user_id TEXT NOT NULL,
    milestone_pct INTEGER NOT NULL, -- 25 | 50 | 75 | 100
    achieved_at TEXT NOT NULL
)
      ''',

      '''
CREATE UNIQUE INDEX IF NOT EXISTS idx_piggy_challenge_milestones_unique
    ON piggy_challenge_milestones(challenge_id, milestone_pct)
      ''',

    ],
    10: [
      '''
CREATE TABLE IF NOT EXISTS piggy_savings_streaks (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    name TEXT NOT NULL,
    cadence TEXT NOT NULL, -- DAILY | WEEKLY | MONTHLY
    min_amount TEXT NOT NULL,
    start_date TEXT NOT NULL, -- YYYY-MM-DD
    linked_jar_id TEXT,
    status TEXT NOT NULL DEFAULT 'ACTIVE', -- ACTIVE | PAUSED | ENDED
    paused_at TEXT,
    ended_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
)
      ''',

      '''
CREATE INDEX IF NOT EXISTS idx_piggy_streaks_user_status
    ON piggy_savings_streaks(user_id, status, start_date ASC)
      ''',

      '''
CREATE TABLE IF NOT EXISTS piggy_savings_streak_milestones (
    id TEXT PRIMARY KEY,
    streak_id TEXT NOT NULL,
    user_id TEXT NOT NULL,
    milestone_count INTEGER NOT NULL, -- 3 | 7 | 14 | 30 | 50 | 100 | 365
    achieved_at TEXT NOT NULL
)
      ''',

      '''
CREATE UNIQUE INDEX IF NOT EXISTS idx_piggy_streak_milestones_unique
    ON piggy_savings_streak_milestones(streak_id, milestone_count)
      ''',

    ],
    11: [
      '''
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
)
      ''',

      '''
CREATE UNIQUE INDEX IF NOT EXISTS idx_piggy_health_user_period_ver
    ON piggy_financial_health_snapshots(user_id, period_label, formula_version)
      ''',

      '''
CREATE INDEX IF NOT EXISTS idx_piggy_health_user_created
    ON piggy_financial_health_snapshots(user_id, created_at DESC)
      ''',

    ],
    12: [
      '''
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
)
      ''',

      '''
CREATE INDEX IF NOT EXISTS idx_piggy_simulations_user_archived
    ON piggy_simulations(user_id, is_archived, created_at DESC)
      ''',

    ],
    13: [
      '''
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
)
      ''',

      '''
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
)
      ''',

      '''
CREATE INDEX IF NOT EXISTS idx_piggy_ef_act_fund_date
    ON piggy_emergency_fund_activities(fund_id, user_id, created_at DESC)
      ''',

    ],
    14: [
      '''
CREATE TABLE IF NOT EXISTS piggy_journal_entries (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    title TEXT NOT NULL,
    body TEXT NOT NULL,
    entry_type TEXT NOT NULL DEFAULT 'FREE_FORM', -- DAILY_REFLECTION | PURCHASE_REFLECTION | SAVINGS_REFLECTION | MONTHLY_REVIEW | GOAL_REFLECTION | FINANCIAL_DECISION | FREE_FORM
    entry_date TEXT NOT NULL, -- YYYY-MM-DD
    tags_json TEXT NOT NULL DEFAULT '[]',
    mood TEXT, -- Confident | Happy | Motivated | Neutral | Concerned | Regretful | Stressed | Uncertain
    amount TEXT,
    category TEXT,
    linked_record_type TEXT,
    linked_record_id TEXT,
    is_archived INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
)
      ''',

      '''
CREATE INDEX IF NOT EXISTS idx_piggy_journal_user_date
    ON piggy_journal_entries(user_id, is_archived, entry_date DESC, created_at DESC)
      ''',

    ],
  };
}
