"""Piggy Financial Dashboard Application Service."""

from calendar import monthrange
import csv
from datetime import date
from decimal import Decimal
import io
import logging
from typing import Any, Dict, List, Optional, Tuple

from app.platform.events import DomainEvent, InProcessEventBus
from app.platform.notifications import (
    NotificationCategory,
    PlatformNotificationService,
)
from app.platform.storage import BaseStorageBackend, LocalDiskStorage

from ..config import piggy_settings
from ..domain.calculations import (
    ZERO,
    calculate_balances,
    calculate_budget_utilization,
    calculate_goal_progress,
    calculate_net_savings,
    calculate_savings_rate,
    classify_bill_status,
    estimate_jar_completion_date,
    format_decimal_str,
    is_effective_transaction,
    parse_decimal_strict,
    summarize_period_transactions,
    to_decimal,
)
from ..repositories.sqlite_repo import PiggySQLiteRepository
from ..schemas.models import (
    AccountCreate,
    AccountResponse,
    AnalyticsCategoryItem,
    AnalyticsOverviewResponse,
    AnalyticsPeriodPreset,
    AnalyticsSavingsSummary,
    AnalyticsSpendingPatterns,
    AnalyticsSubcategoryItem,
    AnalyticsSummaryMetrics,
    AnalyticsTrendPoint,
    AttachmentResponse,
    BalanceSummary,
    BillCreate,
    BillResponse,
    BillUpdate,
    BudgetAlertResponse,
    BudgetCategoryHighlight,
    BudgetCategorySummary,
    BudgetHistoryResponse,
    BudgetOverview,
    BudgetPlanCreate,
    BudgetPlanResponse,
    BudgetPlanUpdate,
    BudgetRecordResponse,
    BudgetUpsert,
    CalendarDaySummaryResponse,
    CalendarEventResponse,
    CalendarEventType,
    CategoryCreate,
    CategoryResponse,
    CategoryUpdate,
    DashboardResponse,
    FinancialInsight,
    JarActivityResponse,
    JarAmountRequest,
    JarMilestone,
    JarProgressResponse,
    JarPurchaseConfirmationRequest,
    JarPurchaseConfirmationResponse,
    MonthlyChartPoint,
    PeriodFinancialSummary,
    PeriodInfo,
    ProcessDueResponse,
    RecurringOccurrenceResponse,
    RecurringScheduleCreate,
    RecurringScheduleResponse,
    RecurringScheduleUpdate,
    ReminderCreate,
    ReminderResponse,
    ReminderStatus,
    ReminderUpdate,
    ReportingPeriod,
    SavingsGoalsOverview,
    SavingsJarCreate,
    SavingsJarResponse,
    SavingsJarUpdate,
    SubcategoryCreate,
    SubcategoryResponse,
    TransactionCreate,
    TransactionResponse,
    TransactionUpdate,
)

logger = logging.getLogger(__name__)

_MONTH_NAMES = [
    "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
]


def _shift_month(year: int, month: int, delta: int) -> Tuple[int, int]:
    total = (year * 12 + (month - 1)) + delta
    return total // 12, (total % 12) + 1


def _month_bounds(year: int, month: int) -> Tuple[date, date]:
    last_day = monthrange(year, month)[1]
    return date(year, month, 1), date(year, month, last_day)


def _resolve_period(
    period: ReportingPeriod, ref_date: date
) -> Tuple[str, date, date, date, date, int]:
    """Return (label, start, end, prev_start, prev_end, chart_months)."""
    y, m = ref_date.year, ref_date.month
    if period == ReportingPeriod.THIS_MONTH:
        start, end = _month_bounds(y, m)
        py, pm = _shift_month(y, m, -1)
        p_start, p_end = _month_bounds(py, pm)
        return "This Month", start, end, p_start, p_end, 6
    if period == ReportingPeriod.LAST_MONTH:
        ly, lm = _shift_month(y, m, -1)
        start, end = _month_bounds(ly, lm)
        py, pm = _shift_month(ly, lm, -1)
        p_start, p_end = _month_bounds(py, pm)
        return "Last Month", start, end, p_start, p_end, 6
    if period == ReportingPeriod.LAST_3_MONTHS:
        sy, sm = _shift_month(y, m, -2)
        start, _ = _month_bounds(sy, sm)
        _, end = _month_bounds(y, m)
        psy, psm = _shift_month(sy, sm, -3)
        pey, pem = _shift_month(sy, sm, -1)
        p_start, _ = _month_bounds(psy, psm)
        _, p_end = _month_bounds(pey, pem)
        return "Last 3 Months", start, end, p_start, p_end, 3
    if period == ReportingPeriod.LAST_6_MONTHS:
        sy, sm = _shift_month(y, m, -5)
        start, _ = _month_bounds(sy, sm)
        _, end = _month_bounds(y, m)
        psy, psm = _shift_month(sy, sm, -6)
        pey, pem = _shift_month(sy, sm, -1)
        p_start, _ = _month_bounds(psy, psm)
        _, p_end = _month_bounds(pey, pem)
        return "Last 6 Months", start, end, p_start, p_end, 6
    # THIS_YEAR
    start = date(y, 1, 1)
    end = date(y, 12, 31)
    p_start = date(y - 1, 1, 1)
    p_end = date(y - 1, 12, 31)
    return f"Year {y}", start, end, p_start, p_end, m


