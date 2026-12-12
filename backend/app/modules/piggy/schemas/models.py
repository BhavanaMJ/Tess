from __future__ import annotations

from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class TransactionType(str, Enum):
    INCOME = "INCOME"
    EXPENSE = "EXPENSE"
    SAVINGS_ALLOCATION = "SAVINGS_ALLOCATION"
    INTERNAL_TRANSFER = "INTERNAL_TRANSFER"


class AccountType(str, Enum):
    CHECKING = "CHECKING"
    SAVINGS = "SAVINGS"
    WALLET = "WALLET"
    EMERGENCY_FUND = "EMERGENCY_FUND"
    CASH = "CASH"


class ReportingPeriod(str, Enum):
    THIS_MONTH = "this_month"
    LAST_MONTH = "last_month"
    LAST_3_MONTHS = "last_3_months"
    LAST_6_MONTHS = "last_6_months"
    THIS_YEAR = "this_year"


class BillStatus(str, Enum):
    SCHEDULED = "SCHEDULED"
    CONFIRMED = "CONFIRMED"
    PAID = "PAID"
    CANCELLED = "CANCELLED"


class AccountCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    account_type: AccountType = AccountType.CHECKING
    opening_balance: str = Field(default="0.00")
    currency: str = Field(default="INR", min_length=3, max_length=3)
    decimal_places: int = Field(default=2, ge=0, le=4)
    is_emergency_fund: bool = False


class AccountResponse(BaseModel):
    id: str
    user_id: str
    name: str
    account_type: AccountType
    opening_balance: str
    currency: str
    decimal_places: int
    is_emergency_fund: bool
    is_active: bool
    created_at: str
    updated_at: str


class TransactionSortBy(str, Enum):
    NEWEST = "newest"
    OLDEST = "oldest"
    HIGHEST_AMOUNT = "highest_amount"
    LOWEST_AMOUNT = "lowest_amount"


class TransactionCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=160)
    amount: str = Field(..., min_length=1)
    currency: str = Field(default="INR", min_length=3, max_length=3)
    decimal_places: int = Field(default=2, ge=0, le=4)
    transaction_type: TransactionType
    category: str = Field(..., min_length=1, max_length=80)
    category_id: Optional[str] = None
    subcategory_id: Optional[str] = None
    subcategory: Optional[str] = Field(default=None, max_length=80)
    payment_method: Optional[str] = Field(default=None, max_length=60)
    transaction_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    transaction_time: Optional[str] = Field(default=None, max_length=20)
    account_id: Optional[str] = None
    target_account_id: Optional[str] = None
    notes: Optional[str] = Field(default=None, max_length=500)
    is_simulated: bool = False


class TransactionUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=160)
    amount: Optional[str] = None
    transaction_type: Optional[TransactionType] = None
    category: Optional[str] = Field(default=None, min_length=1, max_length=80)
    category_id: Optional[str] = None
    subcategory_id: Optional[str] = None
    subcategory: Optional[str] = Field(default=None, max_length=80)
    payment_method: Optional[str] = Field(default=None, max_length=60)
    transaction_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    transaction_time: Optional[str] = Field(default=None, max_length=20)
    account_id: Optional[str] = None
    target_account_id: Optional[str] = None
    notes: Optional[str] = Field(default=None, max_length=500)
    is_reversed: Optional[bool] = None


class TransactionResponse(BaseModel):
    id: str
    user_id: str
    account_id: Optional[str] = None
    target_account_id: Optional[str] = None
    title: str
    amount: str
    currency: str
    decimal_places: int
    transaction_type: TransactionType
    category: str
    category_id: Optional[str] = None
    subcategory_id: Optional[str] = None
    subcategory: Optional[str] = None
    payment_method: Optional[str] = None
    transaction_date: str
    transaction_time: Optional[str] = None
    notes: Optional[str] = None
    attachment_count: int = 0
    is_simulated: bool
    is_reversed: bool
    is_deleted: bool
    created_at: str
    updated_at: str


class SubcategoryCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=80)


class SubcategoryResponse(BaseModel):
    id: str
    category_id: str
    user_id: str
    name: str
    created_at: str


class CategoryCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=80)
    transaction_type: TransactionType
    icon_name: str = Field(default="category", max_length=60)
    color_hex: str = Field(default="#F4A6B7", max_length=16)


class CategoryUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=80)
    icon_name: Optional[str] = Field(default=None, max_length=60)
    color_hex: Optional[str] = Field(default=None, max_length=16)


class CategoryResponse(BaseModel):
    id: str
    user_id: str
    name: str
    transaction_type: TransactionType
    icon_name: str
    color_hex: str
    is_builtin: bool
    subcategories: List[SubcategoryResponse] = Field(default_factory=list)
    created_at: str
    updated_at: str


class AttachmentResponse(BaseModel):
    id: str
    transaction_id: str
    user_id: str
    filename: str
    content_type: str
    size_bytes: int
    created_at: str


class SavingsJarCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = Field(default=None, max_length=300)
    target_amount: str = Field(..., min_length=1)
    saved_amount: str = Field(default="0.00")
    currency: str = Field(default="INR", min_length=3, max_length=3)
    decimal_places: int = Field(default=2, ge=0, le=4)
    target_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    color_hex: Optional[str] = None
    icon_name: Optional[str] = None
    jar_style: str = Field(default="classic", max_length=40)


class SavingsJarUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    description: Optional[str] = Field(default=None, max_length=300)
    target_amount: Optional[str] = None
    saved_amount: Optional[str] = None
    add_amount: Optional[str] = None
    target_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    color_hex: Optional[str] = None
    jar_style: Optional[str] = Field(default=None, max_length=40)
    status: Optional[str] = Field(
        default=None,
        pattern=r"^(ACTIVE|PAUSED|GOAL_REACHED|PURCHASE_CONFIRMED|COMPLETED|ARCHIVED)$",
    )


class SavingsJarResponse(BaseModel):
    id: str
    user_id: str
    name: str
    description: Optional[str] = None
    target_amount: str
    saved_amount: str
    remaining_amount: str = "0.00"
    currency: str
    decimal_places: int
    progress_pct: str
    estimated_completion_date: Optional[str] = None
    target_date: Optional[str] = None
    color_hex: Optional[str] = None
    icon_name: Optional[str] = None
    jar_style: str = "classic"
    status: str
    paused_at: Optional[str] = None
    goal_reached_at: Optional[str] = None
    completed_at: Optional[str] = None
    archived_at: Optional[str] = None
    created_at: str
    updated_at: str


class JarAmountRequest(BaseModel):
    amount: str = Field(..., min_length=1)
    note: Optional[str] = Field(default=None, max_length=300)
    source_account_id: Optional[str] = None
    idempotency_key: Optional[str] = Field(default=None, max_length=80)


class JarTransferRequest(BaseModel):
    target_jar_id: str = Field(..., min_length=1)
    amount: str = Field(..., min_length=1)
    note: Optional[str] = Field(default=None, max_length=300)
    idempotency_key: Optional[str] = Field(default=None, max_length=80)


class JarPurchaseConfirmationRequest(BaseModel):
    purchase_amount: str = Field(..., min_length=1)
    purchase_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    description: str = Field(..., min_length=1, max_length=160)
    category: str = Field(default="Shopping", min_length=1, max_length=80)
    payment_method: Optional[str] = Field(default="UPI", max_length=60)
    complete_jar: bool = True
    idempotency_key: Optional[str] = Field(default=None, max_length=80)


class JarActivityResponse(BaseModel):
    id: str
    user_id: str
    jar_id: str
    activity_type: str
    amount: str
    currency: str
    decimal_places: int
    note: Optional[str] = None
    source_account_id: Optional[str] = None
    linked_transaction_id: Optional[str] = None
    linked_transfer_id: Optional[str] = None
    reversal_of_id: Optional[str] = None
    is_reversed: bool = False
    created_at: str


class JarMilestone(BaseModel):
    percent: int
    reached: bool
    label: str


class JarProgressResponse(BaseModel):
    jar_id: str
    saved_amount: str
    target_amount: str
    remaining_amount: str
    progress_pct: str
    contribution_total: str
    withdrawal_total: str
    average_contribution: str
    days_remaining: Optional[int] = None
    required_per_day: Optional[str] = None
    required_per_week: Optional[str] = None
    required_per_month: Optional[str] = None
    estimated_completion_date: Optional[str] = None
    milestones: List[JarMilestone]


class JarPurchaseConfirmationResponse(BaseModel):
    jar: SavingsJarResponse
    transaction: TransactionResponse
    remaining_amount: str


class BudgetUpsert(BaseModel):
    period_month: str = Field(..., pattern=r"^\d{4}-\d{2}$")
    category: str = Field(default="OVERALL", min_length=1, max_length=80)
    budget_amount: str = Field(..., min_length=1)
    currency: str = Field(default="INR", min_length=3, max_length=3)
    decimal_places: int = Field(default=2, ge=0, le=4)
    warning_threshold_pct: int = Field(default=80, ge=1, le=100)


class BudgetRecordResponse(BaseModel):
    id: str
    user_id: str
    period_month: str
    category: str
    budget_amount: str
    currency: str
    decimal_places: int
    warning_threshold_pct: int
    created_at: str
    updated_at: str


class BillCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    amount: str = Field(..., min_length=1)
    currency: str = Field(default="INR", min_length=3, max_length=3)
    decimal_places: int = Field(default=2, ge=0, le=4)
    due_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    status: BillStatus = BillStatus.SCHEDULED
    category: Optional[str] = Field(default=None, max_length=80)
    notes: Optional[str] = Field(default=None, max_length=300)


class BillUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    amount: Optional[str] = None
    due_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    status: Optional[BillStatus] = None
    category: Optional[str] = Field(default=None, max_length=80)
    notes: Optional[str] = Field(default=None, max_length=300)


class BillResponse(BaseModel):
    id: str
    user_id: str
    name: str
    amount: str
    currency: str
    decimal_places: int
    due_date: str
    status: BillStatus
    effective_status: str
    days_until_due: int
    category: Optional[str] = None
    notes: Optional[str] = None
    created_at: str
    updated_at: str


class PeriodInfo(BaseModel):
    key: ReportingPeriod
    label: str
    start_date: str
    end_date: str


