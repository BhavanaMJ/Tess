from datetime import date
from typing import Any, List, Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, Response, UploadFile, status

from app.core.auth import get_current_user, get_user_id
from app.platform.events import InProcessEventBus
from app.platform.notifications import NotificationCategory, PlatformNotificationService

from ..repositories.sqlite_repo import PiggySQLiteRepository
from ..schemas.models import (
    AIExplanationResponse,
    AffordabilityAssessRequest,
    AffordabilityAssessmentResponse,
    AffordabilityCompareRequest,
    AffordabilityCompareResponse,
    EmergencyFundContributionRequest,
    EmergencyFundResponse,
    EmergencyFundSetupRequest,
    EmergencyFundWithdrawalRequest,
    JournalEntryCreate,
    JournalEntryResponse,
    JournalEntryUpdate,
    JournalSummaryResponse,
    ChallengeCatalogItem,
    ChallengeCreate,
    ChallengeResponse,
    ChallengeUpdate,
    HealthScoreResponse,
    HealthSnapshotSummary,
    SimulationCompareRequest,
    SimulationCompareResponse,
    SimulationCreate,
    SimulationResponse,
    SimulationUpdate,
    IntelligenceInsightResponse,
    IntelligenceOverviewResponse,
    ProcessDueResponse,
    PurchaseCompleteRequest,
    PurchasePlanCreate,
    PurchasePlanResponse,
    PurchasePlanUpdate,
    RecurringOccurrenceResponse,
    RecurringScheduleCreate,
    RecurringScheduleResponse,
    RecurringScheduleUpdate,
    StreakCreate,
    StreakResponse,
    StreakUpdate,
    WishlistItemCreate,
    WishlistItemResponse,
    WishlistItemUpdate,
    AccountCreate,
    AccountResponse,
    AnalyticsOverviewResponse,
    AnalyticsPeriodPreset,
    AttachmentResponse,
    BillCreate,
    BillResponse,
    BillUpdate,
    BudgetAlertResponse,
    BudgetHistoryResponse,
    BudgetPlanCreate,
    BudgetPlanResponse,
    BudgetPlanUpdate,
    BudgetRecordResponse,
    BudgetUpsert,
    CalendarDaySummaryResponse,
    CalendarEventResponse,
    CategoryCreate,
    CategoryResponse,
    CategoryUpdate,
    DashboardResponse,
    JarActivityResponse,
    JarAmountRequest,
    JarProgressResponse,
    JarPurchaseConfirmationRequest,
    JarPurchaseConfirmationResponse,
    ReminderCreate,
    ReminderResponse,
    ReminderUpdate,
    ReportingPeriod,
    SavingsJarCreate,
    SavingsJarResponse,
    SavingsJarUpdate,
    SubcategoryCreate,
    SubcategoryResponse,
    TransactionCreate,
    TransactionResponse,
    TransactionSortBy,
    TransactionUpdate,
)
from ..services.dashboard_service import PiggyDashboardService
from ..services.intelligence_service import PiggyIntelligenceService
from ..services.challenges_service import PiggyChallengesService
from ..services.health_score_service import PiggyHealthScoreService
from ..services.affordability_service import PiggyAffordabilityService
from ..services.emergency_fund_service import PiggyEmergencyFundService
from ..services.journal_service import PiggyJournalService
from ..services.simulator_service import PiggySimulatorService
from ..services.streaks_service import PiggyStreaksService
from ..services.wishlist_service import PiggyWishlistService

router = APIRouter(tags=["piggy"])

_default_repo: Optional[PiggySQLiteRepository] = None
_default_event_bus = InProcessEventBus()
_default_notifications = PlatformNotificationService()


def get_piggy_repository() -> PiggySQLiteRepository:
    global _default_repo
    if _default_repo is None:
        _default_repo = PiggySQLiteRepository()
    return _default_repo


def get_piggy_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
) -> PiggyDashboardService:
    return PiggyDashboardService(
        repository=repo,
        event_bus=_default_event_bus,
        notification_service=_default_notifications,
    )


@router.get("/health")
def module_health() -> dict:
    return {"module": "piggy", "status": "ok"}