class PiggyDashboardService:
    def __init__(
        self,
        repository: PiggySQLiteRepository,
        event_bus: Optional[InProcessEventBus] = None,
        notification_service: Optional[PlatformNotificationService] = None,
        storage: Optional[BaseStorageBackend] = None,
    ) -> None:
        self._repo = repository
        self._event_bus = event_bus
        self._notifications = notification_service
        self._storage = storage or LocalDiskStorage()

    def _emit_event(self, event_name: str, user_id: str, payload: Dict[str, Any]) -> None:
        if not self._event_bus:
            return
        try:
            self._event_bus.publish(
                DomainEvent(
                    event_name=event_name,
                    source_module="piggy",
                    user_id=user_id,
                    payload=payload,
                )
            )
        except Exception as exc:
            logger.warning("[Piggy] Failed to publish event %s: %s", event_name, exc)

    # ── Accounts ─────────────────────────────────────────────────────────────

    def list_accounts(self, user_id: str) -> List[AccountResponse]:
        rows = self._repo.list_accounts(user_id)
        return [self._to_account_response(r) for r in rows]

    def create_account(self, user_id: str, payload: AccountCreate) -> AccountResponse:
        amt = parse_decimal_strict(payload.opening_balance)
        if amt < ZERO:
            raise ValueError("Opening balance cannot be negative.")
        row = self._repo.create_account(user_id, payload.model_dump())
        return self._to_account_response(row)

    # ── Transactions ─────────────────────────────────────────────────────────

    def list_transactions(
        self,
        user_id: str,
        q: Optional[str] = None,
        tx_type: Optional[str] = None,
        category: Optional[str] = None,
        category_id: Optional[str] = None,
        subcategory: Optional[str] = None,
        payment_method: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        sort_by: str = "newest",
        limit: int = 50,
        offset: int = 0,
    ) -> List[TransactionResponse]:
        rows = self._repo.query_transactions(
            user_id=user_id,
            q=q,
            tx_type=tx_type,
            category=category,
            category_id=category_id,
            subcategory=subcategory,
            payment_method=payment_method,
            start_date=start_date,
            end_date=end_date,
            sort_by=sort_by,
            limit=limit,
            offset=offset,
        )
        return [self._to_tx_response(r) for r in rows]

    def export_transactions_csv(
        self,
        user_id: str,
        q: Optional[str] = None,
        tx_type: Optional[str] = None,
        category: Optional[str] = None,
        category_id: Optional[str] = None,
        subcategory: Optional[str] = None,
        payment_method: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        sort_by: str = "newest",
    ) -> str:
        rows = self._repo.query_transactions(
            user_id=user_id,
            q=q,
            tx_type=tx_type,
            category=category,
            category_id=category_id,
            subcategory=subcategory,
            payment_method=payment_method,
            start_date=start_date,
            end_date=end_date,
            sort_by=sort_by,
            limit=10000,
            offset=0,
        )
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow([
            "Transaction Date",
            "Transaction Type",
            "Amount",
            "Currency",
            "Category",
            "Subcategory",
            "Description",
            "Payment Method",
            "Notes",
        ])
        for r in rows:
            writer.writerow([
                r["transaction_date"],
                r["transaction_type"],
                r["amount"],
                r["currency"],
                r["category"],
                r.get("subcategory") or "",
                r["title"],
                r.get("payment_method") or "",
                r.get("notes") or "",
            ])
        return buf.getvalue()

    def get_transaction(self, user_id: str, tx_id: str) -> Optional[TransactionResponse]:
        row = self._repo.get_transaction(user_id, tx_id)
        return self._to_tx_response(row) if row else None

    def create_transaction(self, user_id: str, payload: TransactionCreate) -> TransactionResponse:
        amt = parse_decimal_strict(payload.amount)
        if amt <= ZERO:
            raise ValueError("Transaction amount must be greater than zero.")
        row = self._repo.create_transaction(user_id, payload.model_dump())
        self._emit_event(
            "piggy.transaction.created",
            user_id,
            {"transaction_id": row["id"], "type": row["transaction_type"], "amount": row["amount"]},
        )
        return self._to_tx_response(row)

    def update_transaction(
        self, user_id: str, tx_id: str, payload: TransactionUpdate
    ) -> Optional[TransactionResponse]:
        data = payload.model_dump(exclude_unset=True)
        if "amount" in data and data["amount"] is not None:
            if parse_decimal_strict(data["amount"]) <= ZERO:
                raise ValueError("Transaction amount must be greater than zero.")
        row = self._repo.update_transaction(user_id, tx_id, data)
        if row:
            self._emit_event(
                "piggy.transaction.updated",
                user_id,
                {"transaction_id": row["id"]},
            )
            return self._to_tx_response(row)
        return None

    def delete_transaction(self, user_id: str, tx_id: str) -> bool:
        deleted = self._repo.soft_delete_transaction(user_id, tx_id)
        if deleted:
            self._emit_event(
                "piggy.transaction.deleted",
                user_id,
                {"transaction_id": tx_id},
            )
        return deleted

    # ── Savings Jars ─────────────────────────────────────────────────────────

    def list_savings_jars(
        self, user_id: str, reference_date: Optional[date] = None
    ) -> List[SavingsJarResponse]:
        ref = reference_date or date.today()
        rows = self._repo.list_savings_jars(user_id)
        txs = self._repo.list_all_transactions(user_id)
        monthly_pace = self._estimate_monthly_savings_pace(txs, ref)
        return [self._to_jar_response(r, monthly_pace, ref) for r in rows]

    def create_savings_jar(self, user_id: str, payload: SavingsJarCreate) -> SavingsJarResponse:
        target = parse_decimal_strict(payload.target_amount)
        saved = parse_decimal_strict(payload.saved_amount)
        if target <= ZERO:
            raise ValueError("Savings jar target amount must be greater than zero.")
        if saved < ZERO:
            raise ValueError("Saved amount cannot be negative.")
        row = self._repo.create_savings_jar(user_id, payload.model_dump())
        ref = date.today()
        txs = self._repo.list_all_transactions(user_id)
        monthly_pace = self._estimate_monthly_savings_pace(txs, ref)
        return self._to_jar_response(row, monthly_pace, ref)

    def update_savings_jar(
        self, user_id: str, jar_id: str, payload: SavingsJarUpdate
    ) -> Optional[SavingsJarResponse]:
        existing = self._repo.get_savings_jar(user_id, jar_id)
        if not existing:
            return None

        updates = payload.model_dump(exclude_unset=True)
        add_amt_raw = updates.pop("add_amount", None)

        new_target = (
            parse_decimal_strict(updates["target_amount"])
            if "target_amount" in updates and updates["target_amount"] is not None
            else to_decimal(existing["target_amount"])
        )
        if new_target <= ZERO:
            raise ValueError("Savings jar target amount must be greater than zero.")

        if add_amt_raw is not None:
            add_amt = parse_decimal_strict(add_amt_raw)
            if add_amt <= ZERO:
                raise ValueError("Added savings amount must be greater than zero.")
            new_saved = to_decimal(existing["saved_amount"]) + add_amt
            updates["saved_amount"] = format_decimal_str(new_saved)
        elif "saved_amount" in updates and updates["saved_amount"] is not None:
            new_saved = parse_decimal_strict(updates["saved_amount"])
            if new_saved < ZERO:
                raise ValueError("Saved amount cannot be negative.")
            updates["saved_amount"] = format_decimal_str(new_saved)
        else:
            new_saved = to_decimal(existing["saved_amount"])

        if "target_amount" in updates and updates["target_amount"] is not None:
            updates["target_amount"] = format_decimal_str(new_target)

        if "status" not in updates or updates["status"] is None:
            if new_saved >= new_target:
                updates["status"] = "COMPLETED"
            elif existing["status"] == "COMPLETED":
                updates["status"] = "ACTIVE"

        row = self._repo.update_savings_jar(user_id, jar_id, updates)
        if not row:
            return None
        ref = date.today()
        txs = self._repo.list_all_transactions(user_id)
        monthly_pace = self._estimate_monthly_savings_pace(txs, ref)
        return self._to_jar_response(row, monthly_pace, ref)

    def delete_savings_jar(self, user_id: str, jar_id: str) -> bool:
        return self._repo.delete_savings_jar(user_id, jar_id)

    # ── Budgets ──────────────────────────────────────────────────────────────

    def list_budgets(
        self, user_id: str, period_month: Optional[str] = None
    ) -> List[BudgetRecordResponse]:
        rows = self._repo.list_budgets(user_id, period_month=period_month)
        return [self._to_budget_record(r) for r in rows]

    def upsert_budget(self, user_id: str, payload: BudgetUpsert) -> BudgetRecordResponse:
        amt = parse_decimal_strict(payload.budget_amount)
        if amt <= ZERO:
            raise ValueError("Budget amount must be greater than zero.")
        row = self._repo.upsert_budget(user_id, payload.model_dump())
        return self._to_budget_record(row)

    # ── Bills ────────────────────────────────────────────────────────────────

    def list_bills(
        self, user_id: str, reference_date: Optional[date] = None
    ) -> List[BillResponse]:
        ref = reference_date or date.today()
        rows = self._repo.list_bills(user_id)
        return [self._to_bill_response(r, ref) for r in rows]

    def create_bill(self, user_id: str, payload: BillCreate) -> BillResponse:
        amt = parse_decimal_strict(payload.amount)
        if amt <= ZERO:
            raise ValueError("Bill amount must be greater than zero.")
        row = self._repo.create_bill(user_id, payload.model_dump())
        return self._to_bill_response(row, date.today())

    def update_bill(
        self, user_id: str, bill_id: str, payload: BillUpdate
    ) -> Optional[BillResponse]:
        data = payload.model_dump(exclude_unset=True)
        if "amount" in data and data["amount"] is not None:
            if parse_decimal_strict(data["amount"]) <= ZERO:
                raise ValueError("Bill amount must be greater than zero.")
        row = self._repo.update_bill(user_id, bill_id, data)
        return self._to_bill_response(row, date.today()) if row else None

    # ── Dashboard Aggregation ────────────────────────────────────────────────

    def get_dashboard(
        self,
        user_id: str,
        period: ReportingPeriod = ReportingPeriod.THIS_MONTH,
        reference_date: Optional[date] = None,
    ) -> DashboardResponse:
        ref = reference_date or date.today()
        label, start, end, p_start, p_end, chart_months = _resolve_period(period, ref)

        accounts = self._repo.list_accounts(user_id)
        transactions = self._repo.list_all_transactions(user_id)
        jars = self._repo.list_savings_jars(user_id)
        period_month = f"{end.year:04d}-{end.month:02d}"
        budgets = self._repo.list_budgets(user_id, period_month=period_month)
        bills = self._repo.list_bills(user_id)

        # 1. Balances
        bal = calculate_balances(accounts, transactions, jar_ids=[j["id"] for j in jars])
        opening_total = sum(
            (
                to_decimal(a["opening_balance"])
                for a in accounts
                if int(a.get("is_active", 1)) != 0
                and int(a.get("is_emergency_fund", 0)) == 0
                and a.get("account_type") != "EMERGENCY_FUND"
            ),
            ZERO,
        )

        # 2. Period summaries
        cur_sum = summarize_period_transactions(
            transactions, start.isoformat(), end.isoformat()
        )
        prev_sum = summarize_period_transactions(
            transactions, p_start.isoformat(), p_end.isoformat()
        )

        # 3. Chart series (chronological months ending at `end` month)
        chart_series: List[MonthlyChartPoint] = []
        for offset in range(-(chart_months - 1), 1):
            my, mm = _shift_month(end.year, end.month, offset)
            ms, me = _month_bounds(my, mm)
            ms_sum = summarize_period_transactions(
                transactions, ms.isoformat(), me.isoformat()
            )
            chart_series.append(
                MonthlyChartPoint(
                    month_key=f"{my:04d}-{mm:02d}",
                    label=f"{_MONTH_NAMES[mm - 1]} {str(my)[2:]}",
                    income=format_decimal_str(ms_sum["income"]),
                    expenses=format_decimal_str(ms_sum["expenses"]),
                    net_savings=format_decimal_str(ms_sum["net_savings"]),
                )
            )

        # 4. Savings goals overview
        monthly_pace = self._estimate_monthly_savings_pace(transactions, ref)
        jar_responses = [self._to_jar_response(j, monthly_pace, ref) for j in jars]
        active_jars = [j for j in jar_responses if j.status == "ACTIVE"]
        total_saved = sum((to_decimal(j.saved_amount) for j in jar_responses), ZERO)
        total_target = sum((to_decimal(j.target_amount) for j in jar_responses), ZERO)
        overall_goal_pct = calculate_goal_progress(total_saved, total_target)

        # 5. Budget overview (for the active month `period_month`)
        m_start, m_end = _month_bounds(end.year, end.month)
        month_sum = summarize_period_transactions(
            transactions, m_start.isoformat(), m_end.isoformat()
        )
        budget_overview = self._build_budget_overview(
            period_month=period_month,
            budgets=budgets,
            month_expenses=month_sum["expenses"],
            category_expenses=month_sum["category_expenses"],
        )

        # 6. Upcoming bills (active non-cancelled/non-paid or recent paid for transparency)
        bill_responses = [self._to_bill_response(b, ref) for b in bills]
        upcoming_bills = [
            b for b in bill_responses if b.effective_status != "CANCELLED"
        ][:10]

        # 7. Recent transactions (actual, non-simulated, non-reversed)
        recent_tx = [
            self._to_tx_response(tx)
            for tx in transactions
            if is_effective_transaction(tx)
        ][:10]

        # 8. Deterministic financial insights
        insights = self._build_insights(
            cur_sum=cur_sum,
            prev_sum=prev_sum,
            budget=budget_overview,
            jars=active_jars,
            bills=upcoming_bills,
        )

        # 9. Notifications count from platform notification service
        unread_count = 0
        if self._notifications:
            try:
                notifs = self._notifications.list_for_user(user_id, unread_only=True)
                unread_count = sum(
                    1 for n in notifs if n.category == NotificationCategory.FINANCE
                )
            except Exception:
                unread_count = 0

        cat_breakdown = {
            k: format_decimal_str(v) for k, v in cur_sum["category_expenses"].items()
        }

        return DashboardResponse(
            currency=piggy_settings.default_currency,
            locale=piggy_settings.default_locale,
            decimal_places=piggy_settings.decimal_places,
            reference_date=ref.isoformat(),
            period=PeriodInfo(
                key=period,
                label=label,
                start_date=start.isoformat(),
                end_date=end.isoformat(),
            ),
            balance=BalanceSummary(
                available_balance=format_decimal_str(bal["available_balance"]),
                emergency_fund_balance=format_decimal_str(bal["emergency_fund_balance"]),
                total_income_all_time=format_decimal_str(bal["total_income_all_time"]),
                total_expense_all_time=format_decimal_str(bal["total_expense_all_time"]),
                opening_balance_total=format_decimal_str(opening_total),
                currency=piggy_settings.default_currency,
                decimal_places=piggy_settings.decimal_places,
            ),
            summaries=PeriodFinancialSummary(
                income=format_decimal_str(cur_sum["income"]),
                expenses=format_decimal_str(cur_sum["expenses"]),
                net_savings=format_decimal_str(cur_sum["net_savings"]),
                savings_rate=format_decimal_str(cur_sum["savings_rate"]),
                previous_period_income=format_decimal_str(prev_sum["income"]),
                previous_period_expenses=format_decimal_str(prev_sum["expenses"]),
                currency=piggy_settings.default_currency,
                decimal_places=piggy_settings.decimal_places,
            ),
            chart_series=chart_series,
            savings_goals=SavingsGoalsOverview(
                active_count=len(active_jars),
                total_saved=format_decimal_str(total_saved),
                total_target=format_decimal_str(total_target),
                overall_progress_pct=format_decimal_str(overall_goal_pct),
                jars=jar_responses[:5],
            ),
            budget=budget_overview,
            upcoming_bills=upcoming_bills,
            recent_transactions=recent_tx,
            insights=insights,
            notifications_unread_count=unread_count,
            category_breakdown=cat_breakdown,
        )

    # ── Helpers ──────────────────────────────────────────────────────────────

    def _estimate_monthly_savings_pace(
        self, transactions: List[Dict[str, Any]], ref: date
    ) -> Decimal:
        """Compute average positive monthly net savings over the last 3 months."""
        paces: List[Decimal] = []
        for offset in (-2, -1, 0):
            y, m = _shift_month(ref.year, ref.month, offset)
            ms, me = _month_bounds(y, m)
            s = summarize_period_transactions(transactions, ms.isoformat(), me.isoformat())
            if s["income"] > ZERO or s["expenses"] > ZERO:
                paces.append(s["net_savings"])
        if not paces:
            return ZERO
        avg = sum(paces, ZERO) / Decimal(len(paces))
        return avg if avg > ZERO else ZERO

    def _build_budget_overview(
        self,
        period_month: str,
        budgets: List[Dict[str, Any]],
        month_expenses: Decimal,
        category_expenses: Dict[str, Decimal],
    ) -> BudgetOverview:
        overall_row = next((b for b in budgets if b["category"].upper() == "OVERALL"), None)
        cat_rows = {b["category"]: b for b in budgets if b["category"].upper() != "OVERALL"}

        if overall_row:
            overall_budget = to_decimal(overall_row["budget_amount"])
            threshold = int(overall_row.get("warning_threshold_pct", 80))
        elif cat_rows:
            overall_budget = sum((to_decimal(b["budget_amount"]) for b in cat_rows.values()), ZERO)
            threshold = 80
        else:
            overall_budget = ZERO
            threshold = 80

        has_budget = overall_budget > ZERO
        remaining = (overall_budget - month_expenses) if has_budget else ZERO
        util = calculate_budget_utilization(month_expenses, overall_budget) if has_budget else ZERO

        if not has_budget:
            warning_state = "UNSET"
        elif util > Decimal("100"):
            warning_state = "EXCEEDED"
        elif util >= Decimal(str(threshold)):
            warning_state = "WARNING"
        else:
            warning_state = "NORMAL"

        highlights: List[BudgetCategoryHighlight] = []
        seen_cats = set()
        for cat, b_row in cat_rows.items():
            seen_cats.add(cat)
            b_amt = to_decimal(b_row["budget_amount"])
            spent = category_expenses.get(cat, ZERO)
            c_util = calculate_budget_utilization(spent, b_amt)
            c_thresh = int(b_row.get("warning_threshold_pct", 80))
            c_status = (
                "EXCEEDED"
                if c_util > Decimal("100")
                else ("WARNING" if c_util >= Decimal(str(c_thresh)) else "NORMAL")
            )
            highlights.append(
                BudgetCategoryHighlight(
                    category=cat,
                    budget_amount=format_decimal_str(b_amt),
                    actual_spending=format_decimal_str(spent),
                    utilization_pct=format_decimal_str(c_util),
                    status=c_status,
                )
            )

        for cat, spent in category_expenses.items():
            if cat not in seen_cats:
                highlights.append(
                    BudgetCategoryHighlight(
                        category=cat,
                        budget_amount=None,
                        actual_spending=format_decimal_str(spent),
                        utilization_pct=None,
                        status="UNBUDGETED",
                    )
                )

        return BudgetOverview(
            has_budget=has_budget,
            period_month=period_month,
            overall_budget=format_decimal_str(overall_budget),
            actual_spending=format_decimal_str(month_expenses),
            remaining_amount=format_decimal_str(remaining),
            utilization_pct=format_decimal_str(util),
            warning_state=warning_state,
            category_highlights=highlights[:6],
        )

    def _build_insights(
        self,
        cur_sum: Dict[str, Any],
        prev_sum: Dict[str, Any],
        budget: BudgetOverview,
        jars: List[SavingsJarResponse],
        bills: List[BillResponse],
    ) -> List[FinancialInsight]:
        insights: List[FinancialInsight] = []
        income: Decimal = cur_sum["income"]
        expenses: Decimal = cur_sum["expenses"]
        net: Decimal = cur_sum["net_savings"]
        rate: Decimal = cur_sum["savings_rate"]

        if income > ZERO:
            if net >= ZERO:
                insights.append(
                    FinancialInsight(
                        id="insight_savings_rate",
                        title=f"Savings rate at {rate}%",
                        description=(
                            f"You retained ₹{format_decimal_str(net)} out of ₹{format_decimal_str(income)} "
                            "in this period."
                        ),
                        severity="POSITIVE" if rate >= Decimal("20") else "INFO",
                        category="SAVINGS",
                    )
                )
            else:
                insights.append(
                    FinancialInsight(
                        id="insight_negative_savings",
                        title="Expenses exceed income",
                        description=(
                            f"Outflows exceeded income by ₹{format_decimal_str(-net)} in this period."
                        ),
                        severity="WARNING",
                        category="CASHFLOW",
                    )
                )

        if budget.has_budget:
            if budget.warning_state == "EXCEEDED":
                insights.append(
                    FinancialInsight(
                        id="insight_budget_exceeded",
                        title="Monthly budget exceeded",
                        description=(
                            f"Spending reached {budget.utilization_pct}% of your ₹{budget.overall_budget} budget."
                        ),
                        severity="WARNING",
                        category="BUDGET",
                    )
                )
            elif budget.warning_state == "WARNING":
                insights.append(
                    FinancialInsight(
                        id="insight_budget_warning",
                        title="Approaching budget limit",
                        description=(
                            f"You have used {budget.utilization_pct}% of your monthly budget "
                            f"(₹{budget.remaining_amount} remaining)."
                        ),
                        severity="WARNING",
                        category="BUDGET",
                    )
                )

        cat_exp: Dict[str, Decimal] = cur_sum["category_expenses"]
        if cat_exp and expenses > ZERO:
            top_cat, top_amt = next(iter(cat_exp.items()))
            share = calculate_budget_utilization(top_amt, expenses)
            insights.append(
                FinancialInsight(
                    id="insight_top_category",
                    title=f"Top spend: {top_cat}",
                    description=(
                        f"{top_cat} accounts for {share}% (₹{format_decimal_str(top_amt)}) "
                        "of your expenses in this period."
                    ),
                    severity="INFO",
                    category="SPENDING",
                )
            )

        overdue_bills = [b for b in bills if b.effective_status == "OVERDUE"]
        if overdue_bills:
            insights.append(
                FinancialInsight(
                    id="insight_overdue_bills",
                    title=f"{len(overdue_bills)} overdue bill(s)",
                    description=(
                        f"{overdue_bills[0].name} (₹{overdue_bills[0].amount}) requires your review."
                    ),
                    severity="WARNING",
                    category="CASHFLOW",
                )
            )

        if jars:
            lead = max(jars, key=lambda j: to_decimal(j.progress_pct))
            insights.append(
                FinancialInsight(
                    id="insight_goal_lead",
                    title=f"{lead.name} is {lead.progress_pct}% funded",
                    description=(
                        f"Saved ₹{lead.saved_amount} toward your ₹{lead.target_amount} target."
                    ),
                    severity="POSITIVE" if to_decimal(lead.progress_pct) >= Decimal("50") else "INFO",
                    category="SAVINGS",
                )
            )

        return insights

    def _to_account_response(self, row: Dict[str, Any]) -> AccountResponse:
        return AccountResponse(
            id=row["id"],
            user_id=row["user_id"],
            name=row["name"],
            account_type=row["account_type"],
            opening_balance=row["opening_balance"],
            currency=row["currency"],
            decimal_places=int(row["decimal_places"]),
            is_emergency_fund=bool(row["is_emergency_fund"]),
            is_active=bool(row["is_active"]),
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    def _to_tx_response(self, row: Dict[str, Any]) -> TransactionResponse:
        return TransactionResponse(
            id=row["id"],
            user_id=row["user_id"],
            account_id=row.get("account_id"),
            target_account_id=row.get("target_account_id"),
            title=row["title"],
            amount=row["amount"],
            currency=row["currency"],
            decimal_places=int(row["decimal_places"]),
            transaction_type=row["transaction_type"],
            category=row["category"],
            category_id=row.get("category_id"),
            subcategory_id=row.get("subcategory_id"),
            subcategory=row.get("subcategory"),
            payment_method=row.get("payment_method"),
            transaction_date=row["transaction_date"],
            transaction_time=row.get("transaction_time"),
            notes=row.get("notes"),
            attachment_count=int(row.get("attachment_count", 0) or 0),
            is_simulated=bool(row["is_simulated"]),
            is_reversed=bool(row["is_reversed"]),
            is_deleted=bool(row["is_deleted"]),
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    def _to_jar_response(
        self, row: Dict[str, Any], monthly_pace: Decimal, ref: date
    ) -> SavingsJarResponse:
        saved = to_decimal(row["saved_amount"])
        target = to_decimal(row["target_amount"])
        remaining = max(ZERO, target - saved)
        pct = calculate_goal_progress(saved, target)
        est = estimate_jar_completion_date(saved, target, monthly_pace, ref)
        return SavingsJarResponse(
            id=row["id"],
            user_id=row["user_id"],
            name=row["name"],
            description=row.get("description"),
            target_amount=row["target_amount"],
            saved_amount=row["saved_amount"],
            remaining_amount=format_decimal_str(remaining),
            currency=row["currency"],
            decimal_places=int(row["decimal_places"]),
            progress_pct=format_decimal_str(pct),
            estimated_completion_date=est,
            target_date=row.get("target_date"),
            color_hex=row.get("color_hex"),
            icon_name=row.get("icon_name"),
            jar_style=row.get("jar_style") or "classic",
            status=row["status"],
            paused_at=row.get("paused_at"),
            goal_reached_at=row.get("goal_reached_at"),
            completed_at=row.get("completed_at"),
            archived_at=row.get("archived_at"),
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    def _to_budget_record(self, row: Dict[str, Any]) -> BudgetRecordResponse:
        return BudgetRecordResponse(
            id=row["id"],
            user_id=row["user_id"],
            period_month=row["period_month"],
            category=row["category"],
            budget_amount=row["budget_amount"],
            currency=row["currency"],
            decimal_places=int(row["decimal_places"]),
            warning_threshold_pct=int(row["warning_threshold_pct"]),
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    def _to_bill_response(self, row: Dict[str, Any], ref: date) -> BillResponse:
        eff_status, days_until = classify_bill_status(
            row["status"], row["due_date"], ref
        )
        return BillResponse(
            id=row["id"],
            user_id=row["user_id"],
            name=row["name"],
            amount=row["amount"],
            currency=row["currency"],
            decimal_places=int(row["decimal_places"]),
            due_date=row["due_date"],
            status=row["status"],
            effective_status=eff_status,
            days_until_due=days_until,
            category=row.get("category"),
            notes=row.get("notes"),
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    # ── Categories & Subcategories ───────────────────────────────────────────

    def list_categories(
        self, user_id: str, tx_type: Optional[str] = None
    ) -> List[CategoryResponse]:
        rows = self._repo.list_categories(user_id, tx_type=tx_type)
        return [self._to_category_response(r) for r in rows]

    def create_category(self, user_id: str, payload: CategoryCreate) -> CategoryResponse:
        row = self._repo.create_category(user_id, payload.model_dump())
        return self._to_category_response(row)

    def update_category(
        self, user_id: str, category_id: str, payload: CategoryUpdate
    ) -> Optional[CategoryResponse]:
        row = self._repo.update_category(
            user_id, category_id, payload.model_dump(exclude_unset=True)
        )
        return self._to_category_response(row) if row else None

    def delete_category(self, user_id: str, category_id: str) -> str:
        return self._repo.delete_category(user_id, category_id)

    def create_subcategory(
        self, user_id: str, category_id: str, payload: SubcategoryCreate
    ) -> Optional[SubcategoryResponse]:
        row = self._repo.create_subcategory(user_id, category_id, payload.name)
        if not row:
            return None
        return SubcategoryResponse(
            id=row["id"],
            category_id=row["category_id"],
            user_id=row["user_id"],
            name=row["name"],
            created_at=row["created_at"],
        )

    def update_subcategory(
        self, user_id: str, sub_id: str, payload: SubcategoryCreate
    ) -> Optional[SubcategoryResponse]:
        row = self._repo.update_subcategory(user_id, sub_id, payload.name)
        if not row:
            return None
        return SubcategoryResponse(
            id=row["id"],
            category_id=row["category_id"],
            user_id=row["user_id"],
            name=row["name"],
            created_at=row["created_at"],
        )

    def delete_subcategory(self, user_id: str, sub_id: str) -> bool:
        return self._repo.delete_subcategory(user_id, sub_id)

    def _to_category_response(self, row: Dict[str, Any]) -> CategoryResponse:
        subs = [
            SubcategoryResponse(
                id=s["id"],
                category_id=s["category_id"],
                user_id=s["user_id"],
                name=s["name"],
                created_at=s["created_at"],
            )
            for s in row.get("subcategories", [])
        ]
        return CategoryResponse(
            id=row["id"],
            user_id=row["user_id"],
            name=row["name"],
            transaction_type=row["transaction_type"],
            icon_name=row["icon_name"],
            color_hex=row["color_hex"],
            is_builtin=bool(row["is_builtin"]),
            subcategories=subs,
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    # ── Attachments ──────────────────────────────────────────────────────────

    _ALLOWED_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".pdf"}
    _MAX_ATTACHMENT_BYTES = 5 * 1024 * 1024  # 5 MB

    def upload_attachment(
        self,
        user_id: str,
        tx_id: str,
        filename: str,
        content_type: str,
        data: bytes,
    ) -> Optional[AttachmentResponse]:
        tx = self._repo.get_transaction(user_id, tx_id)
        if not tx:
            return None
        if len(data) == 0:
            raise ValueError("Uploaded file is empty.")
        if len(data) > self._MAX_ATTACHMENT_BYTES:
            raise ValueError("Attachment exceeds maximum size of 5 MB.")
        ext = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
        if ext not in self._ALLOWED_EXTS:
            raise ValueError(f"Unsupported file type '{ext}'. Allowed: jpg, jpeg, png, webp, pdf.")

        meta = self._storage.save(
            namespace=piggy_settings.storage_namespace,
            user_id=user_id,
            filename=filename,
            data=data,
            content_type=content_type or "application/octet-stream",
        )
        row = self._repo.create_attachment(
            user_id=user_id,
            tx_id=tx_id,
            storage_key=meta.key,
            filename=meta.filename,
            content_type=meta.content_type,
            size_bytes=meta.size_bytes,
        )
        return AttachmentResponse(
            id=row["id"],
            transaction_id=row["transaction_id"],
            user_id=row["user_id"],
            filename=row["filename"],
            content_type=row["content_type"],
            size_bytes=int(row["size_bytes"]),
            created_at=row["created_at"],
        )

    def list_attachments(self, user_id: str, tx_id: str) -> Optional[List[AttachmentResponse]]:
        tx = self._repo.get_transaction(user_id, tx_id)
        if not tx:
            return None
        rows = self._repo.list_attachments(user_id, tx_id)
        return [
            AttachmentResponse(
                id=r["id"],
                transaction_id=r["transaction_id"],
                user_id=r["user_id"],
                filename=r["filename"],
                content_type=r["content_type"],
                size_bytes=int(r["size_bytes"]),
                created_at=r["created_at"],
            )
            for r in rows
        ]

    def get_attachment_content(
        self, user_id: str, att_id: str
    ) -> Optional[Tuple[Dict[str, Any], bytes]]:
        row = self._repo.get_attachment(user_id, att_id)
        if not row:
            return None
        data = self._storage.retrieve(
            namespace=piggy_settings.storage_namespace,
            user_id=user_id,
            key=row["storage_key"],
        )
        return row, data

    def delete_attachment(self, user_id: str, att_id: str) -> bool:
        row = self._repo.delete_attachment(user_id, att_id)
        if not row:
            return False
        try:
            self._storage.delete(
                namespace=piggy_settings.storage_namespace,
                user_id=user_id,
                key=row["storage_key"],
            )
        except Exception:
            pass
        return True

    # ── Feature 03: Interactive Savings Jars ─────────────────────────────────

    def get_savings_jar(
        self, user_id: str, jar_id: str, reference_date: Optional[date] = None
    ) -> Optional[SavingsJarResponse]:
        row = self._repo.get_savings_jar(user_id, jar_id)
        if not row:
            return None
        ref = reference_date or date.today()
        txs = self._repo.list_all_transactions(user_id)
        monthly_pace = self._estimate_monthly_savings_pace(txs, ref)
        return self._to_jar_response(row, monthly_pace, ref)

    def list_completed_jars(
        self, user_id: str, reference_date: Optional[date] = None
    ) -> List[SavingsJarResponse]:
        ref = reference_date or date.today()
        rows = self._repo.list_savings_jars(user_id)
        txs = self._repo.list_all_transactions(user_id)
        monthly_pace = self._estimate_monthly_savings_pace(txs, ref)
        return [
            self._to_jar_response(r, monthly_pace, ref)
            for r in rows
            if r["status"] in ("COMPLETED", "PURCHASE_CONFIRMED", "GOAL_REACHED")
        ]

    def pause_jar(self, user_id: str, jar_id: str) -> Optional[SavingsJarResponse]:
        existing = self._repo.get_savings_jar(user_id, jar_id)
        if not existing:
            return None
        if existing["status"] not in ("ACTIVE", "GOAL_REACHED"):
            raise ValueError(f"Cannot pause a jar in '{existing['status']}' state.")
        from datetime import datetime, timezone
        now = datetime.now(timezone.utc).isoformat()
        row = self._repo.update_savings_jar(
            user_id, jar_id, {"status": "PAUSED", "paused_at": now}
        )
        return self._to_jar_response(row, ZERO, date.today()) if row else None

    def resume_jar(self, user_id: str, jar_id: str) -> Optional[SavingsJarResponse]:
        existing = self._repo.get_savings_jar(user_id, jar_id)
        if not existing:
            return None
        if existing["status"] not in ("PAUSED", "ARCHIVED"):
            raise ValueError(f"Cannot resume a jar in '{existing['status']}' state.")
        saved = to_decimal(existing["saved_amount"])
        target = to_decimal(existing["target_amount"])
        new_status = "GOAL_REACHED" if saved >= target and target > 0 else "ACTIVE"
        row = self._repo.update_savings_jar(user_id, jar_id, {"status": new_status})
        return self._to_jar_response(row, ZERO, date.today()) if row else None

    def archive_jar(self, user_id: str, jar_id: str) -> Optional[SavingsJarResponse]:
        existing = self._repo.get_savings_jar(user_id, jar_id)
        if not existing:
            return None
        if existing["status"] == "ARCHIVED":
            raise ValueError("Jar is already archived.")
        from datetime import datetime, timezone
        now = datetime.now(timezone.utc).isoformat()
        row = self._repo.update_savings_jar(
            user_id, jar_id, {"status": "ARCHIVED", "archived_at": now}
        )
        return self._to_jar_response(row, ZERO, date.today()) if row else None

    def contribute_to_jar(
        self, user_id: str, jar_id: str, payload: JarAmountRequest
    ) -> SavingsJarResponse:
        amt = parse_decimal_strict(payload.amount)
        if amt <= ZERO:
            raise ValueError("Contribution amount must be greater than zero.")
        res = self._repo.contribute_to_jar(
            user_id=user_id,
            jar_id=jar_id,
            amount_str=format_decimal_str(amt),
            note=payload.note,
            source_account_id=payload.source_account_id,
            idempotency_key=payload.idempotency_key,
        )
        jar_row = res["jar"]
        if not res.get("deduplicated"):
            self._emit_event(
                "piggy.jar.contributed",
                user_id,
                {"jar_id": jar_id, "amount": format_decimal_str(amt)},
            )
            if jar_row["status"] == "GOAL_REACHED":
                self._emit_event(
                    "piggy.jar.goal_reached",
                    user_id,
                    {"jar_id": jar_id, "name": jar_row["name"]},
                )
        ref = date.today()
        txs = self._repo.list_all_transactions(user_id)
        monthly_pace = self._estimate_monthly_savings_pace(txs, ref)
        return self._to_jar_response(jar_row, monthly_pace, ref)

    def withdraw_from_jar(
        self, user_id: str, jar_id: str, payload: JarAmountRequest
    ) -> SavingsJarResponse:
        amt = parse_decimal_strict(payload.amount)
        if amt <= ZERO:
            raise ValueError("Withdrawal amount must be greater than zero.")
        res = self._repo.withdraw_from_jar(
            user_id=user_id,
            jar_id=jar_id,
            amount_str=format_decimal_str(amt),
            note=payload.note,
            idempotency_key=payload.idempotency_key,
        )
        ref = date.today()
        txs = self._repo.list_all_transactions(user_id)
        monthly_pace = self._estimate_monthly_savings_pace(txs, ref)
        return self._to_jar_response(res["jar"], monthly_pace, ref)

    def confirm_jar_purchase(
        self, user_id: str, jar_id: str, payload: JarPurchaseConfirmationRequest
    ) -> JarPurchaseConfirmationResponse:
        amt = parse_decimal_strict(payload.purchase_amount)
        if amt <= ZERO:
            raise ValueError("Purchase amount must be greater than zero.")
        res = self._repo.confirm_jar_purchase(
            user_id=user_id,
            jar_id=jar_id,
            purchase_amount_str=format_decimal_str(amt),
            purchase_date=payload.purchase_date,
            description=payload.description,
            category=payload.category,
            payment_method=payload.payment_method,
            complete_jar=payload.complete_jar,
            idempotency_key=payload.idempotency_key,
        )
        self._emit_event(
            "piggy.jar.purchase_confirmed",
            user_id,
            {"jar_id": jar_id, "transaction_id": res["transaction"]["id"]},
        )
        ref = date.today()
        txs = self._repo.list_all_transactions(user_id)
        monthly_pace = self._estimate_monthly_savings_pace(txs, ref)
        return JarPurchaseConfirmationResponse(
            jar=self._to_jar_response(res["jar"], monthly_pace, ref),
            transaction=self._to_tx_response(res["transaction"]),
            remaining_amount=res["remaining_amount"],
        )

    def reverse_jar_activity(
        self, user_id: str, jar_id: str, activity_id: str
    ) -> SavingsJarResponse:
        res = self._repo.reverse_jar_activity(user_id, jar_id, activity_id)
        ref = date.today()
        txs = self._repo.list_all_transactions(user_id)
        monthly_pace = self._estimate_monthly_savings_pace(txs, ref)
        return self._to_jar_response(res["jar"], monthly_pace, ref)

    def list_jar_activities(
        self, user_id: str, jar_id: str, limit: int = 50, offset: int = 0
    ) -> Optional[List[JarActivityResponse]]:
        jar = self._repo.get_savings_jar(user_id, jar_id)
        if not jar:
            return None
        rows = self._repo.list_jar_activities(user_id, jar_id, limit=limit, offset=offset)
        return [
            JarActivityResponse(
                id=r["id"],
                user_id=r["user_id"],
                jar_id=r["jar_id"],
                activity_type=r["activity_type"],
                amount=r["amount"],
                currency=r["currency"],
                decimal_places=int(r["decimal_places"]),
                note=r.get("note"),
                source_account_id=r.get("source_account_id"),
                linked_transaction_id=r.get("linked_transaction_id"),
                linked_transfer_id=r.get("linked_transfer_id"),
                reversal_of_id=r.get("reversal_of_id"),
                is_reversed=bool(r.get("is_reversed", 0)),
                created_at=r["created_at"],
            )
            for r in rows
        ]

    def get_jar_progress(
        self, user_id: str, jar_id: str, reference_date: Optional[date] = None
    ) -> Optional[JarProgressResponse]:
        jar = self._repo.get_savings_jar(user_id, jar_id)
        if not jar:
            return None
        ref = reference_date or date.today()
        saved = to_decimal(jar["saved_amount"])
        target = to_decimal(jar["target_amount"])
        remaining = max(ZERO, target - saved)
        pct = calculate_goal_progress(saved, target)

        activities = self._repo.list_jar_activities(user_id, jar_id, limit=500, offset=0)
        contrib_amts = [
            to_decimal(a["amount"])
            for a in activities
            if a["activity_type"] == "CONTRIBUTION" and int(a.get("is_reversed", 0)) == 0
        ]
        withdraw_amts = [
            to_decimal(a["amount"])
            for a in activities
            if a["activity_type"] == "WITHDRAWAL" and int(a.get("is_reversed", 0)) == 0
        ]
        contrib_total = sum(contrib_amts, ZERO)
        withdraw_total = sum(withdraw_amts, ZERO)
        avg_contrib = (
            (contrib_total / Decimal(len(contrib_amts))).quantize(Decimal("0.01"))
            if contrib_amts
            else ZERO
        )

        days_rem: Optional[int] = None
        req_day: Optional[str] = None
        req_week: Optional[str] = None
        req_month: Optional[str] = None
        if jar.get("target_date"):
            try:
                t_date = date.fromisoformat(jar["target_date"])
                days_rem = (t_date - ref).days
                if days_rem > 0 and remaining > ZERO:
                    req_day = format_decimal_str(remaining / Decimal(days_rem))
                    weeks = max(Decimal("1"), Decimal(days_rem) / Decimal("7"))
                    months = max(Decimal("1"), Decimal(days_rem) / Decimal("30"))
                    req_week = format_decimal_str(remaining / weeks)
                    req_month = format_decimal_str(remaining / months)
            except ValueError:
                pass

        txs = self._repo.list_all_transactions(user_id)
        monthly_pace = self._estimate_monthly_savings_pace(txs, ref)
        est = estimate_jar_completion_date(saved, target, monthly_pace, ref)

        milestones = [
            JarMilestone(percent=m, reached=pct >= Decimal(str(m)), label=f"{m}% Saved")
            for m in (25, 50, 75, 100)
        ]

        return JarProgressResponse(
            jar_id=jar_id,
            saved_amount=format_decimal_str(saved),
            target_amount=format_decimal_str(target),
            remaining_amount=format_decimal_str(remaining),
            progress_pct=format_decimal_str(pct),
            contribution_total=format_decimal_str(contrib_total),
            withdrawal_total=format_decimal_str(withdraw_total),
            average_contribution=format_decimal_str(avg_contrib),
            days_remaining=days_rem,
            required_per_day=req_day,
            required_per_week=req_week,
            required_per_month=req_month,
            estimated_completion_date=est,
            milestones=milestones,
        )

    # ── Feature 04: Budget Planner ───────────────────────────────────────────

    def list_budget_plans(
        self, user_id: str, reference_date: Optional[date] = None
    ) -> List[BudgetPlanResponse]:
        ref = reference_date or date.today()
        plans = self._repo.list_budget_plans(user_id)
        txs = self._repo.list_all_transactions(user_id)
        return [self._build_budget_plan_response(p, txs, ref) for p in plans]

    def get_budget_plan(
        self, user_id: str, budget_id: str, reference_date: Optional[date] = None
    ) -> Optional[BudgetPlanResponse]:
        plan = self._repo.get_budget_plan(user_id, budget_id)
        if not plan:
            return None
        ref = reference_date or date.today()
        txs = self._repo.list_all_transactions(user_id)
        return self._build_budget_plan_response(plan, txs, ref)

    def create_budget_plan(
        self, user_id: str, payload: BudgetPlanCreate
    ) -> BudgetPlanResponse:
        s_date = date.fromisoformat(payload.start_date)
        e_date = date.fromisoformat(payload.end_date)
        if e_date < s_date:
            raise ValueError("End date cannot be before start date.")

        overall_amt = parse_decimal_strict(payload.overall_limit)
        if overall_amt < ZERO:
            raise ValueError("Overall budget limit cannot be negative.")
        if payload.budget_type.value == "OVERALL" and overall_amt <= ZERO:
            raise ValueError("Overall budget limit must be greater than zero.")
        if payload.budget_type.value == "CATEGORY" and not payload.category_limits:
            raise ValueError("Category budget requires at least one category limit.")

        cat_limits_data: List[Dict[str, Any]] = []
        for cl in payload.category_limits:
            c_amt = parse_decimal_strict(cl.limit_amount)
            if c_amt <= ZERO:
                raise ValueError(f"Category limit for '{cl.category}' must be greater than zero.")
            if cl.category_id:
                cat_row = self._repo.get_category(user_id, cl.category_id)
                if not cat_row:
                    raise ValueError(f"Invalid category_id: {cl.category_id}")
            cat_limits_data.append(
                {
                    "category_id": cl.category_id,
                    "category": cl.category,
                    "limit_amount": format_decimal_str(c_amt),
                }
            )

        plan = self._repo.create_budget_plan(
            user_id,
            payload.model_dump(exclude={"category_limits"}),
            cat_limits_data,
        )
        txs = self._repo.list_all_transactions(user_id)
        return self._build_budget_plan_response(plan, txs, date.today())

    def update_budget_plan(
        self, user_id: str, budget_id: str, payload: BudgetPlanUpdate
    ) -> Optional[BudgetPlanResponse]:
        updates = payload.model_dump(exclude_unset=True, exclude={"category_limits"})
        if "overall_limit" in updates and updates["overall_limit"] is not None:
            amt = parse_decimal_strict(updates["overall_limit"])
            if amt < ZERO:
                raise ValueError("Overall budget limit cannot be negative.")
            updates["overall_limit"] = format_decimal_str(amt)

        cat_limits_data: Optional[List[Dict[str, Any]]] = None
        if payload.category_limits is not None:
            cat_limits_data = []
            for cl in payload.category_limits:
                c_amt = parse_decimal_strict(cl.limit_amount)
                if c_amt <= ZERO:
                    raise ValueError(f"Category limit for '{cl.category}' must be greater than zero.")
                cat_limits_data.append(
                    {
                        "category_id": cl.category_id,
                        "category": cl.category,
                        "limit_amount": format_decimal_str(c_amt),
                    }
                )

        plan = self._repo.update_budget_plan(user_id, budget_id, updates, cat_limits_data)
        if not plan:
            return None
        txs = self._repo.list_all_transactions(user_id)
        return self._build_budget_plan_response(plan, txs, date.today())

    def pause_budget_plan(self, user_id: str, budget_id: str) -> Optional[BudgetPlanResponse]:
        existing = self._repo.get_budget_plan(user_id, budget_id)
        if not existing:
            return None
        if existing["status"] != "ACTIVE":
            raise ValueError(f"Cannot pause a budget in '{existing['status']}' state.")
        plan = self._repo.set_budget_plan_status(user_id, budget_id, "PAUSED", "paused_at")
        txs = self._repo.list_all_transactions(user_id)
        return self._build_budget_plan_response(plan, txs, date.today()) if plan else None

    def resume_budget_plan(self, user_id: str, budget_id: str) -> Optional[BudgetPlanResponse]:
        existing = self._repo.get_budget_plan(user_id, budget_id)
        if not existing:
            return None
        if existing["status"] not in ("PAUSED", "ARCHIVED"):
            raise ValueError(f"Cannot resume a budget in '{existing['status']}' state.")
        plan = self._repo.set_budget_plan_status(user_id, budget_id, "ACTIVE")
        txs = self._repo.list_all_transactions(user_id)
        return self._build_budget_plan_response(plan, txs, date.today()) if plan else None

    def archive_budget_plan(self, user_id: str, budget_id: str) -> Optional[BudgetPlanResponse]:
        existing = self._repo.get_budget_plan(user_id, budget_id)
        if not existing:
            return None
        plan = self._repo.set_budget_plan_status(user_id, budget_id, "ARCHIVED", "archived_at")
        txs = self._repo.list_all_transactions(user_id)
        return self._build_budget_plan_response(plan, txs, date.today()) if plan else None

    def finalize_budget_period(
        self, user_id: str, budget_id: str
    ) -> BudgetHistoryResponse:
        plan = self._repo.get_budget_plan(user_id, budget_id)
        if not plan:
            raise LookupError("Budget plan not found")
        txs = self._repo.list_all_transactions(user_id)
        summary = self._build_budget_plan_response(plan, txs, date.today())
        rem = to_decimal(summary.remaining_amount)
        overspend = max(ZERO, -rem)
        new_rollover = (
            format_decimal_str(max(ZERO, rem))
            if plan["rollover_policy"] == "CARRY_UNUSED"
            else "0.00"
        )
        cat_rollovers: Dict[str, str] = {}
        for cs in summary.category_summaries:
            c_rem = to_decimal(cs.remaining_amount)
            cat_rollovers[cs.category] = (
                format_decimal_str(max(ZERO, c_rem))
                if plan["rollover_policy"] == "CARRY_UNUSED"
                else "0.00"
            )
        period_key = f"{plan['start_date']}_{plan['end_date']}"
        hist = self._repo.finalize_budget_period(
            user_id=user_id,
            budget_id=budget_id,
            history_data={
                "period_key": period_key,
                "start_date": plan["start_date"],
                "end_date": plan["end_date"],
                "original_limit": summary.original_limit,
                "rollover_amount": summary.rollover_amount,
                "effective_limit": summary.effective_limit,
                "actual_spending": summary.actual_spending,
                "remaining_amount": summary.remaining_amount,
                "overspending": format_decimal_str(overspend),
                "status": summary.status,
            },
            new_rollover_amount=new_rollover,
            cat_rollovers=cat_rollovers,
        )
        return BudgetHistoryResponse(**hist)

    def list_budget_history(self, user_id: str, budget_id: str) -> List[BudgetHistoryResponse]:
        rows = self._repo.list_budget_history(user_id, budget_id)
        return [BudgetHistoryResponse(**r) for r in rows]

    def list_budget_alerts(self, user_id: str, budget_id: str) -> List[BudgetAlertResponse]:
        rows = self._repo.list_budget_alerts(user_id, budget_id)
        return [BudgetAlertResponse(**r) for r in rows]

    def _build_budget_plan_response(
        self,
        plan: Dict[str, Any],
        transactions: List[Dict[str, Any]],
        ref: date,
    ) -> BudgetPlanResponse:
        import json as _json
        s_date_str = plan["start_date"]
        e_date_str = plan["end_date"]
        s_date = date.fromisoformat(s_date_str)
        e_date = date.fromisoformat(e_date_str)

        period_sum = summarize_period_transactions(transactions, s_date_str, e_date_str)
        actual_spending: Decimal = period_sum["expenses"]
        cat_expenses: Dict[str, Decimal] = period_sum["category_expenses"]

        # Count effective expense transactions in period
        tx_in_period = [
            tx for tx in transactions
            if is_effective_transaction(tx)
            and (tx.get("transaction_type") or "").upper() == "EXPENSE"
            and s_date_str <= tx.get("transaction_date", "") <= e_date_str
        ]
        tx_count = len(tx_in_period)

        # Previous period comparison (same duration immediately before start_date)
        from datetime import timedelta
        duration_days = max(1, (e_date - s_date).days + 1)
        prev_end = s_date - timedelta(days=1)
        prev_start = prev_end - timedelta(days=duration_days - 1)
        prev_sum = summarize_period_transactions(
            transactions, prev_start.isoformat(), prev_end.isoformat()
        )
        prev_spending: Decimal = prev_sum["expenses"]

        cat_limits = plan.get("category_limits", [])
        orig_limit = to_decimal(plan.get("overall_limit", "0.00"))
        if orig_limit <= ZERO and cat_limits:
            orig_limit = sum((to_decimal(c["limit_amount"]) for c in cat_limits), ZERO)

        rollover_amt = to_decimal(plan.get("rollover_amount", "0.00"))
        eff_limit = orig_limit + rollover_amt
        remaining = eff_limit - actual_spending
        util_pct = calculate_budget_utilization(actual_spending, eff_limit) if eff_limit > ZERO else ZERO

        elapsed_days = max(1, min(duration_days, (ref - s_date).days + 1)) if ref >= s_date else 1
        remaining_days = max(0, (e_date - ref).days + 1) if ref <= e_date else 0

        avg_daily = (actual_spending / Decimal(elapsed_days)).quantize(Decimal("0.01"))
        avg_tx = (actual_spending / Decimal(tx_count)).quantize(Decimal("0.01")) if tx_count > 0 else ZERO
        rec_daily = (
            (max(ZERO, remaining) / Decimal(remaining_days)).quantize(Decimal("0.01"))
            if remaining_days > 0
            else ZERO
        )
        projected = (avg_daily * Decimal(duration_days)).quantize(Decimal("0.01"))
        variance = eff_limit - actual_spending

        raw_status = plan.get("status", "ACTIVE")
        if raw_status in ("PAUSED", "ARCHIVED", "COMPLETED"):
            eff_status = raw_status
        elif eff_limit <= ZERO:
            eff_status = "HEALTHY"
        elif util_pct > Decimal("100"):
            eff_status = "EXCEEDED"
        elif util_pct >= Decimal("90"):
            eff_status = "NEAR_LIMIT"
        elif util_pct >= Decimal("75"):
            eff_status = "APPROACHING"
        else:
            eff_status = "HEALTHY"

        thresholds = _json.loads(plan.get("alert_thresholds") or "[50, 75, 90, 100]")
        period_key = f"{s_date_str}_{e_date_str}"
        if raw_status == "ACTIVE" and eff_limit > ZERO:
            for th in sorted(thresholds):
                if util_pct >= Decimal(str(th)):
                    self._repo.record_budget_alert(
                        user_id=plan["user_id"],
                        budget_id=plan["id"],
                        category="OVERALL",
                        threshold_pct=int(th),
                        period_key=period_key,
                        message=f"Budget '{plan['name']}' reached {th}% ({util_pct}% used).",
                    )

        cat_summaries: List[BudgetCategorySummary] = []
        for cl in cat_limits:
            c_name = cl["category"]
            c_orig = to_decimal(cl["limit_amount"])
            c_roll = to_decimal(cl.get("rollover_amount", "0.00"))
            c_eff = c_orig + c_roll
            c_spent = cat_expenses.get(c_name, ZERO)
            c_rem = c_eff - c_spent
            c_util = calculate_budget_utilization(c_spent, c_eff) if c_eff > ZERO else ZERO
            c_cnt = sum(1 for tx in tx_in_period if tx.get("category") == c_name)
            c_status = (
                "EXCEEDED" if c_util > Decimal("100")
                else ("NEAR_LIMIT" if c_util >= Decimal("90")
                else ("APPROACHING" if c_util >= Decimal("75") else "HEALTHY"))
            )
            if raw_status == "ACTIVE" and c_eff > ZERO:
                for th in sorted(thresholds):
                    if c_util >= Decimal(str(th)):
                        self._repo.record_budget_alert(
                            user_id=plan["user_id"],
                            budget_id=plan["id"],
                            category=c_name,
                            threshold_pct=int(th),
                            period_key=period_key,
                            message=f"Category '{c_name}' reached {th}% ({c_util}% used).",
                        )
            cat_summaries.append(
                BudgetCategorySummary(
                    category_id=cl.get("category_id"),
                    category=c_name,
                    original_limit=format_decimal_str(c_orig),
                    rollover_amount=format_decimal_str(c_roll),
                    effective_limit=format_decimal_str(c_eff),
                    actual_spending=format_decimal_str(c_spent),
                    remaining_amount=format_decimal_str(c_rem),
                    utilization_pct=format_decimal_str(c_util),
                    transaction_count=c_cnt,
                    status=c_status,
                )
            )

        alerts = self.list_budget_alerts(plan["user_id"], plan["id"])

        return BudgetPlanResponse(
            id=plan["id"],
            user_id=plan["user_id"],
            name=plan["name"],
            budget_type=plan["budget_type"],
            period_type=plan["period_type"],
            period_month=plan.get("period_month"),
            start_date=s_date_str,
            end_date=e_date_str,
            original_limit=format_decimal_str(orig_limit),
            rollover_policy=plan["rollover_policy"],
            rollover_amount=format_decimal_str(rollover_amt),
            effective_limit=format_decimal_str(eff_limit),
            actual_spending=format_decimal_str(actual_spending),
            remaining_amount=format_decimal_str(remaining),
            utilization_pct=format_decimal_str(util_pct),
            transaction_count=tx_count,
            avg_daily_spending=format_decimal_str(avg_daily),
            avg_transaction_amount=format_decimal_str(avg_tx),
            remaining_days=remaining_days,
            recommended_daily_allowance=format_decimal_str(rec_daily),
            projected_end_spending=format_decimal_str(projected),
            variance=format_decimal_str(variance),
            previous_period_spending=format_decimal_str(prev_spending),
            status=eff_status,
            alert_thresholds=thresholds,
            category_summaries=cat_summaries,
            alerts=alerts,
            paused_at=plan.get("paused_at"),
            archived_at=plan.get("archived_at"),
            finalized_at=plan.get("finalized_at"),
            created_at=plan["created_at"],
            updated_at=plan["updated_at"],
        )

    # ── Feature 05: Financial Calendar ───────────────────────────────────────

    def list_calendar_events(
        self,
        user_id: str,
        start_date: str,
        end_date: str,
        event_types: Optional[List[str]] = None,
        status_filter: Optional[str] = None,
        limit: int = 200,
        offset: int = 0,
        reference_date: Optional[date] = None,
    ) -> List[CalendarEventResponse]:
        if end_date < start_date:
            raise ValueError("end_date cannot be before start_date.")
        ref = reference_date or date.today()
        allowed_types = {t.upper() for t in event_types} if event_types else None
        events: List[CalendarEventResponse] = []

        # 1. Actual INCOME and EXPENSE transactions in [start_date, end_date]
        if allowed_types is None or "INCOME" in allowed_types or "EXPENSE" in allowed_types:
            txs = self._repo.query_transactions(
                user_id=user_id,
                start_date=start_date,
                end_date=end_date,
                limit=1000,
                offset=0,
            )
            for tx in txs:
                if not is_effective_transaction(tx):
                    continue
                t_type = (tx.get("transaction_type") or "").upper()
                if t_type not in ("INCOME", "EXPENSE"):
                    continue
                if allowed_types is not None and t_type not in allowed_types:
                    continue
                events.append(
                    CalendarEventResponse(
                        event_id=f"evt_tx_{tx['id']}",
                        event_type=CalendarEventType(t_type),
                        title=tx["title"],
                        description=tx.get("notes"),
                        event_date=tx["transaction_date"],
                        event_time=tx.get("transaction_time"),
                        amount=tx["amount"],
                        currency=tx.get("currency", "INR"),
                        status="POSTED",
                        source_entity_type="TRANSACTION",
                        source_entity_id=tx["id"],
                        category=tx.get("category"),
                        is_actual=True,
                    )
                )

        # 2. Bills from piggy_bills
        if allowed_types is None or "BILL" in allowed_types:
            bills = self._repo.list_bills(user_id)
            for b in bills:
                if not (start_date <= b["due_date"] <= end_date):
                    continue
                if b["status"] == "CANCELLED":
                    continue
                eff_status, days_until = classify_bill_status(b["status"], b["due_date"], ref)
                events.append(
                    CalendarEventResponse(
                        event_id=f"evt_bill_{b['id']}",
                        event_type=CalendarEventType.BILL,
                        title=b["name"],
                        description=b.get("notes"),
                        event_date=b["due_date"],
                        amount=b["amount"],
                        currency=b.get("currency", "INR"),
                        status=eff_status,
                        source_entity_type="BILL",
                        source_entity_id=b["id"],
                        category=b.get("category"),
                        is_actual=False,
                        days_until=days_until,
                    )
                )

        # 3. Budget period start & end events
        if allowed_types is None or "BUDGET" in allowed_types:
            plans = self._repo.list_budget_plans(user_id)
            for p in plans:
                if p["status"] == "ARCHIVED":
                    continue
                if start_date <= p["start_date"] <= end_date:
                    events.append(
                        CalendarEventResponse(
                            event_id=f"evt_bud_start_{p['id']}",
                            event_type=CalendarEventType.BUDGET,
                            title=f"{p['name']} starts",
                            event_date=p["start_date"],
                            amount=p.get("overall_limit"),
                            status=p["status"],
                            source_entity_type="BUDGET",
                            source_entity_id=p["id"],
                            is_actual=False,
                        )
                    )
                if start_date <= p["end_date"] <= end_date:
                    events.append(
                        CalendarEventResponse(
                            event_id=f"evt_bud_end_{p['id']}",
                            event_type=CalendarEventType.BUDGET,
                            title=f"{p['name']} ends",
                            event_date=p["end_date"],
                            amount=p.get("overall_limit"),
                            status=p["status"],
                            source_entity_type="BUDGET",
                            source_entity_id=p["id"],
                            is_actual=False,
                        )
                    )

        # 4. Savings jar target dates (exclude COMPLETED & ARCHIVED)
        if allowed_types is None or "SAVINGS_MILESTONE" in allowed_types:
            jars = self._repo.list_savings_jars(user_id)
            for j in jars:
                if j["status"] in ("COMPLETED", "ARCHIVED"):
                    continue
                t_date = j.get("target_date")
                if t_date and start_date <= t_date <= end_date:
                    events.append(
                        CalendarEventResponse(
                            event_id=f"evt_jar_{j['id']}",
                            event_type=CalendarEventType.SAVINGS_MILESTONE,
                            title=f"Goal: {j['name']}",
                            event_date=t_date,
                            amount=j["target_amount"],
                            status=j["status"],
                            source_entity_type="JAR",
                            source_entity_id=j["id"],
                            is_actual=False,
                        )
                    )

        # 5. Custom reminders
        if allowed_types is None or "REMINDER" in allowed_types:
            rems = self._repo.list_reminders(user_id, start_date=start_date, end_date=end_date)
            for r in rems:
                events.append(
                    CalendarEventResponse(
                        event_id=f"evt_rem_{r['id']}",
                        event_type=CalendarEventType.REMINDER,
                        title=r["title"],
                        description=r.get("description"),
                        event_date=r["reminder_date"],
                        event_time=r.get("reminder_time"),
                        status=r["status"],
                        source_entity_type="REMINDER",
                        source_entity_id=r["id"],
                        is_actual=False,
                    )
                )

        if status_filter:
            sf = status_filter.upper()
            events = [e for e in events if e.status.upper() == sf]

        events.sort(key=lambda e: (e.event_date, e.event_time or "", e.event_id))
        return events[offset : offset + limit]

    def get_calendar_day_summary(
        self, user_id: str, target_date: str
    ) -> CalendarDaySummaryResponse:
        ref = date.fromisoformat(target_date)
        events = self.list_calendar_events(
            user_id=user_id,
            start_date=target_date,
            end_date=target_date,
            reference_date=ref,
        )
        income = ZERO
        expenses = ZERO
        inc_count = 0
        exp_count = 0
        bills_due = 0
        outstanding_bills = ZERO

        for e in events:
            if e.event_type == CalendarEventType.INCOME and e.is_actual:
                income += to_decimal(e.amount)
                inc_count += 1
            elif e.event_type == CalendarEventType.EXPENSE and e.is_actual:
                expenses += to_decimal(e.amount)
                exp_count += 1
            elif e.event_type == CalendarEventType.BILL and e.status != "PAID":
                bills_due += 1
                outstanding_bills += to_decimal(e.amount)

        net = calculate_net_savings(income, expenses)
        return CalendarDaySummaryResponse(
            target_date=target_date,
            actual_income=format_decimal_str(income),
            actual_expenses=format_decimal_str(expenses),
            net_cash_flow=format_decimal_str(net),
            income_count=inc_count,
            expense_count=exp_count,
            bills_due_count=bills_due,
            outstanding_bill_amount=format_decimal_str(outstanding_bills),
            events=events,
        )

    def list_upcoming_calendar_events(
        self, user_id: str, reference_date: Optional[date] = None, days: int = 30
    ) -> List[CalendarEventResponse]:
        from datetime import timedelta
        ref = reference_date or date.today()
        end = ref + timedelta(days=days)
        events = self.list_calendar_events(
            user_id=user_id,
            start_date=ref.isoformat(),
            end_date=end.isoformat(),
            event_types=["BILL", "BUDGET", "SAVINGS_MILESTONE", "REMINDER"],
            reference_date=ref,
        )
        # Exclude paid bills and completed/dismissed reminders from upcoming list
        return [
            e for e in events
            if not (e.event_type == CalendarEventType.BILL and e.status == "PAID")
            and not (e.event_type == CalendarEventType.REMINDER and e.status in ("COMPLETED", "DISMISSED"))
        ]

    # ── Reminders CRUD ───────────────────────────────────────────────────────

    def list_reminders(self, user_id: str) -> List[ReminderResponse]:
        rows = self._repo.list_reminders(user_id)
        return [self._to_reminder_response(r) for r in rows]

    def get_reminder(self, user_id: str, reminder_id: str) -> Optional[ReminderResponse]:
        row = self._repo.get_reminder(user_id, reminder_id)
        return self._to_reminder_response(row) if row else None

    def create_reminder(self, user_id: str, payload: ReminderCreate) -> ReminderResponse:
        row = self._repo.create_reminder(user_id, payload.model_dump())
        return self._to_reminder_response(row)

    def update_reminder(
        self, user_id: str, reminder_id: str, payload: ReminderUpdate
    ) -> Optional[ReminderResponse]:
        row = self._repo.update_reminder(
            user_id, reminder_id, payload.model_dump(exclude_unset=True)
        )
        return self._to_reminder_response(row) if row else None

    def complete_reminder(self, user_id: str, reminder_id: str) -> Optional[ReminderResponse]:
        row = self._repo.update_reminder(user_id, reminder_id, {"status": "COMPLETED"})
        return self._to_reminder_response(row) if row else None

    def delete_reminder(self, user_id: str, reminder_id: str) -> bool:
        return self._repo.delete_reminder(user_id, reminder_id)

    def _to_reminder_response(self, row: Dict[str, Any]) -> ReminderResponse:
        return ReminderResponse(
            id=row["id"],
            user_id=row["user_id"],
            title=row["title"],
            description=row.get("description"),
            reminder_date=row["reminder_date"],
            reminder_time=row.get("reminder_time"),
            reminder_type=row["reminder_type"],
            related_entity_type=row.get("related_entity_type"),
            related_entity_id=row.get("related_entity_id"),
            notify_enabled=bool(row.get("notify_enabled", 1)),
            status=ReminderStatus(row["status"]),
            completed_at=row.get("completed_at"),
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    # ── Feature 06: Financial Analytics (Read-Only) ──────────────────────────

    def _resolve_analytics_range(
        self,
        period: AnalyticsPeriodPreset,
        start_date: Optional[str],
        end_date: Optional[str],
        ref: date,
    ) -> Tuple[date, date]:
        from datetime import timedelta
        if period == AnalyticsPeriodPreset.CUSTOM:
            if not start_date or not end_date:
                raise ValueError("start_date and end_date are required for custom period.")
            s = date.fromisoformat(start_date)
            e = date.fromisoformat(end_date)
            if e < s:
                raise ValueError("end_date cannot be before start_date.")
            return s, e
        if period == AnalyticsPeriodPreset.THIS_MONTH:
            return _month_bounds(ref.year, ref.month)
        if period == AnalyticsPeriodPreset.LAST_MONTH:
            ly, lm = _shift_month(ref.year, ref.month, -1)
            return _month_bounds(ly, lm)
        if period == AnalyticsPeriodPreset.LAST_3_MONTHS:
            sy, sm = _shift_month(ref.year, ref.month, -2)
            s, _ = _month_bounds(sy, sm)
            _, e = _month_bounds(ref.year, ref.month)
            return s, e
        if period == AnalyticsPeriodPreset.LAST_6_MONTHS:
            sy, sm = _shift_month(ref.year, ref.month, -5)
            s, _ = _month_bounds(sy, sm)
            _, e = _month_bounds(ref.year, ref.month)
            return s, e
        if period == AnalyticsPeriodPreset.THIS_YEAR:
            return date(ref.year, 1, 1), date(ref.year, 12, 31)
        if period == AnalyticsPeriodPreset.LAST_YEAR:
            return date(ref.year - 1, 1, 1), date(ref.year - 1, 12, 31)
        # ALL_TIME
        return date(2020, 1, 1), ref

    def get_analytics_overview(
        self,
        user_id: str,
        period: AnalyticsPeriodPreset = AnalyticsPeriodPreset.THIS_MONTH,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        category_filter: Optional[str] = None,
        account_id_filter: Optional[str] = None,
        reference_date: Optional[date] = None,
    ) -> AnalyticsOverviewResponse:
        from datetime import timedelta
        ref = reference_date or date.today()
        s_date, e_date = self._resolve_analytics_range(period, start_date, end_date, ref)
        s_str, e_str = s_date.isoformat(), e_date.isoformat()

        duration_days = max(1, (e_date - s_date).days + 1)
        prev_end = s_date - timedelta(days=1)
        prev_start = prev_end - timedelta(days=duration_days - 1)
        ps_str, pe_str = prev_start.isoformat(), prev_end.isoformat()

        all_txs = self._repo.list_all_transactions(user_id)
        effective_txs = [tx for tx in all_txs if is_effective_transaction(tx)]
        if category_filter:
            effective_txs = [tx for tx in effective_txs if tx.get("category") == category_filter]
        if account_id_filter:
            effective_txs = [tx for tx in effective_txs if tx.get("account_id") == account_id_filter]

        cur_txs = [tx for tx in effective_txs if s_str <= tx.get("transaction_date", "") <= e_str]
        prev_txs = [tx for tx in effective_txs if ps_str <= tx.get("transaction_date", "") <= pe_str]

        cur_inc = sum((to_decimal(t["amount"]) for t in cur_txs if t["transaction_type"] == "INCOME"), ZERO)
        cur_exp = sum((to_decimal(t["amount"]) for t in cur_txs if t["transaction_type"] == "EXPENSE"), ZERO)
        prev_inc = sum((to_decimal(t["amount"]) for t in prev_txs if t["transaction_type"] == "INCOME"), ZERO)
        prev_exp = sum((to_decimal(t["amount"]) for t in prev_txs if t["transaction_type"] == "EXPENSE"), ZERO)

        net = calculate_net_savings(cur_inc, cur_exp)
        rate_str = format_decimal_str(calculate_savings_rate(cur_inc, net)) if cur_inc > ZERO else None
        prev_net = calculate_net_savings(prev_inc, prev_exp)
        prev_rate = calculate_savings_rate(prev_inc, prev_net) if prev_inc > ZERO else None

        inc_count = sum(1 for t in cur_txs if t["transaction_type"] == "INCOME")
        exp_count = sum(1 for t in cur_txs if t["transaction_type"] == "EXPENSE")
        avg_daily = (cur_exp / Decimal(duration_days)).quantize(Decimal("0.01"))
        avg_tx = (cur_exp / Decimal(exp_count)).quantize(Decimal("0.01")) if exp_count > 0 else ZERO

        def _pct_change(cur: Decimal, prev: Decimal) -> Optional[str]:
            if prev <= ZERO:
                return None
            return format_decimal_str(((cur - prev) / prev) * Decimal("100"))

        rate_diff_pp = (
            format_decimal_str(to_decimal(rate_str) - prev_rate)
            if (rate_str is not None and prev_rate is not None)
            else None
        )

        # Aggregation granularity
        aggregation = "daily" if duration_days <= 31 else ("weekly" if duration_days <= 120 else "monthly")
        buckets: Dict[str, Dict[str, Any]] = {}
        for t in cur_txs:
            t_type = t["transaction_type"]
            if t_type not in ("INCOME", "EXPENSE"):
                continue
            d = date.fromisoformat(t["transaction_date"])
            if aggregation == "daily":
                key = d.isoformat()
                label = f"{d.day} {_MONTH_NAMES[d.month - 1]}"
            elif aggregation == "weekly":
                iso_y, iso_w, _ = d.isocalendar()
                key = f"{iso_y}-W{iso_w:02d}"
                label = f"W{iso_w}"
            else:
                key = f"{d.year:04d}-{d.month:02d}"
                label = f"{_MONTH_NAMES[d.month - 1]} {str(d.year)[2:]}"
            b = buckets.setdefault(key, {"label": label, "income": ZERO, "expenses": ZERO})
            if t_type == "INCOME":
                b["income"] += to_decimal(t["amount"])
            else:
                b["expenses"] += to_decimal(t["amount"])

        trends = [
            AnalyticsTrendPoint(
                key=k,
                label=v["label"],
                income=format_decimal_str(v["income"]),
                expenses=format_decimal_str(v["expenses"]),
                net_cash_flow=format_decimal_str(v["income"] - v["expenses"]),
            )
            for k, v in sorted(buckets.items())
        ]

        # Category & Subcategory breakdown
        cur_cats: Dict[str, Dict[str, Any]] = {}
        cur_subs: Dict[Tuple[str, str], Dict[str, Any]] = {}
        for t in cur_txs:
            if t["transaction_type"] != "EXPENSE":
                continue
            c = t.get("category") or "Uncategorized"
            amt = to_decimal(t["amount"])
            entry = cur_cats.setdefault(c, {"amount": ZERO, "count": 0})
            entry["amount"] += amt
            entry["count"] += 1
            sub = t.get("subcategory")
            if sub:
                s_entry = cur_subs.setdefault((c, sub), {"amount": ZERO, "count": 0})
                s_entry["amount"] += amt
                s_entry["count"] += 1

        prev_cats: Dict[str, Decimal] = {}
        for t in prev_txs:
            if t["transaction_type"] != "EXPENSE":
                continue
            c = t.get("category") or "Uncategorized"
            prev_cats[c] = prev_cats.get(c, ZERO) + to_decimal(t["amount"])

        categories = [
            AnalyticsCategoryItem(
                category=c,
                amount=format_decimal_str(v["amount"]),
                share_pct=format_decimal_str(calculate_budget_utilization(v["amount"], cur_exp)) if cur_exp > ZERO else "0.00",
                transaction_count=v["count"],
                previous_amount=format_decimal_str(prev_cats.get(c, ZERO)),
                change_pct=_pct_change(v["amount"], prev_cats.get(c, ZERO)),
            )
            for c, v in sorted(cur_cats.items(), key=lambda kv: kv[1]["amount"], reverse=True)
        ]

        subcategories = [
            AnalyticsSubcategoryItem(
                category=c,
                subcategory=sub,
                amount=format_decimal_str(v["amount"]),
                share_of_parent_pct=format_decimal_str(
                    calculate_budget_utilization(v["amount"], cur_cats[c]["amount"])
                ) if cur_cats[c]["amount"] > ZERO else "0.00",
                transaction_count=v["count"],
            )
            for (c, sub), v in sorted(cur_subs.items(), key=lambda kv: kv[1]["amount"], reverse=True)
        ]

        # Savings analytics
        jar_contribs = sum(
            (
                to_decimal(t["amount"])
                for t in cur_txs
                if t["transaction_type"] == "SAVINGS_ALLOCATION"
                and t.get("target_account_id") != "__AVAILABLE__"
            ),
            ZERO,
        )
        jars = self._repo.list_savings_jars(user_id)
        total_jar_bal = sum((to_decimal(j["saved_amount"]) for j in jars), ZERO)
        completed_jars = sum(1 for j in jars if j["status"] in ("COMPLETED", "PURCHASE_CONFIRMED"))

        # Spending patterns
        day_totals: Dict[str, Decimal] = {}
        weekday_vals: List[Decimal] = []
        weekend_vals: List[Decimal] = []
        for t in cur_txs:
            if t["transaction_type"] != "EXPENSE":
                continue
            d_str = t["transaction_date"]
            amt = to_decimal(t["amount"])
            day_totals[d_str] = day_totals.get(d_str, ZERO) + amt
            if date.fromisoformat(d_str).weekday() >= 5:
                weekend_vals.append(amt)
            else:
                weekday_vals.append(amt)

        highest_day = max(day_totals.items(), key=lambda kv: kv[1]) if day_totals else None
        weekday_avg = (
            format_decimal_str(sum(weekday_vals, ZERO) / Decimal(len(weekday_vals)))
            if weekday_vals
            else None
        )
        weekend_avg = (
            format_decimal_str(sum(weekend_vals, ZERO) / Decimal(len(weekend_vals)))
            if weekend_vals
            else None
        )

        # Top transactions
        top_exp = [
            self._to_tx_response(t)
            for t in sorted(
                (t for t in cur_txs if t["transaction_type"] == "EXPENSE"),
                key=lambda x: to_decimal(x["amount"]),
                reverse=True,
            )[:5]
        ]
        top_inc = [
            self._to_tx_response(t)
            for t in sorted(
                (t for t in cur_txs if t["transaction_type"] == "INCOME"),
                key=lambda x: to_decimal(x["amount"]),
                reverse=True,
            )[:5]
        ]

        # Deterministic insights
        insights: List[FinancialInsight] = []
        if categories and cur_exp > ZERO:
            top_c = categories[0]
            insights.append(
                FinancialInsight(
                    id="ana_top_cat",
                    title=f"Top expense: {top_c.category}",
                    description=f"{top_c.category} accounts for {top_c.share_pct}% (₹{top_c.amount}) of spending.",
                    severity="INFO",
                    category="SPENDING",
                )
            )
        if rate_str is not None:
            insights.append(
                FinancialInsight(
                    id="ana_savings_rate",
                    title=f"Savings rate: {rate_str}%",
                    description=f"Net savings of ₹{format_decimal_str(net)} from ₹{format_decimal_str(cur_inc)} income.",
                    severity="POSITIVE" if to_decimal(rate_str) >= Decimal("20") else "INFO",
                    category="SAVINGS",
                )
            )

        budget_perf = self.list_budget_plans(user_id, reference_date=ref)

        return AnalyticsOverviewResponse(
            start_date=s_str,
            end_date=e_str,
            previous_start_date=ps_str,
            previous_end_date=pe_str,
            aggregation=aggregation,
            summary=AnalyticsSummaryMetrics(
                total_income=format_decimal_str(cur_inc),
                total_expenses=format_decimal_str(cur_exp),
                net_savings=format_decimal_str(net),
                savings_rate=rate_str,
                avg_daily_expenses=format_decimal_str(avg_daily),
                avg_transaction_amount=format_decimal_str(avg_tx),
                income_count=inc_count,
                expense_count=exp_count,
                previous_income=format_decimal_str(prev_inc),
                previous_expenses=format_decimal_str(prev_exp),
                income_change_pct=_pct_change(cur_inc, prev_inc),
                expense_change_pct=_pct_change(cur_exp, prev_exp),
                savings_rate_diff_pp=rate_diff_pp,
            ),
            trends=trends,
            categories=categories,
            subcategories=subcategories,
            savings=AnalyticsSavingsSummary(
                net_savings=format_decimal_str(net),
                savings_rate=rate_str,
                jar_contributions_total=format_decimal_str(jar_contribs),
                total_jar_balance=format_decimal_str(total_jar_bal),
                completed_jars_count=completed_jars,
            ),
            budget_performance=budget_perf,
            spending_patterns=AnalyticsSpendingPatterns(
                highest_spending_day=highest_day[0] if highest_day else None,
                highest_spending_day_amount=format_decimal_str(highest_day[1]) if highest_day else None,
                weekday_avg=weekday_avg,
                weekend_avg=weekend_avg,
            ),
            top_expenses=top_exp,
            top_incomes=top_inc,
            insights=insights,
        )

    def export_analytics_csv(
        self,
        user_id: str,
        period: AnalyticsPeriodPreset = AnalyticsPeriodPreset.THIS_MONTH,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        reference_date: Optional[date] = None,
    ) -> str:
        ov = self.get_analytics_overview(
            user_id=user_id,
            period=period,
            start_date=start_date,
            end_date=end_date,
            reference_date=reference_date,
        )
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(["Report", "Piggy Financial Analytics", "Period", f"{ov.start_date} to {ov.end_date}"])
        writer.writerow(["Total Income", ov.summary.total_income, "Total Expenses", ov.summary.total_expenses])
        writer.writerow(["Net Savings", ov.summary.net_savings, "Savings Rate (%)", ov.summary.savings_rate or "N/A"])
        writer.writerow([])
        writer.writerow(["Category", "Amount (INR)", "Share (%)", "Transactions", "Previous Period (INR)"])
        for c in ov.categories:
            writer.writerow([c.category, c.amount, c.share_pct, c.transaction_count, c.previous_amount])
        return buf.getvalue()

    # ── Feature 07: Recurring Transactions ───────────────────────────────────

    def list_recurring_schedules(self, user_id: str) -> List[RecurringScheduleResponse]:
        rows = self._repo.list_recurring_schedules(user_id)
        return [RecurringScheduleResponse(**r) for r in rows]

    def get_recurring_schedule(
        self, user_id: str, schedule_id: str
    ) -> Optional[RecurringScheduleResponse]:
        row = self._repo.get_recurring_schedule(user_id, schedule_id)
        return RecurringScheduleResponse(**row) if row else None

    def create_recurring_schedule(
        self, user_id: str, payload: RecurringScheduleCreate
    ) -> RecurringScheduleResponse:
        amt = parse_decimal_strict(payload.amount)
        if amt <= ZERO:
            raise ValueError("Recurring amount must be greater than zero.")
        if payload.transaction_type.value not in ("INCOME", "EXPENSE"):
            raise ValueError("Recurring schedules only support INCOME or EXPENSE.")
        if payload.end_date and payload.end_date < payload.start_date:
            raise ValueError("end_date cannot be before start_date.")
        row = self._repo.create_recurring_schedule(user_id, payload.model_dump())
        return RecurringScheduleResponse(**row)

    def update_recurring_schedule(
        self, user_id: str, schedule_id: str, payload: RecurringScheduleUpdate
    ) -> Optional[RecurringScheduleResponse]:
        updates = payload.model_dump(exclude_unset=True)
        if "amount" in updates and updates["amount"] is not None:
            if parse_decimal_strict(updates["amount"]) <= ZERO:
                raise ValueError("Recurring amount must be greater than zero.")
        row = self._repo.update_recurring_schedule(user_id, schedule_id, updates)
        return RecurringScheduleResponse(**row) if row else None

    def pause_recurring_schedule(
        self, user_id: str, schedule_id: str
    ) -> Optional[RecurringScheduleResponse]:
        existing = self._repo.get_recurring_schedule(user_id, schedule_id)
        if not existing:
            return None
        if existing["status"] != "ACTIVE":
            raise ValueError(f"Cannot pause a schedule in '{existing['status']}' state.")
        row = self._repo.set_recurring_schedule_status(user_id, schedule_id, "PAUSED", "paused_at")
        return RecurringScheduleResponse(**row) if row else None

    def resume_recurring_schedule(
        self, user_id: str, schedule_id: str
    ) -> Optional[RecurringScheduleResponse]:
        existing = self._repo.get_recurring_schedule(user_id, schedule_id)
        if not existing:
            return None
        if existing["status"] != "PAUSED":
            raise ValueError(f"Cannot resume a schedule in '{existing['status']}' state.")
        row = self._repo.set_recurring_schedule_status(user_id, schedule_id, "ACTIVE")
        return RecurringScheduleResponse(**row) if row else None

    def cancel_recurring_schedule(
        self, user_id: str, schedule_id: str
    ) -> Optional[RecurringScheduleResponse]:
        existing = self._repo.get_recurring_schedule(user_id, schedule_id)
        if not existing:
            return None
        row = self._repo.set_recurring_schedule_status(user_id, schedule_id, "CANCELLED", "cancelled_at")
        return RecurringScheduleResponse(**row) if row else None

    def preview_schedule_occurrences(
        self, user_id: str, schedule_id: str, count: int = 6
    ) -> Optional[List[str]]:
        from ..domain.calculations import compute_next_occurrence

        s = self._repo.get_recurring_schedule(user_id, schedule_id)
        if not s:
            return None
        if s["status"] != "ACTIVE":
            return []
        cur = date.fromisoformat(s["next_occurrence_date"])
        end_d = date.fromisoformat(s["end_date"]) if s.get("end_date") else None
        max_occ = s.get("max_occurrences")
        gen = int(s["generated_count"])
        out: List[str] = []
        for _ in range(count):
            if end_d and cur > end_d:
                break
            if max_occ is not None and gen >= int(max_occ):
                break
            out.append(cur.isoformat())
            gen += 1
            cur = compute_next_occurrence(cur, int(s["anchor_day"]), s["frequency"])
        return out

    def list_recurring_occurrences(
        self,
        user_id: str,
        schedule_id: Optional[str] = None,
        status: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> List[RecurringOccurrenceResponse]:
        rows = self._repo.list_recurring_occurrences(
            user_id, schedule_id=schedule_id, status=status, limit=limit, offset=offset
        )
        return [RecurringOccurrenceResponse(**r) for r in rows]

    def process_due_occurrences(
        self, user_id: str, reference_date: Optional[date] = None
    ) -> ProcessDueResponse:
        ref = reference_date or date.today()
        res = self._repo.process_due_occurrences(user_id, ref)
        return ProcessDueResponse(
            processed_count=res["processed_count"],
            posted_count=res["posted_count"],
            pending_count=res["pending_count"],
            occurrences=[RecurringOccurrenceResponse(**o) for o in res["occurrences"]],
        )

    def approve_occurrence(self, user_id: str, occ_id: str) -> RecurringOccurrenceResponse:
        row = self._repo.approve_occurrence(user_id, occ_id)
        return RecurringOccurrenceResponse(**row)

    def skip_occurrence(self, user_id: str, occ_id: str) -> RecurringOccurrenceResponse:
        row = self._repo.skip_occurrence(user_id, occ_id)
        return RecurringOccurrenceResponse(**row)