class BalanceSummary(BaseModel):
    available_balance: str
    emergency_fund_balance: str
    total_income_all_time: str
    total_expense_all_time: str
    opening_balance_total: str
    currency: str = "INR"
    decimal_places: int = 2


class PeriodFinancialSummary(BaseModel):
    income: str
    expenses: str
    net_savings: str
    savings_rate: str
    previous_period_income: str
    previous_period_expenses: str
    currency: str = "INR"
    decimal_places: int = 2


class MonthlyChartPoint(BaseModel):
    month_key: str
    label: str
    income: str
    expenses: str
    net_savings: str


class SavingsGoalsOverview(BaseModel):
    active_count: int
    total_saved: str
    total_target: str
    overall_progress_pct: str
    jars: List[SavingsJarResponse]


class BudgetCategoryHighlight(BaseModel):
    category: str
    budget_amount: Optional[str] = None
    actual_spending: str
    utilization_pct: Optional[str] = None
    status: str  # NORMAL | WARNING | EXCEEDED | UNBUDGETED


class BudgetOverview(BaseModel):
    has_budget: bool
    period_month: str
    overall_budget: str
    actual_spending: str
    remaining_amount: str
    utilization_pct: str
    warning_state: str  # NORMAL | WARNING | EXCEEDED | UNSET
    category_highlights: List[BudgetCategoryHighlight]


class FinancialInsight(BaseModel):
    id: str
    title: str
    description: str
    severity: str  # INFO | POSITIVE | WARNING
    category: str  # SAVINGS | BUDGET | SPENDING | CASHFLOW


class DashboardResponse(BaseModel):
    currency: str = "INR"
    locale: str = "en-IN"
    decimal_places: int = 2
    reference_date: str
    period: PeriodInfo
    balance: BalanceSummary
    summaries: PeriodFinancialSummary
    chart_series: List[MonthlyChartPoint]
    savings_goals: SavingsGoalsOverview
    budget: BudgetOverview
    upcoming_bills: List[BillResponse]
    recent_transactions: List[TransactionResponse]
    insights: List[FinancialInsight]
    notifications_unread_count: int = 0
    category_breakdown: Dict[str, str] = Field(default_factory=dict)



# ── Feature 04: Budget Planner Schemas ───────────────────────────────────────


class BudgetPlanType(str, Enum):
    OVERALL = "OVERALL"
    CATEGORY = "CATEGORY"
    COMBINED = "COMBINED"


class BudgetPeriodType(str, Enum):
    MONTHLY = "MONTHLY"
    WEEKLY = "WEEKLY"
    CUSTOM = "CUSTOM"


class RolloverPolicy(str, Enum):
    NONE = "NONE"
    CARRY_UNUSED = "CARRY_UNUSED"


class BudgetCategoryLimitInput(BaseModel):
    category_id: Optional[str] = None
    category: str = Field(..., min_length=1, max_length=80)
    limit_amount: str = Field(..., min_length=1)


class BudgetPlanCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    budget_type: BudgetPlanType = BudgetPlanType.COMBINED
    period_type: BudgetPeriodType = BudgetPeriodType.MONTHLY
    period_month: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}$")
    start_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    end_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    overall_limit: str = Field(default="0.00")
    rollover_policy: RolloverPolicy = RolloverPolicy.NONE
    alert_thresholds: List[int] = Field(default_factory=lambda: [50, 75, 90, 100])
    category_limits: List[BudgetCategoryLimitInput] = Field(default_factory=list)


class BudgetPlanUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    overall_limit: Optional[str] = None
    rollover_policy: Optional[RolloverPolicy] = None
    alert_thresholds: Optional[List[int]] = None
    category_limits: Optional[List[BudgetCategoryLimitInput]] = None


class BudgetCategorySummary(BaseModel):
    category_id: Optional[str] = None
    category: str
    original_limit: str
    rollover_amount: str = "0.00"
    effective_limit: str
    actual_spending: str
    remaining_amount: str
    utilization_pct: str
    transaction_count: int = 0
    status: str  # HEALTHY | APPROACHING | NEAR_LIMIT | EXCEEDED


class BudgetAlertResponse(BaseModel):
    id: str
    budget_id: str
    category: str
    threshold_pct: int
    period_key: str
    message: str
    created_at: str


class BudgetHistoryResponse(BaseModel):
    id: str
    budget_id: str
    period_key: str
    start_date: str
    end_date: str
    original_limit: str
    rollover_amount: str
    effective_limit: str
    actual_spending: str
    remaining_amount: str
    overspending: str
    status: str
    finalized_at: str


class BudgetPlanResponse(BaseModel):
    id: str
    user_id: str
    name: str
    budget_type: BudgetPlanType
    period_type: BudgetPeriodType
    period_month: Optional[str] = None
    start_date: str
    end_date: str
    original_limit: str
    rollover_policy: RolloverPolicy
    rollover_amount: str
    effective_limit: str
    actual_spending: str
    remaining_amount: str
    utilization_pct: str
    transaction_count: int
    avg_daily_spending: str
    avg_transaction_amount: str
    remaining_days: int
    recommended_daily_allowance: str
    projected_end_spending: str
    variance: str
    previous_period_spending: str
    status: str
    alert_thresholds: List[int]
    category_summaries: List[BudgetCategorySummary] = Field(default_factory=list)
    alerts: List[BudgetAlertResponse] = Field(default_factory=list)
    paused_at: Optional[str] = None
    archived_at: Optional[str] = None
    finalized_at: Optional[str] = None
    created_at: str
    updated_at: str


# ── Feature 05: Financial Calendar Schemas ───────────────────────────────────


class CalendarEventType(str, Enum):
    INCOME = "INCOME"
    EXPENSE = "EXPENSE"
    BILL = "BILL"
    BUDGET = "BUDGET"
    SAVINGS_MILESTONE = "SAVINGS_MILESTONE"
    REMINDER = "REMINDER"


class ReminderStatus(str, Enum):
    PENDING = "PENDING"
    COMPLETED = "COMPLETED"
    DISMISSED = "DISMISSED"


class ReminderCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=140)
    description: Optional[str] = Field(default=None, max_length=400)
    reminder_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    reminder_time: Optional[str] = Field(default=None, max_length=20)
    reminder_type: str = Field(default="CUSTOM", max_length=40)
    related_entity_type: Optional[str] = Field(default=None, max_length=40)
    related_entity_id: Optional[str] = None
    notify_enabled: bool = True


class ReminderUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=140)
    description: Optional[str] = Field(default=None, max_length=400)
    reminder_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    reminder_time: Optional[str] = Field(default=None, max_length=20)
    status: Optional[ReminderStatus] = None
    notify_enabled: Optional[bool] = None


class ReminderResponse(BaseModel):
    id: str
    user_id: str
    title: str
    description: Optional[str] = None
    reminder_date: str
    reminder_time: Optional[str] = None
    reminder_type: str
    related_entity_type: Optional[str] = None
    related_entity_id: Optional[str] = None
    notify_enabled: bool
    status: ReminderStatus
    completed_at: Optional[str] = None
    created_at: str
    updated_at: str


# ---------------------------------------------------------------------------
# Feature 11: Savings Streaks
# ---------------------------------------------------------------------------


class StreakCadence(str, Enum):
    DAILY = "DAILY"
    WEEKLY = "WEEKLY"
    MONTHLY = "MONTHLY"


class StreakStatus(str, Enum):
    ACTIVE = "ACTIVE"
    PAUSED = "PAUSED"
    ENDED = "ENDED"


class StreakCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=160)
    cadence: StreakCadence
    min_amount: str
    start_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    linked_jar_id: Optional[str] = None


class StreakUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=160)
    min_amount: Optional[str] = None


class StreakPeriodSummary(BaseModel):
    period_start: str
    period_end: str
    contributed_amount: str
    met: bool
    is_current: bool


class StreakMilestoneResponse(BaseModel):
    id: str
    streak_id: str
    milestone_count: int
    achieved_at: str


class StreakResponse(BaseModel):
    id: str
    user_id: str
    name: str
    cadence: StreakCadence
    min_amount: str
    start_date: str
    linked_jar_id: Optional[str] = None
    status: StreakStatus
    current_streak: int = 0
    longest_streak: int = 0
    total_successful_periods: int = 0
    total_missed_periods: int = 0
    current_period_amount: str = "0.00"
    current_period_remaining: str = "0.00"
    next_deadline: str
    last_qualifying_date: Optional[str] = None
    recent_periods: List[StreakPeriodSummary] = Field(default_factory=list)
    milestones: List[StreakMilestoneResponse] = Field(default_factory=list)
    created_at: str
    updated_at: str


# ---------------------------------------------------------------------------
# Feature 12: Financial Health Score
# ---------------------------------------------------------------------------


class HealthDimensionScore(BaseModel):
    key: str
    name: str
    base_weight_pct: int
    effective_weight_pct: int
    score: Optional[int] = None
    available: bool
    reason: str
    suggestion: Optional[str] = None


class HealthScoreResponse(BaseModel):
    period_label: str
    formula_version: str = "v1.0"
    overall_score: int
    band: str
    is_provisional: bool
    confidence_level: str
    data_coverage_pct: int
    previous_score: Optional[int] = None
    score_delta: Optional[int] = None
    dimensions: List[HealthDimensionScore] = Field(default_factory=list)
    recommendations: List[str] = Field(default_factory=list)
    disclaimer: str = (
        "Educational financial wellness indicator based on recorded Piggy data; "
        "not a credit score or professional financial assessment."
    )
    evaluated_at: str


class HealthSnapshotSummary(BaseModel):
    id: str
    period_label: str
    formula_version: str
    overall_score: int
    band: str
    is_provisional: bool
    confidence_level: str
    data_coverage_pct: int
    created_at: str


# ---------------------------------------------------------------------------
# Feature 13: What-if Simulator
# ---------------------------------------------------------------------------



class ScenarioType(str, Enum):
    SAVINGS_PROJECTION = "SAVINGS_PROJECTION"
    EXPENSE_CHANGE = "EXPENSE_CHANGE"
    INCOME_CHANGE = "INCOME_CHANGE"
    PURCHASE_IMPACT = "PURCHASE_IMPACT"
    GOAL_PROJECTION = "GOAL_PROJECTION"
    COMBINED = "COMBINED"