@router.get("/dashboard", response_model=DashboardResponse)
def get_dashboard(
    period: ReportingPeriod = Query(default=ReportingPeriod.THIS_MONTH),
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> DashboardResponse:
    return service.get_dashboard(
        user_id=get_user_id(user),
        period=period,
        reference_date=reference_date,
    )


# ── Accounts ─────────────────────────────────────────────────────────────────


@router.get("/accounts", response_model=List[AccountResponse])
def list_accounts(
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> List[AccountResponse]:
    return service.list_accounts(get_user_id(user))


@router.post("/accounts", response_model=AccountResponse, status_code=status.HTTP_201_CREATED)
def create_account(
    payload: AccountCreate,
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> AccountResponse:
    try:
        return service.create_account(get_user_id(user), payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


# ── Transactions ─────────────────────────────────────────────────────────────


@router.get("/transactions", response_model=List[TransactionResponse])
def list_transactions(
    q: Optional[str] = Query(default=None),
    transaction_type: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    category_id: Optional[str] = Query(default=None),
    subcategory: Optional[str] = Query(default=None),
    payment_method: Optional[str] = Query(default=None),
    start_date: Optional[str] = Query(default=None),
    end_date: Optional[str] = Query(default=None),
    sort_by: TransactionSortBy = Query(default=TransactionSortBy.NEWEST),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> List[TransactionResponse]:
    return service.list_transactions(
        user_id=get_user_id(user),
        q=q,
        tx_type=transaction_type,
        category=category,
        category_id=category_id,
        subcategory=subcategory,
        payment_method=payment_method,
        start_date=start_date,
        end_date=end_date,
        sort_by=sort_by.value,
        limit=limit,
        offset=offset,
    )


@router.get("/transactions/export")
def export_transactions_csv(
    q: Optional[str] = Query(default=None),
    transaction_type: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    category_id: Optional[str] = Query(default=None),
    subcategory: Optional[str] = Query(default=None),
    payment_method: Optional[str] = Query(default=None),
    start_date: Optional[str] = Query(default=None),
    end_date: Optional[str] = Query(default=None),
    sort_by: TransactionSortBy = Query(default=TransactionSortBy.NEWEST),
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> Response:
    csv_text = service.export_transactions_csv(
        user_id=get_user_id(user),
        q=q,
        tx_type=transaction_type,
        category=category,
        category_id=category_id,
        subcategory=subcategory,
        payment_method=payment_method,
        start_date=start_date,
        end_date=end_date,
        sort_by=sort_by.value,
    )
    filename = f"piggy_transactions_{date.today().isoformat()}.csv"
    return Response(
        content=csv_text.encode("utf-8"),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/transactions", response_model=TransactionResponse, status_code=status.HTTP_201_CREATED)
def create_transaction(
    payload: TransactionCreate,
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> TransactionResponse:
    try:
        return service.create_transaction(get_user_id(user), payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.get("/transactions/{tx_id}", response_model=TransactionResponse)
def get_transaction(
    tx_id: str,
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> TransactionResponse:
    tx = service.get_transaction(get_user_id(user), tx_id)
    if not tx:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transaction not found")
    return tx


@router.patch("/transactions/{tx_id}", response_model=TransactionResponse)
def update_transaction(
    tx_id: str,
    payload: TransactionUpdate,
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> TransactionResponse:
    try:
        tx = service.update_transaction(get_user_id(user), tx_id, payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    if not tx:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transaction not found")
    return tx


@router.delete("/transactions/{tx_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_transaction(
    tx_id: str,
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> None:
    deleted = service.delete_transaction(get_user_id(user), tx_id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transaction not found")


# ── Savings Jars ─────────────────────────────────────────────────────────────


@router.get("/savings-jars", response_model=List[SavingsJarResponse])
def list_savings_jars(
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> List[SavingsJarResponse]:
    return service.list_savings_jars(get_user_id(user))


@router.post("/savings-jars", response_model=SavingsJarResponse, status_code=status.HTTP_201_CREATED)
def create_savings_jar(
    payload: SavingsJarCreate,
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> SavingsJarResponse:
    try:
        return service.create_savings_jar(get_user_id(user), payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.patch("/savings-jars/{jar_id}", response_model=SavingsJarResponse)
def update_savings_jar(
    jar_id: str,
    payload: SavingsJarUpdate,
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> SavingsJarResponse:
    try:
        jar = service.update_savings_jar(get_user_id(user), jar_id, payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    if not jar:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Savings jar not found")
    return jar


@router.delete("/savings-jars/{jar_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_savings_jar(
    jar_id: str,
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> None:
    deleted = service.delete_savings_jar(get_user_id(user), jar_id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Savings jar not found")


# ── Budgets ──────────────────────────────────────────────────────────────────


@router.get("/budgets", response_model=List[BudgetRecordResponse])
def list_budgets(
    period_month: Optional[str] = Query(default=None),
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> List[BudgetRecordResponse]:
    return service.list_budgets(get_user_id(user), period_month=period_month)


@router.post("/budgets", response_model=BudgetRecordResponse, status_code=status.HTTP_201_CREATED)
def upsert_budget(
    payload: BudgetUpsert,
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> BudgetRecordResponse:
    try:
        return service.upsert_budget(get_user_id(user), payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


# ── Bills ────────────────────────────────────────────────────────────────────


@router.get("/bills", response_model=List[BillResponse])
def list_bills(
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> List[BillResponse]:
    return service.list_bills(get_user_id(user))


@router.post("/bills", response_model=BillResponse, status_code=status.HTTP_201_CREATED)
def create_bill(
    payload: BillCreate,
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> BillResponse:
    try:
        return service.create_bill(get_user_id(user), payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.patch("/bills/{bill_id}", response_model=BillResponse)
def update_bill(
    bill_id: str,
    payload: BillUpdate,
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> BillResponse:
    try:
        bill = service.update_bill(get_user_id(user), bill_id, payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    if not bill:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Bill not found")
    return bill


# ── Notifications ────────────────────────────────────────────────────────────


@router.get("/notifications")
def list_notifications(user: Any = Depends(get_current_user)) -> dict:
    uid = get_user_id(user)
    items = [
        n.model_dump()
        for n in _default_notifications.list_for_user(uid)
        if n.category == NotificationCategory.FINANCE
    ]
    return {"notifications": items}


# ── Categories & Subcategories ───────────────────────────────────────────────


@router.get("/categories", response_model=List[CategoryResponse])
def list_categories(
    transaction_type: Optional[str] = Query(default=None),
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> List[CategoryResponse]:
    return service.list_categories(get_user_id(user), tx_type=transaction_type)


@router.post("/categories", response_model=CategoryResponse, status_code=status.HTTP_201_CREATED)
def create_category(
    payload: CategoryCreate,
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> CategoryResponse:
    return service.create_category(get_user_id(user), payload)


@router.patch("/categories/{category_id}", response_model=CategoryResponse)
def update_category(
    category_id: str,
    payload: CategoryUpdate,
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> CategoryResponse:
    cat = service.update_category(get_user_id(user), category_id, payload)
    if not cat:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Custom category not found")
    return cat


@router.delete("/categories/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_category(
    category_id: str,
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> None:
    result = service.delete_category(get_user_id(user), category_id)
    if result == "BUILTIN":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Built-in categories cannot be deleted",
        )
    if result == "NOT_FOUND":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found")


@router.post(
    "/categories/{category_id}/subcategories",
    response_model=SubcategoryResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_subcategory(
    category_id: str,
    payload: SubcategoryCreate,
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> SubcategoryResponse:
    sub = service.create_subcategory(get_user_id(user), category_id, payload)
    if not sub:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found")
    return sub


@router.patch("/subcategories/{sub_id}", response_model=SubcategoryResponse)
def update_subcategory(
    sub_id: str,
    payload: SubcategoryCreate,
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> SubcategoryResponse:
    sub = service.update_subcategory(get_user_id(user), sub_id, payload)
    if not sub:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subcategory not found")
    return sub


@router.delete("/subcategories/{sub_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_subcategory(
    sub_id: str,
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> None:
    if not service.delete_subcategory(get_user_id(user), sub_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subcategory not found")


# ── Attachments ──────────────────────────────────────────────────────────────


@router.post(
    "/transactions/{tx_id}/attachments",
    response_model=AttachmentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_attachment(
    tx_id: str,
    file: UploadFile = File(...),
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> AttachmentResponse:
    data = await file.read()
    try:
        att = service.upload_attachment(
            user_id=get_user_id(user),
            tx_id=tx_id,
            filename=file.filename or "receipt.jpg",
            content_type=file.content_type or "application/octet-stream",
            data=data,
        )
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    if not att:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transaction not found")
    return att


@router.get("/transactions/{tx_id}/attachments", response_model=List[AttachmentResponse])
def list_attachments(
    tx_id: str,
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> List[AttachmentResponse]:
    atts = service.list_attachments(get_user_id(user), tx_id)
    if atts is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transaction not found")
    return atts


@router.get("/attachments/{att_id}/content")
def get_attachment_content(
    att_id: str,
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> Response:
    res = service.get_attachment_content(get_user_id(user), att_id)
    if not res:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Attachment not found")
    meta, data = res
    return Response(
        content=data,
        media_type=meta["content_type"],
        headers={"Content-Disposition": f'inline; filename="{meta["filename"]}"'},
    )


@router.delete("/attachments/{att_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_attachment(
    att_id: str,
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> None:
    if not service.delete_attachment(get_user_id(user), att_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Attachment not found")


# ── Feature 03: Interactive Savings Jars ─────────────────────────────────────


@router.get("/savings-jars/completed", response_model=List[SavingsJarResponse])
def list_completed_jars(
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> List[SavingsJarResponse]:
    return service.list_completed_jars(get_user_id(user))


@router.get("/savings-jars/{jar_id}", response_model=SavingsJarResponse)
def get_savings_jar(
    jar_id: str,
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> SavingsJarResponse:
    jar = service.get_savings_jar(get_user_id(user), jar_id)
    if not jar:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Savings jar not found")
    return jar


@router.post("/savings-jars/{jar_id}/contributions", response_model=SavingsJarResponse)
def contribute_to_jar(
    jar_id: str,
    payload: JarAmountRequest,
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> SavingsJarResponse:
    try:
        return service.contribute_to_jar(get_user_id(user), jar_id, payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/savings-jars/{jar_id}/withdrawals", response_model=SavingsJarResponse)
def withdraw_from_jar(
    jar_id: str,
    payload: JarAmountRequest,
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> SavingsJarResponse:
    try:
        return service.withdraw_from_jar(get_user_id(user), jar_id, payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/savings-jars/{jar_id}/pause", response_model=SavingsJarResponse)
def pause_jar(
    jar_id: str,
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> SavingsJarResponse:
    try:
        jar = service.pause_jar(get_user_id(user), jar_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    if not jar:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Savings jar not found")
    return jar


@router.post("/savings-jars/{jar_id}/resume", response_model=SavingsJarResponse)
def resume_jar(
    jar_id: str,
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> SavingsJarResponse:
    try:
        jar = service.resume_jar(get_user_id(user), jar_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    if not jar:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Savings jar not found")
    return jar


@router.post("/savings-jars/{jar_id}/archive", response_model=SavingsJarResponse)
def archive_jar(
    jar_id: str,
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> SavingsJarResponse:
    try:
        jar = service.archive_jar(get_user_id(user), jar_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    if not jar:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Savings jar not found")
    return jar


@router.get("/savings-jars/{jar_id}/activities", response_model=List[JarActivityResponse])
def list_jar_activities(
    jar_id: str,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> List[JarActivityResponse]:
    acts = service.list_jar_activities(get_user_id(user), jar_id, limit=limit, offset=offset)
    if acts is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Savings jar not found")
    return acts


@router.get("/savings-jars/{jar_id}/progress", response_model=JarProgressResponse)
def get_jar_progress(
    jar_id: str,
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> JarProgressResponse:
    prog = service.get_jar_progress(get_user_id(user), jar_id)
    if not prog:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Savings jar not found")
    return prog


@router.post(
    "/savings-jars/{jar_id}/purchase-confirmation",
    response_model=JarPurchaseConfirmationResponse,
)
def confirm_jar_purchase(
    jar_id: str,
    payload: JarPurchaseConfirmationRequest,
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> JarPurchaseConfirmationResponse:
    try:
        return service.confirm_jar_purchase(get_user_id(user), jar_id, payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post(
    "/savings-jars/{jar_id}/activities/{activity_id}/reverse",
    response_model=SavingsJarResponse,
)
def reverse_jar_activity(
    jar_id: str,
    activity_id: str,
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> SavingsJarResponse:
    try:
        return service.reverse_jar_activity(get_user_id(user), jar_id, activity_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


# ── Feature 04: Budget Planner ───────────────────────────────────────────────


@router.get("/budget-plans", response_model=List[BudgetPlanResponse])
def list_budget_plans(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> List[BudgetPlanResponse]:
    return service.list_budget_plans(get_user_id(user), reference_date=reference_date)


@router.post("/budget-plans", response_model=BudgetPlanResponse, status_code=status.HTTP_201_CREATED)
def create_budget_plan(
    payload: BudgetPlanCreate,
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> BudgetPlanResponse:
    try:
        return service.create_budget_plan(get_user_id(user), payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.get("/budget-plans/{budget_id}", response_model=BudgetPlanResponse)
def get_budget_plan(
    budget_id: str,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> BudgetPlanResponse:
    plan = service.get_budget_plan(get_user_id(user), budget_id, reference_date=reference_date)
    if not plan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Budget plan not found")
    return plan


@router.patch("/budget-plans/{budget_id}", response_model=BudgetPlanResponse)
def update_budget_plan(
    budget_id: str,
    payload: BudgetPlanUpdate,
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> BudgetPlanResponse:
    try:
        plan = service.update_budget_plan(get_user_id(user), budget_id, payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    if not plan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Budget plan not found")
    return plan


@router.post("/budget-plans/{budget_id}/pause", response_model=BudgetPlanResponse)
def pause_budget_plan(
    budget_id: str,
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> BudgetPlanResponse:
    try:
        plan = service.pause_budget_plan(get_user_id(user), budget_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    if not plan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Budget plan not found")
    return plan


@router.post("/budget-plans/{budget_id}/resume", response_model=BudgetPlanResponse)
def resume_budget_plan(
    budget_id: str,
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> BudgetPlanResponse:
    try:
        plan = service.resume_budget_plan(get_user_id(user), budget_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    if not plan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Budget plan not found")
    return plan


@router.post("/budget-plans/{budget_id}/archive", response_model=BudgetPlanResponse)
def archive_budget_plan(
    budget_id: str,
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> BudgetPlanResponse:
    plan = service.archive_budget_plan(get_user_id(user), budget_id)
    if not plan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Budget plan not found")
    return plan


@router.post("/budget-plans/{budget_id}/finalize", response_model=BudgetHistoryResponse)
def finalize_budget_period(
    budget_id: str,
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> BudgetHistoryResponse:
    try:
        return service.finalize_budget_period(get_user_id(user), budget_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.get("/budget-plans/{budget_id}/history", response_model=List[BudgetHistoryResponse])
def list_budget_history(
    budget_id: str,
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> List[BudgetHistoryResponse]:
    return service.list_budget_history(get_user_id(user), budget_id)


@router.get("/budget-plans/{budget_id}/alerts", response_model=List[BudgetAlertResponse])
def list_budget_alerts(
    budget_id: str,
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> List[BudgetAlertResponse]:
    return service.list_budget_alerts(get_user_id(user), budget_id)


# ── Feature 05: Financial Calendar ───────────────────────────────────────────


@router.get("/calendar/events", response_model=List[CalendarEventResponse])
def list_calendar_events(
    start_date: str = Query(..., pattern=r"^\d{4}-\d{2}-\d{2}$"),
    end_date: str = Query(..., pattern=r"^\d{4}-\d{2}-\d{2}$"),
    event_types: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    limit: int = Query(default=200, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> List[CalendarEventResponse]:
    types_list = [t.strip() for t in event_types.split(",") if t.strip()] if event_types else None
    try:
        return service.list_calendar_events(
            user_id=get_user_id(user),
            start_date=start_date,
            end_date=end_date,
            event_types=types_list,
            status_filter=status_filter,
            limit=limit,
            offset=offset,
            reference_date=reference_date,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.get("/calendar/day-summary", response_model=CalendarDaySummaryResponse)
def get_calendar_day_summary(
    target_date: str = Query(..., pattern=r"^\d{4}-\d{2}-\d{2}$"),
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> CalendarDaySummaryResponse:
    return service.get_calendar_day_summary(get_user_id(user), target_date)


@router.get("/calendar/upcoming", response_model=List[CalendarEventResponse])
def list_upcoming_calendar_events(
    days: int = Query(default=30, ge=1, le=365),
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> List[CalendarEventResponse]:
    return service.list_upcoming_calendar_events(
        get_user_id(user), reference_date=reference_date, days=days
    )


@router.get("/calendar/reminders", response_model=List[ReminderResponse])
def list_reminders(
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> List[ReminderResponse]:
    return service.list_reminders(get_user_id(user))


@router.post("/calendar/reminders", response_model=ReminderResponse, status_code=status.HTTP_201_CREATED)
def create_reminder(
    payload: ReminderCreate,
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> ReminderResponse:
    return service.create_reminder(get_user_id(user), payload)


@router.get("/calendar/reminders/{reminder_id}", response_model=ReminderResponse)
def get_reminder(
    reminder_id: str,
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> ReminderResponse:
    rem = service.get_reminder(get_user_id(user), reminder_id)
    if not rem:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reminder not found")
    return rem


@router.patch("/calendar/reminders/{reminder_id}", response_model=ReminderResponse)
def update_reminder(
    reminder_id: str,
    payload: ReminderUpdate,
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> ReminderResponse:
    rem = service.update_reminder(get_user_id(user), reminder_id, payload)
    if not rem:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reminder not found")
    return rem


@router.post("/calendar/reminders/{reminder_id}/complete", response_model=ReminderResponse)
def complete_reminder(
    reminder_id: str,
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> ReminderResponse:
    rem = service.complete_reminder(get_user_id(user), reminder_id)
    if not rem:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reminder not found")
    return rem


@router.delete("/calendar/reminders/{reminder_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_reminder(
    reminder_id: str,
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> None:
    if not service.delete_reminder(get_user_id(user), reminder_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reminder not found")


# ── Feature 06: Financial Analytics (Read-Only) ──────────────────────────────


@router.get("/analytics/overview", response_model=AnalyticsOverviewResponse)
def get_analytics_overview(
    period: AnalyticsPeriodPreset = Query(default=AnalyticsPeriodPreset.THIS_MONTH),
    start_date: Optional[str] = Query(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$"),
    end_date: Optional[str] = Query(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$"),
    category: Optional[str] = Query(default=None),
    account_id: Optional[str] = Query(default=None),
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> AnalyticsOverviewResponse:
    try:
        return service.get_analytics_overview(
            user_id=get_user_id(user),
            period=period,
            start_date=start_date,
            end_date=end_date,
            category_filter=category,
            account_id_filter=account_id,
            reference_date=reference_date,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.get("/analytics/export")
def export_analytics_csv(
    period: AnalyticsPeriodPreset = Query(default=AnalyticsPeriodPreset.THIS_MONTH),
    start_date: Optional[str] = Query(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$"),
    end_date: Optional[str] = Query(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$"),
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> Response:
    try:
        csv_text = service.export_analytics_csv(
            user_id=get_user_id(user),
            period=period,
            start_date=start_date,
            end_date=end_date,
            reference_date=reference_date,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    filename = f"piggy_analytics_{date.today().isoformat()}.csv"
    return Response(
        content=csv_text.encode("utf-8"),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/recurring/schedules", response_model=List[RecurringScheduleResponse])
def list_recurring_schedules(
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> List[RecurringScheduleResponse]:
    return service.list_recurring_schedules(get_user_id(user))


@router.post("/recurring/schedules", response_model=RecurringScheduleResponse, status_code=status.HTTP_201_CREATED)
def create_recurring_schedule(
    payload: RecurringScheduleCreate,
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> RecurringScheduleResponse:
    try:
        return service.create_recurring_schedule(get_user_id(user), payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc



# ---------------------------------------------------------------------------
# Feature 08: Financial Intelligence
# ---------------------------------------------------------------------------


def get_intelligence_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyIntelligenceService:
    return PiggyIntelligenceService(repository=repo, dashboard_service=dash)


@router.get("/intelligence/overview", response_model=IntelligenceOverviewResponse)
def get_intelligence_overview(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    intel: PiggyIntelligenceService = Depends(get_intelligence_service),
) -> IntelligenceOverviewResponse:
    return intel.get_overview(get_user_id(user), reference_date=reference_date)


@router.post("/intelligence/insights/refresh", response_model=IntelligenceOverviewResponse)
def refresh_intelligence_insights(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    intel: PiggyIntelligenceService = Depends(get_intelligence_service),
) -> IntelligenceOverviewResponse:
    return intel.refresh_insights(get_user_id(user), reference_date=reference_date)


@router.get("/intelligence/insights", response_model=List[IntelligenceInsightResponse])
def list_intelligence_insights(
    include_dismissed: bool = Query(default=False),
    category: Optional[str] = Query(default=None),
    severity: Optional[str] = Query(default=None),
    user: Any = Depends(get_current_user),
    intel: PiggyIntelligenceService = Depends(get_intelligence_service),
) -> List[IntelligenceInsightResponse]:
    return intel.list_insights(
        get_user_id(user),
        include_dismissed=include_dismissed,
        category=category,
        severity=severity,
    )


@router.get("/intelligence/insights/{insight_id}", response_model=IntelligenceInsightResponse)
def get_intelligence_insight(
    insight_id: str,
    user: Any = Depends(get_current_user),
    intel: PiggyIntelligenceService = Depends(get_intelligence_service),
) -> IntelligenceInsightResponse:
    ins = intel.get_insight(get_user_id(user), insight_id)
    if not ins:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Insight not found")
    return ins


@router.post("/intelligence/insights/{insight_id}/dismiss", response_model=IntelligenceInsightResponse)
def dismiss_intelligence_insight(
    insight_id: str,
    user: Any = Depends(get_current_user),
    intel: PiggyIntelligenceService = Depends(get_intelligence_service),
) -> IntelligenceInsightResponse:
    ins = intel.dismiss_insight(get_user_id(user), insight_id)
    if not ins:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Insight not found")
    return ins


@router.post("/intelligence/insights/{insight_id}/read", response_model=IntelligenceInsightResponse)
def mark_intelligence_insight_read(
    insight_id: str,
    user: Any = Depends(get_current_user),
    intel: PiggyIntelligenceService = Depends(get_intelligence_service),
) -> IntelligenceInsightResponse:
    ins = intel.mark_read(get_user_id(user), insight_id)
    if not ins:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Insight not found")
    return ins


@router.post("/intelligence/insights/{insight_id}/explain", response_model=AIExplanationResponse)
async def explain_intelligence_insight(
    insight_id: str,
    user: Any = Depends(get_current_user),
    intel: PiggyIntelligenceService = Depends(get_intelligence_service),
) -> AIExplanationResponse:
    res = await intel.explain_insight(get_user_id(user), insight_id)
    if not res:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Insight not found")
    return res



@router.get("/recurring/schedules/{schedule_id}", response_model=RecurringScheduleResponse)
def get_recurring_schedule(
    schedule_id: str,
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> RecurringScheduleResponse:
    s = service.get_recurring_schedule(get_user_id(user), schedule_id)
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recurring schedule not found")
    return s


@router.patch("/recurring/schedules/{schedule_id}", response_model=RecurringScheduleResponse)
def update_recurring_schedule(
    schedule_id: str,
    payload: RecurringScheduleUpdate,
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> RecurringScheduleResponse:
    try:
        s = service.update_recurring_schedule(get_user_id(user), schedule_id, payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc



# ---------------------------------------------------------------------------
# Feature 08: Financial Intelligence
# ---------------------------------------------------------------------------


def get_intelligence_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyIntelligenceService:
    return PiggyIntelligenceService(repository=repo, dashboard_service=dash)


@router.get("/intelligence/overview", response_model=IntelligenceOverviewResponse)
def get_intelligence_overview(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    intel: PiggyIntelligenceService = Depends(get_intelligence_service),
) -> IntelligenceOverviewResponse:
    return intel.get_overview(get_user_id(user), reference_date=reference_date)


@router.post("/intelligence/insights/refresh", response_model=IntelligenceOverviewResponse)
def refresh_intelligence_insights(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    intel: PiggyIntelligenceService = Depends(get_intelligence_service),
) -> IntelligenceOverviewResponse:
    return intel.refresh_insights(get_user_id(user), reference_date=reference_date)


@router.get("/intelligence/insights", response_model=List[IntelligenceInsightResponse])
def list_intelligence_insights(
    include_dismissed: bool = Query(default=False),
    category: Optional[str] = Query(default=None),
    severity: Optional[str] = Query(default=None),
    user: Any = Depends(get_current_user),
    intel: PiggyIntelligenceService = Depends(get_intelligence_service),
) -> List[IntelligenceInsightResponse]:
    return intel.list_insights(
        get_user_id(user),
        include_dismissed=include_dismissed,
        category=category,
        severity=severity,
    )


@router.get("/intelligence/insights/{insight_id}", response_model=IntelligenceInsightResponse)
def get_intelligence_insight(
    insight_id: str,
    user: Any = Depends(get_current_user),
    intel: PiggyIntelligenceService = Depends(get_intelligence_service),
) -> IntelligenceInsightResponse:
    ins = intel.get_insight(get_user_id(user), insight_id)
    if not ins:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Insight not found")
    return ins


@router.post("/intelligence/insights/{insight_id}/dismiss", response_model=IntelligenceInsightResponse)
def dismiss_intelligence_insight(
    insight_id: str,
    user: Any = Depends(get_current_user),
    intel: PiggyIntelligenceService = Depends(get_intelligence_service),
) -> IntelligenceInsightResponse:
    ins = intel.dismiss_insight(get_user_id(user), insight_id)
    if not ins:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Insight not found")
    return ins


@router.post("/intelligence/insights/{insight_id}/read", response_model=IntelligenceInsightResponse)
def mark_intelligence_insight_read(
    insight_id: str,
    user: Any = Depends(get_current_user),
    intel: PiggyIntelligenceService = Depends(get_intelligence_service),
) -> IntelligenceInsightResponse:
    ins = intel.mark_read(get_user_id(user), insight_id)
    if not ins:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Insight not found")
    return ins


@router.post("/intelligence/insights/{insight_id}/explain", response_model=AIExplanationResponse)
async def explain_intelligence_insight(
    insight_id: str,
    user: Any = Depends(get_current_user),
    intel: PiggyIntelligenceService = Depends(get_intelligence_service),
) -> AIExplanationResponse:
    res = await intel.explain_insight(get_user_id(user), insight_id)
    if not res:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Insight not found")
    return res

    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recurring schedule not found")
    return s


@router.post("/recurring/schedules/{schedule_id}/pause", response_model=RecurringScheduleResponse)
def pause_recurring_schedule(
    schedule_id: str,
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> RecurringScheduleResponse:
    try:
        s = service.pause_recurring_schedule(get_user_id(user), schedule_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc



# ---------------------------------------------------------------------------
# Feature 08: Financial Intelligence
# ---------------------------------------------------------------------------


def get_intelligence_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyIntelligenceService:
    return PiggyIntelligenceService(repository=repo, dashboard_service=dash)


@router.get("/intelligence/overview", response_model=IntelligenceOverviewResponse)
def get_intelligence_overview(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    intel: PiggyIntelligenceService = Depends(get_intelligence_service),
) -> IntelligenceOverviewResponse:
    return intel.get_overview(get_user_id(user), reference_date=reference_date)


@router.post("/intelligence/insights/refresh", response_model=IntelligenceOverviewResponse)
def refresh_intelligence_insights(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    intel: PiggyIntelligenceService = Depends(get_intelligence_service),
) -> IntelligenceOverviewResponse:
    return intel.refresh_insights(get_user_id(user), reference_date=reference_date)


@router.get("/intelligence/insights", response_model=List[IntelligenceInsightResponse])
def list_intelligence_insights(
    include_dismissed: bool = Query(default=False),
    category: Optional[str] = Query(default=None),
    severity: Optional[str] = Query(default=None),
    user: Any = Depends(get_current_user),
    intel: PiggyIntelligenceService = Depends(get_intelligence_service),
) -> List[IntelligenceInsightResponse]:
    return intel.list_insights(
        get_user_id(user),
        include_dismissed=include_dismissed,
        category=category,
        severity=severity,
    )


@router.get("/intelligence/insights/{insight_id}", response_model=IntelligenceInsightResponse)
def get_intelligence_insight(
    insight_id: str,
    user: Any = Depends(get_current_user),
    intel: PiggyIntelligenceService = Depends(get_intelligence_service),
) -> IntelligenceInsightResponse:
    ins = intel.get_insight(get_user_id(user), insight_id)
    if not ins:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Insight not found")
    return ins


@router.post("/intelligence/insights/{insight_id}/dismiss", response_model=IntelligenceInsightResponse)
def dismiss_intelligence_insight(
    insight_id: str,
    user: Any = Depends(get_current_user),
    intel: PiggyIntelligenceService = Depends(get_intelligence_service),
) -> IntelligenceInsightResponse:
    ins = intel.dismiss_insight(get_user_id(user), insight_id)
    if not ins:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Insight not found")
    return ins


@router.post("/intelligence/insights/{insight_id}/read", response_model=IntelligenceInsightResponse)
def mark_intelligence_insight_read(
    insight_id: str,
    user: Any = Depends(get_current_user),
    intel: PiggyIntelligenceService = Depends(get_intelligence_service),
) -> IntelligenceInsightResponse:
    ins = intel.mark_read(get_user_id(user), insight_id)
    if not ins:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Insight not found")
    return ins


@router.post("/intelligence/insights/{insight_id}/explain", response_model=AIExplanationResponse)
async def explain_intelligence_insight(
    insight_id: str,
    user: Any = Depends(get_current_user),
    intel: PiggyIntelligenceService = Depends(get_intelligence_service),
) -> AIExplanationResponse:
    res = await intel.explain_insight(get_user_id(user), insight_id)
    if not res:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Insight not found")
    return res

    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recurring schedule not found")
    return s


@router.post("/recurring/schedules/{schedule_id}/resume", response_model=RecurringScheduleResponse)
def resume_recurring_schedule(
    schedule_id: str,
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> RecurringScheduleResponse:
    try:
        s = service.resume_recurring_schedule(get_user_id(user), schedule_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc



# ---------------------------------------------------------------------------
# Feature 08: Financial Intelligence
# ---------------------------------------------------------------------------


def get_intelligence_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyIntelligenceService:
    return PiggyIntelligenceService(repository=repo, dashboard_service=dash)


@router.get("/intelligence/overview", response_model=IntelligenceOverviewResponse)
def get_intelligence_overview(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    intel: PiggyIntelligenceService = Depends(get_intelligence_service),
) -> IntelligenceOverviewResponse:
    return intel.get_overview(get_user_id(user), reference_date=reference_date)


@router.post("/intelligence/insights/refresh", response_model=IntelligenceOverviewResponse)
def refresh_intelligence_insights(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    intel: PiggyIntelligenceService = Depends(get_intelligence_service),
) -> IntelligenceOverviewResponse:
    return intel.refresh_insights(get_user_id(user), reference_date=reference_date)


@router.get("/intelligence/insights", response_model=List[IntelligenceInsightResponse])
def list_intelligence_insights(
    include_dismissed: bool = Query(default=False),
    category: Optional[str] = Query(default=None),
    severity: Optional[str] = Query(default=None),
    user: Any = Depends(get_current_user),
    intel: PiggyIntelligenceService = Depends(get_intelligence_service),
) -> List[IntelligenceInsightResponse]:
    return intel.list_insights(
        get_user_id(user),
        include_dismissed=include_dismissed,
        category=category,
        severity=severity,
    )


@router.get("/intelligence/insights/{insight_id}", response_model=IntelligenceInsightResponse)
def get_intelligence_insight(
    insight_id: str,
    user: Any = Depends(get_current_user),
    intel: PiggyIntelligenceService = Depends(get_intelligence_service),
) -> IntelligenceInsightResponse:
    ins = intel.get_insight(get_user_id(user), insight_id)
    if not ins:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Insight not found")
    return ins


@router.post("/intelligence/insights/{insight_id}/dismiss", response_model=IntelligenceInsightResponse)
def dismiss_intelligence_insight(
    insight_id: str,
    user: Any = Depends(get_current_user),
    intel: PiggyIntelligenceService = Depends(get_intelligence_service),
) -> IntelligenceInsightResponse:
    ins = intel.dismiss_insight(get_user_id(user), insight_id)
    if not ins:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Insight not found")
    return ins


@router.post("/intelligence/insights/{insight_id}/read", response_model=IntelligenceInsightResponse)
def mark_intelligence_insight_read(
    insight_id: str,
    user: Any = Depends(get_current_user),
    intel: PiggyIntelligenceService = Depends(get_intelligence_service),
) -> IntelligenceInsightResponse:
    ins = intel.mark_read(get_user_id(user), insight_id)
    if not ins:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Insight not found")
    return ins


@router.post("/intelligence/insights/{insight_id}/explain", response_model=AIExplanationResponse)
async def explain_intelligence_insight(
    insight_id: str,
    user: Any = Depends(get_current_user),
    intel: PiggyIntelligenceService = Depends(get_intelligence_service),
) -> AIExplanationResponse:
    res = await intel.explain_insight(get_user_id(user), insight_id)
    if not res:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Insight not found")
    return res

    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recurring schedule not found")
    return s


@router.post("/recurring/schedules/{schedule_id}/cancel", response_model=RecurringScheduleResponse)
def cancel_recurring_schedule(
    schedule_id: str,
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> RecurringScheduleResponse:
    s = service.cancel_recurring_schedule(get_user_id(user), schedule_id)
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recurring schedule not found")
    return s


@router.get("/recurring/schedules/{schedule_id}/preview", response_model=List[str])
def preview_schedule_occurrences(
    schedule_id: str,
    count: int = Query(default=6, ge=1, le=24),
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> List[str]:
    dates = service.preview_schedule_occurrences(get_user_id(user), schedule_id, count=count)
    if dates is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recurring schedule not found")
    return dates


@router.get("/recurring/occurrences", response_model=List[RecurringOccurrenceResponse])
def list_recurring_occurrences(
    schedule_id: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> List[RecurringOccurrenceResponse]:
    return service.list_recurring_occurrences(
        get_user_id(user), schedule_id=schedule_id, status=status_filter, limit=limit, offset=offset
    )


@router.post("/recurring/process-due", response_model=ProcessDueResponse)
def process_due_occurrences(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> ProcessDueResponse:
    return service.process_due_occurrences(get_user_id(user), reference_date=reference_date)


@router.post("/recurring/occurrences/{occ_id}/approve", response_model=RecurringOccurrenceResponse)
def approve_occurrence(
    occ_id: str,
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> RecurringOccurrenceResponse:
    try:
        return service.approve_occurrence(get_user_id(user), occ_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc



# ---------------------------------------------------------------------------
# Feature 08: Financial Intelligence
# ---------------------------------------------------------------------------


def get_intelligence_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyIntelligenceService:
    return PiggyIntelligenceService(repository=repo, dashboard_service=dash)


@router.get("/intelligence/overview", response_model=IntelligenceOverviewResponse)
def get_intelligence_overview(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    intel: PiggyIntelligenceService = Depends(get_intelligence_service),
) -> IntelligenceOverviewResponse:
    return intel.get_overview(get_user_id(user), reference_date=reference_date)


@router.post("/intelligence/insights/refresh", response_model=IntelligenceOverviewResponse)
def refresh_intelligence_insights(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    intel: PiggyIntelligenceService = Depends(get_intelligence_service),
) -> IntelligenceOverviewResponse:
    return intel.refresh_insights(get_user_id(user), reference_date=reference_date)


@router.get("/intelligence/insights", response_model=List[IntelligenceInsightResponse])
def list_intelligence_insights(
    include_dismissed: bool = Query(default=False),
    category: Optional[str] = Query(default=None),
    severity: Optional[str] = Query(default=None),
    user: Any = Depends(get_current_user),
    intel: PiggyIntelligenceService = Depends(get_intelligence_service),
) -> List[IntelligenceInsightResponse]:
    return intel.list_insights(
        get_user_id(user),
        include_dismissed=include_dismissed,
        category=category,
        severity=severity,
    )


@router.get("/intelligence/insights/{insight_id}", response_model=IntelligenceInsightResponse)
def get_intelligence_insight(
    insight_id: str,
    user: Any = Depends(get_current_user),
    intel: PiggyIntelligenceService = Depends(get_intelligence_service),
) -> IntelligenceInsightResponse:
    ins = intel.get_insight(get_user_id(user), insight_id)
    if not ins:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Insight not found")
    return ins


@router.post("/intelligence/insights/{insight_id}/dismiss", response_model=IntelligenceInsightResponse)
def dismiss_intelligence_insight(
    insight_id: str,
    user: Any = Depends(get_current_user),
    intel: PiggyIntelligenceService = Depends(get_intelligence_service),
) -> IntelligenceInsightResponse:
    ins = intel.dismiss_insight(get_user_id(user), insight_id)
    if not ins:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Insight not found")
    return ins


@router.post("/intelligence/insights/{insight_id}/read", response_model=IntelligenceInsightResponse)
def mark_intelligence_insight_read(
    insight_id: str,
    user: Any = Depends(get_current_user),
    intel: PiggyIntelligenceService = Depends(get_intelligence_service),
) -> IntelligenceInsightResponse:
    ins = intel.mark_read(get_user_id(user), insight_id)
    if not ins:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Insight not found")
    return ins


@router.post("/intelligence/insights/{insight_id}/explain", response_model=AIExplanationResponse)
async def explain_intelligence_insight(
    insight_id: str,
    user: Any = Depends(get_current_user),
    intel: PiggyIntelligenceService = Depends(get_intelligence_service),
) -> AIExplanationResponse:
    res = await intel.explain_insight(get_user_id(user), insight_id)
    if not res:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Insight not found")
    return res



@router.post("/recurring/occurrences/{occ_id}/skip", response_model=RecurringOccurrenceResponse)
def skip_occurrence(
    occ_id: str,
    user: Any = Depends(get_current_user),
    service: PiggyDashboardService = Depends(get_piggy_service),
) -> RecurringOccurrenceResponse:
    try:
        return service.skip_occurrence(get_user_id(user), occ_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# Feature 08: Financial Intelligence
# ---------------------------------------------------------------------------


def get_intelligence_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyIntelligenceService:
    return PiggyIntelligenceService(repository=repo, dashboard_service=dash)


@router.get("/intelligence/overview", response_model=IntelligenceOverviewResponse)
def get_intelligence_overview(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    intel: PiggyIntelligenceService = Depends(get_intelligence_service),
) -> IntelligenceOverviewResponse:
    return intel.get_overview(get_user_id(user), reference_date=reference_date)


@router.post("/intelligence/insights/refresh", response_model=IntelligenceOverviewResponse)
def refresh_intelligence_insights(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    intel: PiggyIntelligenceService = Depends(get_intelligence_service),
) -> IntelligenceOverviewResponse:
    return intel.refresh_insights(get_user_id(user), reference_date=reference_date)


@router.get("/intelligence/insights", response_model=List[IntelligenceInsightResponse])
def list_intelligence_insights(
    include_dismissed: bool = Query(default=False),
    category: Optional[str] = Query(default=None),
    severity: Optional[str] = Query(default=None),
    user: Any = Depends(get_current_user),
    intel: PiggyIntelligenceService = Depends(get_intelligence_service),
) -> List[IntelligenceInsightResponse]:
    return intel.list_insights(
        get_user_id(user),
        include_dismissed=include_dismissed,
        category=category,
        severity=severity,
    )


@router.get("/intelligence/insights/{insight_id}", response_model=IntelligenceInsightResponse)
def get_intelligence_insight(
    insight_id: str,
    user: Any = Depends(get_current_user),
    intel: PiggyIntelligenceService = Depends(get_intelligence_service),
) -> IntelligenceInsightResponse:
    ins = intel.get_insight(get_user_id(user), insight_id)
    if not ins:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Insight not found")
    return ins


@router.post("/intelligence/insights/{insight_id}/dismiss", response_model=IntelligenceInsightResponse)
def dismiss_intelligence_insight(
    insight_id: str,
    user: Any = Depends(get_current_user),
    intel: PiggyIntelligenceService = Depends(get_intelligence_service),
) -> IntelligenceInsightResponse:
    ins = intel.dismiss_insight(get_user_id(user), insight_id)
    if not ins:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Insight not found")
    return ins


@router.post("/intelligence/insights/{insight_id}/read", response_model=IntelligenceInsightResponse)
def mark_intelligence_insight_read(
    insight_id: str,
    user: Any = Depends(get_current_user),
    intel: PiggyIntelligenceService = Depends(get_intelligence_service),
) -> IntelligenceInsightResponse:
    ins = intel.mark_read(get_user_id(user), insight_id)
    if not ins:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Insight not found")
    return ins


@router.post("/intelligence/insights/{insight_id}/explain", response_model=AIExplanationResponse)
async def explain_intelligence_insight(
    insight_id: str,
    user: Any = Depends(get_current_user),
    intel: PiggyIntelligenceService = Depends(get_intelligence_service),
) -> AIExplanationResponse:
    res = await intel.explain_insight(get_user_id(user), insight_id)
    if not res:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Insight not found")
    return res


# ---------------------------------------------------------------------------
# Feature 09: Wishlist & Purchase Planner
# ---------------------------------------------------------------------------


def get_wishlist_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyWishlistService:
    return PiggyWishlistService(repository=repo, dashboard_service=dash)


@router.get("/wishlist", response_model=List[WishlistItemResponse])
def list_wishlist_items(
    search: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    priority: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    user: Any = Depends(get_current_user),
    wl: PiggyWishlistService = Depends(get_wishlist_service),
) -> List[WishlistItemResponse]:
    return wl.list_items(
        get_user_id(user),
        search=search,
        category=category,
        priority=priority,
        status=status_filter,
    )


@router.post("/wishlist", response_model=WishlistItemResponse, status_code=status.HTTP_201_CREATED)
def create_wishlist_item(
    payload: WishlistItemCreate,
    user: Any = Depends(get_current_user),
    wl: PiggyWishlistService = Depends(get_wishlist_service),
) -> WishlistItemResponse:
    try:
        return wl.create_item(get_user_id(user), payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.get("/wishlist/{item_id}", response_model=WishlistItemResponse)
def get_wishlist_item(
    item_id: str,
    user: Any = Depends(get_current_user),
    wl: PiggyWishlistService = Depends(get_wishlist_service),
) -> WishlistItemResponse:
    item = wl.get_item(get_user_id(user), item_id)
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Wishlist item not found")
    return item


@router.patch("/wishlist/{item_id}", response_model=WishlistItemResponse)
def update_wishlist_item(
    item_id: str,
    payload: WishlistItemUpdate,
    user: Any = Depends(get_current_user),
    wl: PiggyWishlistService = Depends(get_wishlist_service),
) -> WishlistItemResponse:
    try:
        item = wl.update_item(get_user_id(user), item_id, payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Wishlist item not found")
    return item


@router.delete("/wishlist/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_wishlist_item(
    item_id: str,
    user: Any = Depends(get_current_user),
    wl: PiggyWishlistService = Depends(get_wishlist_service),
) -> None:
    try:
        ok = wl.delete_item(get_user_id(user), item_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    if not ok:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Wishlist item not found")


@router.get("/wishlist/{item_id}/affordability", response_model=AffordabilityAssessmentResponse)
def assess_wishlist_affordability(
    item_id: str,
    linked_jar_id: Optional[str] = Query(default=None),
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    wl: PiggyWishlistService = Depends(get_wishlist_service),
) -> AffordabilityAssessmentResponse:
    try:
        return wl.assess_affordability(
            get_user_id(user),
            item_id,
            linked_jar_id=linked_jar_id,
            reference_date=reference_date,
        )
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post("/wishlist/{item_id}/complete", response_model=WishlistItemResponse)
def complete_wishlist_purchase(
    item_id: str,
    payload: PurchaseCompleteRequest,
    user: Any = Depends(get_current_user),
    wl: PiggyWishlistService = Depends(get_wishlist_service),
) -> WishlistItemResponse:
    try:
        return wl.complete_purchase(get_user_id(user), item_id, payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.get("/purchases/plans", response_model=List[PurchasePlanResponse])
def list_purchase_plans(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    user: Any = Depends(get_current_user),
    wl: PiggyWishlistService = Depends(get_wishlist_service),
) -> List[PurchasePlanResponse]:
    return wl.list_plans(get_user_id(user), status=status_filter)


@router.post("/purchases/plans", response_model=PurchasePlanResponse, status_code=status.HTTP_201_CREATED)
def create_purchase_plan(
    payload: PurchasePlanCreate,
    user: Any = Depends(get_current_user),
    wl: PiggyWishlistService = Depends(get_wishlist_service),
) -> PurchasePlanResponse:
    try:
        return wl.create_plan(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.patch("/purchases/plans/{plan_id}", response_model=PurchasePlanResponse)
def update_purchase_plan(
    plan_id: str,
    payload: PurchasePlanUpdate,
    user: Any = Depends(get_current_user),
    wl: PiggyWishlistService = Depends(get_wishlist_service),
) -> PurchasePlanResponse:
    try:
        plan = wl.update_plan(get_user_id(user), plan_id, payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    if not plan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Purchase plan not found")
    return plan


@router.post("/purchases/plans/{plan_id}/pause", response_model=PurchasePlanResponse)
def pause_purchase_plan(
    plan_id: str,
    user: Any = Depends(get_current_user),
    wl: PiggyWishlistService = Depends(get_wishlist_service),
) -> PurchasePlanResponse:
    plan = wl.set_plan_status(get_user_id(user), plan_id, "PAUSED")
    if not plan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Purchase plan not found")
    return plan


@router.post("/purchases/plans/{plan_id}/resume", response_model=PurchasePlanResponse)
def resume_purchase_plan(
    plan_id: str,
    user: Any = Depends(get_current_user),
    wl: PiggyWishlistService = Depends(get_wishlist_service),
) -> PurchasePlanResponse:
    plan = wl.set_plan_status(get_user_id(user), plan_id, "ACTIVE")
    if not plan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Purchase plan not found")
    return plan


@router.post("/purchases/plans/{plan_id}/cancel", response_model=PurchasePlanResponse)
def cancel_purchase_plan(
    plan_id: str,
    user: Any = Depends(get_current_user),
    wl: PiggyWishlistService = Depends(get_wishlist_service),
) -> PurchasePlanResponse:
    plan = wl.set_plan_status(get_user_id(user), plan_id, "CANCELLED")
    if not plan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Purchase plan not found")
    return plan


# ---------------------------------------------------------------------------
# Feature 10: Challenges
# ---------------------------------------------------------------------------


def get_challenges_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyChallengesService:
    return PiggyChallengesService(repository=repo, dashboard_service=dash)


@router.get("/challenges/catalog", response_model=List[ChallengeCatalogItem])
def get_challenges_catalog(
    ch: PiggyChallengesService = Depends(get_challenges_service),
) -> List[ChallengeCatalogItem]:
    return ch.get_catalog()


@router.get("/challenges", response_model=List[ChallengeResponse])
def list_challenges(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    ch: PiggyChallengesService = Depends(get_challenges_service),
) -> List[ChallengeResponse]:
    return ch.list_challenges(
        get_user_id(user), status=status_filter, reference_date=reference_date
    )


@router.post("/challenges", response_model=ChallengeResponse, status_code=status.HTTP_201_CREATED)
def create_challenge(
    payload: ChallengeCreate,
    user: Any = Depends(get_current_user),
    ch: PiggyChallengesService = Depends(get_challenges_service),
) -> ChallengeResponse:
    try:
        return ch.create_challenge(get_user_id(user), payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.get("/challenges/{challenge_id}", response_model=ChallengeResponse)
def get_challenge(
    challenge_id: str,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    ch: PiggyChallengesService = Depends(get_challenges_service),
) -> ChallengeResponse:
    c = ch.get_challenge(get_user_id(user), challenge_id, reference_date=reference_date)
    if not c:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Challenge not found")
    return c


# ---------------------------------------------------------------------------
# Feature 11: Savings Streaks
# ---------------------------------------------------------------------------


def get_streaks_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
) -> PiggyStreaksService:
    return PiggyStreaksService(repository=repo)


@router.get("/streaks", response_model=List[StreakResponse])
def list_streaks(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    st: PiggyStreaksService = Depends(get_streaks_service),
) -> List[StreakResponse]:
    return st.list_streaks(
        get_user_id(user), status=status_filter, reference_date=reference_date
    )


@router.post("/streaks", response_model=StreakResponse, status_code=status.HTTP_201_CREATED)
def create_streak(
    payload: StreakCreate,
    user: Any = Depends(get_current_user),
    st: PiggyStreaksService = Depends(get_streaks_service),
) -> StreakResponse:
    try:
        return st.create_streak(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.get("/streaks/{streak_id}", response_model=StreakResponse)
def get_streak(
    streak_id: str,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    st: PiggyStreaksService = Depends(get_streaks_service),
) -> StreakResponse:
    s = st.get_streak(get_user_id(user), streak_id, reference_date=reference_date)
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Streak not found")
    return s


# ---------------------------------------------------------------------------
# Feature 12: Financial Health Score
# ---------------------------------------------------------------------------


def get_health_score_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyHealthScoreService:
    return PiggyHealthScoreService(repository=repo, dashboard_service=dash)


@router.get("/health-score", response_model=HealthScoreResponse)
def get_health_score(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> HealthScoreResponse:
    return hs.evaluate_score(get_user_id(user), reference_date=reference_date)


@router.post("/health-score/refresh", response_model=HealthScoreResponse)
def refresh_health_score(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> HealthScoreResponse:
    return hs.evaluate_score(
        get_user_id(user), reference_date=reference_date, persist_snapshot=True
    )


@router.get("/health-score/history", response_model=List[HealthSnapshotSummary])
def get_health_score_history(
    limit: int = Query(default=12, ge=1, le=50),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> List[HealthSnapshotSummary]:
    return hs.get_history(get_user_id(user), limit=limit)


# ---------------------------------------------------------------------------
# Feature 13: What-if Simulator
# ---------------------------------------------------------------------------


def get_simulator_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggySimulatorService:
    return PiggySimulatorService(repository=repo, dashboard_service=dash)


@router.get("/simulations", response_model=List[SimulationResponse])
def list_simulations(
    include_archived: bool = Query(default=False),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> List[SimulationResponse]:
    return sim.list_simulations(get_user_id(user), include_archived=include_archived)


@router.post("/simulations/preview", response_model=SimulationResponse)
def preview_simulation(
    payload: SimulationCreate,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    return sim.preview(get_user_id(user), payload, reference_date=reference_date)


@router.post("/simulations", response_model=SimulationResponse, status_code=status.HTTP_201_CREATED)
def create_simulation(
    payload: SimulationCreate,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    return sim.create_simulation(get_user_id(user), payload, reference_date=reference_date)


@router.post("/simulations/compare", response_model=SimulationCompareResponse)
def compare_simulations(
    payload: SimulationCompareRequest,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationCompareResponse:
    try:
        return sim.compare(get_user_id(user), payload.scenario_a_id, payload.scenario_b_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/simulations/{sim_id}", response_model=SimulationResponse)
def get_simulation(
    sim_id: str,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    s = sim.get_simulation(get_user_id(user), sim_id)
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")
    return s


@router.patch("/simulations/{sim_id}", response_model=SimulationResponse)
def update_simulation(
    sim_id: str,
    payload: SimulationUpdate,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    s = sim.update_simulation(get_user_id(user), sim_id, payload)
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")
    return s


@router.delete("/simulations/{sim_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_simulation(
    sim_id: str,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> None:
    if not sim.delete_simulation(get_user_id(user), sim_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")


# ---------------------------------------------------------------------------
# Feature 14: Purchase Affordability Checker
# ---------------------------------------------------------------------------


def get_affordability_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyAffordabilityService:
    return PiggyAffordabilityService(repository=repo, dashboard_service=dash)


@router.post("/affordability/assess", response_model=AffordabilityAssessmentResponse)
def assess_purchase_affordability(
    payload: AffordabilityAssessRequest,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    aff: PiggyAffordabilityService = Depends(get_affordability_service),
) -> AffordabilityAssessmentResponse:
    try:
        return aff.assess(get_user_id(user), payload, reference_date=reference_date)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/affordability/compare", response_model=AffordabilityCompareResponse)
def compare_purchase_affordability(
    payload: AffordabilityCompareRequest,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    aff: PiggyAffordabilityService = Depends(get_affordability_service),
) -> AffordabilityCompareResponse:
    try:
        return aff.compare(
            get_user_id(user),
            payload.scenario_a,
            payload.scenario_b,
            reference_date=reference_date,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# Feature 15: Emergency Fund Tracker
# ---------------------------------------------------------------------------


def get_emergency_fund_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyEmergencyFundService:
    return PiggyEmergencyFundService(repository=repo, dashboard_service=dash)


@router.get("/emergency-fund", response_model=EmergencyFundResponse)
def get_emergency_fund(
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    return ef.get_fund(get_user_id(user))


@router.post("/emergency-fund", response_model=EmergencyFundResponse)
def setup_emergency_fund(
    payload: EmergencyFundSetupRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.setup_fund(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/contributions", response_model=EmergencyFundResponse)
def contribute_emergency_fund(
    payload: EmergencyFundContributionRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.contribute(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/withdrawals", response_model=EmergencyFundResponse)
def withdraw_emergency_fund(
    payload: EmergencyFundWithdrawalRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.withdraw(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/activities/{activity_id}/reverse", response_model=EmergencyFundResponse)
def reverse_emergency_fund_activity(
    activity_id: str,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.reverse_activity(get_user_id(user), activity_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# Feature 16: Financial Journal
# ---------------------------------------------------------------------------


def get_journal_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
) -> PiggyJournalService:
    return PiggyJournalService(repository=repo)


@router.get("/journal/summary", response_model=JournalSummaryResponse)
def get_journal_summary(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalSummaryResponse:
    return jrn.get_summary(get_user_id(user), reference_date=reference_date)


@router.get("/journal", response_model=List[JournalEntryResponse])
def list_journal_entries(
    search: Optional[str] = Query(default=None),
    entry_type: Optional[str] = Query(default=None),
    tag: Optional[str] = Query(default=None),
    include_archived: bool = Query(default=False),
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> List[JournalEntryResponse]:
    return jrn.list_entries(
        get_user_id(user),
        search=search,
        entry_type=entry_type,
        tag=tag,
        include_archived=include_archived,
    )


@router.post("/journal", response_model=JournalEntryResponse, status_code=status.HTTP_201_CREATED)
def create_journal_entry(
    payload: JournalEntryCreate,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    return jrn.create_entry(get_user_id(user), payload)


@router.get("/journal/{entry_id}", response_model=JournalEntryResponse)
def get_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.get_entry(get_user_id(user), entry_id)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.patch("/journal/{entry_id}", response_model=JournalEntryResponse)
def update_journal_entry(
    entry_id: str,
    payload: JournalEntryUpdate,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.update_entry(get_user_id(user), entry_id, payload)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.post("/journal/{entry_id}/archive", response_model=JournalEntryResponse)
def archive_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.set_archived(get_user_id(user), entry_id, True)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.post("/journal/{entry_id}/restore", response_model=JournalEntryResponse)
def restore_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.set_archived(get_user_id(user), entry_id, False)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.delete("/journal/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> None:
    if not jrn.delete_entry(get_user_id(user), entry_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")


@router.patch("/streaks/{streak_id}", response_model=StreakResponse)
def update_streak(
    streak_id: str,
    payload: StreakUpdate,
    user: Any = Depends(get_current_user),
    st: PiggyStreaksService = Depends(get_streaks_service),
) -> StreakResponse:
    try:
        s = st.update_streak(get_user_id(user), streak_id, payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Streak not found")
    return s


# ---------------------------------------------------------------------------
# Feature 12: Financial Health Score
# ---------------------------------------------------------------------------


def get_health_score_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyHealthScoreService:
    return PiggyHealthScoreService(repository=repo, dashboard_service=dash)


@router.get("/health-score", response_model=HealthScoreResponse)
def get_health_score(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> HealthScoreResponse:
    return hs.evaluate_score(get_user_id(user), reference_date=reference_date)


@router.post("/health-score/refresh", response_model=HealthScoreResponse)
def refresh_health_score(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> HealthScoreResponse:
    return hs.evaluate_score(
        get_user_id(user), reference_date=reference_date, persist_snapshot=True
    )


@router.get("/health-score/history", response_model=List[HealthSnapshotSummary])
def get_health_score_history(
    limit: int = Query(default=12, ge=1, le=50),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> List[HealthSnapshotSummary]:
    return hs.get_history(get_user_id(user), limit=limit)


# ---------------------------------------------------------------------------
# Feature 13: What-if Simulator
# ---------------------------------------------------------------------------


def get_simulator_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggySimulatorService:
    return PiggySimulatorService(repository=repo, dashboard_service=dash)


@router.get("/simulations", response_model=List[SimulationResponse])
def list_simulations(
    include_archived: bool = Query(default=False),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> List[SimulationResponse]:
    return sim.list_simulations(get_user_id(user), include_archived=include_archived)


@router.post("/simulations/preview", response_model=SimulationResponse)
def preview_simulation(
    payload: SimulationCreate,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    return sim.preview(get_user_id(user), payload, reference_date=reference_date)


@router.post("/simulations", response_model=SimulationResponse, status_code=status.HTTP_201_CREATED)
def create_simulation(
    payload: SimulationCreate,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    return sim.create_simulation(get_user_id(user), payload, reference_date=reference_date)


@router.post("/simulations/compare", response_model=SimulationCompareResponse)
def compare_simulations(
    payload: SimulationCompareRequest,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationCompareResponse:
    try:
        return sim.compare(get_user_id(user), payload.scenario_a_id, payload.scenario_b_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/simulations/{sim_id}", response_model=SimulationResponse)
def get_simulation(
    sim_id: str,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    s = sim.get_simulation(get_user_id(user), sim_id)
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")
    return s


@router.patch("/simulations/{sim_id}", response_model=SimulationResponse)
def update_simulation(
    sim_id: str,
    payload: SimulationUpdate,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    s = sim.update_simulation(get_user_id(user), sim_id, payload)
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")
    return s


@router.delete("/simulations/{sim_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_simulation(
    sim_id: str,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> None:
    if not sim.delete_simulation(get_user_id(user), sim_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")


# ---------------------------------------------------------------------------
# Feature 14: Purchase Affordability Checker
# ---------------------------------------------------------------------------


def get_affordability_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyAffordabilityService:
    return PiggyAffordabilityService(repository=repo, dashboard_service=dash)


@router.post("/affordability/assess", response_model=AffordabilityAssessmentResponse)
def assess_purchase_affordability(
    payload: AffordabilityAssessRequest,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    aff: PiggyAffordabilityService = Depends(get_affordability_service),
) -> AffordabilityAssessmentResponse:
    try:
        return aff.assess(get_user_id(user), payload, reference_date=reference_date)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/affordability/compare", response_model=AffordabilityCompareResponse)
def compare_purchase_affordability(
    payload: AffordabilityCompareRequest,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    aff: PiggyAffordabilityService = Depends(get_affordability_service),
) -> AffordabilityCompareResponse:
    try:
        return aff.compare(
            get_user_id(user),
            payload.scenario_a,
            payload.scenario_b,
            reference_date=reference_date,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# Feature 15: Emergency Fund Tracker
# ---------------------------------------------------------------------------


def get_emergency_fund_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyEmergencyFundService:
    return PiggyEmergencyFundService(repository=repo, dashboard_service=dash)


@router.get("/emergency-fund", response_model=EmergencyFundResponse)
def get_emergency_fund(
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    return ef.get_fund(get_user_id(user))


@router.post("/emergency-fund", response_model=EmergencyFundResponse)
def setup_emergency_fund(
    payload: EmergencyFundSetupRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.setup_fund(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/contributions", response_model=EmergencyFundResponse)
def contribute_emergency_fund(
    payload: EmergencyFundContributionRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.contribute(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/withdrawals", response_model=EmergencyFundResponse)
def withdraw_emergency_fund(
    payload: EmergencyFundWithdrawalRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.withdraw(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/activities/{activity_id}/reverse", response_model=EmergencyFundResponse)
def reverse_emergency_fund_activity(
    activity_id: str,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.reverse_activity(get_user_id(user), activity_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# Feature 16: Financial Journal
# ---------------------------------------------------------------------------


def get_journal_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
) -> PiggyJournalService:
    return PiggyJournalService(repository=repo)


@router.get("/journal/summary", response_model=JournalSummaryResponse)
def get_journal_summary(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalSummaryResponse:
    return jrn.get_summary(get_user_id(user), reference_date=reference_date)


@router.get("/journal", response_model=List[JournalEntryResponse])
def list_journal_entries(
    search: Optional[str] = Query(default=None),
    entry_type: Optional[str] = Query(default=None),
    tag: Optional[str] = Query(default=None),
    include_archived: bool = Query(default=False),
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> List[JournalEntryResponse]:
    return jrn.list_entries(
        get_user_id(user),
        search=search,
        entry_type=entry_type,
        tag=tag,
        include_archived=include_archived,
    )


@router.post("/journal", response_model=JournalEntryResponse, status_code=status.HTTP_201_CREATED)
def create_journal_entry(
    payload: JournalEntryCreate,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    return jrn.create_entry(get_user_id(user), payload)


@router.get("/journal/{entry_id}", response_model=JournalEntryResponse)
def get_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.get_entry(get_user_id(user), entry_id)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.patch("/journal/{entry_id}", response_model=JournalEntryResponse)
def update_journal_entry(
    entry_id: str,
    payload: JournalEntryUpdate,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.update_entry(get_user_id(user), entry_id, payload)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.post("/journal/{entry_id}/archive", response_model=JournalEntryResponse)
def archive_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.set_archived(get_user_id(user), entry_id, True)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.post("/journal/{entry_id}/restore", response_model=JournalEntryResponse)
def restore_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.set_archived(get_user_id(user), entry_id, False)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.delete("/journal/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> None:
    if not jrn.delete_entry(get_user_id(user), entry_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")


@router.post("/streaks/{streak_id}/pause", response_model=StreakResponse)
def pause_streak(
    streak_id: str,
    user: Any = Depends(get_current_user),
    st: PiggyStreaksService = Depends(get_streaks_service),
) -> StreakResponse:
    try:
        s = st.transition_status(get_user_id(user), streak_id, "PAUSED")
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Streak not found")
    return s


# ---------------------------------------------------------------------------
# Feature 12: Financial Health Score
# ---------------------------------------------------------------------------


def get_health_score_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyHealthScoreService:
    return PiggyHealthScoreService(repository=repo, dashboard_service=dash)


@router.get("/health-score", response_model=HealthScoreResponse)
def get_health_score(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> HealthScoreResponse:
    return hs.evaluate_score(get_user_id(user), reference_date=reference_date)


@router.post("/health-score/refresh", response_model=HealthScoreResponse)
def refresh_health_score(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> HealthScoreResponse:
    return hs.evaluate_score(
        get_user_id(user), reference_date=reference_date, persist_snapshot=True
    )


@router.get("/health-score/history", response_model=List[HealthSnapshotSummary])
def get_health_score_history(
    limit: int = Query(default=12, ge=1, le=50),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> List[HealthSnapshotSummary]:
    return hs.get_history(get_user_id(user), limit=limit)


# ---------------------------------------------------------------------------
# Feature 13: What-if Simulator
# ---------------------------------------------------------------------------


def get_simulator_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggySimulatorService:
    return PiggySimulatorService(repository=repo, dashboard_service=dash)


@router.get("/simulations", response_model=List[SimulationResponse])
def list_simulations(
    include_archived: bool = Query(default=False),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> List[SimulationResponse]:
    return sim.list_simulations(get_user_id(user), include_archived=include_archived)


@router.post("/simulations/preview", response_model=SimulationResponse)
def preview_simulation(
    payload: SimulationCreate,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    return sim.preview(get_user_id(user), payload, reference_date=reference_date)


@router.post("/simulations", response_model=SimulationResponse, status_code=status.HTTP_201_CREATED)
def create_simulation(
    payload: SimulationCreate,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    return sim.create_simulation(get_user_id(user), payload, reference_date=reference_date)


@router.post("/simulations/compare", response_model=SimulationCompareResponse)
def compare_simulations(
    payload: SimulationCompareRequest,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationCompareResponse:
    try:
        return sim.compare(get_user_id(user), payload.scenario_a_id, payload.scenario_b_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/simulations/{sim_id}", response_model=SimulationResponse)
def get_simulation(
    sim_id: str,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    s = sim.get_simulation(get_user_id(user), sim_id)
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")
    return s


@router.patch("/simulations/{sim_id}", response_model=SimulationResponse)
def update_simulation(
    sim_id: str,
    payload: SimulationUpdate,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    s = sim.update_simulation(get_user_id(user), sim_id, payload)
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")
    return s


@router.delete("/simulations/{sim_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_simulation(
    sim_id: str,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> None:
    if not sim.delete_simulation(get_user_id(user), sim_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")


# ---------------------------------------------------------------------------
# Feature 14: Purchase Affordability Checker
# ---------------------------------------------------------------------------


def get_affordability_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyAffordabilityService:
    return PiggyAffordabilityService(repository=repo, dashboard_service=dash)


@router.post("/affordability/assess", response_model=AffordabilityAssessmentResponse)
def assess_purchase_affordability(
    payload: AffordabilityAssessRequest,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    aff: PiggyAffordabilityService = Depends(get_affordability_service),
) -> AffordabilityAssessmentResponse:
    try:
        return aff.assess(get_user_id(user), payload, reference_date=reference_date)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/affordability/compare", response_model=AffordabilityCompareResponse)
def compare_purchase_affordability(
    payload: AffordabilityCompareRequest,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    aff: PiggyAffordabilityService = Depends(get_affordability_service),
) -> AffordabilityCompareResponse:
    try:
        return aff.compare(
            get_user_id(user),
            payload.scenario_a,
            payload.scenario_b,
            reference_date=reference_date,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# Feature 15: Emergency Fund Tracker
# ---------------------------------------------------------------------------


def get_emergency_fund_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyEmergencyFundService:
    return PiggyEmergencyFundService(repository=repo, dashboard_service=dash)


@router.get("/emergency-fund", response_model=EmergencyFundResponse)
def get_emergency_fund(
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    return ef.get_fund(get_user_id(user))


@router.post("/emergency-fund", response_model=EmergencyFundResponse)
def setup_emergency_fund(
    payload: EmergencyFundSetupRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.setup_fund(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/contributions", response_model=EmergencyFundResponse)
def contribute_emergency_fund(
    payload: EmergencyFundContributionRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.contribute(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/withdrawals", response_model=EmergencyFundResponse)
def withdraw_emergency_fund(
    payload: EmergencyFundWithdrawalRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.withdraw(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/activities/{activity_id}/reverse", response_model=EmergencyFundResponse)
def reverse_emergency_fund_activity(
    activity_id: str,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.reverse_activity(get_user_id(user), activity_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# Feature 16: Financial Journal
# ---------------------------------------------------------------------------


def get_journal_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
) -> PiggyJournalService:
    return PiggyJournalService(repository=repo)


@router.get("/journal/summary", response_model=JournalSummaryResponse)
def get_journal_summary(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalSummaryResponse:
    return jrn.get_summary(get_user_id(user), reference_date=reference_date)


@router.get("/journal", response_model=List[JournalEntryResponse])
def list_journal_entries(
    search: Optional[str] = Query(default=None),
    entry_type: Optional[str] = Query(default=None),
    tag: Optional[str] = Query(default=None),
    include_archived: bool = Query(default=False),
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> List[JournalEntryResponse]:
    return jrn.list_entries(
        get_user_id(user),
        search=search,
        entry_type=entry_type,
        tag=tag,
        include_archived=include_archived,
    )


@router.post("/journal", response_model=JournalEntryResponse, status_code=status.HTTP_201_CREATED)
def create_journal_entry(
    payload: JournalEntryCreate,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    return jrn.create_entry(get_user_id(user), payload)


@router.get("/journal/{entry_id}", response_model=JournalEntryResponse)
def get_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.get_entry(get_user_id(user), entry_id)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.patch("/journal/{entry_id}", response_model=JournalEntryResponse)
def update_journal_entry(
    entry_id: str,
    payload: JournalEntryUpdate,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.update_entry(get_user_id(user), entry_id, payload)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.post("/journal/{entry_id}/archive", response_model=JournalEntryResponse)
def archive_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.set_archived(get_user_id(user), entry_id, True)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.post("/journal/{entry_id}/restore", response_model=JournalEntryResponse)
def restore_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.set_archived(get_user_id(user), entry_id, False)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.delete("/journal/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> None:
    if not jrn.delete_entry(get_user_id(user), entry_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")


@router.post("/streaks/{streak_id}/resume", response_model=StreakResponse)
def resume_streak(
    streak_id: str,
    user: Any = Depends(get_current_user),
    st: PiggyStreaksService = Depends(get_streaks_service),
) -> StreakResponse:
    try:
        s = st.transition_status(get_user_id(user), streak_id, "ACTIVE")
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Streak not found")
    return s


# ---------------------------------------------------------------------------
# Feature 12: Financial Health Score
# ---------------------------------------------------------------------------


def get_health_score_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyHealthScoreService:
    return PiggyHealthScoreService(repository=repo, dashboard_service=dash)


@router.get("/health-score", response_model=HealthScoreResponse)
def get_health_score(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> HealthScoreResponse:
    return hs.evaluate_score(get_user_id(user), reference_date=reference_date)


@router.post("/health-score/refresh", response_model=HealthScoreResponse)
def refresh_health_score(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> HealthScoreResponse:
    return hs.evaluate_score(
        get_user_id(user), reference_date=reference_date, persist_snapshot=True
    )


@router.get("/health-score/history", response_model=List[HealthSnapshotSummary])
def get_health_score_history(
    limit: int = Query(default=12, ge=1, le=50),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> List[HealthSnapshotSummary]:
    return hs.get_history(get_user_id(user), limit=limit)


# ---------------------------------------------------------------------------
# Feature 13: What-if Simulator
# ---------------------------------------------------------------------------


def get_simulator_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggySimulatorService:
    return PiggySimulatorService(repository=repo, dashboard_service=dash)


@router.get("/simulations", response_model=List[SimulationResponse])
def list_simulations(
    include_archived: bool = Query(default=False),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> List[SimulationResponse]:
    return sim.list_simulations(get_user_id(user), include_archived=include_archived)


@router.post("/simulations/preview", response_model=SimulationResponse)
def preview_simulation(
    payload: SimulationCreate,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    return sim.preview(get_user_id(user), payload, reference_date=reference_date)


@router.post("/simulations", response_model=SimulationResponse, status_code=status.HTTP_201_CREATED)
def create_simulation(
    payload: SimulationCreate,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    return sim.create_simulation(get_user_id(user), payload, reference_date=reference_date)


@router.post("/simulations/compare", response_model=SimulationCompareResponse)
def compare_simulations(
    payload: SimulationCompareRequest,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationCompareResponse:
    try:
        return sim.compare(get_user_id(user), payload.scenario_a_id, payload.scenario_b_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/simulations/{sim_id}", response_model=SimulationResponse)
def get_simulation(
    sim_id: str,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    s = sim.get_simulation(get_user_id(user), sim_id)
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")
    return s


@router.patch("/simulations/{sim_id}", response_model=SimulationResponse)
def update_simulation(
    sim_id: str,
    payload: SimulationUpdate,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    s = sim.update_simulation(get_user_id(user), sim_id, payload)
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")
    return s


@router.delete("/simulations/{sim_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_simulation(
    sim_id: str,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> None:
    if not sim.delete_simulation(get_user_id(user), sim_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")


# ---------------------------------------------------------------------------
# Feature 14: Purchase Affordability Checker
# ---------------------------------------------------------------------------


def get_affordability_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyAffordabilityService:
    return PiggyAffordabilityService(repository=repo, dashboard_service=dash)


@router.post("/affordability/assess", response_model=AffordabilityAssessmentResponse)
def assess_purchase_affordability(
    payload: AffordabilityAssessRequest,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    aff: PiggyAffordabilityService = Depends(get_affordability_service),
) -> AffordabilityAssessmentResponse:
    try:
        return aff.assess(get_user_id(user), payload, reference_date=reference_date)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/affordability/compare", response_model=AffordabilityCompareResponse)
def compare_purchase_affordability(
    payload: AffordabilityCompareRequest,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    aff: PiggyAffordabilityService = Depends(get_affordability_service),
) -> AffordabilityCompareResponse:
    try:
        return aff.compare(
            get_user_id(user),
            payload.scenario_a,
            payload.scenario_b,
            reference_date=reference_date,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# Feature 15: Emergency Fund Tracker
# ---------------------------------------------------------------------------


def get_emergency_fund_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyEmergencyFundService:
    return PiggyEmergencyFundService(repository=repo, dashboard_service=dash)


@router.get("/emergency-fund", response_model=EmergencyFundResponse)
def get_emergency_fund(
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    return ef.get_fund(get_user_id(user))


@router.post("/emergency-fund", response_model=EmergencyFundResponse)
def setup_emergency_fund(
    payload: EmergencyFundSetupRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.setup_fund(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/contributions", response_model=EmergencyFundResponse)
def contribute_emergency_fund(
    payload: EmergencyFundContributionRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.contribute(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/withdrawals", response_model=EmergencyFundResponse)
def withdraw_emergency_fund(
    payload: EmergencyFundWithdrawalRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.withdraw(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/activities/{activity_id}/reverse", response_model=EmergencyFundResponse)
def reverse_emergency_fund_activity(
    activity_id: str,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.reverse_activity(get_user_id(user), activity_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# Feature 16: Financial Journal
# ---------------------------------------------------------------------------


def get_journal_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
) -> PiggyJournalService:
    return PiggyJournalService(repository=repo)


@router.get("/journal/summary", response_model=JournalSummaryResponse)
def get_journal_summary(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalSummaryResponse:
    return jrn.get_summary(get_user_id(user), reference_date=reference_date)


@router.get("/journal", response_model=List[JournalEntryResponse])
def list_journal_entries(
    search: Optional[str] = Query(default=None),
    entry_type: Optional[str] = Query(default=None),
    tag: Optional[str] = Query(default=None),
    include_archived: bool = Query(default=False),
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> List[JournalEntryResponse]:
    return jrn.list_entries(
        get_user_id(user),
        search=search,
        entry_type=entry_type,
        tag=tag,
        include_archived=include_archived,
    )


@router.post("/journal", response_model=JournalEntryResponse, status_code=status.HTTP_201_CREATED)
def create_journal_entry(
    payload: JournalEntryCreate,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    return jrn.create_entry(get_user_id(user), payload)


@router.get("/journal/{entry_id}", response_model=JournalEntryResponse)
def get_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.get_entry(get_user_id(user), entry_id)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.patch("/journal/{entry_id}", response_model=JournalEntryResponse)
def update_journal_entry(
    entry_id: str,
    payload: JournalEntryUpdate,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.update_entry(get_user_id(user), entry_id, payload)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.post("/journal/{entry_id}/archive", response_model=JournalEntryResponse)
def archive_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.set_archived(get_user_id(user), entry_id, True)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.post("/journal/{entry_id}/restore", response_model=JournalEntryResponse)
def restore_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.set_archived(get_user_id(user), entry_id, False)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.delete("/journal/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> None:
    if not jrn.delete_entry(get_user_id(user), entry_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")


@router.post("/streaks/{streak_id}/end", response_model=StreakResponse)
def end_streak(
    streak_id: str,
    user: Any = Depends(get_current_user),
    st: PiggyStreaksService = Depends(get_streaks_service),
) -> StreakResponse:
    try:
        s = st.transition_status(get_user_id(user), streak_id, "ENDED")
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Streak not found")
    return s


# ---------------------------------------------------------------------------
# Feature 12: Financial Health Score
# ---------------------------------------------------------------------------


def get_health_score_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyHealthScoreService:
    return PiggyHealthScoreService(repository=repo, dashboard_service=dash)


@router.get("/health-score", response_model=HealthScoreResponse)
def get_health_score(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> HealthScoreResponse:
    return hs.evaluate_score(get_user_id(user), reference_date=reference_date)


@router.post("/health-score/refresh", response_model=HealthScoreResponse)
def refresh_health_score(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> HealthScoreResponse:
    return hs.evaluate_score(
        get_user_id(user), reference_date=reference_date, persist_snapshot=True
    )


@router.get("/health-score/history", response_model=List[HealthSnapshotSummary])
def get_health_score_history(
    limit: int = Query(default=12, ge=1, le=50),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> List[HealthSnapshotSummary]:
    return hs.get_history(get_user_id(user), limit=limit)


# ---------------------------------------------------------------------------
# Feature 13: What-if Simulator
# ---------------------------------------------------------------------------


def get_simulator_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggySimulatorService:
    return PiggySimulatorService(repository=repo, dashboard_service=dash)


@router.get("/simulations", response_model=List[SimulationResponse])
def list_simulations(
    include_archived: bool = Query(default=False),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> List[SimulationResponse]:
    return sim.list_simulations(get_user_id(user), include_archived=include_archived)


@router.post("/simulations/preview", response_model=SimulationResponse)
def preview_simulation(
    payload: SimulationCreate,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    return sim.preview(get_user_id(user), payload, reference_date=reference_date)


@router.post("/simulations", response_model=SimulationResponse, status_code=status.HTTP_201_CREATED)
def create_simulation(
    payload: SimulationCreate,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    return sim.create_simulation(get_user_id(user), payload, reference_date=reference_date)


@router.post("/simulations/compare", response_model=SimulationCompareResponse)
def compare_simulations(
    payload: SimulationCompareRequest,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationCompareResponse:
    try:
        return sim.compare(get_user_id(user), payload.scenario_a_id, payload.scenario_b_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/simulations/{sim_id}", response_model=SimulationResponse)
def get_simulation(
    sim_id: str,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    s = sim.get_simulation(get_user_id(user), sim_id)
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")
    return s


@router.patch("/simulations/{sim_id}", response_model=SimulationResponse)
def update_simulation(
    sim_id: str,
    payload: SimulationUpdate,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    s = sim.update_simulation(get_user_id(user), sim_id, payload)
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")
    return s


@router.delete("/simulations/{sim_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_simulation(
    sim_id: str,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> None:
    if not sim.delete_simulation(get_user_id(user), sim_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")


# ---------------------------------------------------------------------------
# Feature 14: Purchase Affordability Checker
# ---------------------------------------------------------------------------


def get_affordability_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyAffordabilityService:
    return PiggyAffordabilityService(repository=repo, dashboard_service=dash)


@router.post("/affordability/assess", response_model=AffordabilityAssessmentResponse)
def assess_purchase_affordability(
    payload: AffordabilityAssessRequest,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    aff: PiggyAffordabilityService = Depends(get_affordability_service),
) -> AffordabilityAssessmentResponse:
    try:
        return aff.assess(get_user_id(user), payload, reference_date=reference_date)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/affordability/compare", response_model=AffordabilityCompareResponse)
def compare_purchase_affordability(
    payload: AffordabilityCompareRequest,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    aff: PiggyAffordabilityService = Depends(get_affordability_service),
) -> AffordabilityCompareResponse:
    try:
        return aff.compare(
            get_user_id(user),
            payload.scenario_a,
            payload.scenario_b,
            reference_date=reference_date,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# Feature 15: Emergency Fund Tracker
# ---------------------------------------------------------------------------


def get_emergency_fund_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyEmergencyFundService:
    return PiggyEmergencyFundService(repository=repo, dashboard_service=dash)


@router.get("/emergency-fund", response_model=EmergencyFundResponse)
def get_emergency_fund(
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    return ef.get_fund(get_user_id(user))


@router.post("/emergency-fund", response_model=EmergencyFundResponse)
def setup_emergency_fund(
    payload: EmergencyFundSetupRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.setup_fund(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/contributions", response_model=EmergencyFundResponse)
def contribute_emergency_fund(
    payload: EmergencyFundContributionRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.contribute(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/withdrawals", response_model=EmergencyFundResponse)
def withdraw_emergency_fund(
    payload: EmergencyFundWithdrawalRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.withdraw(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/activities/{activity_id}/reverse", response_model=EmergencyFundResponse)
def reverse_emergency_fund_activity(
    activity_id: str,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.reverse_activity(get_user_id(user), activity_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# Feature 16: Financial Journal
# ---------------------------------------------------------------------------


def get_journal_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
) -> PiggyJournalService:
    return PiggyJournalService(repository=repo)


@router.get("/journal/summary", response_model=JournalSummaryResponse)
def get_journal_summary(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalSummaryResponse:
    return jrn.get_summary(get_user_id(user), reference_date=reference_date)


@router.get("/journal", response_model=List[JournalEntryResponse])
def list_journal_entries(
    search: Optional[str] = Query(default=None),
    entry_type: Optional[str] = Query(default=None),
    tag: Optional[str] = Query(default=None),
    include_archived: bool = Query(default=False),
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> List[JournalEntryResponse]:
    return jrn.list_entries(
        get_user_id(user),
        search=search,
        entry_type=entry_type,
        tag=tag,
        include_archived=include_archived,
    )


@router.post("/journal", response_model=JournalEntryResponse, status_code=status.HTTP_201_CREATED)
def create_journal_entry(
    payload: JournalEntryCreate,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    return jrn.create_entry(get_user_id(user), payload)


@router.get("/journal/{entry_id}", response_model=JournalEntryResponse)
def get_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.get_entry(get_user_id(user), entry_id)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.patch("/journal/{entry_id}", response_model=JournalEntryResponse)
def update_journal_entry(
    entry_id: str,
    payload: JournalEntryUpdate,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.update_entry(get_user_id(user), entry_id, payload)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.post("/journal/{entry_id}/archive", response_model=JournalEntryResponse)
def archive_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.set_archived(get_user_id(user), entry_id, True)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.post("/journal/{entry_id}/restore", response_model=JournalEntryResponse)
def restore_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.set_archived(get_user_id(user), entry_id, False)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.delete("/journal/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> None:
    if not jrn.delete_entry(get_user_id(user), entry_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")


@router.patch("/challenges/{challenge_id}", response_model=ChallengeResponse)
def update_challenge(
    challenge_id: str,
    payload: ChallengeUpdate,
    user: Any = Depends(get_current_user),
    ch: PiggyChallengesService = Depends(get_challenges_service),
) -> ChallengeResponse:
    try:
        c = ch.update_challenge(get_user_id(user), challenge_id, payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    if not c:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Challenge not found")
    return c


# ---------------------------------------------------------------------------
# Feature 11: Savings Streaks
# ---------------------------------------------------------------------------


def get_streaks_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
) -> PiggyStreaksService:
    return PiggyStreaksService(repository=repo)


@router.get("/streaks", response_model=List[StreakResponse])
def list_streaks(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    st: PiggyStreaksService = Depends(get_streaks_service),
) -> List[StreakResponse]:
    return st.list_streaks(
        get_user_id(user), status=status_filter, reference_date=reference_date
    )


@router.post("/streaks", response_model=StreakResponse, status_code=status.HTTP_201_CREATED)
def create_streak(
    payload: StreakCreate,
    user: Any = Depends(get_current_user),
    st: PiggyStreaksService = Depends(get_streaks_service),
) -> StreakResponse:
    try:
        return st.create_streak(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.get("/streaks/{streak_id}", response_model=StreakResponse)
def get_streak(
    streak_id: str,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    st: PiggyStreaksService = Depends(get_streaks_service),
) -> StreakResponse:
    s = st.get_streak(get_user_id(user), streak_id, reference_date=reference_date)
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Streak not found")
    return s


# ---------------------------------------------------------------------------
# Feature 12: Financial Health Score
# ---------------------------------------------------------------------------


def get_health_score_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyHealthScoreService:
    return PiggyHealthScoreService(repository=repo, dashboard_service=dash)


@router.get("/health-score", response_model=HealthScoreResponse)
def get_health_score(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> HealthScoreResponse:
    return hs.evaluate_score(get_user_id(user), reference_date=reference_date)


@router.post("/health-score/refresh", response_model=HealthScoreResponse)
def refresh_health_score(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> HealthScoreResponse:
    return hs.evaluate_score(
        get_user_id(user), reference_date=reference_date, persist_snapshot=True
    )


@router.get("/health-score/history", response_model=List[HealthSnapshotSummary])
def get_health_score_history(
    limit: int = Query(default=12, ge=1, le=50),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> List[HealthSnapshotSummary]:
    return hs.get_history(get_user_id(user), limit=limit)


# ---------------------------------------------------------------------------
# Feature 13: What-if Simulator
# ---------------------------------------------------------------------------


def get_simulator_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggySimulatorService:
    return PiggySimulatorService(repository=repo, dashboard_service=dash)


@router.get("/simulations", response_model=List[SimulationResponse])
def list_simulations(
    include_archived: bool = Query(default=False),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> List[SimulationResponse]:
    return sim.list_simulations(get_user_id(user), include_archived=include_archived)


@router.post("/simulations/preview", response_model=SimulationResponse)
def preview_simulation(
    payload: SimulationCreate,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    return sim.preview(get_user_id(user), payload, reference_date=reference_date)


@router.post("/simulations", response_model=SimulationResponse, status_code=status.HTTP_201_CREATED)
def create_simulation(
    payload: SimulationCreate,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    return sim.create_simulation(get_user_id(user), payload, reference_date=reference_date)


@router.post("/simulations/compare", response_model=SimulationCompareResponse)
def compare_simulations(
    payload: SimulationCompareRequest,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationCompareResponse:
    try:
        return sim.compare(get_user_id(user), payload.scenario_a_id, payload.scenario_b_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/simulations/{sim_id}", response_model=SimulationResponse)
def get_simulation(
    sim_id: str,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    s = sim.get_simulation(get_user_id(user), sim_id)
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")
    return s


@router.patch("/simulations/{sim_id}", response_model=SimulationResponse)
def update_simulation(
    sim_id: str,
    payload: SimulationUpdate,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    s = sim.update_simulation(get_user_id(user), sim_id, payload)
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")
    return s


@router.delete("/simulations/{sim_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_simulation(
    sim_id: str,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> None:
    if not sim.delete_simulation(get_user_id(user), sim_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")


# ---------------------------------------------------------------------------
# Feature 14: Purchase Affordability Checker
# ---------------------------------------------------------------------------


def get_affordability_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyAffordabilityService:
    return PiggyAffordabilityService(repository=repo, dashboard_service=dash)


@router.post("/affordability/assess", response_model=AffordabilityAssessmentResponse)
def assess_purchase_affordability(
    payload: AffordabilityAssessRequest,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    aff: PiggyAffordabilityService = Depends(get_affordability_service),
) -> AffordabilityAssessmentResponse:
    try:
        return aff.assess(get_user_id(user), payload, reference_date=reference_date)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/affordability/compare", response_model=AffordabilityCompareResponse)
def compare_purchase_affordability(
    payload: AffordabilityCompareRequest,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    aff: PiggyAffordabilityService = Depends(get_affordability_service),
) -> AffordabilityCompareResponse:
    try:
        return aff.compare(
            get_user_id(user),
            payload.scenario_a,
            payload.scenario_b,
            reference_date=reference_date,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# Feature 15: Emergency Fund Tracker
# ---------------------------------------------------------------------------


def get_emergency_fund_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyEmergencyFundService:
    return PiggyEmergencyFundService(repository=repo, dashboard_service=dash)


@router.get("/emergency-fund", response_model=EmergencyFundResponse)
def get_emergency_fund(
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    return ef.get_fund(get_user_id(user))


@router.post("/emergency-fund", response_model=EmergencyFundResponse)
def setup_emergency_fund(
    payload: EmergencyFundSetupRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.setup_fund(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/contributions", response_model=EmergencyFundResponse)
def contribute_emergency_fund(
    payload: EmergencyFundContributionRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.contribute(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/withdrawals", response_model=EmergencyFundResponse)
def withdraw_emergency_fund(
    payload: EmergencyFundWithdrawalRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.withdraw(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/activities/{activity_id}/reverse", response_model=EmergencyFundResponse)
def reverse_emergency_fund_activity(
    activity_id: str,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.reverse_activity(get_user_id(user), activity_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# Feature 16: Financial Journal
# ---------------------------------------------------------------------------


def get_journal_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
) -> PiggyJournalService:
    return PiggyJournalService(repository=repo)


@router.get("/journal/summary", response_model=JournalSummaryResponse)
def get_journal_summary(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalSummaryResponse:
    return jrn.get_summary(get_user_id(user), reference_date=reference_date)


@router.get("/journal", response_model=List[JournalEntryResponse])
def list_journal_entries(
    search: Optional[str] = Query(default=None),
    entry_type: Optional[str] = Query(default=None),
    tag: Optional[str] = Query(default=None),
    include_archived: bool = Query(default=False),
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> List[JournalEntryResponse]:
    return jrn.list_entries(
        get_user_id(user),
        search=search,
        entry_type=entry_type,
        tag=tag,
        include_archived=include_archived,
    )


@router.post("/journal", response_model=JournalEntryResponse, status_code=status.HTTP_201_CREATED)
def create_journal_entry(
    payload: JournalEntryCreate,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    return jrn.create_entry(get_user_id(user), payload)


@router.get("/journal/{entry_id}", response_model=JournalEntryResponse)
def get_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.get_entry(get_user_id(user), entry_id)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.patch("/journal/{entry_id}", response_model=JournalEntryResponse)
def update_journal_entry(
    entry_id: str,
    payload: JournalEntryUpdate,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.update_entry(get_user_id(user), entry_id, payload)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.post("/journal/{entry_id}/archive", response_model=JournalEntryResponse)
def archive_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.set_archived(get_user_id(user), entry_id, True)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.post("/journal/{entry_id}/restore", response_model=JournalEntryResponse)
def restore_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.set_archived(get_user_id(user), entry_id, False)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.delete("/journal/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> None:
    if not jrn.delete_entry(get_user_id(user), entry_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")


@router.patch("/streaks/{streak_id}", response_model=StreakResponse)
def update_streak(
    streak_id: str,
    payload: StreakUpdate,
    user: Any = Depends(get_current_user),
    st: PiggyStreaksService = Depends(get_streaks_service),
) -> StreakResponse:
    try:
        s = st.update_streak(get_user_id(user), streak_id, payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Streak not found")
    return s


# ---------------------------------------------------------------------------
# Feature 12: Financial Health Score
# ---------------------------------------------------------------------------


def get_health_score_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyHealthScoreService:
    return PiggyHealthScoreService(repository=repo, dashboard_service=dash)


@router.get("/health-score", response_model=HealthScoreResponse)
def get_health_score(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> HealthScoreResponse:
    return hs.evaluate_score(get_user_id(user), reference_date=reference_date)


@router.post("/health-score/refresh", response_model=HealthScoreResponse)
def refresh_health_score(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> HealthScoreResponse:
    return hs.evaluate_score(
        get_user_id(user), reference_date=reference_date, persist_snapshot=True
    )


@router.get("/health-score/history", response_model=List[HealthSnapshotSummary])
def get_health_score_history(
    limit: int = Query(default=12, ge=1, le=50),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> List[HealthSnapshotSummary]:
    return hs.get_history(get_user_id(user), limit=limit)


# ---------------------------------------------------------------------------
# Feature 13: What-if Simulator
# ---------------------------------------------------------------------------


def get_simulator_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggySimulatorService:
    return PiggySimulatorService(repository=repo, dashboard_service=dash)


@router.get("/simulations", response_model=List[SimulationResponse])
def list_simulations(
    include_archived: bool = Query(default=False),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> List[SimulationResponse]:
    return sim.list_simulations(get_user_id(user), include_archived=include_archived)


@router.post("/simulations/preview", response_model=SimulationResponse)
def preview_simulation(
    payload: SimulationCreate,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    return sim.preview(get_user_id(user), payload, reference_date=reference_date)


@router.post("/simulations", response_model=SimulationResponse, status_code=status.HTTP_201_CREATED)
def create_simulation(
    payload: SimulationCreate,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    return sim.create_simulation(get_user_id(user), payload, reference_date=reference_date)


@router.post("/simulations/compare", response_model=SimulationCompareResponse)
def compare_simulations(
    payload: SimulationCompareRequest,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationCompareResponse:
    try:
        return sim.compare(get_user_id(user), payload.scenario_a_id, payload.scenario_b_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/simulations/{sim_id}", response_model=SimulationResponse)
def get_simulation(
    sim_id: str,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    s = sim.get_simulation(get_user_id(user), sim_id)
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")
    return s


@router.patch("/simulations/{sim_id}", response_model=SimulationResponse)
def update_simulation(
    sim_id: str,
    payload: SimulationUpdate,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    s = sim.update_simulation(get_user_id(user), sim_id, payload)
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")
    return s


@router.delete("/simulations/{sim_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_simulation(
    sim_id: str,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> None:
    if not sim.delete_simulation(get_user_id(user), sim_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")


# ---------------------------------------------------------------------------
# Feature 14: Purchase Affordability Checker
# ---------------------------------------------------------------------------


def get_affordability_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyAffordabilityService:
    return PiggyAffordabilityService(repository=repo, dashboard_service=dash)


@router.post("/affordability/assess", response_model=AffordabilityAssessmentResponse)
def assess_purchase_affordability(
    payload: AffordabilityAssessRequest,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    aff: PiggyAffordabilityService = Depends(get_affordability_service),
) -> AffordabilityAssessmentResponse:
    try:
        return aff.assess(get_user_id(user), payload, reference_date=reference_date)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/affordability/compare", response_model=AffordabilityCompareResponse)
def compare_purchase_affordability(
    payload: AffordabilityCompareRequest,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    aff: PiggyAffordabilityService = Depends(get_affordability_service),
) -> AffordabilityCompareResponse:
    try:
        return aff.compare(
            get_user_id(user),
            payload.scenario_a,
            payload.scenario_b,
            reference_date=reference_date,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# Feature 15: Emergency Fund Tracker
# ---------------------------------------------------------------------------


def get_emergency_fund_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyEmergencyFundService:
    return PiggyEmergencyFundService(repository=repo, dashboard_service=dash)


@router.get("/emergency-fund", response_model=EmergencyFundResponse)
def get_emergency_fund(
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    return ef.get_fund(get_user_id(user))


@router.post("/emergency-fund", response_model=EmergencyFundResponse)
def setup_emergency_fund(
    payload: EmergencyFundSetupRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.setup_fund(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/contributions", response_model=EmergencyFundResponse)
def contribute_emergency_fund(
    payload: EmergencyFundContributionRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.contribute(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/withdrawals", response_model=EmergencyFundResponse)
def withdraw_emergency_fund(
    payload: EmergencyFundWithdrawalRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.withdraw(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/activities/{activity_id}/reverse", response_model=EmergencyFundResponse)
def reverse_emergency_fund_activity(
    activity_id: str,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.reverse_activity(get_user_id(user), activity_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# Feature 16: Financial Journal
# ---------------------------------------------------------------------------


def get_journal_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
) -> PiggyJournalService:
    return PiggyJournalService(repository=repo)


@router.get("/journal/summary", response_model=JournalSummaryResponse)
def get_journal_summary(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalSummaryResponse:
    return jrn.get_summary(get_user_id(user), reference_date=reference_date)


@router.get("/journal", response_model=List[JournalEntryResponse])
def list_journal_entries(
    search: Optional[str] = Query(default=None),
    entry_type: Optional[str] = Query(default=None),
    tag: Optional[str] = Query(default=None),
    include_archived: bool = Query(default=False),
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> List[JournalEntryResponse]:
    return jrn.list_entries(
        get_user_id(user),
        search=search,
        entry_type=entry_type,
        tag=tag,
        include_archived=include_archived,
    )


@router.post("/journal", response_model=JournalEntryResponse, status_code=status.HTTP_201_CREATED)
def create_journal_entry(
    payload: JournalEntryCreate,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    return jrn.create_entry(get_user_id(user), payload)


@router.get("/journal/{entry_id}", response_model=JournalEntryResponse)
def get_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.get_entry(get_user_id(user), entry_id)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.patch("/journal/{entry_id}", response_model=JournalEntryResponse)
def update_journal_entry(
    entry_id: str,
    payload: JournalEntryUpdate,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.update_entry(get_user_id(user), entry_id, payload)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.post("/journal/{entry_id}/archive", response_model=JournalEntryResponse)
def archive_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.set_archived(get_user_id(user), entry_id, True)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.post("/journal/{entry_id}/restore", response_model=JournalEntryResponse)
def restore_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.set_archived(get_user_id(user), entry_id, False)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.delete("/journal/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> None:
    if not jrn.delete_entry(get_user_id(user), entry_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")


@router.post("/streaks/{streak_id}/pause", response_model=StreakResponse)
def pause_streak(
    streak_id: str,
    user: Any = Depends(get_current_user),
    st: PiggyStreaksService = Depends(get_streaks_service),
) -> StreakResponse:
    try:
        s = st.transition_status(get_user_id(user), streak_id, "PAUSED")
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Streak not found")
    return s


# ---------------------------------------------------------------------------
# Feature 12: Financial Health Score
# ---------------------------------------------------------------------------


def get_health_score_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyHealthScoreService:
    return PiggyHealthScoreService(repository=repo, dashboard_service=dash)


@router.get("/health-score", response_model=HealthScoreResponse)
def get_health_score(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> HealthScoreResponse:
    return hs.evaluate_score(get_user_id(user), reference_date=reference_date)


@router.post("/health-score/refresh", response_model=HealthScoreResponse)
def refresh_health_score(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> HealthScoreResponse:
    return hs.evaluate_score(
        get_user_id(user), reference_date=reference_date, persist_snapshot=True
    )


@router.get("/health-score/history", response_model=List[HealthSnapshotSummary])
def get_health_score_history(
    limit: int = Query(default=12, ge=1, le=50),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> List[HealthSnapshotSummary]:
    return hs.get_history(get_user_id(user), limit=limit)


# ---------------------------------------------------------------------------
# Feature 13: What-if Simulator
# ---------------------------------------------------------------------------


def get_simulator_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggySimulatorService:
    return PiggySimulatorService(repository=repo, dashboard_service=dash)


@router.get("/simulations", response_model=List[SimulationResponse])
def list_simulations(
    include_archived: bool = Query(default=False),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> List[SimulationResponse]:
    return sim.list_simulations(get_user_id(user), include_archived=include_archived)


@router.post("/simulations/preview", response_model=SimulationResponse)
def preview_simulation(
    payload: SimulationCreate,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    return sim.preview(get_user_id(user), payload, reference_date=reference_date)


@router.post("/simulations", response_model=SimulationResponse, status_code=status.HTTP_201_CREATED)
def create_simulation(
    payload: SimulationCreate,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    return sim.create_simulation(get_user_id(user), payload, reference_date=reference_date)


@router.post("/simulations/compare", response_model=SimulationCompareResponse)
def compare_simulations(
    payload: SimulationCompareRequest,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationCompareResponse:
    try:
        return sim.compare(get_user_id(user), payload.scenario_a_id, payload.scenario_b_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/simulations/{sim_id}", response_model=SimulationResponse)
def get_simulation(
    sim_id: str,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    s = sim.get_simulation(get_user_id(user), sim_id)
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")
    return s


@router.patch("/simulations/{sim_id}", response_model=SimulationResponse)
def update_simulation(
    sim_id: str,
    payload: SimulationUpdate,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    s = sim.update_simulation(get_user_id(user), sim_id, payload)
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")
    return s


@router.delete("/simulations/{sim_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_simulation(
    sim_id: str,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> None:
    if not sim.delete_simulation(get_user_id(user), sim_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")


# ---------------------------------------------------------------------------
# Feature 14: Purchase Affordability Checker
# ---------------------------------------------------------------------------


def get_affordability_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyAffordabilityService:
    return PiggyAffordabilityService(repository=repo, dashboard_service=dash)


@router.post("/affordability/assess", response_model=AffordabilityAssessmentResponse)
def assess_purchase_affordability(
    payload: AffordabilityAssessRequest,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    aff: PiggyAffordabilityService = Depends(get_affordability_service),
) -> AffordabilityAssessmentResponse:
    try:
        return aff.assess(get_user_id(user), payload, reference_date=reference_date)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/affordability/compare", response_model=AffordabilityCompareResponse)
def compare_purchase_affordability(
    payload: AffordabilityCompareRequest,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    aff: PiggyAffordabilityService = Depends(get_affordability_service),
) -> AffordabilityCompareResponse:
    try:
        return aff.compare(
            get_user_id(user),
            payload.scenario_a,
            payload.scenario_b,
            reference_date=reference_date,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# Feature 15: Emergency Fund Tracker
# ---------------------------------------------------------------------------


def get_emergency_fund_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyEmergencyFundService:
    return PiggyEmergencyFundService(repository=repo, dashboard_service=dash)


@router.get("/emergency-fund", response_model=EmergencyFundResponse)
def get_emergency_fund(
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    return ef.get_fund(get_user_id(user))


@router.post("/emergency-fund", response_model=EmergencyFundResponse)
def setup_emergency_fund(
    payload: EmergencyFundSetupRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.setup_fund(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/contributions", response_model=EmergencyFundResponse)
def contribute_emergency_fund(
    payload: EmergencyFundContributionRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.contribute(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/withdrawals", response_model=EmergencyFundResponse)
def withdraw_emergency_fund(
    payload: EmergencyFundWithdrawalRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.withdraw(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/activities/{activity_id}/reverse", response_model=EmergencyFundResponse)
def reverse_emergency_fund_activity(
    activity_id: str,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.reverse_activity(get_user_id(user), activity_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# Feature 16: Financial Journal
# ---------------------------------------------------------------------------


def get_journal_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
) -> PiggyJournalService:
    return PiggyJournalService(repository=repo)


@router.get("/journal/summary", response_model=JournalSummaryResponse)
def get_journal_summary(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalSummaryResponse:
    return jrn.get_summary(get_user_id(user), reference_date=reference_date)


@router.get("/journal", response_model=List[JournalEntryResponse])
def list_journal_entries(
    search: Optional[str] = Query(default=None),
    entry_type: Optional[str] = Query(default=None),
    tag: Optional[str] = Query(default=None),
    include_archived: bool = Query(default=False),
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> List[JournalEntryResponse]:
    return jrn.list_entries(
        get_user_id(user),
        search=search,
        entry_type=entry_type,
        tag=tag,
        include_archived=include_archived,
    )


@router.post("/journal", response_model=JournalEntryResponse, status_code=status.HTTP_201_CREATED)
def create_journal_entry(
    payload: JournalEntryCreate,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    return jrn.create_entry(get_user_id(user), payload)


@router.get("/journal/{entry_id}", response_model=JournalEntryResponse)
def get_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.get_entry(get_user_id(user), entry_id)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.patch("/journal/{entry_id}", response_model=JournalEntryResponse)
def update_journal_entry(
    entry_id: str,
    payload: JournalEntryUpdate,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.update_entry(get_user_id(user), entry_id, payload)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.post("/journal/{entry_id}/archive", response_model=JournalEntryResponse)
def archive_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.set_archived(get_user_id(user), entry_id, True)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.post("/journal/{entry_id}/restore", response_model=JournalEntryResponse)
def restore_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.set_archived(get_user_id(user), entry_id, False)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.delete("/journal/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> None:
    if not jrn.delete_entry(get_user_id(user), entry_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")


@router.post("/streaks/{streak_id}/resume", response_model=StreakResponse)
def resume_streak(
    streak_id: str,
    user: Any = Depends(get_current_user),
    st: PiggyStreaksService = Depends(get_streaks_service),
) -> StreakResponse:
    try:
        s = st.transition_status(get_user_id(user), streak_id, "ACTIVE")
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Streak not found")
    return s


# ---------------------------------------------------------------------------
# Feature 12: Financial Health Score
# ---------------------------------------------------------------------------


def get_health_score_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyHealthScoreService:
    return PiggyHealthScoreService(repository=repo, dashboard_service=dash)


@router.get("/health-score", response_model=HealthScoreResponse)
def get_health_score(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> HealthScoreResponse:
    return hs.evaluate_score(get_user_id(user), reference_date=reference_date)


@router.post("/health-score/refresh", response_model=HealthScoreResponse)
def refresh_health_score(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> HealthScoreResponse:
    return hs.evaluate_score(
        get_user_id(user), reference_date=reference_date, persist_snapshot=True
    )


@router.get("/health-score/history", response_model=List[HealthSnapshotSummary])
def get_health_score_history(
    limit: int = Query(default=12, ge=1, le=50),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> List[HealthSnapshotSummary]:
    return hs.get_history(get_user_id(user), limit=limit)


# ---------------------------------------------------------------------------
# Feature 13: What-if Simulator
# ---------------------------------------------------------------------------


def get_simulator_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggySimulatorService:
    return PiggySimulatorService(repository=repo, dashboard_service=dash)


@router.get("/simulations", response_model=List[SimulationResponse])
def list_simulations(
    include_archived: bool = Query(default=False),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> List[SimulationResponse]:
    return sim.list_simulations(get_user_id(user), include_archived=include_archived)


@router.post("/simulations/preview", response_model=SimulationResponse)
def preview_simulation(
    payload: SimulationCreate,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    return sim.preview(get_user_id(user), payload, reference_date=reference_date)


@router.post("/simulations", response_model=SimulationResponse, status_code=status.HTTP_201_CREATED)
def create_simulation(
    payload: SimulationCreate,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    return sim.create_simulation(get_user_id(user), payload, reference_date=reference_date)


@router.post("/simulations/compare", response_model=SimulationCompareResponse)
def compare_simulations(
    payload: SimulationCompareRequest,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationCompareResponse:
    try:
        return sim.compare(get_user_id(user), payload.scenario_a_id, payload.scenario_b_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/simulations/{sim_id}", response_model=SimulationResponse)
def get_simulation(
    sim_id: str,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    s = sim.get_simulation(get_user_id(user), sim_id)
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")
    return s


@router.patch("/simulations/{sim_id}", response_model=SimulationResponse)
def update_simulation(
    sim_id: str,
    payload: SimulationUpdate,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    s = sim.update_simulation(get_user_id(user), sim_id, payload)
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")
    return s


@router.delete("/simulations/{sim_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_simulation(
    sim_id: str,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> None:
    if not sim.delete_simulation(get_user_id(user), sim_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")


# ---------------------------------------------------------------------------
# Feature 14: Purchase Affordability Checker
# ---------------------------------------------------------------------------


def get_affordability_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyAffordabilityService:
    return PiggyAffordabilityService(repository=repo, dashboard_service=dash)


@router.post("/affordability/assess", response_model=AffordabilityAssessmentResponse)
def assess_purchase_affordability(
    payload: AffordabilityAssessRequest,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    aff: PiggyAffordabilityService = Depends(get_affordability_service),
) -> AffordabilityAssessmentResponse:
    try:
        return aff.assess(get_user_id(user), payload, reference_date=reference_date)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/affordability/compare", response_model=AffordabilityCompareResponse)
def compare_purchase_affordability(
    payload: AffordabilityCompareRequest,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    aff: PiggyAffordabilityService = Depends(get_affordability_service),
) -> AffordabilityCompareResponse:
    try:
        return aff.compare(
            get_user_id(user),
            payload.scenario_a,
            payload.scenario_b,
            reference_date=reference_date,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# Feature 15: Emergency Fund Tracker
# ---------------------------------------------------------------------------


def get_emergency_fund_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyEmergencyFundService:
    return PiggyEmergencyFundService(repository=repo, dashboard_service=dash)


@router.get("/emergency-fund", response_model=EmergencyFundResponse)
def get_emergency_fund(
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    return ef.get_fund(get_user_id(user))


@router.post("/emergency-fund", response_model=EmergencyFundResponse)
def setup_emergency_fund(
    payload: EmergencyFundSetupRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.setup_fund(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/contributions", response_model=EmergencyFundResponse)
def contribute_emergency_fund(
    payload: EmergencyFundContributionRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.contribute(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/withdrawals", response_model=EmergencyFundResponse)
def withdraw_emergency_fund(
    payload: EmergencyFundWithdrawalRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.withdraw(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/activities/{activity_id}/reverse", response_model=EmergencyFundResponse)
def reverse_emergency_fund_activity(
    activity_id: str,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.reverse_activity(get_user_id(user), activity_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# Feature 16: Financial Journal
# ---------------------------------------------------------------------------


def get_journal_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
) -> PiggyJournalService:
    return PiggyJournalService(repository=repo)


@router.get("/journal/summary", response_model=JournalSummaryResponse)
def get_journal_summary(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalSummaryResponse:
    return jrn.get_summary(get_user_id(user), reference_date=reference_date)


@router.get("/journal", response_model=List[JournalEntryResponse])
def list_journal_entries(
    search: Optional[str] = Query(default=None),
    entry_type: Optional[str] = Query(default=None),
    tag: Optional[str] = Query(default=None),
    include_archived: bool = Query(default=False),
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> List[JournalEntryResponse]:
    return jrn.list_entries(
        get_user_id(user),
        search=search,
        entry_type=entry_type,
        tag=tag,
        include_archived=include_archived,
    )


@router.post("/journal", response_model=JournalEntryResponse, status_code=status.HTTP_201_CREATED)
def create_journal_entry(
    payload: JournalEntryCreate,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    return jrn.create_entry(get_user_id(user), payload)


@router.get("/journal/{entry_id}", response_model=JournalEntryResponse)
def get_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.get_entry(get_user_id(user), entry_id)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.patch("/journal/{entry_id}", response_model=JournalEntryResponse)
def update_journal_entry(
    entry_id: str,
    payload: JournalEntryUpdate,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.update_entry(get_user_id(user), entry_id, payload)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.post("/journal/{entry_id}/archive", response_model=JournalEntryResponse)
def archive_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.set_archived(get_user_id(user), entry_id, True)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.post("/journal/{entry_id}/restore", response_model=JournalEntryResponse)
def restore_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.set_archived(get_user_id(user), entry_id, False)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.delete("/journal/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> None:
    if not jrn.delete_entry(get_user_id(user), entry_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")


@router.post("/streaks/{streak_id}/end", response_model=StreakResponse)
def end_streak(
    streak_id: str,
    user: Any = Depends(get_current_user),
    st: PiggyStreaksService = Depends(get_streaks_service),
) -> StreakResponse:
    try:
        s = st.transition_status(get_user_id(user), streak_id, "ENDED")
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Streak not found")
    return s


# ---------------------------------------------------------------------------
# Feature 12: Financial Health Score
# ---------------------------------------------------------------------------


def get_health_score_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyHealthScoreService:
    return PiggyHealthScoreService(repository=repo, dashboard_service=dash)


@router.get("/health-score", response_model=HealthScoreResponse)
def get_health_score(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> HealthScoreResponse:
    return hs.evaluate_score(get_user_id(user), reference_date=reference_date)


@router.post("/health-score/refresh", response_model=HealthScoreResponse)
def refresh_health_score(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> HealthScoreResponse:
    return hs.evaluate_score(
        get_user_id(user), reference_date=reference_date, persist_snapshot=True
    )


@router.get("/health-score/history", response_model=List[HealthSnapshotSummary])
def get_health_score_history(
    limit: int = Query(default=12, ge=1, le=50),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> List[HealthSnapshotSummary]:
    return hs.get_history(get_user_id(user), limit=limit)


# ---------------------------------------------------------------------------
# Feature 13: What-if Simulator
# ---------------------------------------------------------------------------


def get_simulator_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggySimulatorService:
    return PiggySimulatorService(repository=repo, dashboard_service=dash)


@router.get("/simulations", response_model=List[SimulationResponse])
def list_simulations(
    include_archived: bool = Query(default=False),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> List[SimulationResponse]:
    return sim.list_simulations(get_user_id(user), include_archived=include_archived)


@router.post("/simulations/preview", response_model=SimulationResponse)
def preview_simulation(
    payload: SimulationCreate,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    return sim.preview(get_user_id(user), payload, reference_date=reference_date)


@router.post("/simulations", response_model=SimulationResponse, status_code=status.HTTP_201_CREATED)
def create_simulation(
    payload: SimulationCreate,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    return sim.create_simulation(get_user_id(user), payload, reference_date=reference_date)


@router.post("/simulations/compare", response_model=SimulationCompareResponse)
def compare_simulations(
    payload: SimulationCompareRequest,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationCompareResponse:
    try:
        return sim.compare(get_user_id(user), payload.scenario_a_id, payload.scenario_b_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/simulations/{sim_id}", response_model=SimulationResponse)
def get_simulation(
    sim_id: str,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    s = sim.get_simulation(get_user_id(user), sim_id)
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")
    return s


@router.patch("/simulations/{sim_id}", response_model=SimulationResponse)
def update_simulation(
    sim_id: str,
    payload: SimulationUpdate,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    s = sim.update_simulation(get_user_id(user), sim_id, payload)
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")
    return s


@router.delete("/simulations/{sim_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_simulation(
    sim_id: str,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> None:
    if not sim.delete_simulation(get_user_id(user), sim_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")


# ---------------------------------------------------------------------------
# Feature 14: Purchase Affordability Checker
# ---------------------------------------------------------------------------


def get_affordability_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyAffordabilityService:
    return PiggyAffordabilityService(repository=repo, dashboard_service=dash)


@router.post("/affordability/assess", response_model=AffordabilityAssessmentResponse)
def assess_purchase_affordability(
    payload: AffordabilityAssessRequest,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    aff: PiggyAffordabilityService = Depends(get_affordability_service),
) -> AffordabilityAssessmentResponse:
    try:
        return aff.assess(get_user_id(user), payload, reference_date=reference_date)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/affordability/compare", response_model=AffordabilityCompareResponse)
def compare_purchase_affordability(
    payload: AffordabilityCompareRequest,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    aff: PiggyAffordabilityService = Depends(get_affordability_service),
) -> AffordabilityCompareResponse:
    try:
        return aff.compare(
            get_user_id(user),
            payload.scenario_a,
            payload.scenario_b,
            reference_date=reference_date,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# Feature 15: Emergency Fund Tracker
# ---------------------------------------------------------------------------


def get_emergency_fund_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyEmergencyFundService:
    return PiggyEmergencyFundService(repository=repo, dashboard_service=dash)


@router.get("/emergency-fund", response_model=EmergencyFundResponse)
def get_emergency_fund(
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    return ef.get_fund(get_user_id(user))


@router.post("/emergency-fund", response_model=EmergencyFundResponse)
def setup_emergency_fund(
    payload: EmergencyFundSetupRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.setup_fund(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/contributions", response_model=EmergencyFundResponse)
def contribute_emergency_fund(
    payload: EmergencyFundContributionRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.contribute(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/withdrawals", response_model=EmergencyFundResponse)
def withdraw_emergency_fund(
    payload: EmergencyFundWithdrawalRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.withdraw(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/activities/{activity_id}/reverse", response_model=EmergencyFundResponse)
def reverse_emergency_fund_activity(
    activity_id: str,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.reverse_activity(get_user_id(user), activity_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# Feature 16: Financial Journal
# ---------------------------------------------------------------------------


def get_journal_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
) -> PiggyJournalService:
    return PiggyJournalService(repository=repo)


@router.get("/journal/summary", response_model=JournalSummaryResponse)
def get_journal_summary(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalSummaryResponse:
    return jrn.get_summary(get_user_id(user), reference_date=reference_date)


@router.get("/journal", response_model=List[JournalEntryResponse])
def list_journal_entries(
    search: Optional[str] = Query(default=None),
    entry_type: Optional[str] = Query(default=None),
    tag: Optional[str] = Query(default=None),
    include_archived: bool = Query(default=False),
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> List[JournalEntryResponse]:
    return jrn.list_entries(
        get_user_id(user),
        search=search,
        entry_type=entry_type,
        tag=tag,
        include_archived=include_archived,
    )


@router.post("/journal", response_model=JournalEntryResponse, status_code=status.HTTP_201_CREATED)
def create_journal_entry(
    payload: JournalEntryCreate,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    return jrn.create_entry(get_user_id(user), payload)


@router.get("/journal/{entry_id}", response_model=JournalEntryResponse)
def get_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.get_entry(get_user_id(user), entry_id)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.patch("/journal/{entry_id}", response_model=JournalEntryResponse)
def update_journal_entry(
    entry_id: str,
    payload: JournalEntryUpdate,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.update_entry(get_user_id(user), entry_id, payload)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.post("/journal/{entry_id}/archive", response_model=JournalEntryResponse)
def archive_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.set_archived(get_user_id(user), entry_id, True)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.post("/journal/{entry_id}/restore", response_model=JournalEntryResponse)
def restore_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.set_archived(get_user_id(user), entry_id, False)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.delete("/journal/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> None:
    if not jrn.delete_entry(get_user_id(user), entry_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")


@router.post("/challenges/{challenge_id}/pause", response_model=ChallengeResponse)
def pause_challenge(
    challenge_id: str,
    user: Any = Depends(get_current_user),
    ch: PiggyChallengesService = Depends(get_challenges_service),
) -> ChallengeResponse:
    try:
        c = ch.transition_status(get_user_id(user), challenge_id, "PAUSED")
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    if not c:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Challenge not found")
    return c


# ---------------------------------------------------------------------------
# Feature 11: Savings Streaks
# ---------------------------------------------------------------------------


def get_streaks_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
) -> PiggyStreaksService:
    return PiggyStreaksService(repository=repo)


@router.get("/streaks", response_model=List[StreakResponse])
def list_streaks(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    st: PiggyStreaksService = Depends(get_streaks_service),
) -> List[StreakResponse]:
    return st.list_streaks(
        get_user_id(user), status=status_filter, reference_date=reference_date
    )


@router.post("/streaks", response_model=StreakResponse, status_code=status.HTTP_201_CREATED)
def create_streak(
    payload: StreakCreate,
    user: Any = Depends(get_current_user),
    st: PiggyStreaksService = Depends(get_streaks_service),
) -> StreakResponse:
    try:
        return st.create_streak(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.get("/streaks/{streak_id}", response_model=StreakResponse)
def get_streak(
    streak_id: str,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    st: PiggyStreaksService = Depends(get_streaks_service),
) -> StreakResponse:
    s = st.get_streak(get_user_id(user), streak_id, reference_date=reference_date)
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Streak not found")
    return s


# ---------------------------------------------------------------------------
# Feature 12: Financial Health Score
# ---------------------------------------------------------------------------


def get_health_score_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyHealthScoreService:
    return PiggyHealthScoreService(repository=repo, dashboard_service=dash)


@router.get("/health-score", response_model=HealthScoreResponse)
def get_health_score(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> HealthScoreResponse:
    return hs.evaluate_score(get_user_id(user), reference_date=reference_date)


@router.post("/health-score/refresh", response_model=HealthScoreResponse)
def refresh_health_score(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> HealthScoreResponse:
    return hs.evaluate_score(
        get_user_id(user), reference_date=reference_date, persist_snapshot=True
    )


@router.get("/health-score/history", response_model=List[HealthSnapshotSummary])
def get_health_score_history(
    limit: int = Query(default=12, ge=1, le=50),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> List[HealthSnapshotSummary]:
    return hs.get_history(get_user_id(user), limit=limit)


# ---------------------------------------------------------------------------
# Feature 13: What-if Simulator
# ---------------------------------------------------------------------------


def get_simulator_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggySimulatorService:
    return PiggySimulatorService(repository=repo, dashboard_service=dash)


@router.get("/simulations", response_model=List[SimulationResponse])
def list_simulations(
    include_archived: bool = Query(default=False),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> List[SimulationResponse]:
    return sim.list_simulations(get_user_id(user), include_archived=include_archived)


@router.post("/simulations/preview", response_model=SimulationResponse)
def preview_simulation(
    payload: SimulationCreate,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    return sim.preview(get_user_id(user), payload, reference_date=reference_date)


@router.post("/simulations", response_model=SimulationResponse, status_code=status.HTTP_201_CREATED)
def create_simulation(
    payload: SimulationCreate,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    return sim.create_simulation(get_user_id(user), payload, reference_date=reference_date)


@router.post("/simulations/compare", response_model=SimulationCompareResponse)
def compare_simulations(
    payload: SimulationCompareRequest,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationCompareResponse:
    try:
        return sim.compare(get_user_id(user), payload.scenario_a_id, payload.scenario_b_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/simulations/{sim_id}", response_model=SimulationResponse)
def get_simulation(
    sim_id: str,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    s = sim.get_simulation(get_user_id(user), sim_id)
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")
    return s


@router.patch("/simulations/{sim_id}", response_model=SimulationResponse)
def update_simulation(
    sim_id: str,
    payload: SimulationUpdate,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    s = sim.update_simulation(get_user_id(user), sim_id, payload)
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")
    return s


@router.delete("/simulations/{sim_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_simulation(
    sim_id: str,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> None:
    if not sim.delete_simulation(get_user_id(user), sim_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")


# ---------------------------------------------------------------------------
# Feature 14: Purchase Affordability Checker
# ---------------------------------------------------------------------------


def get_affordability_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyAffordabilityService:
    return PiggyAffordabilityService(repository=repo, dashboard_service=dash)


@router.post("/affordability/assess", response_model=AffordabilityAssessmentResponse)
def assess_purchase_affordability(
    payload: AffordabilityAssessRequest,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    aff: PiggyAffordabilityService = Depends(get_affordability_service),
) -> AffordabilityAssessmentResponse:
    try:
        return aff.assess(get_user_id(user), payload, reference_date=reference_date)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/affordability/compare", response_model=AffordabilityCompareResponse)
def compare_purchase_affordability(
    payload: AffordabilityCompareRequest,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    aff: PiggyAffordabilityService = Depends(get_affordability_service),
) -> AffordabilityCompareResponse:
    try:
        return aff.compare(
            get_user_id(user),
            payload.scenario_a,
            payload.scenario_b,
            reference_date=reference_date,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# Feature 15: Emergency Fund Tracker
# ---------------------------------------------------------------------------


def get_emergency_fund_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyEmergencyFundService:
    return PiggyEmergencyFundService(repository=repo, dashboard_service=dash)


@router.get("/emergency-fund", response_model=EmergencyFundResponse)
def get_emergency_fund(
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    return ef.get_fund(get_user_id(user))


@router.post("/emergency-fund", response_model=EmergencyFundResponse)
def setup_emergency_fund(
    payload: EmergencyFundSetupRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.setup_fund(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/contributions", response_model=EmergencyFundResponse)
def contribute_emergency_fund(
    payload: EmergencyFundContributionRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.contribute(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/withdrawals", response_model=EmergencyFundResponse)
def withdraw_emergency_fund(
    payload: EmergencyFundWithdrawalRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.withdraw(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/activities/{activity_id}/reverse", response_model=EmergencyFundResponse)
def reverse_emergency_fund_activity(
    activity_id: str,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.reverse_activity(get_user_id(user), activity_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# Feature 16: Financial Journal
# ---------------------------------------------------------------------------


def get_journal_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
) -> PiggyJournalService:
    return PiggyJournalService(repository=repo)


@router.get("/journal/summary", response_model=JournalSummaryResponse)
def get_journal_summary(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalSummaryResponse:
    return jrn.get_summary(get_user_id(user), reference_date=reference_date)


@router.get("/journal", response_model=List[JournalEntryResponse])
def list_journal_entries(
    search: Optional[str] = Query(default=None),
    entry_type: Optional[str] = Query(default=None),
    tag: Optional[str] = Query(default=None),
    include_archived: bool = Query(default=False),
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> List[JournalEntryResponse]:
    return jrn.list_entries(
        get_user_id(user),
        search=search,
        entry_type=entry_type,
        tag=tag,
        include_archived=include_archived,
    )


@router.post("/journal", response_model=JournalEntryResponse, status_code=status.HTTP_201_CREATED)
def create_journal_entry(
    payload: JournalEntryCreate,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    return jrn.create_entry(get_user_id(user), payload)


@router.get("/journal/{entry_id}", response_model=JournalEntryResponse)
def get_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.get_entry(get_user_id(user), entry_id)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.patch("/journal/{entry_id}", response_model=JournalEntryResponse)
def update_journal_entry(
    entry_id: str,
    payload: JournalEntryUpdate,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.update_entry(get_user_id(user), entry_id, payload)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.post("/journal/{entry_id}/archive", response_model=JournalEntryResponse)
def archive_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.set_archived(get_user_id(user), entry_id, True)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.post("/journal/{entry_id}/restore", response_model=JournalEntryResponse)
def restore_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.set_archived(get_user_id(user), entry_id, False)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.delete("/journal/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> None:
    if not jrn.delete_entry(get_user_id(user), entry_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")


@router.patch("/streaks/{streak_id}", response_model=StreakResponse)
def update_streak(
    streak_id: str,
    payload: StreakUpdate,
    user: Any = Depends(get_current_user),
    st: PiggyStreaksService = Depends(get_streaks_service),
) -> StreakResponse:
    try:
        s = st.update_streak(get_user_id(user), streak_id, payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Streak not found")
    return s


# ---------------------------------------------------------------------------
# Feature 12: Financial Health Score
# ---------------------------------------------------------------------------


def get_health_score_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyHealthScoreService:
    return PiggyHealthScoreService(repository=repo, dashboard_service=dash)


@router.get("/health-score", response_model=HealthScoreResponse)
def get_health_score(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> HealthScoreResponse:
    return hs.evaluate_score(get_user_id(user), reference_date=reference_date)


@router.post("/health-score/refresh", response_model=HealthScoreResponse)
def refresh_health_score(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> HealthScoreResponse:
    return hs.evaluate_score(
        get_user_id(user), reference_date=reference_date, persist_snapshot=True
    )


@router.get("/health-score/history", response_model=List[HealthSnapshotSummary])
def get_health_score_history(
    limit: int = Query(default=12, ge=1, le=50),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> List[HealthSnapshotSummary]:
    return hs.get_history(get_user_id(user), limit=limit)


# ---------------------------------------------------------------------------
# Feature 13: What-if Simulator
# ---------------------------------------------------------------------------


def get_simulator_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggySimulatorService:
    return PiggySimulatorService(repository=repo, dashboard_service=dash)


@router.get("/simulations", response_model=List[SimulationResponse])
def list_simulations(
    include_archived: bool = Query(default=False),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> List[SimulationResponse]:
    return sim.list_simulations(get_user_id(user), include_archived=include_archived)


@router.post("/simulations/preview", response_model=SimulationResponse)
def preview_simulation(
    payload: SimulationCreate,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    return sim.preview(get_user_id(user), payload, reference_date=reference_date)


@router.post("/simulations", response_model=SimulationResponse, status_code=status.HTTP_201_CREATED)
def create_simulation(
    payload: SimulationCreate,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    return sim.create_simulation(get_user_id(user), payload, reference_date=reference_date)


@router.post("/simulations/compare", response_model=SimulationCompareResponse)
def compare_simulations(
    payload: SimulationCompareRequest,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationCompareResponse:
    try:
        return sim.compare(get_user_id(user), payload.scenario_a_id, payload.scenario_b_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/simulations/{sim_id}", response_model=SimulationResponse)
def get_simulation(
    sim_id: str,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    s = sim.get_simulation(get_user_id(user), sim_id)
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")
    return s


@router.patch("/simulations/{sim_id}", response_model=SimulationResponse)
def update_simulation(
    sim_id: str,
    payload: SimulationUpdate,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    s = sim.update_simulation(get_user_id(user), sim_id, payload)
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")
    return s


@router.delete("/simulations/{sim_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_simulation(
    sim_id: str,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> None:
    if not sim.delete_simulation(get_user_id(user), sim_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")


# ---------------------------------------------------------------------------
# Feature 14: Purchase Affordability Checker
# ---------------------------------------------------------------------------


def get_affordability_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyAffordabilityService:
    return PiggyAffordabilityService(repository=repo, dashboard_service=dash)


@router.post("/affordability/assess", response_model=AffordabilityAssessmentResponse)
def assess_purchase_affordability(
    payload: AffordabilityAssessRequest,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    aff: PiggyAffordabilityService = Depends(get_affordability_service),
) -> AffordabilityAssessmentResponse:
    try:
        return aff.assess(get_user_id(user), payload, reference_date=reference_date)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/affordability/compare", response_model=AffordabilityCompareResponse)
def compare_purchase_affordability(
    payload: AffordabilityCompareRequest,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    aff: PiggyAffordabilityService = Depends(get_affordability_service),
) -> AffordabilityCompareResponse:
    try:
        return aff.compare(
            get_user_id(user),
            payload.scenario_a,
            payload.scenario_b,
            reference_date=reference_date,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# Feature 15: Emergency Fund Tracker
# ---------------------------------------------------------------------------


def get_emergency_fund_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyEmergencyFundService:
    return PiggyEmergencyFundService(repository=repo, dashboard_service=dash)


@router.get("/emergency-fund", response_model=EmergencyFundResponse)
def get_emergency_fund(
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    return ef.get_fund(get_user_id(user))


@router.post("/emergency-fund", response_model=EmergencyFundResponse)
def setup_emergency_fund(
    payload: EmergencyFundSetupRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.setup_fund(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/contributions", response_model=EmergencyFundResponse)
def contribute_emergency_fund(
    payload: EmergencyFundContributionRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.contribute(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/withdrawals", response_model=EmergencyFundResponse)
def withdraw_emergency_fund(
    payload: EmergencyFundWithdrawalRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.withdraw(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/activities/{activity_id}/reverse", response_model=EmergencyFundResponse)
def reverse_emergency_fund_activity(
    activity_id: str,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.reverse_activity(get_user_id(user), activity_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# Feature 16: Financial Journal
# ---------------------------------------------------------------------------


def get_journal_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
) -> PiggyJournalService:
    return PiggyJournalService(repository=repo)


@router.get("/journal/summary", response_model=JournalSummaryResponse)
def get_journal_summary(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalSummaryResponse:
    return jrn.get_summary(get_user_id(user), reference_date=reference_date)


@router.get("/journal", response_model=List[JournalEntryResponse])
def list_journal_entries(
    search: Optional[str] = Query(default=None),
    entry_type: Optional[str] = Query(default=None),
    tag: Optional[str] = Query(default=None),
    include_archived: bool = Query(default=False),
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> List[JournalEntryResponse]:
    return jrn.list_entries(
        get_user_id(user),
        search=search,
        entry_type=entry_type,
        tag=tag,
        include_archived=include_archived,
    )


@router.post("/journal", response_model=JournalEntryResponse, status_code=status.HTTP_201_CREATED)
def create_journal_entry(
    payload: JournalEntryCreate,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    return jrn.create_entry(get_user_id(user), payload)


@router.get("/journal/{entry_id}", response_model=JournalEntryResponse)
def get_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.get_entry(get_user_id(user), entry_id)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.patch("/journal/{entry_id}", response_model=JournalEntryResponse)
def update_journal_entry(
    entry_id: str,
    payload: JournalEntryUpdate,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.update_entry(get_user_id(user), entry_id, payload)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.post("/journal/{entry_id}/archive", response_model=JournalEntryResponse)
def archive_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.set_archived(get_user_id(user), entry_id, True)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.post("/journal/{entry_id}/restore", response_model=JournalEntryResponse)
def restore_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.set_archived(get_user_id(user), entry_id, False)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.delete("/journal/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> None:
    if not jrn.delete_entry(get_user_id(user), entry_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")


@router.post("/streaks/{streak_id}/pause", response_model=StreakResponse)
def pause_streak(
    streak_id: str,
    user: Any = Depends(get_current_user),
    st: PiggyStreaksService = Depends(get_streaks_service),
) -> StreakResponse:
    try:
        s = st.transition_status(get_user_id(user), streak_id, "PAUSED")
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Streak not found")
    return s


# ---------------------------------------------------------------------------
# Feature 12: Financial Health Score
# ---------------------------------------------------------------------------


def get_health_score_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyHealthScoreService:
    return PiggyHealthScoreService(repository=repo, dashboard_service=dash)


@router.get("/health-score", response_model=HealthScoreResponse)
def get_health_score(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> HealthScoreResponse:
    return hs.evaluate_score(get_user_id(user), reference_date=reference_date)


@router.post("/health-score/refresh", response_model=HealthScoreResponse)
def refresh_health_score(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> HealthScoreResponse:
    return hs.evaluate_score(
        get_user_id(user), reference_date=reference_date, persist_snapshot=True
    )


@router.get("/health-score/history", response_model=List[HealthSnapshotSummary])
def get_health_score_history(
    limit: int = Query(default=12, ge=1, le=50),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> List[HealthSnapshotSummary]:
    return hs.get_history(get_user_id(user), limit=limit)


# ---------------------------------------------------------------------------
# Feature 13: What-if Simulator
# ---------------------------------------------------------------------------


def get_simulator_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggySimulatorService:
    return PiggySimulatorService(repository=repo, dashboard_service=dash)


@router.get("/simulations", response_model=List[SimulationResponse])
def list_simulations(
    include_archived: bool = Query(default=False),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> List[SimulationResponse]:
    return sim.list_simulations(get_user_id(user), include_archived=include_archived)


@router.post("/simulations/preview", response_model=SimulationResponse)
def preview_simulation(
    payload: SimulationCreate,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    return sim.preview(get_user_id(user), payload, reference_date=reference_date)


@router.post("/simulations", response_model=SimulationResponse, status_code=status.HTTP_201_CREATED)
def create_simulation(
    payload: SimulationCreate,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    return sim.create_simulation(get_user_id(user), payload, reference_date=reference_date)


@router.post("/simulations/compare", response_model=SimulationCompareResponse)
def compare_simulations(
    payload: SimulationCompareRequest,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationCompareResponse:
    try:
        return sim.compare(get_user_id(user), payload.scenario_a_id, payload.scenario_b_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/simulations/{sim_id}", response_model=SimulationResponse)
def get_simulation(
    sim_id: str,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    s = sim.get_simulation(get_user_id(user), sim_id)
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")
    return s


@router.patch("/simulations/{sim_id}", response_model=SimulationResponse)
def update_simulation(
    sim_id: str,
    payload: SimulationUpdate,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    s = sim.update_simulation(get_user_id(user), sim_id, payload)
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")
    return s


@router.delete("/simulations/{sim_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_simulation(
    sim_id: str,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> None:
    if not sim.delete_simulation(get_user_id(user), sim_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")


# ---------------------------------------------------------------------------
# Feature 14: Purchase Affordability Checker
# ---------------------------------------------------------------------------


def get_affordability_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyAffordabilityService:
    return PiggyAffordabilityService(repository=repo, dashboard_service=dash)


@router.post("/affordability/assess", response_model=AffordabilityAssessmentResponse)
def assess_purchase_affordability(
    payload: AffordabilityAssessRequest,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    aff: PiggyAffordabilityService = Depends(get_affordability_service),
) -> AffordabilityAssessmentResponse:
    try:
        return aff.assess(get_user_id(user), payload, reference_date=reference_date)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/affordability/compare", response_model=AffordabilityCompareResponse)
def compare_purchase_affordability(
    payload: AffordabilityCompareRequest,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    aff: PiggyAffordabilityService = Depends(get_affordability_service),
) -> AffordabilityCompareResponse:
    try:
        return aff.compare(
            get_user_id(user),
            payload.scenario_a,
            payload.scenario_b,
            reference_date=reference_date,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# Feature 15: Emergency Fund Tracker
# ---------------------------------------------------------------------------


def get_emergency_fund_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyEmergencyFundService:
    return PiggyEmergencyFundService(repository=repo, dashboard_service=dash)


@router.get("/emergency-fund", response_model=EmergencyFundResponse)
def get_emergency_fund(
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    return ef.get_fund(get_user_id(user))


@router.post("/emergency-fund", response_model=EmergencyFundResponse)
def setup_emergency_fund(
    payload: EmergencyFundSetupRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.setup_fund(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/contributions", response_model=EmergencyFundResponse)
def contribute_emergency_fund(
    payload: EmergencyFundContributionRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.contribute(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/withdrawals", response_model=EmergencyFundResponse)
def withdraw_emergency_fund(
    payload: EmergencyFundWithdrawalRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.withdraw(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/activities/{activity_id}/reverse", response_model=EmergencyFundResponse)
def reverse_emergency_fund_activity(
    activity_id: str,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.reverse_activity(get_user_id(user), activity_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# Feature 16: Financial Journal
# ---------------------------------------------------------------------------


def get_journal_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
) -> PiggyJournalService:
    return PiggyJournalService(repository=repo)


@router.get("/journal/summary", response_model=JournalSummaryResponse)
def get_journal_summary(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalSummaryResponse:
    return jrn.get_summary(get_user_id(user), reference_date=reference_date)


@router.get("/journal", response_model=List[JournalEntryResponse])
def list_journal_entries(
    search: Optional[str] = Query(default=None),
    entry_type: Optional[str] = Query(default=None),
    tag: Optional[str] = Query(default=None),
    include_archived: bool = Query(default=False),
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> List[JournalEntryResponse]:
    return jrn.list_entries(
        get_user_id(user),
        search=search,
        entry_type=entry_type,
        tag=tag,
        include_archived=include_archived,
    )


@router.post("/journal", response_model=JournalEntryResponse, status_code=status.HTTP_201_CREATED)
def create_journal_entry(
    payload: JournalEntryCreate,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    return jrn.create_entry(get_user_id(user), payload)


@router.get("/journal/{entry_id}", response_model=JournalEntryResponse)
def get_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.get_entry(get_user_id(user), entry_id)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.patch("/journal/{entry_id}", response_model=JournalEntryResponse)
def update_journal_entry(
    entry_id: str,
    payload: JournalEntryUpdate,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.update_entry(get_user_id(user), entry_id, payload)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.post("/journal/{entry_id}/archive", response_model=JournalEntryResponse)
def archive_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.set_archived(get_user_id(user), entry_id, True)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.post("/journal/{entry_id}/restore", response_model=JournalEntryResponse)
def restore_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.set_archived(get_user_id(user), entry_id, False)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.delete("/journal/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> None:
    if not jrn.delete_entry(get_user_id(user), entry_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")


@router.post("/streaks/{streak_id}/resume", response_model=StreakResponse)
def resume_streak(
    streak_id: str,
    user: Any = Depends(get_current_user),
    st: PiggyStreaksService = Depends(get_streaks_service),
) -> StreakResponse:
    try:
        s = st.transition_status(get_user_id(user), streak_id, "ACTIVE")
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Streak not found")
    return s


# ---------------------------------------------------------------------------
# Feature 12: Financial Health Score
# ---------------------------------------------------------------------------


def get_health_score_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyHealthScoreService:
    return PiggyHealthScoreService(repository=repo, dashboard_service=dash)


@router.get("/health-score", response_model=HealthScoreResponse)
def get_health_score(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> HealthScoreResponse:
    return hs.evaluate_score(get_user_id(user), reference_date=reference_date)


@router.post("/health-score/refresh", response_model=HealthScoreResponse)
def refresh_health_score(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> HealthScoreResponse:
    return hs.evaluate_score(
        get_user_id(user), reference_date=reference_date, persist_snapshot=True
    )


@router.get("/health-score/history", response_model=List[HealthSnapshotSummary])
def get_health_score_history(
    limit: int = Query(default=12, ge=1, le=50),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> List[HealthSnapshotSummary]:
    return hs.get_history(get_user_id(user), limit=limit)


# ---------------------------------------------------------------------------
# Feature 13: What-if Simulator
# ---------------------------------------------------------------------------


def get_simulator_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggySimulatorService:
    return PiggySimulatorService(repository=repo, dashboard_service=dash)


@router.get("/simulations", response_model=List[SimulationResponse])
def list_simulations(
    include_archived: bool = Query(default=False),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> List[SimulationResponse]:
    return sim.list_simulations(get_user_id(user), include_archived=include_archived)


@router.post("/simulations/preview", response_model=SimulationResponse)
def preview_simulation(
    payload: SimulationCreate,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    return sim.preview(get_user_id(user), payload, reference_date=reference_date)


@router.post("/simulations", response_model=SimulationResponse, status_code=status.HTTP_201_CREATED)
def create_simulation(
    payload: SimulationCreate,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    return sim.create_simulation(get_user_id(user), payload, reference_date=reference_date)


@router.post("/simulations/compare", response_model=SimulationCompareResponse)
def compare_simulations(
    payload: SimulationCompareRequest,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationCompareResponse:
    try:
        return sim.compare(get_user_id(user), payload.scenario_a_id, payload.scenario_b_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/simulations/{sim_id}", response_model=SimulationResponse)
def get_simulation(
    sim_id: str,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    s = sim.get_simulation(get_user_id(user), sim_id)
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")
    return s


@router.patch("/simulations/{sim_id}", response_model=SimulationResponse)
def update_simulation(
    sim_id: str,
    payload: SimulationUpdate,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    s = sim.update_simulation(get_user_id(user), sim_id, payload)
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")
    return s


@router.delete("/simulations/{sim_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_simulation(
    sim_id: str,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> None:
    if not sim.delete_simulation(get_user_id(user), sim_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")


# ---------------------------------------------------------------------------
# Feature 14: Purchase Affordability Checker
# ---------------------------------------------------------------------------


def get_affordability_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyAffordabilityService:
    return PiggyAffordabilityService(repository=repo, dashboard_service=dash)


@router.post("/affordability/assess", response_model=AffordabilityAssessmentResponse)
def assess_purchase_affordability(
    payload: AffordabilityAssessRequest,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    aff: PiggyAffordabilityService = Depends(get_affordability_service),
) -> AffordabilityAssessmentResponse:
    try:
        return aff.assess(get_user_id(user), payload, reference_date=reference_date)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/affordability/compare", response_model=AffordabilityCompareResponse)
def compare_purchase_affordability(
    payload: AffordabilityCompareRequest,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    aff: PiggyAffordabilityService = Depends(get_affordability_service),
) -> AffordabilityCompareResponse:
    try:
        return aff.compare(
            get_user_id(user),
            payload.scenario_a,
            payload.scenario_b,
            reference_date=reference_date,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# Feature 15: Emergency Fund Tracker
# ---------------------------------------------------------------------------


def get_emergency_fund_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyEmergencyFundService:
    return PiggyEmergencyFundService(repository=repo, dashboard_service=dash)


@router.get("/emergency-fund", response_model=EmergencyFundResponse)
def get_emergency_fund(
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    return ef.get_fund(get_user_id(user))


@router.post("/emergency-fund", response_model=EmergencyFundResponse)
def setup_emergency_fund(
    payload: EmergencyFundSetupRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.setup_fund(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/contributions", response_model=EmergencyFundResponse)
def contribute_emergency_fund(
    payload: EmergencyFundContributionRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.contribute(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/withdrawals", response_model=EmergencyFundResponse)
def withdraw_emergency_fund(
    payload: EmergencyFundWithdrawalRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.withdraw(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/activities/{activity_id}/reverse", response_model=EmergencyFundResponse)
def reverse_emergency_fund_activity(
    activity_id: str,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.reverse_activity(get_user_id(user), activity_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# Feature 16: Financial Journal
# ---------------------------------------------------------------------------


def get_journal_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
) -> PiggyJournalService:
    return PiggyJournalService(repository=repo)


@router.get("/journal/summary", response_model=JournalSummaryResponse)
def get_journal_summary(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalSummaryResponse:
    return jrn.get_summary(get_user_id(user), reference_date=reference_date)


@router.get("/journal", response_model=List[JournalEntryResponse])
def list_journal_entries(
    search: Optional[str] = Query(default=None),
    entry_type: Optional[str] = Query(default=None),
    tag: Optional[str] = Query(default=None),
    include_archived: bool = Query(default=False),
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> List[JournalEntryResponse]:
    return jrn.list_entries(
        get_user_id(user),
        search=search,
        entry_type=entry_type,
        tag=tag,
        include_archived=include_archived,
    )


@router.post("/journal", response_model=JournalEntryResponse, status_code=status.HTTP_201_CREATED)
def create_journal_entry(
    payload: JournalEntryCreate,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    return jrn.create_entry(get_user_id(user), payload)


@router.get("/journal/{entry_id}", response_model=JournalEntryResponse)
def get_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.get_entry(get_user_id(user), entry_id)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.patch("/journal/{entry_id}", response_model=JournalEntryResponse)
def update_journal_entry(
    entry_id: str,
    payload: JournalEntryUpdate,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.update_entry(get_user_id(user), entry_id, payload)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.post("/journal/{entry_id}/archive", response_model=JournalEntryResponse)
def archive_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.set_archived(get_user_id(user), entry_id, True)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.post("/journal/{entry_id}/restore", response_model=JournalEntryResponse)
def restore_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.set_archived(get_user_id(user), entry_id, False)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.delete("/journal/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> None:
    if not jrn.delete_entry(get_user_id(user), entry_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")


@router.post("/streaks/{streak_id}/end", response_model=StreakResponse)
def end_streak(
    streak_id: str,
    user: Any = Depends(get_current_user),
    st: PiggyStreaksService = Depends(get_streaks_service),
) -> StreakResponse:
    try:
        s = st.transition_status(get_user_id(user), streak_id, "ENDED")
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Streak not found")
    return s


# ---------------------------------------------------------------------------
# Feature 12: Financial Health Score
# ---------------------------------------------------------------------------


def get_health_score_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyHealthScoreService:
    return PiggyHealthScoreService(repository=repo, dashboard_service=dash)


@router.get("/health-score", response_model=HealthScoreResponse)
def get_health_score(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> HealthScoreResponse:
    return hs.evaluate_score(get_user_id(user), reference_date=reference_date)


@router.post("/health-score/refresh", response_model=HealthScoreResponse)
def refresh_health_score(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> HealthScoreResponse:
    return hs.evaluate_score(
        get_user_id(user), reference_date=reference_date, persist_snapshot=True
    )


@router.get("/health-score/history", response_model=List[HealthSnapshotSummary])
def get_health_score_history(
    limit: int = Query(default=12, ge=1, le=50),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> List[HealthSnapshotSummary]:
    return hs.get_history(get_user_id(user), limit=limit)


# ---------------------------------------------------------------------------
# Feature 13: What-if Simulator
# ---------------------------------------------------------------------------


def get_simulator_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggySimulatorService:
    return PiggySimulatorService(repository=repo, dashboard_service=dash)


@router.get("/simulations", response_model=List[SimulationResponse])
def list_simulations(
    include_archived: bool = Query(default=False),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> List[SimulationResponse]:
    return sim.list_simulations(get_user_id(user), include_archived=include_archived)


@router.post("/simulations/preview", response_model=SimulationResponse)
def preview_simulation(
    payload: SimulationCreate,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    return sim.preview(get_user_id(user), payload, reference_date=reference_date)


@router.post("/simulations", response_model=SimulationResponse, status_code=status.HTTP_201_CREATED)
def create_simulation(
    payload: SimulationCreate,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    return sim.create_simulation(get_user_id(user), payload, reference_date=reference_date)


@router.post("/simulations/compare", response_model=SimulationCompareResponse)
def compare_simulations(
    payload: SimulationCompareRequest,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationCompareResponse:
    try:
        return sim.compare(get_user_id(user), payload.scenario_a_id, payload.scenario_b_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/simulations/{sim_id}", response_model=SimulationResponse)
def get_simulation(
    sim_id: str,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    s = sim.get_simulation(get_user_id(user), sim_id)
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")
    return s


@router.patch("/simulations/{sim_id}", response_model=SimulationResponse)
def update_simulation(
    sim_id: str,
    payload: SimulationUpdate,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    s = sim.update_simulation(get_user_id(user), sim_id, payload)
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")
    return s


@router.delete("/simulations/{sim_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_simulation(
    sim_id: str,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> None:
    if not sim.delete_simulation(get_user_id(user), sim_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")


# ---------------------------------------------------------------------------
# Feature 14: Purchase Affordability Checker
# ---------------------------------------------------------------------------


def get_affordability_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyAffordabilityService:
    return PiggyAffordabilityService(repository=repo, dashboard_service=dash)


@router.post("/affordability/assess", response_model=AffordabilityAssessmentResponse)
def assess_purchase_affordability(
    payload: AffordabilityAssessRequest,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    aff: PiggyAffordabilityService = Depends(get_affordability_service),
) -> AffordabilityAssessmentResponse:
    try:
        return aff.assess(get_user_id(user), payload, reference_date=reference_date)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/affordability/compare", response_model=AffordabilityCompareResponse)
def compare_purchase_affordability(
    payload: AffordabilityCompareRequest,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    aff: PiggyAffordabilityService = Depends(get_affordability_service),
) -> AffordabilityCompareResponse:
    try:
        return aff.compare(
            get_user_id(user),
            payload.scenario_a,
            payload.scenario_b,
            reference_date=reference_date,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# Feature 15: Emergency Fund Tracker
# ---------------------------------------------------------------------------


def get_emergency_fund_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyEmergencyFundService:
    return PiggyEmergencyFundService(repository=repo, dashboard_service=dash)


@router.get("/emergency-fund", response_model=EmergencyFundResponse)
def get_emergency_fund(
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    return ef.get_fund(get_user_id(user))


@router.post("/emergency-fund", response_model=EmergencyFundResponse)
def setup_emergency_fund(
    payload: EmergencyFundSetupRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.setup_fund(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/contributions", response_model=EmergencyFundResponse)
def contribute_emergency_fund(
    payload: EmergencyFundContributionRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.contribute(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/withdrawals", response_model=EmergencyFundResponse)
def withdraw_emergency_fund(
    payload: EmergencyFundWithdrawalRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.withdraw(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/activities/{activity_id}/reverse", response_model=EmergencyFundResponse)
def reverse_emergency_fund_activity(
    activity_id: str,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.reverse_activity(get_user_id(user), activity_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# Feature 16: Financial Journal
# ---------------------------------------------------------------------------


def get_journal_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
) -> PiggyJournalService:
    return PiggyJournalService(repository=repo)


@router.get("/journal/summary", response_model=JournalSummaryResponse)
def get_journal_summary(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalSummaryResponse:
    return jrn.get_summary(get_user_id(user), reference_date=reference_date)


@router.get("/journal", response_model=List[JournalEntryResponse])
def list_journal_entries(
    search: Optional[str] = Query(default=None),
    entry_type: Optional[str] = Query(default=None),
    tag: Optional[str] = Query(default=None),
    include_archived: bool = Query(default=False),
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> List[JournalEntryResponse]:
    return jrn.list_entries(
        get_user_id(user),
        search=search,
        entry_type=entry_type,
        tag=tag,
        include_archived=include_archived,
    )


@router.post("/journal", response_model=JournalEntryResponse, status_code=status.HTTP_201_CREATED)
def create_journal_entry(
    payload: JournalEntryCreate,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    return jrn.create_entry(get_user_id(user), payload)


@router.get("/journal/{entry_id}", response_model=JournalEntryResponse)
def get_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.get_entry(get_user_id(user), entry_id)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.patch("/journal/{entry_id}", response_model=JournalEntryResponse)
def update_journal_entry(
    entry_id: str,
    payload: JournalEntryUpdate,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.update_entry(get_user_id(user), entry_id, payload)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.post("/journal/{entry_id}/archive", response_model=JournalEntryResponse)
def archive_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.set_archived(get_user_id(user), entry_id, True)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.post("/journal/{entry_id}/restore", response_model=JournalEntryResponse)
def restore_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.set_archived(get_user_id(user), entry_id, False)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.delete("/journal/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> None:
    if not jrn.delete_entry(get_user_id(user), entry_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")


@router.post("/challenges/{challenge_id}/resume", response_model=ChallengeResponse)
def resume_challenge(
    challenge_id: str,
    user: Any = Depends(get_current_user),
    ch: PiggyChallengesService = Depends(get_challenges_service),
) -> ChallengeResponse:
    try:
        c = ch.transition_status(get_user_id(user), challenge_id, "ACTIVE")
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    if not c:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Challenge not found")
    return c


# ---------------------------------------------------------------------------
# Feature 11: Savings Streaks
# ---------------------------------------------------------------------------


def get_streaks_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
) -> PiggyStreaksService:
    return PiggyStreaksService(repository=repo)


@router.get("/streaks", response_model=List[StreakResponse])
def list_streaks(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    st: PiggyStreaksService = Depends(get_streaks_service),
) -> List[StreakResponse]:
    return st.list_streaks(
        get_user_id(user), status=status_filter, reference_date=reference_date
    )


@router.post("/streaks", response_model=StreakResponse, status_code=status.HTTP_201_CREATED)
def create_streak(
    payload: StreakCreate,
    user: Any = Depends(get_current_user),
    st: PiggyStreaksService = Depends(get_streaks_service),
) -> StreakResponse:
    try:
        return st.create_streak(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.get("/streaks/{streak_id}", response_model=StreakResponse)
def get_streak(
    streak_id: str,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    st: PiggyStreaksService = Depends(get_streaks_service),
) -> StreakResponse:
    s = st.get_streak(get_user_id(user), streak_id, reference_date=reference_date)
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Streak not found")
    return s


# ---------------------------------------------------------------------------
# Feature 12: Financial Health Score
# ---------------------------------------------------------------------------


def get_health_score_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyHealthScoreService:
    return PiggyHealthScoreService(repository=repo, dashboard_service=dash)


@router.get("/health-score", response_model=HealthScoreResponse)
def get_health_score(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> HealthScoreResponse:
    return hs.evaluate_score(get_user_id(user), reference_date=reference_date)


@router.post("/health-score/refresh", response_model=HealthScoreResponse)
def refresh_health_score(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> HealthScoreResponse:
    return hs.evaluate_score(
        get_user_id(user), reference_date=reference_date, persist_snapshot=True
    )


@router.get("/health-score/history", response_model=List[HealthSnapshotSummary])
def get_health_score_history(
    limit: int = Query(default=12, ge=1, le=50),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> List[HealthSnapshotSummary]:
    return hs.get_history(get_user_id(user), limit=limit)


# ---------------------------------------------------------------------------
# Feature 13: What-if Simulator
# ---------------------------------------------------------------------------


def get_simulator_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggySimulatorService:
    return PiggySimulatorService(repository=repo, dashboard_service=dash)


@router.get("/simulations", response_model=List[SimulationResponse])
def list_simulations(
    include_archived: bool = Query(default=False),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> List[SimulationResponse]:
    return sim.list_simulations(get_user_id(user), include_archived=include_archived)


@router.post("/simulations/preview", response_model=SimulationResponse)
def preview_simulation(
    payload: SimulationCreate,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    return sim.preview(get_user_id(user), payload, reference_date=reference_date)


@router.post("/simulations", response_model=SimulationResponse, status_code=status.HTTP_201_CREATED)
def create_simulation(
    payload: SimulationCreate,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    return sim.create_simulation(get_user_id(user), payload, reference_date=reference_date)


@router.post("/simulations/compare", response_model=SimulationCompareResponse)
def compare_simulations(
    payload: SimulationCompareRequest,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationCompareResponse:
    try:
        return sim.compare(get_user_id(user), payload.scenario_a_id, payload.scenario_b_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/simulations/{sim_id}", response_model=SimulationResponse)
def get_simulation(
    sim_id: str,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    s = sim.get_simulation(get_user_id(user), sim_id)
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")
    return s


@router.patch("/simulations/{sim_id}", response_model=SimulationResponse)
def update_simulation(
    sim_id: str,
    payload: SimulationUpdate,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    s = sim.update_simulation(get_user_id(user), sim_id, payload)
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")
    return s


@router.delete("/simulations/{sim_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_simulation(
    sim_id: str,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> None:
    if not sim.delete_simulation(get_user_id(user), sim_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")


# ---------------------------------------------------------------------------
# Feature 14: Purchase Affordability Checker
# ---------------------------------------------------------------------------


def get_affordability_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyAffordabilityService:
    return PiggyAffordabilityService(repository=repo, dashboard_service=dash)


@router.post("/affordability/assess", response_model=AffordabilityAssessmentResponse)
def assess_purchase_affordability(
    payload: AffordabilityAssessRequest,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    aff: PiggyAffordabilityService = Depends(get_affordability_service),
) -> AffordabilityAssessmentResponse:
    try:
        return aff.assess(get_user_id(user), payload, reference_date=reference_date)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/affordability/compare", response_model=AffordabilityCompareResponse)
def compare_purchase_affordability(
    payload: AffordabilityCompareRequest,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    aff: PiggyAffordabilityService = Depends(get_affordability_service),
) -> AffordabilityCompareResponse:
    try:
        return aff.compare(
            get_user_id(user),
            payload.scenario_a,
            payload.scenario_b,
            reference_date=reference_date,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# Feature 15: Emergency Fund Tracker
# ---------------------------------------------------------------------------


def get_emergency_fund_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyEmergencyFundService:
    return PiggyEmergencyFundService(repository=repo, dashboard_service=dash)


@router.get("/emergency-fund", response_model=EmergencyFundResponse)
def get_emergency_fund(
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    return ef.get_fund(get_user_id(user))


@router.post("/emergency-fund", response_model=EmergencyFundResponse)
def setup_emergency_fund(
    payload: EmergencyFundSetupRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.setup_fund(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/contributions", response_model=EmergencyFundResponse)
def contribute_emergency_fund(
    payload: EmergencyFundContributionRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.contribute(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/withdrawals", response_model=EmergencyFundResponse)
def withdraw_emergency_fund(
    payload: EmergencyFundWithdrawalRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.withdraw(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/activities/{activity_id}/reverse", response_model=EmergencyFundResponse)
def reverse_emergency_fund_activity(
    activity_id: str,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.reverse_activity(get_user_id(user), activity_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# Feature 16: Financial Journal
# ---------------------------------------------------------------------------


def get_journal_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
) -> PiggyJournalService:
    return PiggyJournalService(repository=repo)


@router.get("/journal/summary", response_model=JournalSummaryResponse)
def get_journal_summary(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalSummaryResponse:
    return jrn.get_summary(get_user_id(user), reference_date=reference_date)


@router.get("/journal", response_model=List[JournalEntryResponse])
def list_journal_entries(
    search: Optional[str] = Query(default=None),
    entry_type: Optional[str] = Query(default=None),
    tag: Optional[str] = Query(default=None),
    include_archived: bool = Query(default=False),
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> List[JournalEntryResponse]:
    return jrn.list_entries(
        get_user_id(user),
        search=search,
        entry_type=entry_type,
        tag=tag,
        include_archived=include_archived,
    )


@router.post("/journal", response_model=JournalEntryResponse, status_code=status.HTTP_201_CREATED)
def create_journal_entry(
    payload: JournalEntryCreate,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    return jrn.create_entry(get_user_id(user), payload)


@router.get("/journal/{entry_id}", response_model=JournalEntryResponse)
def get_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.get_entry(get_user_id(user), entry_id)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.patch("/journal/{entry_id}", response_model=JournalEntryResponse)
def update_journal_entry(
    entry_id: str,
    payload: JournalEntryUpdate,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.update_entry(get_user_id(user), entry_id, payload)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.post("/journal/{entry_id}/archive", response_model=JournalEntryResponse)
def archive_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.set_archived(get_user_id(user), entry_id, True)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.post("/journal/{entry_id}/restore", response_model=JournalEntryResponse)
def restore_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.set_archived(get_user_id(user), entry_id, False)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.delete("/journal/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> None:
    if not jrn.delete_entry(get_user_id(user), entry_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")


@router.patch("/streaks/{streak_id}", response_model=StreakResponse)
def update_streak(
    streak_id: str,
    payload: StreakUpdate,
    user: Any = Depends(get_current_user),
    st: PiggyStreaksService = Depends(get_streaks_service),
) -> StreakResponse:
    try:
        s = st.update_streak(get_user_id(user), streak_id, payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Streak not found")
    return s


# ---------------------------------------------------------------------------
# Feature 12: Financial Health Score
# ---------------------------------------------------------------------------


def get_health_score_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyHealthScoreService:
    return PiggyHealthScoreService(repository=repo, dashboard_service=dash)


@router.get("/health-score", response_model=HealthScoreResponse)
def get_health_score(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> HealthScoreResponse:
    return hs.evaluate_score(get_user_id(user), reference_date=reference_date)


@router.post("/health-score/refresh", response_model=HealthScoreResponse)
def refresh_health_score(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> HealthScoreResponse:
    return hs.evaluate_score(
        get_user_id(user), reference_date=reference_date, persist_snapshot=True
    )


@router.get("/health-score/history", response_model=List[HealthSnapshotSummary])
def get_health_score_history(
    limit: int = Query(default=12, ge=1, le=50),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> List[HealthSnapshotSummary]:
    return hs.get_history(get_user_id(user), limit=limit)


# ---------------------------------------------------------------------------
# Feature 13: What-if Simulator
# ---------------------------------------------------------------------------


def get_simulator_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggySimulatorService:
    return PiggySimulatorService(repository=repo, dashboard_service=dash)


@router.get("/simulations", response_model=List[SimulationResponse])
def list_simulations(
    include_archived: bool = Query(default=False),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> List[SimulationResponse]:
    return sim.list_simulations(get_user_id(user), include_archived=include_archived)


@router.post("/simulations/preview", response_model=SimulationResponse)
def preview_simulation(
    payload: SimulationCreate,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    return sim.preview(get_user_id(user), payload, reference_date=reference_date)


@router.post("/simulations", response_model=SimulationResponse, status_code=status.HTTP_201_CREATED)
def create_simulation(
    payload: SimulationCreate,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    return sim.create_simulation(get_user_id(user), payload, reference_date=reference_date)


@router.post("/simulations/compare", response_model=SimulationCompareResponse)
def compare_simulations(
    payload: SimulationCompareRequest,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationCompareResponse:
    try:
        return sim.compare(get_user_id(user), payload.scenario_a_id, payload.scenario_b_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/simulations/{sim_id}", response_model=SimulationResponse)
def get_simulation(
    sim_id: str,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    s = sim.get_simulation(get_user_id(user), sim_id)
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")
    return s


@router.patch("/simulations/{sim_id}", response_model=SimulationResponse)
def update_simulation(
    sim_id: str,
    payload: SimulationUpdate,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    s = sim.update_simulation(get_user_id(user), sim_id, payload)
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")
    return s


@router.delete("/simulations/{sim_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_simulation(
    sim_id: str,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> None:
    if not sim.delete_simulation(get_user_id(user), sim_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")


# ---------------------------------------------------------------------------
# Feature 14: Purchase Affordability Checker
# ---------------------------------------------------------------------------


def get_affordability_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyAffordabilityService:
    return PiggyAffordabilityService(repository=repo, dashboard_service=dash)


@router.post("/affordability/assess", response_model=AffordabilityAssessmentResponse)
def assess_purchase_affordability(
    payload: AffordabilityAssessRequest,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    aff: PiggyAffordabilityService = Depends(get_affordability_service),
) -> AffordabilityAssessmentResponse:
    try:
        return aff.assess(get_user_id(user), payload, reference_date=reference_date)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/affordability/compare", response_model=AffordabilityCompareResponse)
def compare_purchase_affordability(
    payload: AffordabilityCompareRequest,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    aff: PiggyAffordabilityService = Depends(get_affordability_service),
) -> AffordabilityCompareResponse:
    try:
        return aff.compare(
            get_user_id(user),
            payload.scenario_a,
            payload.scenario_b,
            reference_date=reference_date,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# Feature 15: Emergency Fund Tracker
# ---------------------------------------------------------------------------


def get_emergency_fund_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyEmergencyFundService:
    return PiggyEmergencyFundService(repository=repo, dashboard_service=dash)


@router.get("/emergency-fund", response_model=EmergencyFundResponse)
def get_emergency_fund(
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    return ef.get_fund(get_user_id(user))


@router.post("/emergency-fund", response_model=EmergencyFundResponse)
def setup_emergency_fund(
    payload: EmergencyFundSetupRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.setup_fund(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/contributions", response_model=EmergencyFundResponse)
def contribute_emergency_fund(
    payload: EmergencyFundContributionRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.contribute(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/withdrawals", response_model=EmergencyFundResponse)
def withdraw_emergency_fund(
    payload: EmergencyFundWithdrawalRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.withdraw(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/activities/{activity_id}/reverse", response_model=EmergencyFundResponse)
def reverse_emergency_fund_activity(
    activity_id: str,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.reverse_activity(get_user_id(user), activity_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# Feature 16: Financial Journal
# ---------------------------------------------------------------------------


def get_journal_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
) -> PiggyJournalService:
    return PiggyJournalService(repository=repo)


@router.get("/journal/summary", response_model=JournalSummaryResponse)
def get_journal_summary(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalSummaryResponse:
    return jrn.get_summary(get_user_id(user), reference_date=reference_date)


@router.get("/journal", response_model=List[JournalEntryResponse])
def list_journal_entries(
    search: Optional[str] = Query(default=None),
    entry_type: Optional[str] = Query(default=None),
    tag: Optional[str] = Query(default=None),
    include_archived: bool = Query(default=False),
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> List[JournalEntryResponse]:
    return jrn.list_entries(
        get_user_id(user),
        search=search,
        entry_type=entry_type,
        tag=tag,
        include_archived=include_archived,
    )


@router.post("/journal", response_model=JournalEntryResponse, status_code=status.HTTP_201_CREATED)
def create_journal_entry(
    payload: JournalEntryCreate,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    return jrn.create_entry(get_user_id(user), payload)


@router.get("/journal/{entry_id}", response_model=JournalEntryResponse)
def get_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.get_entry(get_user_id(user), entry_id)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.patch("/journal/{entry_id}", response_model=JournalEntryResponse)
def update_journal_entry(
    entry_id: str,
    payload: JournalEntryUpdate,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.update_entry(get_user_id(user), entry_id, payload)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.post("/journal/{entry_id}/archive", response_model=JournalEntryResponse)
def archive_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.set_archived(get_user_id(user), entry_id, True)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.post("/journal/{entry_id}/restore", response_model=JournalEntryResponse)
def restore_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.set_archived(get_user_id(user), entry_id, False)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.delete("/journal/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> None:
    if not jrn.delete_entry(get_user_id(user), entry_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")


@router.post("/streaks/{streak_id}/pause", response_model=StreakResponse)
def pause_streak(
    streak_id: str,
    user: Any = Depends(get_current_user),
    st: PiggyStreaksService = Depends(get_streaks_service),
) -> StreakResponse:
    try:
        s = st.transition_status(get_user_id(user), streak_id, "PAUSED")
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Streak not found")
    return s


# ---------------------------------------------------------------------------
# Feature 12: Financial Health Score
# ---------------------------------------------------------------------------


def get_health_score_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyHealthScoreService:
    return PiggyHealthScoreService(repository=repo, dashboard_service=dash)


@router.get("/health-score", response_model=HealthScoreResponse)
def get_health_score(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> HealthScoreResponse:
    return hs.evaluate_score(get_user_id(user), reference_date=reference_date)


@router.post("/health-score/refresh", response_model=HealthScoreResponse)
def refresh_health_score(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> HealthScoreResponse:
    return hs.evaluate_score(
        get_user_id(user), reference_date=reference_date, persist_snapshot=True
    )


@router.get("/health-score/history", response_model=List[HealthSnapshotSummary])
def get_health_score_history(
    limit: int = Query(default=12, ge=1, le=50),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> List[HealthSnapshotSummary]:
    return hs.get_history(get_user_id(user), limit=limit)


# ---------------------------------------------------------------------------
# Feature 13: What-if Simulator
# ---------------------------------------------------------------------------


def get_simulator_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggySimulatorService:
    return PiggySimulatorService(repository=repo, dashboard_service=dash)


@router.get("/simulations", response_model=List[SimulationResponse])
def list_simulations(
    include_archived: bool = Query(default=False),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> List[SimulationResponse]:
    return sim.list_simulations(get_user_id(user), include_archived=include_archived)


@router.post("/simulations/preview", response_model=SimulationResponse)
def preview_simulation(
    payload: SimulationCreate,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    return sim.preview(get_user_id(user), payload, reference_date=reference_date)


@router.post("/simulations", response_model=SimulationResponse, status_code=status.HTTP_201_CREATED)
def create_simulation(
    payload: SimulationCreate,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    return sim.create_simulation(get_user_id(user), payload, reference_date=reference_date)


@router.post("/simulations/compare", response_model=SimulationCompareResponse)
def compare_simulations(
    payload: SimulationCompareRequest,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationCompareResponse:
    try:
        return sim.compare(get_user_id(user), payload.scenario_a_id, payload.scenario_b_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/simulations/{sim_id}", response_model=SimulationResponse)
def get_simulation(
    sim_id: str,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    s = sim.get_simulation(get_user_id(user), sim_id)
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")
    return s


@router.patch("/simulations/{sim_id}", response_model=SimulationResponse)
def update_simulation(
    sim_id: str,
    payload: SimulationUpdate,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    s = sim.update_simulation(get_user_id(user), sim_id, payload)
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")
    return s


@router.delete("/simulations/{sim_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_simulation(
    sim_id: str,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> None:
    if not sim.delete_simulation(get_user_id(user), sim_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")


# ---------------------------------------------------------------------------
# Feature 14: Purchase Affordability Checker
# ---------------------------------------------------------------------------


def get_affordability_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyAffordabilityService:
    return PiggyAffordabilityService(repository=repo, dashboard_service=dash)


@router.post("/affordability/assess", response_model=AffordabilityAssessmentResponse)
def assess_purchase_affordability(
    payload: AffordabilityAssessRequest,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    aff: PiggyAffordabilityService = Depends(get_affordability_service),
) -> AffordabilityAssessmentResponse:
    try:
        return aff.assess(get_user_id(user), payload, reference_date=reference_date)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/affordability/compare", response_model=AffordabilityCompareResponse)
def compare_purchase_affordability(
    payload: AffordabilityCompareRequest,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    aff: PiggyAffordabilityService = Depends(get_affordability_service),
) -> AffordabilityCompareResponse:
    try:
        return aff.compare(
            get_user_id(user),
            payload.scenario_a,
            payload.scenario_b,
            reference_date=reference_date,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# Feature 15: Emergency Fund Tracker
# ---------------------------------------------------------------------------


def get_emergency_fund_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyEmergencyFundService:
    return PiggyEmergencyFundService(repository=repo, dashboard_service=dash)


@router.get("/emergency-fund", response_model=EmergencyFundResponse)
def get_emergency_fund(
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    return ef.get_fund(get_user_id(user))


@router.post("/emergency-fund", response_model=EmergencyFundResponse)
def setup_emergency_fund(
    payload: EmergencyFundSetupRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.setup_fund(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/contributions", response_model=EmergencyFundResponse)
def contribute_emergency_fund(
    payload: EmergencyFundContributionRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.contribute(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/withdrawals", response_model=EmergencyFundResponse)
def withdraw_emergency_fund(
    payload: EmergencyFundWithdrawalRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.withdraw(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/activities/{activity_id}/reverse", response_model=EmergencyFundResponse)
def reverse_emergency_fund_activity(
    activity_id: str,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.reverse_activity(get_user_id(user), activity_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# Feature 16: Financial Journal
# ---------------------------------------------------------------------------


def get_journal_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
) -> PiggyJournalService:
    return PiggyJournalService(repository=repo)


@router.get("/journal/summary", response_model=JournalSummaryResponse)
def get_journal_summary(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalSummaryResponse:
    return jrn.get_summary(get_user_id(user), reference_date=reference_date)


@router.get("/journal", response_model=List[JournalEntryResponse])
def list_journal_entries(
    search: Optional[str] = Query(default=None),
    entry_type: Optional[str] = Query(default=None),
    tag: Optional[str] = Query(default=None),
    include_archived: bool = Query(default=False),
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> List[JournalEntryResponse]:
    return jrn.list_entries(
        get_user_id(user),
        search=search,
        entry_type=entry_type,
        tag=tag,
        include_archived=include_archived,
    )


@router.post("/journal", response_model=JournalEntryResponse, status_code=status.HTTP_201_CREATED)
def create_journal_entry(
    payload: JournalEntryCreate,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    return jrn.create_entry(get_user_id(user), payload)


@router.get("/journal/{entry_id}", response_model=JournalEntryResponse)
def get_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.get_entry(get_user_id(user), entry_id)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.patch("/journal/{entry_id}", response_model=JournalEntryResponse)
def update_journal_entry(
    entry_id: str,
    payload: JournalEntryUpdate,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.update_entry(get_user_id(user), entry_id, payload)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.post("/journal/{entry_id}/archive", response_model=JournalEntryResponse)
def archive_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.set_archived(get_user_id(user), entry_id, True)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.post("/journal/{entry_id}/restore", response_model=JournalEntryResponse)
def restore_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.set_archived(get_user_id(user), entry_id, False)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.delete("/journal/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> None:
    if not jrn.delete_entry(get_user_id(user), entry_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")


@router.post("/streaks/{streak_id}/resume", response_model=StreakResponse)
def resume_streak(
    streak_id: str,
    user: Any = Depends(get_current_user),
    st: PiggyStreaksService = Depends(get_streaks_service),
) -> StreakResponse:
    try:
        s = st.transition_status(get_user_id(user), streak_id, "ACTIVE")
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Streak not found")
    return s


# ---------------------------------------------------------------------------
# Feature 12: Financial Health Score
# ---------------------------------------------------------------------------


def get_health_score_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyHealthScoreService:
    return PiggyHealthScoreService(repository=repo, dashboard_service=dash)


@router.get("/health-score", response_model=HealthScoreResponse)
def get_health_score(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> HealthScoreResponse:
    return hs.evaluate_score(get_user_id(user), reference_date=reference_date)


@router.post("/health-score/refresh", response_model=HealthScoreResponse)
def refresh_health_score(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> HealthScoreResponse:
    return hs.evaluate_score(
        get_user_id(user), reference_date=reference_date, persist_snapshot=True
    )


@router.get("/health-score/history", response_model=List[HealthSnapshotSummary])
def get_health_score_history(
    limit: int = Query(default=12, ge=1, le=50),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> List[HealthSnapshotSummary]:
    return hs.get_history(get_user_id(user), limit=limit)


# ---------------------------------------------------------------------------
# Feature 13: What-if Simulator
# ---------------------------------------------------------------------------


def get_simulator_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggySimulatorService:
    return PiggySimulatorService(repository=repo, dashboard_service=dash)


@router.get("/simulations", response_model=List[SimulationResponse])
def list_simulations(
    include_archived: bool = Query(default=False),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> List[SimulationResponse]:
    return sim.list_simulations(get_user_id(user), include_archived=include_archived)


@router.post("/simulations/preview", response_model=SimulationResponse)
def preview_simulation(
    payload: SimulationCreate,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    return sim.preview(get_user_id(user), payload, reference_date=reference_date)


@router.post("/simulations", response_model=SimulationResponse, status_code=status.HTTP_201_CREATED)
def create_simulation(
    payload: SimulationCreate,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    return sim.create_simulation(get_user_id(user), payload, reference_date=reference_date)


@router.post("/simulations/compare", response_model=SimulationCompareResponse)
def compare_simulations(
    payload: SimulationCompareRequest,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationCompareResponse:
    try:
        return sim.compare(get_user_id(user), payload.scenario_a_id, payload.scenario_b_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/simulations/{sim_id}", response_model=SimulationResponse)
def get_simulation(
    sim_id: str,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    s = sim.get_simulation(get_user_id(user), sim_id)
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")
    return s


@router.patch("/simulations/{sim_id}", response_model=SimulationResponse)
def update_simulation(
    sim_id: str,
    payload: SimulationUpdate,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    s = sim.update_simulation(get_user_id(user), sim_id, payload)
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")
    return s


@router.delete("/simulations/{sim_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_simulation(
    sim_id: str,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> None:
    if not sim.delete_simulation(get_user_id(user), sim_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")


# ---------------------------------------------------------------------------
# Feature 14: Purchase Affordability Checker
# ---------------------------------------------------------------------------


def get_affordability_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyAffordabilityService:
    return PiggyAffordabilityService(repository=repo, dashboard_service=dash)


@router.post("/affordability/assess", response_model=AffordabilityAssessmentResponse)
def assess_purchase_affordability(
    payload: AffordabilityAssessRequest,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    aff: PiggyAffordabilityService = Depends(get_affordability_service),
) -> AffordabilityAssessmentResponse:
    try:
        return aff.assess(get_user_id(user), payload, reference_date=reference_date)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/affordability/compare", response_model=AffordabilityCompareResponse)
def compare_purchase_affordability(
    payload: AffordabilityCompareRequest,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    aff: PiggyAffordabilityService = Depends(get_affordability_service),
) -> AffordabilityCompareResponse:
    try:
        return aff.compare(
            get_user_id(user),
            payload.scenario_a,
            payload.scenario_b,
            reference_date=reference_date,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# Feature 15: Emergency Fund Tracker
# ---------------------------------------------------------------------------


def get_emergency_fund_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyEmergencyFundService:
    return PiggyEmergencyFundService(repository=repo, dashboard_service=dash)


@router.get("/emergency-fund", response_model=EmergencyFundResponse)
def get_emergency_fund(
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    return ef.get_fund(get_user_id(user))


@router.post("/emergency-fund", response_model=EmergencyFundResponse)
def setup_emergency_fund(
    payload: EmergencyFundSetupRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.setup_fund(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/contributions", response_model=EmergencyFundResponse)
def contribute_emergency_fund(
    payload: EmergencyFundContributionRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.contribute(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/withdrawals", response_model=EmergencyFundResponse)
def withdraw_emergency_fund(
    payload: EmergencyFundWithdrawalRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.withdraw(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/activities/{activity_id}/reverse", response_model=EmergencyFundResponse)
def reverse_emergency_fund_activity(
    activity_id: str,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.reverse_activity(get_user_id(user), activity_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# Feature 16: Financial Journal
# ---------------------------------------------------------------------------


def get_journal_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
) -> PiggyJournalService:
    return PiggyJournalService(repository=repo)


@router.get("/journal/summary", response_model=JournalSummaryResponse)
def get_journal_summary(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalSummaryResponse:
    return jrn.get_summary(get_user_id(user), reference_date=reference_date)


@router.get("/journal", response_model=List[JournalEntryResponse])
def list_journal_entries(
    search: Optional[str] = Query(default=None),
    entry_type: Optional[str] = Query(default=None),
    tag: Optional[str] = Query(default=None),
    include_archived: bool = Query(default=False),
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> List[JournalEntryResponse]:
    return jrn.list_entries(
        get_user_id(user),
        search=search,
        entry_type=entry_type,
        tag=tag,
        include_archived=include_archived,
    )


@router.post("/journal", response_model=JournalEntryResponse, status_code=status.HTTP_201_CREATED)
def create_journal_entry(
    payload: JournalEntryCreate,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    return jrn.create_entry(get_user_id(user), payload)


@router.get("/journal/{entry_id}", response_model=JournalEntryResponse)
def get_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.get_entry(get_user_id(user), entry_id)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.patch("/journal/{entry_id}", response_model=JournalEntryResponse)
def update_journal_entry(
    entry_id: str,
    payload: JournalEntryUpdate,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.update_entry(get_user_id(user), entry_id, payload)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.post("/journal/{entry_id}/archive", response_model=JournalEntryResponse)
def archive_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.set_archived(get_user_id(user), entry_id, True)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.post("/journal/{entry_id}/restore", response_model=JournalEntryResponse)
def restore_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.set_archived(get_user_id(user), entry_id, False)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.delete("/journal/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> None:
    if not jrn.delete_entry(get_user_id(user), entry_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")


@router.post("/streaks/{streak_id}/end", response_model=StreakResponse)
def end_streak(
    streak_id: str,
    user: Any = Depends(get_current_user),
    st: PiggyStreaksService = Depends(get_streaks_service),
) -> StreakResponse:
    try:
        s = st.transition_status(get_user_id(user), streak_id, "ENDED")
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Streak not found")
    return s


# ---------------------------------------------------------------------------
# Feature 12: Financial Health Score
# ---------------------------------------------------------------------------


def get_health_score_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyHealthScoreService:
    return PiggyHealthScoreService(repository=repo, dashboard_service=dash)


@router.get("/health-score", response_model=HealthScoreResponse)
def get_health_score(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> HealthScoreResponse:
    return hs.evaluate_score(get_user_id(user), reference_date=reference_date)


@router.post("/health-score/refresh", response_model=HealthScoreResponse)
def refresh_health_score(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> HealthScoreResponse:
    return hs.evaluate_score(
        get_user_id(user), reference_date=reference_date, persist_snapshot=True
    )


@router.get("/health-score/history", response_model=List[HealthSnapshotSummary])
def get_health_score_history(
    limit: int = Query(default=12, ge=1, le=50),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> List[HealthSnapshotSummary]:
    return hs.get_history(get_user_id(user), limit=limit)


# ---------------------------------------------------------------------------
# Feature 13: What-if Simulator
# ---------------------------------------------------------------------------


def get_simulator_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggySimulatorService:
    return PiggySimulatorService(repository=repo, dashboard_service=dash)


@router.get("/simulations", response_model=List[SimulationResponse])
def list_simulations(
    include_archived: bool = Query(default=False),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> List[SimulationResponse]:
    return sim.list_simulations(get_user_id(user), include_archived=include_archived)


@router.post("/simulations/preview", response_model=SimulationResponse)
def preview_simulation(
    payload: SimulationCreate,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    return sim.preview(get_user_id(user), payload, reference_date=reference_date)


@router.post("/simulations", response_model=SimulationResponse, status_code=status.HTTP_201_CREATED)
def create_simulation(
    payload: SimulationCreate,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    return sim.create_simulation(get_user_id(user), payload, reference_date=reference_date)


@router.post("/simulations/compare", response_model=SimulationCompareResponse)
def compare_simulations(
    payload: SimulationCompareRequest,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationCompareResponse:
    try:
        return sim.compare(get_user_id(user), payload.scenario_a_id, payload.scenario_b_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/simulations/{sim_id}", response_model=SimulationResponse)
def get_simulation(
    sim_id: str,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    s = sim.get_simulation(get_user_id(user), sim_id)
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")
    return s


@router.patch("/simulations/{sim_id}", response_model=SimulationResponse)
def update_simulation(
    sim_id: str,
    payload: SimulationUpdate,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    s = sim.update_simulation(get_user_id(user), sim_id, payload)
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")
    return s


@router.delete("/simulations/{sim_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_simulation(
    sim_id: str,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> None:
    if not sim.delete_simulation(get_user_id(user), sim_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")


# ---------------------------------------------------------------------------
# Feature 14: Purchase Affordability Checker
# ---------------------------------------------------------------------------


def get_affordability_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyAffordabilityService:
    return PiggyAffordabilityService(repository=repo, dashboard_service=dash)


@router.post("/affordability/assess", response_model=AffordabilityAssessmentResponse)
def assess_purchase_affordability(
    payload: AffordabilityAssessRequest,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    aff: PiggyAffordabilityService = Depends(get_affordability_service),
) -> AffordabilityAssessmentResponse:
    try:
        return aff.assess(get_user_id(user), payload, reference_date=reference_date)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/affordability/compare", response_model=AffordabilityCompareResponse)
def compare_purchase_affordability(
    payload: AffordabilityCompareRequest,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    aff: PiggyAffordabilityService = Depends(get_affordability_service),
) -> AffordabilityCompareResponse:
    try:
        return aff.compare(
            get_user_id(user),
            payload.scenario_a,
            payload.scenario_b,
            reference_date=reference_date,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# Feature 15: Emergency Fund Tracker
# ---------------------------------------------------------------------------


def get_emergency_fund_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyEmergencyFundService:
    return PiggyEmergencyFundService(repository=repo, dashboard_service=dash)


@router.get("/emergency-fund", response_model=EmergencyFundResponse)
def get_emergency_fund(
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    return ef.get_fund(get_user_id(user))


@router.post("/emergency-fund", response_model=EmergencyFundResponse)
def setup_emergency_fund(
    payload: EmergencyFundSetupRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.setup_fund(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/contributions", response_model=EmergencyFundResponse)
def contribute_emergency_fund(
    payload: EmergencyFundContributionRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.contribute(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/withdrawals", response_model=EmergencyFundResponse)
def withdraw_emergency_fund(
    payload: EmergencyFundWithdrawalRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.withdraw(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/activities/{activity_id}/reverse", response_model=EmergencyFundResponse)
def reverse_emergency_fund_activity(
    activity_id: str,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.reverse_activity(get_user_id(user), activity_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# Feature 16: Financial Journal
# ---------------------------------------------------------------------------


def get_journal_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
) -> PiggyJournalService:
    return PiggyJournalService(repository=repo)


@router.get("/journal/summary", response_model=JournalSummaryResponse)
def get_journal_summary(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalSummaryResponse:
    return jrn.get_summary(get_user_id(user), reference_date=reference_date)


@router.get("/journal", response_model=List[JournalEntryResponse])
def list_journal_entries(
    search: Optional[str] = Query(default=None),
    entry_type: Optional[str] = Query(default=None),
    tag: Optional[str] = Query(default=None),
    include_archived: bool = Query(default=False),
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> List[JournalEntryResponse]:
    return jrn.list_entries(
        get_user_id(user),
        search=search,
        entry_type=entry_type,
        tag=tag,
        include_archived=include_archived,
    )


@router.post("/journal", response_model=JournalEntryResponse, status_code=status.HTTP_201_CREATED)
def create_journal_entry(
    payload: JournalEntryCreate,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    return jrn.create_entry(get_user_id(user), payload)


@router.get("/journal/{entry_id}", response_model=JournalEntryResponse)
def get_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.get_entry(get_user_id(user), entry_id)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.patch("/journal/{entry_id}", response_model=JournalEntryResponse)
def update_journal_entry(
    entry_id: str,
    payload: JournalEntryUpdate,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.update_entry(get_user_id(user), entry_id, payload)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.post("/journal/{entry_id}/archive", response_model=JournalEntryResponse)
def archive_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.set_archived(get_user_id(user), entry_id, True)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.post("/journal/{entry_id}/restore", response_model=JournalEntryResponse)
def restore_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.set_archived(get_user_id(user), entry_id, False)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.delete("/journal/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> None:
    if not jrn.delete_entry(get_user_id(user), entry_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")


@router.post("/challenges/{challenge_id}/abandon", response_model=ChallengeResponse)
def abandon_challenge(
    challenge_id: str,
    user: Any = Depends(get_current_user),
    ch: PiggyChallengesService = Depends(get_challenges_service),
) -> ChallengeResponse:
    try:
        c = ch.transition_status(get_user_id(user), challenge_id, "ABANDONED")
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    if not c:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Challenge not found")
    return c


# ---------------------------------------------------------------------------
# Feature 11: Savings Streaks
# ---------------------------------------------------------------------------


def get_streaks_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
) -> PiggyStreaksService:
    return PiggyStreaksService(repository=repo)


@router.get("/streaks", response_model=List[StreakResponse])
def list_streaks(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    st: PiggyStreaksService = Depends(get_streaks_service),
) -> List[StreakResponse]:
    return st.list_streaks(
        get_user_id(user), status=status_filter, reference_date=reference_date
    )


@router.post("/streaks", response_model=StreakResponse, status_code=status.HTTP_201_CREATED)
def create_streak(
    payload: StreakCreate,
    user: Any = Depends(get_current_user),
    st: PiggyStreaksService = Depends(get_streaks_service),
) -> StreakResponse:
    try:
        return st.create_streak(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.get("/streaks/{streak_id}", response_model=StreakResponse)
def get_streak(
    streak_id: str,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    st: PiggyStreaksService = Depends(get_streaks_service),
) -> StreakResponse:
    s = st.get_streak(get_user_id(user), streak_id, reference_date=reference_date)
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Streak not found")
    return s


# ---------------------------------------------------------------------------
# Feature 12: Financial Health Score
# ---------------------------------------------------------------------------


def get_health_score_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyHealthScoreService:
    return PiggyHealthScoreService(repository=repo, dashboard_service=dash)


@router.get("/health-score", response_model=HealthScoreResponse)
def get_health_score(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> HealthScoreResponse:
    return hs.evaluate_score(get_user_id(user), reference_date=reference_date)


@router.post("/health-score/refresh", response_model=HealthScoreResponse)
def refresh_health_score(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> HealthScoreResponse:
    return hs.evaluate_score(
        get_user_id(user), reference_date=reference_date, persist_snapshot=True
    )


@router.get("/health-score/history", response_model=List[HealthSnapshotSummary])
def get_health_score_history(
    limit: int = Query(default=12, ge=1, le=50),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> List[HealthSnapshotSummary]:
    return hs.get_history(get_user_id(user), limit=limit)


# ---------------------------------------------------------------------------
# Feature 13: What-if Simulator
# ---------------------------------------------------------------------------


def get_simulator_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggySimulatorService:
    return PiggySimulatorService(repository=repo, dashboard_service=dash)


@router.get("/simulations", response_model=List[SimulationResponse])
def list_simulations(
    include_archived: bool = Query(default=False),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> List[SimulationResponse]:
    return sim.list_simulations(get_user_id(user), include_archived=include_archived)


@router.post("/simulations/preview", response_model=SimulationResponse)
def preview_simulation(
    payload: SimulationCreate,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    return sim.preview(get_user_id(user), payload, reference_date=reference_date)


@router.post("/simulations", response_model=SimulationResponse, status_code=status.HTTP_201_CREATED)
def create_simulation(
    payload: SimulationCreate,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    return sim.create_simulation(get_user_id(user), payload, reference_date=reference_date)


@router.post("/simulations/compare", response_model=SimulationCompareResponse)
def compare_simulations(
    payload: SimulationCompareRequest,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationCompareResponse:
    try:
        return sim.compare(get_user_id(user), payload.scenario_a_id, payload.scenario_b_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/simulations/{sim_id}", response_model=SimulationResponse)
def get_simulation(
    sim_id: str,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    s = sim.get_simulation(get_user_id(user), sim_id)
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")
    return s


@router.patch("/simulations/{sim_id}", response_model=SimulationResponse)
def update_simulation(
    sim_id: str,
    payload: SimulationUpdate,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    s = sim.update_simulation(get_user_id(user), sim_id, payload)
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")
    return s


@router.delete("/simulations/{sim_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_simulation(
    sim_id: str,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> None:
    if not sim.delete_simulation(get_user_id(user), sim_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")


# ---------------------------------------------------------------------------
# Feature 14: Purchase Affordability Checker
# ---------------------------------------------------------------------------


def get_affordability_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyAffordabilityService:
    return PiggyAffordabilityService(repository=repo, dashboard_service=dash)


@router.post("/affordability/assess", response_model=AffordabilityAssessmentResponse)
def assess_purchase_affordability(
    payload: AffordabilityAssessRequest,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    aff: PiggyAffordabilityService = Depends(get_affordability_service),
) -> AffordabilityAssessmentResponse:
    try:
        return aff.assess(get_user_id(user), payload, reference_date=reference_date)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/affordability/compare", response_model=AffordabilityCompareResponse)
def compare_purchase_affordability(
    payload: AffordabilityCompareRequest,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    aff: PiggyAffordabilityService = Depends(get_affordability_service),
) -> AffordabilityCompareResponse:
    try:
        return aff.compare(
            get_user_id(user),
            payload.scenario_a,
            payload.scenario_b,
            reference_date=reference_date,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# Feature 15: Emergency Fund Tracker
# ---------------------------------------------------------------------------


def get_emergency_fund_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyEmergencyFundService:
    return PiggyEmergencyFundService(repository=repo, dashboard_service=dash)


@router.get("/emergency-fund", response_model=EmergencyFundResponse)
def get_emergency_fund(
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    return ef.get_fund(get_user_id(user))


@router.post("/emergency-fund", response_model=EmergencyFundResponse)
def setup_emergency_fund(
    payload: EmergencyFundSetupRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.setup_fund(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/contributions", response_model=EmergencyFundResponse)
def contribute_emergency_fund(
    payload: EmergencyFundContributionRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.contribute(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/withdrawals", response_model=EmergencyFundResponse)
def withdraw_emergency_fund(
    payload: EmergencyFundWithdrawalRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.withdraw(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/activities/{activity_id}/reverse", response_model=EmergencyFundResponse)
def reverse_emergency_fund_activity(
    activity_id: str,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.reverse_activity(get_user_id(user), activity_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# Feature 16: Financial Journal
# ---------------------------------------------------------------------------


def get_journal_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
) -> PiggyJournalService:
    return PiggyJournalService(repository=repo)


@router.get("/journal/summary", response_model=JournalSummaryResponse)
def get_journal_summary(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalSummaryResponse:
    return jrn.get_summary(get_user_id(user), reference_date=reference_date)


@router.get("/journal", response_model=List[JournalEntryResponse])
def list_journal_entries(
    search: Optional[str] = Query(default=None),
    entry_type: Optional[str] = Query(default=None),
    tag: Optional[str] = Query(default=None),
    include_archived: bool = Query(default=False),
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> List[JournalEntryResponse]:
    return jrn.list_entries(
        get_user_id(user),
        search=search,
        entry_type=entry_type,
        tag=tag,
        include_archived=include_archived,
    )


@router.post("/journal", response_model=JournalEntryResponse, status_code=status.HTTP_201_CREATED)
def create_journal_entry(
    payload: JournalEntryCreate,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    return jrn.create_entry(get_user_id(user), payload)


@router.get("/journal/{entry_id}", response_model=JournalEntryResponse)
def get_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.get_entry(get_user_id(user), entry_id)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.patch("/journal/{entry_id}", response_model=JournalEntryResponse)
def update_journal_entry(
    entry_id: str,
    payload: JournalEntryUpdate,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.update_entry(get_user_id(user), entry_id, payload)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.post("/journal/{entry_id}/archive", response_model=JournalEntryResponse)
def archive_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.set_archived(get_user_id(user), entry_id, True)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.post("/journal/{entry_id}/restore", response_model=JournalEntryResponse)
def restore_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.set_archived(get_user_id(user), entry_id, False)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.delete("/journal/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> None:
    if not jrn.delete_entry(get_user_id(user), entry_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")


@router.patch("/streaks/{streak_id}", response_model=StreakResponse)
def update_streak(
    streak_id: str,
    payload: StreakUpdate,
    user: Any = Depends(get_current_user),
    st: PiggyStreaksService = Depends(get_streaks_service),
) -> StreakResponse:
    try:
        s = st.update_streak(get_user_id(user), streak_id, payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Streak not found")
    return s


# ---------------------------------------------------------------------------
# Feature 12: Financial Health Score
# ---------------------------------------------------------------------------


def get_health_score_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyHealthScoreService:
    return PiggyHealthScoreService(repository=repo, dashboard_service=dash)


@router.get("/health-score", response_model=HealthScoreResponse)
def get_health_score(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> HealthScoreResponse:
    return hs.evaluate_score(get_user_id(user), reference_date=reference_date)


@router.post("/health-score/refresh", response_model=HealthScoreResponse)
def refresh_health_score(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> HealthScoreResponse:
    return hs.evaluate_score(
        get_user_id(user), reference_date=reference_date, persist_snapshot=True
    )


@router.get("/health-score/history", response_model=List[HealthSnapshotSummary])
def get_health_score_history(
    limit: int = Query(default=12, ge=1, le=50),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> List[HealthSnapshotSummary]:
    return hs.get_history(get_user_id(user), limit=limit)


# ---------------------------------------------------------------------------
# Feature 13: What-if Simulator
# ---------------------------------------------------------------------------


def get_simulator_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggySimulatorService:
    return PiggySimulatorService(repository=repo, dashboard_service=dash)


@router.get("/simulations", response_model=List[SimulationResponse])
def list_simulations(
    include_archived: bool = Query(default=False),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> List[SimulationResponse]:
    return sim.list_simulations(get_user_id(user), include_archived=include_archived)


@router.post("/simulations/preview", response_model=SimulationResponse)
def preview_simulation(
    payload: SimulationCreate,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    return sim.preview(get_user_id(user), payload, reference_date=reference_date)


@router.post("/simulations", response_model=SimulationResponse, status_code=status.HTTP_201_CREATED)
def create_simulation(
    payload: SimulationCreate,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    return sim.create_simulation(get_user_id(user), payload, reference_date=reference_date)


@router.post("/simulations/compare", response_model=SimulationCompareResponse)
def compare_simulations(
    payload: SimulationCompareRequest,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationCompareResponse:
    try:
        return sim.compare(get_user_id(user), payload.scenario_a_id, payload.scenario_b_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/simulations/{sim_id}", response_model=SimulationResponse)
def get_simulation(
    sim_id: str,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    s = sim.get_simulation(get_user_id(user), sim_id)
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")
    return s


@router.patch("/simulations/{sim_id}", response_model=SimulationResponse)
def update_simulation(
    sim_id: str,
    payload: SimulationUpdate,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    s = sim.update_simulation(get_user_id(user), sim_id, payload)
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")
    return s


@router.delete("/simulations/{sim_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_simulation(
    sim_id: str,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> None:
    if not sim.delete_simulation(get_user_id(user), sim_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")


# ---------------------------------------------------------------------------
# Feature 14: Purchase Affordability Checker
# ---------------------------------------------------------------------------


def get_affordability_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyAffordabilityService:
    return PiggyAffordabilityService(repository=repo, dashboard_service=dash)


@router.post("/affordability/assess", response_model=AffordabilityAssessmentResponse)
def assess_purchase_affordability(
    payload: AffordabilityAssessRequest,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    aff: PiggyAffordabilityService = Depends(get_affordability_service),
) -> AffordabilityAssessmentResponse:
    try:
        return aff.assess(get_user_id(user), payload, reference_date=reference_date)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/affordability/compare", response_model=AffordabilityCompareResponse)
def compare_purchase_affordability(
    payload: AffordabilityCompareRequest,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    aff: PiggyAffordabilityService = Depends(get_affordability_service),
) -> AffordabilityCompareResponse:
    try:
        return aff.compare(
            get_user_id(user),
            payload.scenario_a,
            payload.scenario_b,
            reference_date=reference_date,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# Feature 15: Emergency Fund Tracker
# ---------------------------------------------------------------------------


def get_emergency_fund_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyEmergencyFundService:
    return PiggyEmergencyFundService(repository=repo, dashboard_service=dash)


@router.get("/emergency-fund", response_model=EmergencyFundResponse)
def get_emergency_fund(
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    return ef.get_fund(get_user_id(user))


@router.post("/emergency-fund", response_model=EmergencyFundResponse)
def setup_emergency_fund(
    payload: EmergencyFundSetupRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.setup_fund(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/contributions", response_model=EmergencyFundResponse)
def contribute_emergency_fund(
    payload: EmergencyFundContributionRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.contribute(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/withdrawals", response_model=EmergencyFundResponse)
def withdraw_emergency_fund(
    payload: EmergencyFundWithdrawalRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.withdraw(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/activities/{activity_id}/reverse", response_model=EmergencyFundResponse)
def reverse_emergency_fund_activity(
    activity_id: str,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.reverse_activity(get_user_id(user), activity_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# Feature 16: Financial Journal
# ---------------------------------------------------------------------------


def get_journal_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
) -> PiggyJournalService:
    return PiggyJournalService(repository=repo)


@router.get("/journal/summary", response_model=JournalSummaryResponse)
def get_journal_summary(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalSummaryResponse:
    return jrn.get_summary(get_user_id(user), reference_date=reference_date)


@router.get("/journal", response_model=List[JournalEntryResponse])
def list_journal_entries(
    search: Optional[str] = Query(default=None),
    entry_type: Optional[str] = Query(default=None),
    tag: Optional[str] = Query(default=None),
    include_archived: bool = Query(default=False),
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> List[JournalEntryResponse]:
    return jrn.list_entries(
        get_user_id(user),
        search=search,
        entry_type=entry_type,
        tag=tag,
        include_archived=include_archived,
    )


@router.post("/journal", response_model=JournalEntryResponse, status_code=status.HTTP_201_CREATED)
def create_journal_entry(
    payload: JournalEntryCreate,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    return jrn.create_entry(get_user_id(user), payload)


@router.get("/journal/{entry_id}", response_model=JournalEntryResponse)
def get_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.get_entry(get_user_id(user), entry_id)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.patch("/journal/{entry_id}", response_model=JournalEntryResponse)
def update_journal_entry(
    entry_id: str,
    payload: JournalEntryUpdate,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.update_entry(get_user_id(user), entry_id, payload)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.post("/journal/{entry_id}/archive", response_model=JournalEntryResponse)
def archive_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.set_archived(get_user_id(user), entry_id, True)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.post("/journal/{entry_id}/restore", response_model=JournalEntryResponse)
def restore_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.set_archived(get_user_id(user), entry_id, False)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.delete("/journal/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> None:
    if not jrn.delete_entry(get_user_id(user), entry_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")


@router.post("/streaks/{streak_id}/pause", response_model=StreakResponse)
def pause_streak(
    streak_id: str,
    user: Any = Depends(get_current_user),
    st: PiggyStreaksService = Depends(get_streaks_service),
) -> StreakResponse:
    try:
        s = st.transition_status(get_user_id(user), streak_id, "PAUSED")
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Streak not found")
    return s


# ---------------------------------------------------------------------------
# Feature 12: Financial Health Score
# ---------------------------------------------------------------------------


def get_health_score_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyHealthScoreService:
    return PiggyHealthScoreService(repository=repo, dashboard_service=dash)


@router.get("/health-score", response_model=HealthScoreResponse)
def get_health_score(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> HealthScoreResponse:
    return hs.evaluate_score(get_user_id(user), reference_date=reference_date)


@router.post("/health-score/refresh", response_model=HealthScoreResponse)
def refresh_health_score(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> HealthScoreResponse:
    return hs.evaluate_score(
        get_user_id(user), reference_date=reference_date, persist_snapshot=True
    )


@router.get("/health-score/history", response_model=List[HealthSnapshotSummary])
def get_health_score_history(
    limit: int = Query(default=12, ge=1, le=50),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> List[HealthSnapshotSummary]:
    return hs.get_history(get_user_id(user), limit=limit)


# ---------------------------------------------------------------------------
# Feature 13: What-if Simulator
# ---------------------------------------------------------------------------


def get_simulator_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggySimulatorService:
    return PiggySimulatorService(repository=repo, dashboard_service=dash)


@router.get("/simulations", response_model=List[SimulationResponse])
def list_simulations(
    include_archived: bool = Query(default=False),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> List[SimulationResponse]:
    return sim.list_simulations(get_user_id(user), include_archived=include_archived)


@router.post("/simulations/preview", response_model=SimulationResponse)
def preview_simulation(
    payload: SimulationCreate,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    return sim.preview(get_user_id(user), payload, reference_date=reference_date)


@router.post("/simulations", response_model=SimulationResponse, status_code=status.HTTP_201_CREATED)
def create_simulation(
    payload: SimulationCreate,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    return sim.create_simulation(get_user_id(user), payload, reference_date=reference_date)


@router.post("/simulations/compare", response_model=SimulationCompareResponse)
def compare_simulations(
    payload: SimulationCompareRequest,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationCompareResponse:
    try:
        return sim.compare(get_user_id(user), payload.scenario_a_id, payload.scenario_b_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/simulations/{sim_id}", response_model=SimulationResponse)
def get_simulation(
    sim_id: str,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    s = sim.get_simulation(get_user_id(user), sim_id)
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")
    return s


@router.patch("/simulations/{sim_id}", response_model=SimulationResponse)
def update_simulation(
    sim_id: str,
    payload: SimulationUpdate,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    s = sim.update_simulation(get_user_id(user), sim_id, payload)
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")
    return s


@router.delete("/simulations/{sim_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_simulation(
    sim_id: str,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> None:
    if not sim.delete_simulation(get_user_id(user), sim_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")


# ---------------------------------------------------------------------------
# Feature 14: Purchase Affordability Checker
# ---------------------------------------------------------------------------


def get_affordability_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyAffordabilityService:
    return PiggyAffordabilityService(repository=repo, dashboard_service=dash)


@router.post("/affordability/assess", response_model=AffordabilityAssessmentResponse)
def assess_purchase_affordability(
    payload: AffordabilityAssessRequest,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    aff: PiggyAffordabilityService = Depends(get_affordability_service),
) -> AffordabilityAssessmentResponse:
    try:
        return aff.assess(get_user_id(user), payload, reference_date=reference_date)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/affordability/compare", response_model=AffordabilityCompareResponse)
def compare_purchase_affordability(
    payload: AffordabilityCompareRequest,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    aff: PiggyAffordabilityService = Depends(get_affordability_service),
) -> AffordabilityCompareResponse:
    try:
        return aff.compare(
            get_user_id(user),
            payload.scenario_a,
            payload.scenario_b,
            reference_date=reference_date,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# Feature 15: Emergency Fund Tracker
# ---------------------------------------------------------------------------


def get_emergency_fund_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyEmergencyFundService:
    return PiggyEmergencyFundService(repository=repo, dashboard_service=dash)


@router.get("/emergency-fund", response_model=EmergencyFundResponse)
def get_emergency_fund(
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    return ef.get_fund(get_user_id(user))


@router.post("/emergency-fund", response_model=EmergencyFundResponse)
def setup_emergency_fund(
    payload: EmergencyFundSetupRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.setup_fund(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/contributions", response_model=EmergencyFundResponse)
def contribute_emergency_fund(
    payload: EmergencyFundContributionRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.contribute(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/withdrawals", response_model=EmergencyFundResponse)
def withdraw_emergency_fund(
    payload: EmergencyFundWithdrawalRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.withdraw(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/activities/{activity_id}/reverse", response_model=EmergencyFundResponse)
def reverse_emergency_fund_activity(
    activity_id: str,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.reverse_activity(get_user_id(user), activity_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# Feature 16: Financial Journal
# ---------------------------------------------------------------------------


def get_journal_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
) -> PiggyJournalService:
    return PiggyJournalService(repository=repo)


@router.get("/journal/summary", response_model=JournalSummaryResponse)
def get_journal_summary(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalSummaryResponse:
    return jrn.get_summary(get_user_id(user), reference_date=reference_date)


@router.get("/journal", response_model=List[JournalEntryResponse])
def list_journal_entries(
    search: Optional[str] = Query(default=None),
    entry_type: Optional[str] = Query(default=None),
    tag: Optional[str] = Query(default=None),
    include_archived: bool = Query(default=False),
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> List[JournalEntryResponse]:
    return jrn.list_entries(
        get_user_id(user),
        search=search,
        entry_type=entry_type,
        tag=tag,
        include_archived=include_archived,
    )


@router.post("/journal", response_model=JournalEntryResponse, status_code=status.HTTP_201_CREATED)
def create_journal_entry(
    payload: JournalEntryCreate,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    return jrn.create_entry(get_user_id(user), payload)


@router.get("/journal/{entry_id}", response_model=JournalEntryResponse)
def get_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.get_entry(get_user_id(user), entry_id)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.patch("/journal/{entry_id}", response_model=JournalEntryResponse)
def update_journal_entry(
    entry_id: str,
    payload: JournalEntryUpdate,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.update_entry(get_user_id(user), entry_id, payload)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.post("/journal/{entry_id}/archive", response_model=JournalEntryResponse)
def archive_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.set_archived(get_user_id(user), entry_id, True)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.post("/journal/{entry_id}/restore", response_model=JournalEntryResponse)
def restore_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.set_archived(get_user_id(user), entry_id, False)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.delete("/journal/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> None:
    if not jrn.delete_entry(get_user_id(user), entry_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")


@router.post("/streaks/{streak_id}/resume", response_model=StreakResponse)
def resume_streak(
    streak_id: str,
    user: Any = Depends(get_current_user),
    st: PiggyStreaksService = Depends(get_streaks_service),
) -> StreakResponse:
    try:
        s = st.transition_status(get_user_id(user), streak_id, "ACTIVE")
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Streak not found")
    return s


# ---------------------------------------------------------------------------
# Feature 12: Financial Health Score
# ---------------------------------------------------------------------------


def get_health_score_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyHealthScoreService:
    return PiggyHealthScoreService(repository=repo, dashboard_service=dash)


@router.get("/health-score", response_model=HealthScoreResponse)
def get_health_score(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> HealthScoreResponse:
    return hs.evaluate_score(get_user_id(user), reference_date=reference_date)


@router.post("/health-score/refresh", response_model=HealthScoreResponse)
def refresh_health_score(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> HealthScoreResponse:
    return hs.evaluate_score(
        get_user_id(user), reference_date=reference_date, persist_snapshot=True
    )


@router.get("/health-score/history", response_model=List[HealthSnapshotSummary])
def get_health_score_history(
    limit: int = Query(default=12, ge=1, le=50),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> List[HealthSnapshotSummary]:
    return hs.get_history(get_user_id(user), limit=limit)


# ---------------------------------------------------------------------------
# Feature 13: What-if Simulator
# ---------------------------------------------------------------------------


def get_simulator_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggySimulatorService:
    return PiggySimulatorService(repository=repo, dashboard_service=dash)


@router.get("/simulations", response_model=List[SimulationResponse])
def list_simulations(
    include_archived: bool = Query(default=False),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> List[SimulationResponse]:
    return sim.list_simulations(get_user_id(user), include_archived=include_archived)


@router.post("/simulations/preview", response_model=SimulationResponse)
def preview_simulation(
    payload: SimulationCreate,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    return sim.preview(get_user_id(user), payload, reference_date=reference_date)


@router.post("/simulations", response_model=SimulationResponse, status_code=status.HTTP_201_CREATED)
def create_simulation(
    payload: SimulationCreate,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    return sim.create_simulation(get_user_id(user), payload, reference_date=reference_date)


@router.post("/simulations/compare", response_model=SimulationCompareResponse)
def compare_simulations(
    payload: SimulationCompareRequest,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationCompareResponse:
    try:
        return sim.compare(get_user_id(user), payload.scenario_a_id, payload.scenario_b_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/simulations/{sim_id}", response_model=SimulationResponse)
def get_simulation(
    sim_id: str,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    s = sim.get_simulation(get_user_id(user), sim_id)
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")
    return s


@router.patch("/simulations/{sim_id}", response_model=SimulationResponse)
def update_simulation(
    sim_id: str,
    payload: SimulationUpdate,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    s = sim.update_simulation(get_user_id(user), sim_id, payload)
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")
    return s


@router.delete("/simulations/{sim_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_simulation(
    sim_id: str,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> None:
    if not sim.delete_simulation(get_user_id(user), sim_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")


# ---------------------------------------------------------------------------
# Feature 14: Purchase Affordability Checker
# ---------------------------------------------------------------------------


def get_affordability_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyAffordabilityService:
    return PiggyAffordabilityService(repository=repo, dashboard_service=dash)


@router.post("/affordability/assess", response_model=AffordabilityAssessmentResponse)
def assess_purchase_affordability(
    payload: AffordabilityAssessRequest,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    aff: PiggyAffordabilityService = Depends(get_affordability_service),
) -> AffordabilityAssessmentResponse:
    try:
        return aff.assess(get_user_id(user), payload, reference_date=reference_date)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/affordability/compare", response_model=AffordabilityCompareResponse)
def compare_purchase_affordability(
    payload: AffordabilityCompareRequest,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    aff: PiggyAffordabilityService = Depends(get_affordability_service),
) -> AffordabilityCompareResponse:
    try:
        return aff.compare(
            get_user_id(user),
            payload.scenario_a,
            payload.scenario_b,
            reference_date=reference_date,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# Feature 15: Emergency Fund Tracker
# ---------------------------------------------------------------------------


def get_emergency_fund_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyEmergencyFundService:
    return PiggyEmergencyFundService(repository=repo, dashboard_service=dash)


@router.get("/emergency-fund", response_model=EmergencyFundResponse)
def get_emergency_fund(
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    return ef.get_fund(get_user_id(user))


@router.post("/emergency-fund", response_model=EmergencyFundResponse)
def setup_emergency_fund(
    payload: EmergencyFundSetupRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.setup_fund(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/contributions", response_model=EmergencyFundResponse)
def contribute_emergency_fund(
    payload: EmergencyFundContributionRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.contribute(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/withdrawals", response_model=EmergencyFundResponse)
def withdraw_emergency_fund(
    payload: EmergencyFundWithdrawalRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.withdraw(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/activities/{activity_id}/reverse", response_model=EmergencyFundResponse)
def reverse_emergency_fund_activity(
    activity_id: str,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.reverse_activity(get_user_id(user), activity_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# Feature 16: Financial Journal
# ---------------------------------------------------------------------------


def get_journal_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
) -> PiggyJournalService:
    return PiggyJournalService(repository=repo)


@router.get("/journal/summary", response_model=JournalSummaryResponse)
def get_journal_summary(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalSummaryResponse:
    return jrn.get_summary(get_user_id(user), reference_date=reference_date)


@router.get("/journal", response_model=List[JournalEntryResponse])
def list_journal_entries(
    search: Optional[str] = Query(default=None),
    entry_type: Optional[str] = Query(default=None),
    tag: Optional[str] = Query(default=None),
    include_archived: bool = Query(default=False),
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> List[JournalEntryResponse]:
    return jrn.list_entries(
        get_user_id(user),
        search=search,
        entry_type=entry_type,
        tag=tag,
        include_archived=include_archived,
    )


@router.post("/journal", response_model=JournalEntryResponse, status_code=status.HTTP_201_CREATED)
def create_journal_entry(
    payload: JournalEntryCreate,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    return jrn.create_entry(get_user_id(user), payload)


@router.get("/journal/{entry_id}", response_model=JournalEntryResponse)
def get_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.get_entry(get_user_id(user), entry_id)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.patch("/journal/{entry_id}", response_model=JournalEntryResponse)
def update_journal_entry(
    entry_id: str,
    payload: JournalEntryUpdate,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.update_entry(get_user_id(user), entry_id, payload)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.post("/journal/{entry_id}/archive", response_model=JournalEntryResponse)
def archive_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.set_archived(get_user_id(user), entry_id, True)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.post("/journal/{entry_id}/restore", response_model=JournalEntryResponse)
def restore_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.set_archived(get_user_id(user), entry_id, False)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.delete("/journal/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> None:
    if not jrn.delete_entry(get_user_id(user), entry_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")


@router.post("/streaks/{streak_id}/end", response_model=StreakResponse)
def end_streak(
    streak_id: str,
    user: Any = Depends(get_current_user),
    st: PiggyStreaksService = Depends(get_streaks_service),
) -> StreakResponse:
    try:
        s = st.transition_status(get_user_id(user), streak_id, "ENDED")
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Streak not found")
    return s


# ---------------------------------------------------------------------------
# Feature 12: Financial Health Score
# ---------------------------------------------------------------------------


def get_health_score_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyHealthScoreService:
    return PiggyHealthScoreService(repository=repo, dashboard_service=dash)


@router.get("/health-score", response_model=HealthScoreResponse)
def get_health_score(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> HealthScoreResponse:
    return hs.evaluate_score(get_user_id(user), reference_date=reference_date)


@router.post("/health-score/refresh", response_model=HealthScoreResponse)
def refresh_health_score(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> HealthScoreResponse:
    return hs.evaluate_score(
        get_user_id(user), reference_date=reference_date, persist_snapshot=True
    )


@router.get("/health-score/history", response_model=List[HealthSnapshotSummary])
def get_health_score_history(
    limit: int = Query(default=12, ge=1, le=50),
    user: Any = Depends(get_current_user),
    hs: PiggyHealthScoreService = Depends(get_health_score_service),
) -> List[HealthSnapshotSummary]:
    return hs.get_history(get_user_id(user), limit=limit)


# ---------------------------------------------------------------------------
# Feature 13: What-if Simulator
# ---------------------------------------------------------------------------


def get_simulator_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggySimulatorService:
    return PiggySimulatorService(repository=repo, dashboard_service=dash)


@router.get("/simulations", response_model=List[SimulationResponse])
def list_simulations(
    include_archived: bool = Query(default=False),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> List[SimulationResponse]:
    return sim.list_simulations(get_user_id(user), include_archived=include_archived)


@router.post("/simulations/preview", response_model=SimulationResponse)
def preview_simulation(
    payload: SimulationCreate,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    return sim.preview(get_user_id(user), payload, reference_date=reference_date)


@router.post("/simulations", response_model=SimulationResponse, status_code=status.HTTP_201_CREATED)
def create_simulation(
    payload: SimulationCreate,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    return sim.create_simulation(get_user_id(user), payload, reference_date=reference_date)


@router.post("/simulations/compare", response_model=SimulationCompareResponse)
def compare_simulations(
    payload: SimulationCompareRequest,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationCompareResponse:
    try:
        return sim.compare(get_user_id(user), payload.scenario_a_id, payload.scenario_b_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/simulations/{sim_id}", response_model=SimulationResponse)
def get_simulation(
    sim_id: str,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    s = sim.get_simulation(get_user_id(user), sim_id)
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")
    return s


@router.patch("/simulations/{sim_id}", response_model=SimulationResponse)
def update_simulation(
    sim_id: str,
    payload: SimulationUpdate,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> SimulationResponse:
    s = sim.update_simulation(get_user_id(user), sim_id, payload)
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")
    return s


@router.delete("/simulations/{sim_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_simulation(
    sim_id: str,
    user: Any = Depends(get_current_user),
    sim: PiggySimulatorService = Depends(get_simulator_service),
) -> None:
    if not sim.delete_simulation(get_user_id(user), sim_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")


# ---------------------------------------------------------------------------
# Feature 14: Purchase Affordability Checker
# ---------------------------------------------------------------------------


def get_affordability_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyAffordabilityService:
    return PiggyAffordabilityService(repository=repo, dashboard_service=dash)


@router.post("/affordability/assess", response_model=AffordabilityAssessmentResponse)
def assess_purchase_affordability(
    payload: AffordabilityAssessRequest,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    aff: PiggyAffordabilityService = Depends(get_affordability_service),
) -> AffordabilityAssessmentResponse:
    try:
        return aff.assess(get_user_id(user), payload, reference_date=reference_date)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/affordability/compare", response_model=AffordabilityCompareResponse)
def compare_purchase_affordability(
    payload: AffordabilityCompareRequest,
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    aff: PiggyAffordabilityService = Depends(get_affordability_service),
) -> AffordabilityCompareResponse:
    try:
        return aff.compare(
            get_user_id(user),
            payload.scenario_a,
            payload.scenario_b,
            reference_date=reference_date,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# Feature 15: Emergency Fund Tracker
# ---------------------------------------------------------------------------


def get_emergency_fund_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
    dash: PiggyDashboardService = Depends(get_piggy_service),
) -> PiggyEmergencyFundService:
    return PiggyEmergencyFundService(repository=repo, dashboard_service=dash)


@router.get("/emergency-fund", response_model=EmergencyFundResponse)
def get_emergency_fund(
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    return ef.get_fund(get_user_id(user))


@router.post("/emergency-fund", response_model=EmergencyFundResponse)
def setup_emergency_fund(
    payload: EmergencyFundSetupRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.setup_fund(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/contributions", response_model=EmergencyFundResponse)
def contribute_emergency_fund(
    payload: EmergencyFundContributionRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.contribute(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/withdrawals", response_model=EmergencyFundResponse)
def withdraw_emergency_fund(
    payload: EmergencyFundWithdrawalRequest,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.withdraw(get_user_id(user), payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/emergency-fund/activities/{activity_id}/reverse", response_model=EmergencyFundResponse)
def reverse_emergency_fund_activity(
    activity_id: str,
    user: Any = Depends(get_current_user),
    ef: PiggyEmergencyFundService = Depends(get_emergency_fund_service),
) -> EmergencyFundResponse:
    try:
        return ef.reverse_activity(get_user_id(user), activity_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# Feature 16: Financial Journal
# ---------------------------------------------------------------------------


def get_journal_service(
    repo: PiggySQLiteRepository = Depends(get_piggy_repository),
) -> PiggyJournalService:
    return PiggyJournalService(repository=repo)


@router.get("/journal/summary", response_model=JournalSummaryResponse)
def get_journal_summary(
    reference_date: Optional[date] = Query(default=None),
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalSummaryResponse:
    return jrn.get_summary(get_user_id(user), reference_date=reference_date)


@router.get("/journal", response_model=List[JournalEntryResponse])
def list_journal_entries(
    search: Optional[str] = Query(default=None),
    entry_type: Optional[str] = Query(default=None),
    tag: Optional[str] = Query(default=None),
    include_archived: bool = Query(default=False),
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> List[JournalEntryResponse]:
    return jrn.list_entries(
        get_user_id(user),
        search=search,
        entry_type=entry_type,
        tag=tag,
        include_archived=include_archived,
    )


@router.post("/journal", response_model=JournalEntryResponse, status_code=status.HTTP_201_CREATED)
def create_journal_entry(
    payload: JournalEntryCreate,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    return jrn.create_entry(get_user_id(user), payload)


@router.get("/journal/{entry_id}", response_model=JournalEntryResponse)
def get_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.get_entry(get_user_id(user), entry_id)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.patch("/journal/{entry_id}", response_model=JournalEntryResponse)
def update_journal_entry(
    entry_id: str,
    payload: JournalEntryUpdate,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.update_entry(get_user_id(user), entry_id, payload)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.post("/journal/{entry_id}/archive", response_model=JournalEntryResponse)
def archive_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.set_archived(get_user_id(user), entry_id, True)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.post("/journal/{entry_id}/restore", response_model=JournalEntryResponse)
def restore_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> JournalEntryResponse:
    e = jrn.set_archived(get_user_id(user), entry_id, False)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    return e


@router.delete("/journal/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_journal_entry(
    entry_id: str,
    user: Any = Depends(get_current_user),
    jrn: PiggyJournalService = Depends(get_journal_service),
) -> None:
    if not jrn.delete_entry(get_user_id(user), entry_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