class SimulationAssumptions(BaseModel):
    monthly_income_delta: str = "0.00"
    monthly_expense_delta: str = "0.00"
    monthly_savings_contribution: str = "0.00"
    one_time_purchase_amount: str = "0.00"
    purchase_month: int = Field(default=1, ge=1, le=120)
    target_amount: Optional[str] = None
    starting_savings: str = "0.00"


class SimulationMonthPoint(BaseModel):
    month_index: int
    opening_balance: str
    income: str
    expenses: str
    purchase_impact: str
    savings_contribution: str
    closing_balance: str
    cumulative_savings: str


class SimulationCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=160)
    scenario_type: ScenarioType
    duration_months: int = Field(default=12, ge=1, le=120)
    assumptions: SimulationAssumptions = Field(default_factory=SimulationAssumptions)


class SimulationUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=160)
    duration_months: Optional[int] = Field(default=None, ge=1, le=120)
    assumptions: Optional[SimulationAssumptions] = None
    is_archived: Optional[bool] = None


class SimulationResponse(BaseModel):
    id: Optional[str] = None
    user_id: Optional[str] = None
    name: str
    scenario_type: ScenarioType
    duration_months: int
    assumptions: SimulationAssumptions
    baseline_date: str
    baseline_monthly_income: str
    baseline_monthly_expenses: str
    baseline_available_balance: str
    projected_final_balance: str
    projected_total_savings: str
    months_to_target: Optional[int] = None
    monthly_series: List[SimulationMonthPoint] = Field(default_factory=list)
    calculation_version: str = "sim-v1.0"
    is_hypothetical: bool = True
    is_archived: bool = False
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


class SimulationCompareRequest(BaseModel):
    scenario_a_id: str
    scenario_b_id: str


class SimulationCompareResponse(BaseModel):
    baseline_available_balance: str
    baseline_monthly_income: str
    baseline_monthly_expenses: str
    scenario_a: SimulationResponse
    scenario_b: SimulationResponse
    final_balance_diff_b_minus_a: str
    total_savings_diff_b_minus_a: str


# ---------------------------------------------------------------------------
# Feature 14: Purchase Affordability Checker
# ---------------------------------------------------------------------------



class AffordabilityAssessRequest(BaseModel):
    purchase_name: str = Field(..., min_length=1, max_length=160)
    purchase_price: str
    category: str = Field(default="Shopping", min_length=1, max_length=80)
    purchase_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    linked_jar_id: Optional[str] = None
    wishlist_item_id: Optional[str] = None
    recurring_monthly_cost: str = "0.00"
    installment_months: int = Field(default=1, ge=1, le=60)
    notes: Optional[str] = Field(default=None, max_length=500)


class AffordabilityCompareRequest(BaseModel):
    scenario_a: AffordabilityAssessRequest
    scenario_b: AffordabilityAssessRequest


class AffordabilityCompareResponse(BaseModel):
    scenario_a: AffordabilityAssessmentResponse
    scenario_b: AffordabilityAssessmentResponse
    projected_balance_diff_b_minus_a: str


# ---------------------------------------------------------------------------
# Feature 15: Emergency Fund Tracker
# ---------------------------------------------------------------------------



class EmergencyFundSetupRequest(BaseModel):
    name: str = Field(default="Emergency Fund", min_length=1, max_length=160)
    target_coverage_months: int = Field(default=6, ge=1, le=60)
    monthly_essential_expenses: str
    linked_jar_id: Optional[str] = None
    monthly_contribution_target: Optional[str] = None
    status: str = "ACTIVE"


class EmergencyFundContributionRequest(BaseModel):
    amount: str
    activity_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    notes: Optional[str] = Field(default=None, max_length=500)


class EmergencyFundWithdrawalRequest(BaseModel):
    amount: str
    reason: str = Field(..., min_length=1, max_length=160)
    activity_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    notes: Optional[str] = Field(default=None, max_length=500)


class EmergencyFundActivityResponse(BaseModel):
    id: str
    fund_id: str
    activity_type: str
    amount: str
    reason: Optional[str] = None
    notes: Optional[str] = None
    activity_date: str
    is_reversed: bool = False
    reversed_at: Optional[str] = None
    created_at: str


class EmergencyFundResponse(BaseModel):
    id: Optional[str] = None
    user_id: str
    is_configured: bool = True
    name: str = "Emergency Fund"
    target_coverage_months: int = 6
    monthly_essential_expenses: str = "0.00"
    target_amount: str = "0.00"
    current_balance: str = "0.00"
    remaining_amount: str = "0.00"
    progress_pct: str = "0.00"
    coverage_months: Optional[str] = None
    linked_jar_id: Optional[str] = None
    monthly_contribution_target: Optional[str] = None
    status: str = "ACTIVE"
    recommendation: str = ""
    recent_activities: List[EmergencyFundActivityResponse] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Feature 16: Financial Journal
# ---------------------------------------------------------------------------



class JournalEntryType(str, Enum):
    DAILY_REFLECTION = "DAILY_REFLECTION"
    PURCHASE_REFLECTION = "PURCHASE_REFLECTION"
    SAVINGS_REFLECTION = "SAVINGS_REFLECTION"
    MONTHLY_REVIEW = "MONTHLY_REVIEW"
    GOAL_REFLECTION = "GOAL_REFLECTION"
    FINANCIAL_DECISION = "FINANCIAL_DECISION"
    FREE_FORM = "FREE_FORM"


class JournalEntryCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=160)
    body: str = Field(..., min_length=1, max_length=10000)
    entry_type: JournalEntryType = JournalEntryType.FREE_FORM
    entry_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    tags: List[str] = Field(default_factory=list)
    mood: Optional[str] = Field(default=None, max_length=40)
    amount: Optional[str] = None
    category: Optional[str] = Field(default=None, max_length=80)
    linked_record_type: Optional[str] = Field(default=None, max_length=60)
    linked_record_id: Optional[str] = Field(default=None, max_length=80)


class JournalEntryUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=160)
    body: Optional[str] = Field(default=None, min_length=1, max_length=10000)
    entry_type: Optional[JournalEntryType] = None
    entry_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    tags: Optional[List[str]] = None
    mood: Optional[str] = Field(default=None, max_length=40)
    amount: Optional[str] = None
    category: Optional[str] = Field(default=None, max_length=80)


class JournalEntryResponse(BaseModel):
    id: str
    user_id: str
    title: str
    body: str
    entry_type: JournalEntryType
    entry_date: str
    tags: List[str] = Field(default_factory=list)
    mood: Optional[str] = None
    amount: Optional[str] = None
    category: Optional[str] = None
    linked_record_type: Optional[str] = None
    linked_record_id: Optional[str] = None
    is_archived: bool = False
    created_at: str
    updated_at: str


class JournalSummaryResponse(BaseModel):
    total_entries: int
    entries_this_month: int
    entry_type_counts: Dict[str, int] = Field(default_factory=dict)
    top_tags: Dict[str, int] = Field(default_factory=dict)




class CalendarEventResponse(BaseModel):
    event_id: str
    event_type: CalendarEventType
    title: str
    description: Optional[str] = None
    event_date: str
    event_time: Optional[str] = None
    amount: Optional[str] = None
    currency: str = "INR"
    status: str
    source_entity_type: str
    source_entity_id: str
    category: Optional[str] = None
    is_actual: bool
    days_until: Optional[int] = None


class CalendarDaySummaryResponse(BaseModel):
    target_date: str
    actual_income: str
    actual_expenses: str
    net_cash_flow: str
    income_count: int
    expense_count: int
    bills_due_count: int
    outstanding_bill_amount: str
    events: List[CalendarEventResponse] = Field(default_factory=list)


# ── Feature 06: Financial Analytics Schemas ──────────────────────────────────


class AnalyticsPeriodPreset(str, Enum):
    THIS_MONTH = "this_month"
    LAST_MONTH = "last_month"
    LAST_3_MONTHS = "last_3_months"
    LAST_6_MONTHS = "last_6_months"
    THIS_YEAR = "this_year"
    LAST_YEAR = "last_year"
    ALL_TIME = "all_time"
    CUSTOM = "custom"


class AnalyticsSummaryMetrics(BaseModel):
    total_income: str
    total_expenses: str
    net_savings: str
    savings_rate: Optional[str] = None  # None when total_income <= 0
    avg_daily_expenses: str
    avg_transaction_amount: str
    income_count: int
    expense_count: int
    previous_income: str
    previous_expenses: str
    income_change_pct: Optional[str] = None
    expense_change_pct: Optional[str] = None
    savings_rate_diff_pp: Optional[str] = None


class AnalyticsTrendPoint(BaseModel):
    key: str
    label: str
    income: str
    expenses: str
    net_cash_flow: str


class AnalyticsCategoryItem(BaseModel):
    category: str
    amount: str
    share_pct: str
    transaction_count: int
    previous_amount: str
    change_pct: Optional[str] = None


class AnalyticsSubcategoryItem(BaseModel):
    category: str
    subcategory: str
    amount: str
    share_of_parent_pct: str
    transaction_count: int


class AnalyticsSavingsSummary(BaseModel):
    net_savings: str
    savings_rate: Optional[str] = None
    jar_contributions_total: str
    total_jar_balance: str
    completed_jars_count: int


class AnalyticsSpendingPatterns(BaseModel):
    highest_spending_day: Optional[str] = None
    highest_spending_day_amount: Optional[str] = None
    weekday_avg: Optional[str] = None
    weekend_avg: Optional[str] = None


class AnalyticsOverviewResponse(BaseModel):
    currency: str = "INR"
    locale: str = "en-IN"
    start_date: str
    end_date: str
    previous_start_date: str
    previous_end_date: str
    aggregation: str  # daily | weekly | monthly
    summary: AnalyticsSummaryMetrics
    trends: List[AnalyticsTrendPoint] = Field(default_factory=list)
    categories: List[AnalyticsCategoryItem] = Field(default_factory=list)
    subcategories: List[AnalyticsSubcategoryItem] = Field(default_factory=list)
    savings: AnalyticsSavingsSummary
    budget_performance: List[BudgetPlanResponse] = Field(default_factory=list)
    spending_patterns: AnalyticsSpendingPatterns
    top_expenses: List[TransactionResponse] = Field(default_factory=list)
    top_incomes: List[TransactionResponse] = Field(default_factory=list)
    insights: List[FinancialInsight] = Field(default_factory=list)


# ── Feature 07: Recurring Transactions Schemas ───────────────────────────────


class RecurrenceFrequency(str, Enum):
    DAILY = "DAILY"
    WEEKLY = "WEEKLY"
    BIWEEKLY = "BIWEEKLY"
    MONTHLY = "MONTHLY"
    QUARTERLY = "QUARTERLY"
    YEARLY = "YEARLY"


class PostingMode(str, Enum):
    REQUIRE_CONFIRMATION = "REQUIRE_CONFIRMATION"
    AUTOMATIC = "AUTOMATIC"


class ScheduleStatus(str, Enum):
    ACTIVE = "ACTIVE"
    PAUSED = "PAUSED"
    CANCELLED = "CANCELLED"


class OccurrenceStatus(str, Enum):
    PENDING_APPROVAL = "PENDING_APPROVAL"
    POSTED = "POSTED"
    SKIPPED = "SKIPPED"
    FAILED = "FAILED"


class RecurringScheduleCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=160)
    transaction_type: TransactionType
    amount: str = Field(..., min_length=1)
    currency: str = Field(default="INR", min_length=3, max_length=3)
    decimal_places: int = Field(default=2, ge=0, le=4)
    category: str = Field(..., min_length=1, max_length=80)
    category_id: Optional[str] = None
    subcategory: Optional[str] = Field(default=None, max_length=80)
    account_id: Optional[str] = None
    payment_method: Optional[str] = Field(default=None, max_length=60)
    notes: Optional[str] = Field(default=None, max_length=500)
    frequency: RecurrenceFrequency
    start_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    end_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    max_occurrences: Optional[int] = Field(default=None, ge=1, le=1000)
    posting_mode: PostingMode = PostingMode.REQUIRE_CONFIRMATION


class RecurringScheduleUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=160)
    amount: Optional[str] = None
    category: Optional[str] = Field(default=None, min_length=1, max_length=80)
    payment_method: Optional[str] = Field(default=None, max_length=60)
    notes: Optional[str] = Field(default=None, max_length=500)
    frequency: Optional[RecurrenceFrequency] = None
    end_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    max_occurrences: Optional[int] = Field(default=None, ge=1, le=1000)
    posting_mode: Optional[PostingMode] = None


class RecurringScheduleResponse(BaseModel):
    id: str
    user_id: str
    title: str
    transaction_type: TransactionType
    amount: str
    currency: str
    decimal_places: int
    category: str
    category_id: Optional[str] = None
    subcategory: Optional[str] = None
    account_id: Optional[str] = None
    payment_method: Optional[str] = None
    notes: Optional[str] = None
    frequency: RecurrenceFrequency
    start_date: str
    anchor_day: int
    next_occurrence_date: str
    end_date: Optional[str] = None
    max_occurrences: Optional[int] = None
    generated_count: int
    posting_mode: PostingMode
    status: ScheduleStatus
    paused_at: Optional[str] = None
    cancelled_at: Optional[str] = None
    created_at: str
    updated_at: str


class RecurringOccurrenceResponse(BaseModel):
    id: str
    schedule_id: str
    user_id: str
    occurrence_date: str
    amount: str
    status: OccurrenceStatus
    linked_transaction_id: Optional[str] = None
    error_message: Optional[str] = None
    posted_at: Optional[str] = None
    created_at: str
    updated_at: str
    schedule_title: Optional[str] = None
    transaction_type: Optional[TransactionType] = None
    category: Optional[str] = None


class ProcessDueResponse(BaseModel):
    processed_count: int
    posted_count: int
    pending_count: int
    occurrences: List[RecurringOccurrenceResponse] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Feature 08: Financial Intelligence
# ---------------------------------------------------------------------------


class InsightCategory(str, Enum):
    SPENDING = "SPENDING"
    UNUSUAL = "UNUSUAL"
    INCOME_SAVINGS = "INCOME_SAVINGS"
    BUDGET = "BUDGET"
    RECURRING = "RECURRING"
    CASH_FLOW = "CASH_FLOW"


class InsightSeverity(str, Enum):
    INFO = "INFO"
    POSITIVE = "POSITIVE"
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"


class IntelligenceInsightResponse(BaseModel):
    id: str
    user_id: str
    dedup_key: str
    insight_type: str
    category: InsightCategory
    severity: InsightSeverity
    title: str
    description: str
    supporting_metrics: Dict[str, Any] = Field(default_factory=dict)
    recommendation: str
    period_label: str
    confidence: str
    status: str
    is_read: bool
    dismissed_at: Optional[str] = None
    created_at: str
    updated_at: str


class IntelligenceOverviewResponse(BaseModel):
    period_label: str
    has_sufficient_data: bool
    insufficient_data_message: Optional[str] = None
    total_active_insights: int
    critical_count: int
    warning_count: int
    positive_count: int
    info_count: int
    insights: List[IntelligenceInsightResponse] = Field(default_factory=list)
    last_refreshed_at: str


class AIExplanationResponse(BaseModel):
    insight_id: str
    ai_available: bool
    provider: Optional[str] = None
    explanation: str
    is_ai_generated: bool


# ---------------------------------------------------------------------------
# Feature 09: Wishlist & Purchase Planner
# ---------------------------------------------------------------------------


class WishlistPriority(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    ESSENTIAL = "ESSENTIAL"


class WishlistStatus(str, Enum):
    WISHLIST = "WISHLIST"
    PLANNED = "PLANNED"
    SAVING = "SAVING"
    READY_TO_PURCHASE = "READY_TO_PURCHASE"
    PURCHASED = "PURCHASED"
    CANCELLED = "CANCELLED"


class PurchasePlanStatus(str, Enum):
    ACTIVE = "ACTIVE"
    PAUSED = "PAUSED"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"


class AffordabilityOutcome(str, Enum):
    COMFORTABLE = "COMFORTABLE"
    AFFORDABLE_WITH_CAUTION = "AFFORDABLE_WITH_CAUTION"
    NOT_RECOMMENDED = "NOT_RECOMMENDED"
    INSUFFICIENT_DATA = "INSUFFICIENT_DATA"


class WishlistItemCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=160)
    description: Optional[str] = Field(default=None, max_length=500)
    product_url: Optional[str] = Field(default=None, max_length=500)
    image_url: Optional[str] = Field(default=None, max_length=500)
    estimated_price: str
    category: str = Field(default="Shopping", min_length=1, max_length=80)
    priority: WishlistPriority = WishlistPriority.MEDIUM
    desired_purchase_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    notes: Optional[str] = Field(default=None, max_length=500)


class WishlistItemUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=160)
    description: Optional[str] = Field(default=None, max_length=500)
    product_url: Optional[str] = Field(default=None, max_length=500)
    image_url: Optional[str] = Field(default=None, max_length=500)
    estimated_price: Optional[str] = None
    category: Optional[str] = Field(default=None, min_length=1, max_length=80)
    priority: Optional[WishlistPriority] = None
    desired_purchase_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    notes: Optional[str] = Field(default=None, max_length=500)
    status: Optional[WishlistStatus] = None


class WishlistItemResponse(BaseModel):
    id: str
    user_id: str
    name: str
    description: Optional[str] = None
    product_url: Optional[str] = None
    image_url: Optional[str] = None
    estimated_price: str
    currency: str
    decimal_places: int
    category: str
    priority: WishlistPriority
    desired_purchase_date: Optional[str] = None
    notes: Optional[str] = None
    status: WishlistStatus
    actual_price: Optional[str] = None
    linked_transaction_id: Optional[str] = None
    purchased_at: Optional[str] = None
    created_at: str
    updated_at: str


class PurchasePlanCreate(BaseModel):
    wishlist_item_id: str
    target_amount: str
    planned_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    priority: WishlistPriority = WishlistPriority.MEDIUM
    linked_jar_id: Optional[str] = None
    notes: Optional[str] = Field(default=None, max_length=500)


class PurchasePlanUpdate(BaseModel):
    target_amount: Optional[str] = None
    planned_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    priority: Optional[WishlistPriority] = None
    linked_jar_id: Optional[str] = None
    notes: Optional[str] = Field(default=None, max_length=500)


class PurchasePlanResponse(BaseModel):
    id: str
    user_id: str
    wishlist_item_id: str
    item_name: Optional[str] = None
    item_category: Optional[str] = None
    target_amount: str
    planned_date: Optional[str] = None
    priority: WishlistPriority
    linked_jar_id: Optional[str] = None
    jar_saved_amount: str = "0.00"
    remaining_amount: str = "0.00"
    progress_pct: str = "0.00"
    notes: Optional[str] = None
    status: PurchasePlanStatus
    linked_transaction_id: Optional[str] = None
    completed_at: Optional[str] = None
    created_at: str
    updated_at: str


# ---------------------------------------------------------------------------
# Feature 11: Savings Streaks
# ---------------------------------------------------------------------------


class StreakCadence(str, Enum):
    DAILY = "DAILY"
    WEEKLY = "WEEKLY"
    MONTHLY = "MONTHLY"


class StreakStatus(str, Enum):
    ACTIVE = "ACTIVE"
    PAUSED = "PAUSED"
    ENDED = "ENDED"


class StreakCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=160)
    cadence: StreakCadence
    min_amount: str
    start_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    linked_jar_id: Optional[str] = None


class StreakUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=160)
    min_amount: Optional[str] = None


class StreakPeriodSummary(BaseModel):
    period_start: str
    period_end: str
    contributed_amount: str
    met: bool
    is_current: bool


class StreakMilestoneResponse(BaseModel):
    id: str
    streak_id: str
    milestone_count: int
    achieved_at: str


class StreakResponse(BaseModel):
    id: str
    user_id: str
    name: str
    cadence: StreakCadence
    min_amount: str
    start_date: str
    linked_jar_id: Optional[str] = None
    status: StreakStatus
    current_streak: int = 0
    longest_streak: int = 0
    total_successful_periods: int = 0
    total_missed_periods: int = 0
    current_period_amount: str = "0.00"
    current_period_remaining: str = "0.00"
    next_deadline: str
    last_qualifying_date: Optional[str] = None
    recent_periods: List[StreakPeriodSummary] = Field(default_factory=list)
    milestones: List[StreakMilestoneResponse] = Field(default_factory=list)
    created_at: str
    updated_at: str


# ---------------------------------------------------------------------------
# Feature 12: Financial Health Score
# ---------------------------------------------------------------------------


class HealthDimensionScore(BaseModel):
    key: str
    name: str
    base_weight_pct: int
    effective_weight_pct: int
    score: Optional[int] = None
    available: bool
    reason: str
    suggestion: Optional[str] = None


class HealthScoreResponse(BaseModel):
    period_label: str
    formula_version: str = "v1.0"
    overall_score: int
    band: str
    is_provisional: bool
    confidence_level: str
    data_coverage_pct: int
    previous_score: Optional[int] = None
    score_delta: Optional[int] = None
    dimensions: List[HealthDimensionScore] = Field(default_factory=list)
    recommendations: List[str] = Field(default_factory=list)
    disclaimer: str = (
        "Educational financial wellness indicator based on recorded Piggy data; "
        "not a credit score or professional financial assessment."
    )
    evaluated_at: str


class HealthSnapshotSummary(BaseModel):
    id: str
    period_label: str
    formula_version: str
    overall_score: int
    band: str
    is_provisional: bool
    confidence_level: str
    data_coverage_pct: int
    created_at: str


# ---------------------------------------------------------------------------
# Feature 13: What-if Simulator
# ---------------------------------------------------------------------------



class ScenarioType(str, Enum):
    SAVINGS_PROJECTION = "SAVINGS_PROJECTION"
    EXPENSE_CHANGE = "EXPENSE_CHANGE"
    INCOME_CHANGE = "INCOME_CHANGE"
    PURCHASE_IMPACT = "PURCHASE_IMPACT"
    GOAL_PROJECTION = "GOAL_PROJECTION"
    COMBINED = "COMBINED"


class SimulationAssumptions(BaseModel):
    monthly_income_delta: str = "0.00"
    monthly_expense_delta: str = "0.00"
    monthly_savings_contribution: str = "0.00"
    one_time_purchase_amount: str = "0.00"
    purchase_month: int = Field(default=1, ge=1, le=120)
    target_amount: Optional[str] = None
    starting_savings: str = "0.00"


class SimulationMonthPoint(BaseModel):
    month_index: int
    opening_balance: str
    income: str
    expenses: str
    purchase_impact: str
    savings_contribution: str
    closing_balance: str
    cumulative_savings: str


class SimulationCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=160)
    scenario_type: ScenarioType
    duration_months: int = Field(default=12, ge=1, le=120)
    assumptions: SimulationAssumptions = Field(default_factory=SimulationAssumptions)


class SimulationUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=160)
    duration_months: Optional[int] = Field(default=None, ge=1, le=120)
    assumptions: Optional[SimulationAssumptions] = None
    is_archived: Optional[bool] = None


class SimulationResponse(BaseModel):
    id: Optional[str] = None
    user_id: Optional[str] = None
    name: str
    scenario_type: ScenarioType
    duration_months: int
    assumptions: SimulationAssumptions
    baseline_date: str
    baseline_monthly_income: str
    baseline_monthly_expenses: str
    baseline_available_balance: str
    projected_final_balance: str
    projected_total_savings: str
    months_to_target: Optional[int] = None
    monthly_series: List[SimulationMonthPoint] = Field(default_factory=list)
    calculation_version: str = "sim-v1.0"
    is_hypothetical: bool = True
    is_archived: bool = False
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


class SimulationCompareRequest(BaseModel):
    scenario_a_id: str
    scenario_b_id: str


class SimulationCompareResponse(BaseModel):
    baseline_available_balance: str
    baseline_monthly_income: str
    baseline_monthly_expenses: str
    scenario_a: SimulationResponse
    scenario_b: SimulationResponse
    final_balance_diff_b_minus_a: str
    total_savings_diff_b_minus_a: str


# ---------------------------------------------------------------------------
# Feature 14: Purchase Affordability Checker
# ---------------------------------------------------------------------------



class AffordabilityAssessRequest(BaseModel):
    purchase_name: str = Field(..., min_length=1, max_length=160)
    purchase_price: str
    category: str = Field(default="Shopping", min_length=1, max_length=80)
    purchase_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    linked_jar_id: Optional[str] = None
    wishlist_item_id: Optional[str] = None
    recurring_monthly_cost: str = "0.00"
    installment_months: int = Field(default=1, ge=1, le=60)
    notes: Optional[str] = Field(default=None, max_length=500)


class AffordabilityCompareRequest(BaseModel):
    scenario_a: AffordabilityAssessRequest
    scenario_b: AffordabilityAssessRequest


class AffordabilityCompareResponse(BaseModel):
    scenario_a: AffordabilityAssessmentResponse
    scenario_b: AffordabilityAssessmentResponse
    projected_balance_diff_b_minus_a: str


# ---------------------------------------------------------------------------
# Feature 15: Emergency Fund Tracker
# ---------------------------------------------------------------------------



class EmergencyFundSetupRequest(BaseModel):
    name: str = Field(default="Emergency Fund", min_length=1, max_length=160)
    target_coverage_months: int = Field(default=6, ge=1, le=60)
    monthly_essential_expenses: str
    linked_jar_id: Optional[str] = None
    monthly_contribution_target: Optional[str] = None
    status: str = "ACTIVE"


class EmergencyFundContributionRequest(BaseModel):
    amount: str
    activity_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    notes: Optional[str] = Field(default=None, max_length=500)


class EmergencyFundWithdrawalRequest(BaseModel):
    amount: str
    reason: str = Field(..., min_length=1, max_length=160)
    activity_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    notes: Optional[str] = Field(default=None, max_length=500)


class EmergencyFundActivityResponse(BaseModel):
    id: str
    fund_id: str
    activity_type: str
    amount: str
    reason: Optional[str] = None
    notes: Optional[str] = None
    activity_date: str
    is_reversed: bool = False
    reversed_at: Optional[str] = None
    created_at: str


class EmergencyFundResponse(BaseModel):
    id: Optional[str] = None
    user_id: str
    is_configured: bool = True
    name: str = "Emergency Fund"
    target_coverage_months: int = 6
    monthly_essential_expenses: str = "0.00"
    target_amount: str = "0.00"
    current_balance: str = "0.00"
    remaining_amount: str = "0.00"
    progress_pct: str = "0.00"
    coverage_months: Optional[str] = None
    linked_jar_id: Optional[str] = None
    monthly_contribution_target: Optional[str] = None
    status: str = "ACTIVE"
    recommendation: str = ""
    recent_activities: List[EmergencyFundActivityResponse] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Feature 16: Financial Journal
# ---------------------------------------------------------------------------



class JournalEntryType(str, Enum):
    DAILY_REFLECTION = "DAILY_REFLECTION"
    PURCHASE_REFLECTION = "PURCHASE_REFLECTION"
    SAVINGS_REFLECTION = "SAVINGS_REFLECTION"
    MONTHLY_REVIEW = "MONTHLY_REVIEW"
    GOAL_REFLECTION = "GOAL_REFLECTION"
    FINANCIAL_DECISION = "FINANCIAL_DECISION"
    FREE_FORM = "FREE_FORM"


class JournalEntryCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=160)
    body: str = Field(..., min_length=1, max_length=10000)
    entry_type: JournalEntryType = JournalEntryType.FREE_FORM
    entry_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    tags: List[str] = Field(default_factory=list)
    mood: Optional[str] = Field(default=None, max_length=40)
    amount: Optional[str] = None
    category: Optional[str] = Field(default=None, max_length=80)
    linked_record_type: Optional[str] = Field(default=None, max_length=60)
    linked_record_id: Optional[str] = Field(default=None, max_length=80)


class JournalEntryUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=160)
    body: Optional[str] = Field(default=None, min_length=1, max_length=10000)
    entry_type: Optional[JournalEntryType] = None
    entry_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    tags: Optional[List[str]] = None
    mood: Optional[str] = Field(default=None, max_length=40)
    amount: Optional[str] = None
    category: Optional[str] = Field(default=None, max_length=80)


class JournalEntryResponse(BaseModel):
    id: str
    user_id: str
    title: str
    body: str
    entry_type: JournalEntryType
    entry_date: str
    tags: List[str] = Field(default_factory=list)
    mood: Optional[str] = None
    amount: Optional[str] = None
    category: Optional[str] = None
    linked_record_type: Optional[str] = None
    linked_record_id: Optional[str] = None
    is_archived: bool = False
    created_at: str
    updated_at: str


class JournalSummaryResponse(BaseModel):
    total_entries: int
    entries_this_month: int
    entry_type_counts: Dict[str, int] = Field(default_factory=dict)
    top_tags: Dict[str, int] = Field(default_factory=dict)




class AffordabilityAssessmentResponse(BaseModel):
    wishlist_item_id: str
    estimated_price: str
    available_balance: str
    linked_jar_balance: str = "0.00"
    upcoming_bills_total: str
    pending_recurring_total: str
    remaining_projected_balance: str
    outcome: AffordabilityOutcome
    explanation: str
    limitations: str
    assessed_at: str


class PurchaseCompleteRequest(BaseModel):
    actual_price: str
    category: str = Field(default="Shopping", min_length=1, max_length=80)
    account_id: Optional[str] = None
    payment_method: Optional[str] = Field(default=None, max_length=60)
    purchase_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    notes: Optional[str] = Field(default=None, max_length=500)
    linked_jar_id: Optional[str] = None
    plan_id: Optional[str] = None


# ---------------------------------------------------------------------------
# Feature 10: Challenges
# ---------------------------------------------------------------------------


class ChallengeType(str, Enum):
    SAVINGS_TARGET = "SAVINGS_TARGET"
    NO_SPEND = "NO_SPEND"
    CATEGORY_SPENDING = "CATEGORY_SPENDING"
    BUDGET_ADHERENCE = "BUDGET_ADHERENCE"
    JAR_CONTRIBUTION = "JAR_CONTRIBUTION"


class ChallengeStatus(str, Enum):
    ACTIVE = "ACTIVE"
    PAUSED = "PAUSED"
    COMPLETED = "COMPLETED"
    EXPIRED = "EXPIRED"
    ABANDONED = "ABANDONED"


class ChallengeCatalogItem(BaseModel):
    template_key: str
    title: str
    description: str
    challenge_type: ChallengeType
    suggested_target_amount: str
    suggested_days: int
    category: Optional[str] = None


class ChallengeCreate(BaseModel):
    template_key: Optional[str] = None
    title: str = Field(..., min_length=1, max_length=160)
    description: Optional[str] = Field(default=None, max_length=500)
    challenge_type: ChallengeType
    target_amount: str = "0.00"
    category: Optional[str] = Field(default=None, max_length=80)
    excluded_categories: List[str] = Field(default_factory=list)
    linked_jar_id: Optional[str] = None
    linked_budget_plan_id: Optional[str] = None
    start_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    end_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")


class ChallengeUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=160)
    description: Optional[str] = Field(default=None, max_length=500)
    target_amount: Optional[str] = None
    end_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")


class ChallengeMilestoneResponse(BaseModel):
    id: str
    challenge_id: str
    milestone_pct: int
    achieved_at: str


class ChallengeResponse(BaseModel):
    id: str
    user_id: str
    template_key: Optional[str] = None
    title: str
    description: Optional[str] = None
    challenge_type: ChallengeType
    target_amount: str
    current_value: str = "0.00"
    remaining_value: str = "0.00"
    progress_pct: str = "0.00"
    category: Optional[str] = None
    excluded_categories: List[str] = Field(default_factory=list)
    linked_jar_id: Optional[str] = None
    linked_budget_plan_id: Optional[str] = None
    start_date: str
    end_date: str
    days_elapsed: int = 0
    days_remaining: int = 0
    status: ChallengeStatus
    milestones: List[ChallengeMilestoneResponse] = Field(default_factory=list)
    completed_at: Optional[str] = None
    created_at: str
    updated_at: str



# ---------------------------------------------------------------------------
# Feature 11: Savings Streaks
# ---------------------------------------------------------------------------


class StreakCadence(str, Enum):
    DAILY = "DAILY"
    WEEKLY = "WEEKLY"
    MONTHLY = "MONTHLY"


class StreakStatus(str, Enum):
    ACTIVE = "ACTIVE"
    PAUSED = "PAUSED"
    ENDED = "ENDED"


class StreakCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=160)
    cadence: StreakCadence
    min_amount: str
    start_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    linked_jar_id: Optional[str] = None


class StreakUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=160)
    min_amount: Optional[str] = None


class StreakPeriodSummary(BaseModel):
    period_start: str
    period_end: str
    contributed_amount: str
    met: bool
    is_current: bool


class StreakMilestoneResponse(BaseModel):
    id: str
    streak_id: str
    milestone_count: int
    achieved_at: str


class StreakResponse(BaseModel):
    id: str
    user_id: str
    name: str
    cadence: StreakCadence
    min_amount: str
    start_date: str
    linked_jar_id: Optional[str] = None
    status: StreakStatus
    current_streak: int = 0
    longest_streak: int = 0
    total_successful_periods: int = 0
    total_missed_periods: int = 0
    current_period_amount: str = "0.00"
    current_period_remaining: str = "0.00"
    next_deadline: str
    last_qualifying_date: Optional[str] = None
    recent_periods: List[StreakPeriodSummary] = Field(default_factory=list)
    milestones: List[StreakMilestoneResponse] = Field(default_factory=list)
    created_at: str
    updated_at: str


# ---------------------------------------------------------------------------
# Feature 12: Financial Health Score
# ---------------------------------------------------------------------------


class HealthDimensionScore(BaseModel):
    key: str
    name: str
    base_weight_pct: int
    effective_weight_pct: int
    score: Optional[int] = None
    available: bool
    reason: str
    suggestion: Optional[str] = None


class HealthScoreResponse(BaseModel):
    period_label: str
    formula_version: str = "v1.0"
    overall_score: int
    band: str
    is_provisional: bool
    confidence_level: str
    data_coverage_pct: int
    previous_score: Optional[int] = None
    score_delta: Optional[int] = None
    dimensions: List[HealthDimensionScore] = Field(default_factory=list)
    recommendations: List[str] = Field(default_factory=list)
    disclaimer: str = (
        "Educational financial wellness indicator based on recorded Piggy data; "
        "not a credit score or professional financial assessment."
    )
    evaluated_at: str


class HealthSnapshotSummary(BaseModel):
    id: str
    period_label: str
    formula_version: str
    overall_score: int
    band: str
    is_provisional: bool
    confidence_level: str
    data_coverage_pct: int
    created_at: str



# ---------------------------------------------------------------------------
# Feature 13: What-if Simulator
# ---------------------------------------------------------------------------


class ScenarioType(str, Enum):
    SAVINGS_PROJECTION = "SAVINGS_PROJECTION"
    EXPENSE_CHANGE = "EXPENSE_CHANGE"
    INCOME_CHANGE = "INCOME_CHANGE"
    PURCHASE_IMPACT = "PURCHASE_IMPACT"
    GOAL_PROJECTION = "GOAL_PROJECTION"
    COMBINED = "COMBINED"


class SimulationAssumptions(BaseModel):
    monthly_income_delta: str = "0.00"
    monthly_expense_delta: str = "0.00"
    monthly_savings_contribution: str = "0.00"
    one_time_purchase_amount: str = "0.00"
    purchase_month: int = Field(default=1, ge=1, le=120)
    target_amount: Optional[str] = None
    starting_savings: str = "0.00"


class SimulationMonthPoint(BaseModel):
    month_index: int
    opening_balance: str
    income: str
    expenses: str
    purchase_impact: str
    savings_contribution: str
    closing_balance: str
    cumulative_savings: str


class SimulationCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=160)
    scenario_type: ScenarioType
    duration_months: int = Field(default=12, ge=1, le=120)
    assumptions: SimulationAssumptions = Field(default_factory=SimulationAssumptions)


class SimulationUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=160)
    duration_months: Optional[int] = Field(default=None, ge=1, le=120)
    assumptions: Optional[SimulationAssumptions] = None
    is_archived: Optional[bool] = None


class SimulationResponse(BaseModel):
    id: Optional[str] = None
    user_id: Optional[str] = None
    name: str
    scenario_type: ScenarioType
    duration_months: int
    assumptions: SimulationAssumptions
    baseline_date: str
    baseline_monthly_income: str
    baseline_monthly_expenses: str
    baseline_available_balance: str
    projected_final_balance: str
    projected_total_savings: str
    months_to_target: Optional[int] = None
    monthly_series: List[SimulationMonthPoint] = Field(default_factory=list)
    calculation_version: str = "sim-v1.0"
    is_hypothetical: bool = True
    is_archived: bool = False
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


class SimulationCompareRequest(BaseModel):
    scenario_a_id: str
    scenario_b_id: str


class SimulationCompareResponse(BaseModel):
    baseline_available_balance: str
    baseline_monthly_income: str
    baseline_monthly_expenses: str
    scenario_a: SimulationResponse
    scenario_b: SimulationResponse
    final_balance_diff_b_minus_a: str
    total_savings_diff_b_minus_a: str



# ---------------------------------------------------------------------------
# Feature 14: Purchase Affordability Checker
# ---------------------------------------------------------------------------


class AffordabilityAssessRequest(BaseModel):
    purchase_name: str = Field(..., min_length=1, max_length=160)
    purchase_price: str
    category: str = Field(default="Shopping", min_length=1, max_length=80)
    purchase_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    linked_jar_id: Optional[str] = None
    wishlist_item_id: Optional[str] = None
    recurring_monthly_cost: str = "0.00"
    installment_months: int = Field(default=1, ge=1, le=60)
    notes: Optional[str] = Field(default=None, max_length=500)


class AffordabilityCompareRequest(BaseModel):
    scenario_a: AffordabilityAssessRequest
    scenario_b: AffordabilityAssessRequest


class AffordabilityCompareResponse(BaseModel):
    scenario_a: AffordabilityAssessmentResponse
    scenario_b: AffordabilityAssessmentResponse
    projected_balance_diff_b_minus_a: str



# ---------------------------------------------------------------------------
# Feature 15: Emergency Fund Tracker
# ---------------------------------------------------------------------------


class EmergencyFundSetupRequest(BaseModel):
    name: str = Field(default="Emergency Fund", min_length=1, max_length=160)
    target_coverage_months: int = Field(default=6, ge=1, le=60)
    monthly_essential_expenses: str
    linked_jar_id: Optional[str] = None
    monthly_contribution_target: Optional[str] = None
    status: str = "ACTIVE"


class EmergencyFundContributionRequest(BaseModel):
    amount: str
    activity_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    notes: Optional[str] = Field(default=None, max_length=500)


class EmergencyFundWithdrawalRequest(BaseModel):
    amount: str
    reason: str = Field(..., min_length=1, max_length=160)
    activity_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    notes: Optional[str] = Field(default=None, max_length=500)


class EmergencyFundActivityResponse(BaseModel):
    id: str
    fund_id: str
    activity_type: str
    amount: str
    reason: Optional[str] = None
    notes: Optional[str] = None
    activity_date: str
    is_reversed: bool = False
    reversed_at: Optional[str] = None
    created_at: str


class EmergencyFundResponse(BaseModel):
    id: Optional[str] = None
    user_id: str
    is_configured: bool = True
    name: str = "Emergency Fund"
    target_coverage_months: int = 6
    monthly_essential_expenses: str = "0.00"
    target_amount: str = "0.00"
    current_balance: str = "0.00"
    remaining_amount: str = "0.00"
    progress_pct: str = "0.00"
    coverage_months: Optional[str] = None
    linked_jar_id: Optional[str] = None
    monthly_contribution_target: Optional[str] = None
    status: str = "ACTIVE"
    recommendation: str = ""
    recent_activities: List[EmergencyFundActivityResponse] = Field(default_factory=list)



# ---------------------------------------------------------------------------
# Feature 16: Financial Journal
# ---------------------------------------------------------------------------


class JournalEntryType(str, Enum):
    DAILY_REFLECTION = "DAILY_REFLECTION"
    PURCHASE_REFLECTION = "PURCHASE_REFLECTION"
    SAVINGS_REFLECTION = "SAVINGS_REFLECTION"
    MONTHLY_REVIEW = "MONTHLY_REVIEW"
    GOAL_REFLECTION = "GOAL_REFLECTION"
    FINANCIAL_DECISION = "FINANCIAL_DECISION"
    FREE_FORM = "FREE_FORM"


class JournalEntryCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=160)
    body: str = Field(..., min_length=1, max_length=10000)
    entry_type: JournalEntryType = JournalEntryType.FREE_FORM
    entry_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    tags: List[str] = Field(default_factory=list)
    mood: Optional[str] = Field(default=None, max_length=40)
    amount: Optional[str] = None
    category: Optional[str] = Field(default=None, max_length=80)
    linked_record_type: Optional[str] = Field(default=None, max_length=60)
    linked_record_id: Optional[str] = Field(default=None, max_length=80)


class JournalEntryUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=160)
    body: Optional[str] = Field(default=None, min_length=1, max_length=10000)
    entry_type: Optional[JournalEntryType] = None
    entry_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    tags: Optional[List[str]] = None
    mood: Optional[str] = Field(default=None, max_length=40)
    amount: Optional[str] = None
    category: Optional[str] = Field(default=None, max_length=80)


class JournalEntryResponse(BaseModel):
    id: str
    user_id: str
    title: str
    body: str
    entry_type: JournalEntryType
    entry_date: str
    tags: List[str] = Field(default_factory=list)
    mood: Optional[str] = None
    amount: Optional[str] = None
    category: Optional[str] = None
    linked_record_type: Optional[str] = None
    linked_record_id: Optional[str] = None
    is_archived: bool = False
    created_at: str
    updated_at: str


class JournalSummaryResponse(BaseModel):
    total_entries: int
    entries_this_month: int
    entry_type_counts: Dict[str, int] = Field(default_factory=dict)
    top_tags: Dict[str, int] = Field(default_factory=dict)


# ---------------------------------------------------------------------------
# Feature 12: Financial Health Score
# ---------------------------------------------------------------------------


class HealthDimensionScore(BaseModel):
    key: str
    name: str
    base_weight_pct: int
    effective_weight_pct: int
    score: Optional[int] = None
    available: bool
    reason: str
    suggestion: Optional[str] = None


class HealthScoreResponse(BaseModel):
    period_label: str
    formula_version: str = "v1.0"
    overall_score: int
    band: str
    is_provisional: bool
    confidence_level: str
    data_coverage_pct: int
    previous_score: Optional[int] = None
    score_delta: Optional[int] = None
    dimensions: List[HealthDimensionScore] = Field(default_factory=list)
    recommendations: List[str] = Field(default_factory=list)
    disclaimer: str = (
        "Educational financial wellness indicator based on recorded Piggy data; "
        "not a credit score or professional financial assessment."
    )
    evaluated_at: str


class HealthSnapshotSummary(BaseModel):
    id: str
    period_label: str
    formula_version: str
    overall_score: int
    band: str
    is_provisional: bool
    confidence_level: str
    data_coverage_pct: int
    created_at: str



# ---------------------------------------------------------------------------
# Feature 13: What-if Simulator
# ---------------------------------------------------------------------------


class ScenarioType(str, Enum):
    SAVINGS_PROJECTION = "SAVINGS_PROJECTION"
    EXPENSE_CHANGE = "EXPENSE_CHANGE"
    INCOME_CHANGE = "INCOME_CHANGE"
    PURCHASE_IMPACT = "PURCHASE_IMPACT"
    GOAL_PROJECTION = "GOAL_PROJECTION"
    COMBINED = "COMBINED"


class SimulationAssumptions(BaseModel):
    monthly_income_delta: str = "0.00"
    monthly_expense_delta: str = "0.00"
    monthly_savings_contribution: str = "0.00"
    one_time_purchase_amount: str = "0.00"
    purchase_month: int = Field(default=1, ge=1, le=120)
    target_amount: Optional[str] = None
    starting_savings: str = "0.00"


class SimulationMonthPoint(BaseModel):
    month_index: int
    opening_balance: str
    income: str
    expenses: str
    purchase_impact: str
    savings_contribution: str
    closing_balance: str
    cumulative_savings: str


class SimulationCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=160)
    scenario_type: ScenarioType
    duration_months: int = Field(default=12, ge=1, le=120)
    assumptions: SimulationAssumptions = Field(default_factory=SimulationAssumptions)


class SimulationUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=160)
    duration_months: Optional[int] = Field(default=None, ge=1, le=120)
    assumptions: Optional[SimulationAssumptions] = None
    is_archived: Optional[bool] = None


class SimulationResponse(BaseModel):
    id: Optional[str] = None
    user_id: Optional[str] = None
    name: str
    scenario_type: ScenarioType
    duration_months: int
    assumptions: SimulationAssumptions
    baseline_date: str
    baseline_monthly_income: str
    baseline_monthly_expenses: str
    baseline_available_balance: str
    projected_final_balance: str
    projected_total_savings: str
    months_to_target: Optional[int] = None
    monthly_series: List[SimulationMonthPoint] = Field(default_factory=list)
    calculation_version: str = "sim-v1.0"
    is_hypothetical: bool = True
    is_archived: bool = False
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


class SimulationCompareRequest(BaseModel):
    scenario_a_id: str
    scenario_b_id: str


class SimulationCompareResponse(BaseModel):
    baseline_available_balance: str
    baseline_monthly_income: str
    baseline_monthly_expenses: str
    scenario_a: SimulationResponse
    scenario_b: SimulationResponse
    final_balance_diff_b_minus_a: str
    total_savings_diff_b_minus_a: str



# ---------------------------------------------------------------------------
# Feature 14: Purchase Affordability Checker
# ---------------------------------------------------------------------------


class AffordabilityAssessRequest(BaseModel):
    purchase_name: str = Field(..., min_length=1, max_length=160)
    purchase_price: str
    category: str = Field(default="Shopping", min_length=1, max_length=80)
    purchase_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    linked_jar_id: Optional[str] = None
    wishlist_item_id: Optional[str] = None
    recurring_monthly_cost: str = "0.00"
    installment_months: int = Field(default=1, ge=1, le=60)
    notes: Optional[str] = Field(default=None, max_length=500)


class AffordabilityCompareRequest(BaseModel):
    scenario_a: AffordabilityAssessRequest
    scenario_b: AffordabilityAssessRequest


class AffordabilityCompareResponse(BaseModel):
    scenario_a: AffordabilityAssessmentResponse
    scenario_b: AffordabilityAssessmentResponse
    projected_balance_diff_b_minus_a: str



# ---------------------------------------------------------------------------
# Feature 15: Emergency Fund Tracker
# ---------------------------------------------------------------------------


class EmergencyFundSetupRequest(BaseModel):
    name: str = Field(default="Emergency Fund", min_length=1, max_length=160)
    target_coverage_months: int = Field(default=6, ge=1, le=60)
    monthly_essential_expenses: str
    linked_jar_id: Optional[str] = None
    monthly_contribution_target: Optional[str] = None
    status: str = "ACTIVE"


class EmergencyFundContributionRequest(BaseModel):
    amount: str
    activity_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    notes: Optional[str] = Field(default=None, max_length=500)


class EmergencyFundWithdrawalRequest(BaseModel):
    amount: str
    reason: str = Field(..., min_length=1, max_length=160)
    activity_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    notes: Optional[str] = Field(default=None, max_length=500)


class EmergencyFundActivityResponse(BaseModel):
    id: str
    fund_id: str
    activity_type: str
    amount: str
    reason: Optional[str] = None
    notes: Optional[str] = None
    activity_date: str
    is_reversed: bool = False
    reversed_at: Optional[str] = None
    created_at: str


class EmergencyFundResponse(BaseModel):
    id: Optional[str] = None
    user_id: str
    is_configured: bool = True
    name: str = "Emergency Fund"
    target_coverage_months: int = 6
    monthly_essential_expenses: str = "0.00"
    target_amount: str = "0.00"
    current_balance: str = "0.00"
    remaining_amount: str = "0.00"
    progress_pct: str = "0.00"
    coverage_months: Optional[str] = None
    linked_jar_id: Optional[str] = None
    monthly_contribution_target: Optional[str] = None
    status: str = "ACTIVE"
    recommendation: str = ""
    recent_activities: List[EmergencyFundActivityResponse] = Field(default_factory=list)



# ---------------------------------------------------------------------------
# Feature 16: Financial Journal
# ---------------------------------------------------------------------------


class JournalEntryType(str, Enum):
    DAILY_REFLECTION = "DAILY_REFLECTION"
    PURCHASE_REFLECTION = "PURCHASE_REFLECTION"
    SAVINGS_REFLECTION = "SAVINGS_REFLECTION"
    MONTHLY_REVIEW = "MONTHLY_REVIEW"
    GOAL_REFLECTION = "GOAL_REFLECTION"
    FINANCIAL_DECISION = "FINANCIAL_DECISION"
    FREE_FORM = "FREE_FORM"


class JournalEntryCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=160)
    body: str = Field(..., min_length=1, max_length=10000)
    entry_type: JournalEntryType = JournalEntryType.FREE_FORM
    entry_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    tags: List[str] = Field(default_factory=list)
    mood: Optional[str] = Field(default=None, max_length=40)
    amount: Optional[str] = None
    category: Optional[str] = Field(default=None, max_length=80)
    linked_record_type: Optional[str] = Field(default=None, max_length=60)
    linked_record_id: Optional[str] = Field(default=None, max_length=80)


class JournalEntryUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=160)
    body: Optional[str] = Field(default=None, min_length=1, max_length=10000)
    entry_type: Optional[JournalEntryType] = None
    entry_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    tags: Optional[List[str]] = None
    mood: Optional[str] = Field(default=None, max_length=40)
    amount: Optional[str] = None
    category: Optional[str] = Field(default=None, max_length=80)


class JournalEntryResponse(BaseModel):
    id: str
    user_id: str
    title: str
    body: str
    entry_type: JournalEntryType
    entry_date: str
    tags: List[str] = Field(default_factory=list)
    mood: Optional[str] = None
    amount: Optional[str] = None
    category: Optional[str] = None
    linked_record_type: Optional[str] = None
    linked_record_id: Optional[str] = None
    is_archived: bool = False
    created_at: str
    updated_at: str


class JournalSummaryResponse(BaseModel):
    total_entries: int
    entries_this_month: int
    entry_type_counts: Dict[str, int] = Field(default_factory=dict)
    top_tags: Dict[str, int] = Field(default_factory=dict)


# ---------------------------------------------------------------------------
# Feature 11: Savings Streaks
# ---------------------------------------------------------------------------


class StreakCadence(str, Enum):
    DAILY = "DAILY"
    WEEKLY = "WEEKLY"
    MONTHLY = "MONTHLY"


class StreakStatus(str, Enum):
    ACTIVE = "ACTIVE"
    PAUSED = "PAUSED"
    ENDED = "ENDED"


class StreakCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=160)
    cadence: StreakCadence
    min_amount: str
    start_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    linked_jar_id: Optional[str] = None


class StreakUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=160)
    min_amount: Optional[str] = None


class StreakPeriodSummary(BaseModel):
    period_start: str
    period_end: str
    contributed_amount: str
    met: bool
    is_current: bool


class StreakMilestoneResponse(BaseModel):
    id: str
    streak_id: str
    milestone_count: int
    achieved_at: str


class StreakResponse(BaseModel):
    id: str
    user_id: str
    name: str
    cadence: StreakCadence
    min_amount: str
    start_date: str
    linked_jar_id: Optional[str] = None
    status: StreakStatus
    current_streak: int = 0
    longest_streak: int = 0
    total_successful_periods: int = 0
    total_missed_periods: int = 0
    current_period_amount: str = "0.00"
    current_period_remaining: str = "0.00"
    next_deadline: str
    last_qualifying_date: Optional[str] = None
    recent_periods: List[StreakPeriodSummary] = Field(default_factory=list)
    milestones: List[StreakMilestoneResponse] = Field(default_factory=list)
    created_at: str
    updated_at: str


# ---------------------------------------------------------------------------
# Feature 12: Financial Health Score
# ---------------------------------------------------------------------------


class HealthDimensionScore(BaseModel):
    key: str
    name: str
    base_weight_pct: int
    effective_weight_pct: int
    score: Optional[int] = None
    available: bool
    reason: str
    suggestion: Optional[str] = None


class HealthScoreResponse(BaseModel):
    period_label: str
    formula_version: str = "v1.0"
    overall_score: int
    band: str
    is_provisional: bool
    confidence_level: str
    data_coverage_pct: int
    previous_score: Optional[int] = None
    score_delta: Optional[int] = None
    dimensions: List[HealthDimensionScore] = Field(default_factory=list)
    recommendations: List[str] = Field(default_factory=list)
    disclaimer: str = (
        "Educational financial wellness indicator based on recorded Piggy data; "
        "not a credit score or professional financial assessment."
    )
    evaluated_at: str


class HealthSnapshotSummary(BaseModel):
    id: str
    period_label: str
    formula_version: str
    overall_score: int
    band: str
    is_provisional: bool
    confidence_level: str
    data_coverage_pct: int
    created_at: str


# ---------------------------------------------------------------------------
# Feature 13: What-if Simulator
# ---------------------------------------------------------------------------


class ScenarioType(str, Enum):
    SAVINGS_PROJECTION = "SAVINGS_PROJECTION"
    EXPENSE_CHANGE = "EXPENSE_CHANGE"
    INCOME_CHANGE = "INCOME_CHANGE"
    PURCHASE_IMPACT = "PURCHASE_IMPACT"
    GOAL_PROJECTION = "GOAL_PROJECTION"
    COMBINED = "COMBINED"


class SimulationAssumptions(BaseModel):
    monthly_income_delta: str = "0.00"
    monthly_expense_delta: str = "0.00"
    monthly_savings_contribution: str = "0.00"
    one_time_purchase_amount: str = "0.00"
    purchase_month: int = Field(default=1, ge=1, le=120)
    target_amount: Optional[str] = None
    starting_savings: str = "0.00"


class SimulationMonthPoint(BaseModel):
    month_index: int
    opening_balance: str
    income: str
    expenses: str
    purchase_impact: str
    savings_contribution: str
    closing_balance: str
    cumulative_savings: str


class SimulationCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=160)
    scenario_type: ScenarioType
    duration_months: int = Field(default=12, ge=1, le=120)
    assumptions: SimulationAssumptions = Field(default_factory=SimulationAssumptions)


class SimulationUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=160)
    duration_months: Optional[int] = Field(default=None, ge=1, le=120)
    assumptions: Optional[SimulationAssumptions] = None
    is_archived: Optional[bool] = None


class SimulationResponse(BaseModel):
    id: Optional[str] = None
    user_id: Optional[str] = None
    name: str
    scenario_type: ScenarioType
    duration_months: int
    assumptions: SimulationAssumptions
    baseline_date: str
    baseline_monthly_income: str
    baseline_monthly_expenses: str
    baseline_available_balance: str
    projected_final_balance: str
    projected_total_savings: str
    months_to_target: Optional[int] = None
    monthly_series: List[SimulationMonthPoint] = Field(default_factory=list)
    calculation_version: str = "sim-v1.0"
    is_hypothetical: bool = True
    is_archived: bool = False
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


class SimulationCompareRequest(BaseModel):
    scenario_a_id: str
    scenario_b_id: str


class SimulationCompareResponse(BaseModel):
    baseline_available_balance: str
    baseline_monthly_income: str
    baseline_monthly_expenses: str
    scenario_a: SimulationResponse
    scenario_b: SimulationResponse
    final_balance_diff_b_minus_a: str
    total_savings_diff_b_minus_a: str


# ---------------------------------------------------------------------------
# Feature 14: Purchase Affordability Checker
# ---------------------------------------------------------------------------


class AffordabilityAssessRequest(BaseModel):
    purchase_name: str = Field(..., min_length=1, max_length=160)
    purchase_price: str
    category: str = Field(default="Shopping", min_length=1, max_length=80)
    purchase_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    linked_jar_id: Optional[str] = None
    wishlist_item_id: Optional[str] = None
    recurring_monthly_cost: str = "0.00"
    installment_months: int = Field(default=1, ge=1, le=60)
    notes: Optional[str] = Field(default=None, max_length=500)


class AffordabilityCompareRequest(BaseModel):
    scenario_a: AffordabilityAssessRequest
    scenario_b: AffordabilityAssessRequest


class AffordabilityCompareResponse(BaseModel):
    scenario_a: AffordabilityAssessmentResponse
    scenario_b: AffordabilityAssessmentResponse
    projected_balance_diff_b_minus_a: str


# ---------------------------------------------------------------------------
# Feature 15: Emergency Fund Tracker
# ---------------------------------------------------------------------------


class EmergencyFundSetupRequest(BaseModel):
    name: str = Field(default="Emergency Fund", min_length=1, max_length=160)
    target_coverage_months: int = Field(default=6, ge=1, le=60)
    monthly_essential_expenses: str
    linked_jar_id: Optional[str] = None
    monthly_contribution_target: Optional[str] = None
    status: str = "ACTIVE"


class EmergencyFundContributionRequest(BaseModel):
    amount: str
    activity_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    notes: Optional[str] = Field(default=None, max_length=500)


class EmergencyFundWithdrawalRequest(BaseModel):
    amount: str
    reason: str = Field(..., min_length=1, max_length=160)
    activity_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    notes: Optional[str] = Field(default=None, max_length=500)


class EmergencyFundActivityResponse(BaseModel):
    id: str
    fund_id: str
    activity_type: str
    amount: str
    reason: Optional[str] = None
    notes: Optional[str] = None
    activity_date: str
    is_reversed: bool = False
    reversed_at: Optional[str] = None
    created_at: str


class EmergencyFundResponse(BaseModel):
    id: Optional[str] = None
    user_id: str
    is_configured: bool = True
    name: str = "Emergency Fund"
    target_coverage_months: int = 6
    monthly_essential_expenses: str = "0.00"
    target_amount: str = "0.00"
    current_balance: str = "0.00"
    remaining_amount: str = "0.00"
    progress_pct: str = "0.00"
    coverage_months: Optional[str] = None
    linked_jar_id: Optional[str] = None
    monthly_contribution_target: Optional[str] = None
    status: str = "ACTIVE"
    recommendation: str = ""
    recent_activities: List[EmergencyFundActivityResponse] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Feature 16: Financial Journal
# ---------------------------------------------------------------------------


class JournalEntryType(str, Enum):
    DAILY_REFLECTION = "DAILY_REFLECTION"
    PURCHASE_REFLECTION = "PURCHASE_REFLECTION"
    SAVINGS_REFLECTION = "SAVINGS_REFLECTION"
    MONTHLY_REVIEW = "MONTHLY_REVIEW"
    GOAL_REFLECTION = "GOAL_REFLECTION"
    FINANCIAL_DECISION = "FINANCIAL_DECISION"
    FREE_FORM = "FREE_FORM"


class JournalEntryCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=160)
    body: str = Field(..., min_length=1, max_length=10000)
    entry_type: JournalEntryType = JournalEntryType.FREE_FORM
    entry_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    tags: List[str] = Field(default_factory=list)
    mood: Optional[str] = Field(default=None, max_length=40)
    amount: Optional[str] = None
    category: Optional[str] = Field(default=None, max_length=80)
    linked_record_type: Optional[str] = Field(default=None, max_length=60)
    linked_record_id: Optional[str] = Field(default=None, max_length=80)


class JournalEntryUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=160)
    body: Optional[str] = Field(default=None, min_length=1, max_length=10000)
    entry_type: Optional[JournalEntryType] = None
    entry_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    tags: Optional[List[str]] = None
    mood: Optional[str] = Field(default=None, max_length=40)
    amount: Optional[str] = None
    category: Optional[str] = Field(default=None, max_length=80)


class JournalEntryResponse(BaseModel):
    id: str
    user_id: str
    title: str
    body: str
    entry_type: JournalEntryType
    entry_date: str
    tags: List[str] = Field(default_factory=list)
    mood: Optional[str] = None
    amount: Optional[str] = None
    category: Optional[str] = None
    linked_record_type: Optional[str] = None
    linked_record_id: Optional[str] = None
    is_archived: bool = False
    created_at: str
    updated_at: str


class JournalSummaryResponse(BaseModel):
    total_entries: int
    entries_this_month: int
    entry_type_counts: Dict[str, int] = Field(default_factory=dict)
    top_tags: Dict[str, int] = Field(default_factory=dict)
