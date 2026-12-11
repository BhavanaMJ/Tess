from datetime import datetime, date, timedelta, timezone
from typing import List, Optional, Dict, Any
import uuid
import logging
from supabase import Client

from app.schemas.calendar import (
    WeatherSummary,
    OutfitPlanCreate,
    OutfitPlanUpdate,
    OutfitPlanResponse,
    ActualWearCreate,
    ActualWearUpdate,
    ActualWearResponse,
    CalendarDayDetailResponse,
    CalendarWeekResponse,
    CalendarMonthResponse,
    RecentlyWornGarmentItem,
    UnusedGarmentItem,
    RepetitionCheckResponse,
)
from app.schemas.outfit import OutfitResponse, OutfitItemSummary, OutfitWearRequest
from app.services.wardrobe.local_db import LocalWardrobeDB
from app.services.wardrobe.outfit_service import OutfitService
from app.services.wardrobe.weather_service import WeatherService

logger = logging.getLogger(__name__)

# Deprecated: retained only for backward-compatible import in insights_service / tests
_SESSION_PLANS_STORE: Dict[str, Dict[str, Dict[str, Any]]] = {}
_SESSION_CALENDAR_WEAR_STORE: Dict[str, Dict[str, Dict[str, Any]]] = {}


class CalendarService:
    def __init__(
        self,
        supabase: Client,
        user_id: str,
        outfit_service: OutfitService,
        weather_service: WeatherService,
    ):
        self.supabase = supabase
        self.user_id = user_id
        self.outfit_service = outfit_service
        self.weather_service = weather_service
        self.local_db = LocalWardrobeDB.get_instance()

    # --- 1. OUTFIT PLANNING ---
    def create_plan(self, req: OutfitPlanCreate) -> OutfitPlanResponse:
        if req.outfit_id and req.outfit_id != "custom_clothes":
            outfit = self.outfit_service.get_outfit(req.outfit_id)
            if not outfit:
                raise ValueError(f"Outfit {req.outfit_id} not found.")
            outfit_id = req.outfit_id
            rep_check = self.check_repetition(outfit_id, req.planned_date)
            rep_warning = rep_check.message if rep_check.is_repeated else None
        else:
            if not req.item_ids and not (req.notes and req.notes.strip()):
                raise ValueError("Please select at least one garment or enter a note.")
            outfit_id = "custom_clothes"
            outfit = self._build_custom_clothes_outfit({
                "item_ids": req.item_ids or [],
                "notes": req.notes,
            })
            rep_warning = None

        plan_id = f"plan_{uuid.uuid4().hex[:10]}"
        now = datetime.now(timezone.utc)

        plan_data = {
            "id": plan_id,
            "user_id": self.user_id,
            "outfit_id": outfit_id,
            "outfit_name": outfit.name,
            "planned_date": req.planned_date,
            "occasion": req.occasion,
            "notes": req.notes,
            "item_ids": req.item_ids or [],
            "is_worn": False,
            "is_available": outfit.is_available,
            "repetition_warning": rep_warning,
            "created_at": now,
            "updated_at": now,
        }

        # Persist durably in SQLite + best-effort Supabase
        self.local_db.save_outfit_plan(plan_data)

        # Save to Supabase
        try:
            self.supabase.table("outfit_plans").insert(
                {
                    "id": plan_id,
                    "user_id": self.user_id,
                    "outfit_id": outfit_id,
                    "planned_date": req.planned_date,
                    "occasion": req.occasion,
                    "notes": req.notes,
                    "is_worn": False,
                    "created_at": now.isoformat(),
                    "updated_at": now.isoformat(),
                }
            ).execute()
        except Exception as e:
            logger.warning(f"[CalendarService] Remote plan insert fallback: {e}")

        return self._to_plan_response(plan_data, outfit)

    def update_plan(self, plan_id: str, req: OutfitPlanUpdate) -> OutfitPlanResponse:
        plan_data = self.local_db.get_outfit_plan(plan_id, self.user_id)
        if not plan_data:
            raise ValueError(f"Plan {plan_id} not found.")

        outfit = self.outfit_service.get_outfit(plan_data["outfit_id"])
        if not outfit:
            raise ValueError(f"Outfit {plan_data['outfit_id']} not found.")

        now = datetime.now(timezone.utc)
        if req.planned_date is not None:
            plan_data["planned_date"] = req.planned_date
            rep_check = self.check_repetition(plan_data["outfit_id"], req.planned_date)
            plan_data["repetition_warning"] = rep_check.message if rep_check.is_repeated else None
        if req.occasion is not None:
            plan_data["occasion"] = req.occasion
        if req.notes is not None:
            plan_data["notes"] = req.notes
        plan_data["updated_at"] = now
        self.local_db.save_outfit_plan(plan_data)

        try:
            update_payload = {"updated_at": now.isoformat()}
            if req.planned_date is not None:
                update_payload["planned_date"] = req.planned_date
            if req.occasion is not None:
                update_payload["occasion"] = req.occasion
            if req.notes is not None:
                update_payload["notes"] = req.notes

            self.supabase.table("outfit_plans").update(update_payload).eq("id", plan_id).execute()
        except Exception as e:
            logger.warning(f"[CalendarService] Remote plan update fallback: {e}")

        return self._to_plan_response(plan_data, outfit)

    def delete_plan(self, plan_id: str) -> bool:
        deleted = self.local_db.delete_outfit_plan(plan_id, self.user_id)
        if not deleted:
            raise ValueError(f"Plan {plan_id} not found.")

        try:
            self.supabase.table("outfit_plans").delete().eq("id", plan_id).execute()
        except Exception as e:
            logger.warning(f"[CalendarService] Remote plan delete fallback: {e}")
        return True

    def get_plan(self, plan_id: str) -> Optional[OutfitPlanResponse]:
        plan_data = self.local_db.get_outfit_plan(plan_id, self.user_id)
        if not plan_data:
            return None
        outfit = self.outfit_service.get_outfit(plan_data["outfit_id"])
        if not outfit:
            return None
        return self._to_plan_response(plan_data, outfit)

    # --- 2. ACTUAL WEAR CONFIRMATION ---
    def record_actual_wear(self, req: ActualWearCreate) -> ActualWearResponse:
        # Check durable idempotency in SQLite calendar wears
        if req.idempotency_key:
            existing_wear = self.local_db.get_calendar_wear_by_idempotency(self.user_id, req.idempotency_key)
            if existing_wear:
                logger.info(f"[CalendarService] Idempotent calendar wear hit: {req.idempotency_key}")
                outfit_obj = self.outfit_service.get_outfit(existing_wear["outfit_id"]) if existing_wear.get("outfit_id") else None
                if outfit_obj is None:
                    outfit_obj = OutfitResponse(
                        id=existing_wear.get("outfit_id") or "custom_clothes",
                        user_id=self.user_id,
                        name=existing_wear.get("outfit_name") or "Custom Wear",
                        occasion="Casual",
                        creation_source="MANUAL",
                        items=[],
                        garment_ids=existing_wear.get("garments_updated") or [],
                        created_at=datetime.now(timezone.utc),
                        updated_at=datetime.now(timezone.utc),
                    )
                return self._to_wear_response(existing_wear, outfit_obj)

        now = datetime.now(timezone.utc)
        if req.outfit_id:
            outfit = self.outfit_service.get_outfit(req.outfit_id)
            if not outfit:
                raise ValueError(f"Outfit {req.outfit_id} not found.")

            # Trigger outfit wear lifecycle through OutfitService
            wear_req = OutfitWearRequest(
                notes=req.notes,
                idempotency_key=req.idempotency_key,
            )
            wear_res = self.outfit_service.wear_outfit(req.outfit_id, wear_req)
            worn_at = wear_res.worn_at
            wear_count = wear_res.wear_count
            updated_garment_ids = list(wear_res.garments_updated or [])
            if not updated_garment_ids and outfit.garments:
                updated_garment_ids = [g.garment_id for g in outfit.garments]
            outfit_id_val = req.outfit_id
            outfit_name_val = outfit.name
        else:
            if not req.garment_ids and not (req.notes and req.notes.strip()):
                raise ValueError("Please select at least one garment, an outfit, or provide wear notes.")
            updated_garment_ids = list(req.garment_ids)
            garment_names: List[str] = []
            for gid in updated_garment_ids:
                g_row = self.local_db.get_item(gid, self.user_id)
                if g_row:
                    garment_names.append(g_row.get("name") or gid)
            outfit_id_val = "custom_clothes"
            outfit_name_val = ", ".join(garment_names[:3]) if garment_names else (req.notes or "Custom Wear")[:48]
            worn_at = now
            wear_count = 1
            outfit = OutfitResponse(
                id=outfit_id_val,
                user_id=self.user_id,
                name=outfit_name_val,
                occasion="Casual",
                creation_source="MANUAL",
                items=[],
                garment_ids=updated_garment_ids,
                created_at=now,
                updated_at=now,
            )

        # Ensure constituent garments are durably updated in LocalWardrobeDB for custom wear
        # (outfit_service.wear_outfit already updates LocalWardrobeDB when req.outfit_id is set)
        if not req.outfit_id:
            for gid in updated_garment_ids:
                g_row = self.local_db.get_item(gid, self.user_id)
                if g_row:
                    self.local_db.update_item_fields(
                        gid,
                        self.user_id,
                        {
                            "laundry_status": "WORN",
                            "wear_count": int(g_row.get("wear_count") or 0) + 1,
                            "last_worn_date": worn_at.isoformat(),
                        },
                    )

        # Workflow A vs Workflow B: Only mark plan as worn if plan belongs to user AND matches worn outfit
        effective_plan_id = None
        if req.plan_id and req.outfit_id:
            plan_row = self.local_db.get_outfit_plan(req.plan_id, self.user_id)
            if plan_row and plan_row["outfit_id"] == req.outfit_id:
                effective_plan_id = req.plan_id
                plan_row["is_worn"] = True
                plan_row["updated_at"] = now.isoformat()
                self.local_db.save_outfit_plan(plan_row)
                try:
                    self.supabase.table("outfit_plans").update({"is_worn": True}).eq("id", req.plan_id).execute()
                except Exception as e:
                    logger.warning(f"[CalendarService] Plan is_worn update fallback: {e}")

        record_id = f"cwear_{uuid.uuid4().hex[:10]}"
        record_data = {
            "id": record_id,
            "user_id": self.user_id,
            "outfit_id": outfit_id_val,
            "outfit_name": outfit_name_val,
            "plan_id": effective_plan_id,
            "actual_worn_date": req.actual_worn_date,
            "worn_at": worn_at,
            "garments_updated": updated_garment_ids,
            "wear_count": wear_count,
            "notes": req.notes,
            "idempotency_key": req.idempotency_key,
            "created_at": now,
        }
        self.local_db.save_calendar_wear(record_data)

        try:
            self.supabase.table("outfit_calendar_wear_records").insert(
                {
                    "id": record_id,
                    "user_id": self.user_id,
                    "outfit_id": outfit_id_val,
                    "plan_id": effective_plan_id,
                    "actual_worn_date": req.actual_worn_date,
                    "worn_at": worn_at.isoformat(),
                    "notes": req.notes,
                    "idempotency_key": req.idempotency_key,
                    "created_at": now.isoformat(),
                }
            ).execute()
        except Exception as e:
            logger.warning(f"[CalendarService] Remote calendar wear insert fallback: {e}")

        # Refresh outfit entity after wear
        refreshed_outfit = (self.outfit_service.get_outfit(req.outfit_id) if req.outfit_id else None) or outfit
        return self._to_wear_response(record_data, refreshed_outfit)

    def _build_custom_clothes_outfit(self, wear_data: Dict[str, Any]) -> OutfitResponse:
        garment_ids = wear_data.get("garments_updated") or []
        items: List[OutfitItemSummary] = []
        for idx, gid in enumerate(garment_ids):
            g_row = self.local_db.get_item(gid, self.user_id)
            if g_row:
                items.append(
                    OutfitItemSummary(
                        id=f"citem_{idx}",
                        garment_id=gid,
                        garment_name=g_row.get("name") or gid,
                        main_category=g_row.get("main_category") or "Tops",
                        primary_color=g_row.get("primary_color") or "Unknown",
                        thumbnail_ref=g_row.get("thumbnail_ref") or g_row.get("processed_image_ref"),
                        laundry_status=g_row.get("laundry_status"),
                    )
                )
        now = datetime.now(timezone.utc)
        return OutfitResponse(
            id="custom_clothes",
            user_id=self.user_id,
            name=wear_data.get("outfit_name") or "Custom Wear",
            occasion="Casual",
            creation_source="MANUAL",
            items=items,
            garment_ids=garment_ids,
            created_at=now,
            updated_at=now,
        )

    def update_actual_wear(self, wear_id: str, req: ActualWearUpdate) -> ActualWearResponse:
        wear_data = self.local_db.get_calendar_wear(wear_id, self.user_id)
        if not wear_data:
            raise ValueError(f"Wear record {wear_id} not found.")

        if req.actual_worn_date is not None:
            wear_data["actual_worn_date"] = req.actual_worn_date
        if req.notes is not None:
            wear_data["notes"] = req.notes

        self.local_db.save_calendar_wear(wear_data)
        try:
            payload: Dict[str, Any] = {}
            if req.actual_worn_date is not None:
                payload["actual_worn_date"] = req.actual_worn_date
            if req.notes is not None:
                payload["notes"] = req.notes
            if payload:
                self.supabase.table("outfit_calendar_wear_records").update(payload).eq("id", wear_id).execute()
        except Exception as e:
            logger.warning(f"[CalendarService] Remote calendar wear update fallback: {e}")

        outfit_obj = (
            self.outfit_service.get_outfit(wear_data["outfit_id"])
            if wear_data.get("outfit_id") != "custom_clothes"
            else None
        ) or self._build_custom_clothes_outfit(wear_data)
        return self._to_wear_response(wear_data, outfit_obj)

    def delete_actual_wear(self, wear_id: str) -> bool:
        wear_data = self.local_db.get_calendar_wear(wear_id, self.user_id)
        if not wear_data:
            raise ValueError(f"Wear record {wear_id} not found.")

        deleted = self.local_db.delete_calendar_wear(wear_id, self.user_id)
        if not deleted:
            raise ValueError(f"Wear record {wear_id} not found.")

        # If linked to a plan, reset is_worn = False
        plan_id = wear_data.get("plan_id")
        if plan_id:
            plan_row = self.local_db.get_outfit_plan(plan_id, self.user_id)
            if plan_row:
                plan_row["is_worn"] = False
                plan_row["updated_at"] = datetime.now(timezone.utc).isoformat()
                self.local_db.save_outfit_plan(plan_row)

        try:
            self.supabase.table("outfit_calendar_wear_records").delete().eq("id", wear_id).execute()
        except Exception as e:
            logger.warning(f"[CalendarService] Remote calendar wear delete fallback: {e}")

        return True

    # --- 3. CALENDAR VIEWS ---
    def get_day_detail(self, date_str: str) -> CalendarDayDetailResponse:
        plans = [
            self._to_plan_response(p, self.outfit_service.get_outfit(p["outfit_id"]))
            for p in self.local_db.list_outfit_plans(self.user_id)
            if p["planned_date"] == date_str
            and self.outfit_service.get_outfit(p["outfit_id"]) is not None
        ]

        actuals = []
        for w in self.local_db.list_calendar_wears(self.user_id):
            if w["actual_worn_date"] != date_str:
                continue
            outfit_obj = self.outfit_service.get_outfit(w["outfit_id"]) if w.get("outfit_id") != "custom_clothes" else None
            if outfit_obj is None and w.get("outfit_id") == "custom_clothes":
                outfit_obj = self._build_custom_clothes_outfit(w)
            if outfit_obj is not None:
                actuals.append(self._to_wear_response(w, outfit_obj))

        weather = self.weather_service.get_weather_for_date(date_str)

        return CalendarDayDetailResponse(
            date=date_str,
            plans=plans,
            actual_wears=actuals,
            has_plan=len(plans) > 0,
            has_actual_wear=len(actuals) > 0,
            weather=weather,
        )

    def get_week_view(self, start_date_str: str) -> CalendarWeekResponse:
        try:
            start_date = datetime.strptime(start_date_str, "%Y-%m-%d").date()
        except ValueError:
            start_date = datetime.now(timezone.utc).date()

        days = []
        for i in range(7):
            d = start_date + timedelta(days=i)
            d_str = d.strftime("%Y-%m-%d")
            days.append(self.get_day_detail(d_str))

        end_date_str = (start_date + timedelta(days=6)).strftime("%Y-%m-%d")
        return CalendarWeekResponse(
            start_date=start_date_str,
            end_date=end_date_str,
            days=days,
        )

    def get_month_view(self, year: int, month: int) -> CalendarMonthResponse:
        first_day = date(year, month, 1)
        if month == 12:
            next_month = date(year + 1, 1, 1)
        else:
            next_month = date(year, month + 1, 1)
        num_days = (next_month - first_day).days

        days = []
        for d in range(1, num_days + 1):
            curr_date = date(year, month, d)
            d_str = curr_date.strftime("%Y-%m-%d")
            days.append(self.get_day_detail(d_str))

        return CalendarMonthResponse(
            year=year,
            month=month,
            days=days,
        )

    # --- 4. CALENDAR INTELLIGENCE ---
    def check_repetition(self, outfit_id: str, date_str: str, window_days: int = 14) -> RepetitionCheckResponse:
        try:
            target_date = datetime.strptime(date_str, "%Y-%m-%d").date()
        except ValueError:
            target_date = datetime.now(timezone.utc).date()

        recent_wears = []
        for w in self.local_db.list_calendar_wears(self.user_id):
            if w.get("outfit_id") == outfit_id:
                try:
                    w_date = datetime.strptime(w["actual_worn_date"], "%Y-%m-%d").date()
                    diff = abs((target_date - w_date).days)
                    if diff <= window_days and w_date != target_date:
                        recent_wears.append((w_date, w["actual_worn_date"]))
                except Exception:
                    continue

        if recent_wears:
            recent_wears.sort(key=lambda x: x[0], reverse=True)
            last_date_str = recent_wears[0][1]
            days_diff = abs((target_date - recent_wears[0][0]).days)
            return RepetitionCheckResponse(
                is_repeated=True,
                last_worn_date=last_date_str,
                last_planned_or_worn_date=last_date_str,
                days_since=days_diff,
                repetition_count=len(recent_wears),
                message=f"You wore this outfit on {last_date_str}. Consider styling with an alternative piece to keep your look fresh.",
            )

        return RepetitionCheckResponse(
            is_repeated=False,
            last_worn_date=None,
            last_planned_or_worn_date=None,
            days_since=None,
            repetition_count=0,
            message=None,
        )

    def get_recently_worn_garments(self, limit: int = 10) -> List[RecentlyWornGarmentItem]:
        all_garments = self.outfit_service._get_all_user_garments()
        worn = [g for g in all_garments if g.get("last_worn_date") is not None]
        # Sort descending by last_worn_date
        def _get_sort_key(g):
            lw = g.get("last_worn_date")
            if isinstance(lw, datetime):
                return lw
            if isinstance(lw, str):
                try:
                    return datetime.fromisoformat(lw.replace("Z", "+00:00"))
                except Exception:
                    pass
            return datetime.min.replace(tzinfo=timezone.utc)

        worn.sort(key=_get_sort_key, reverse=True)
        res = []
        for g in worn[:limit]:
            lw = g.get("last_worn_date")
            lw_dt = None
            if isinstance(lw, datetime):
                lw_dt = lw
            elif isinstance(lw, str):
                try:
                    lw_dt = datetime.fromisoformat(lw.replace("Z", "+00:00"))
                except Exception:
                    pass

            res.append(
                RecentlyWornGarmentItem(
                    garment_id=g["id"],
                    garment_name=g.get("name") or "Garment",
                    main_category=g.get("main_category") or g.get("category") or "Tops",
                    primary_color=g.get("primary_color") or "Unknown",
                    thumbnail_ref=g.get("thumbnail_ref") or g.get("processed_image_ref") or g.get("image_url"),
                    last_worn_date=lw_dt,
                    wear_count=g.get("wear_count", 0),
                )
            )
        return res

    def get_unused_garments(self, days_threshold: int = 30) -> List[UnusedGarmentItem]:
        all_garments = self.outfit_service._get_all_user_garments()
        now = datetime.now(timezone.utc)
        unused = []

        for g in all_garments:
            wear_count = g.get("wear_count", 0)
            lw = g.get("last_worn_date")
            days_since = 999
            if lw:
                try:
                    if isinstance(lw, str):
                        dt = datetime.fromisoformat(lw.replace("Z", "+00:00"))
                    else:
                        dt = lw
                    days_since = (now - dt).days
                except Exception:
                    pass

            if wear_count == 0 or days_since >= days_threshold:
                if wear_count == 0 and not lw:
                    status_cat = "NEVER_WORN"
                elif wear_count > 0 and not lw:
                    status_cat = "MISSING_DATA"
                else:
                    status_cat = "INACTIVE_LONG_TERM"
                unused.append(
                    UnusedGarmentItem(
                        garment_id=g["id"],
                        garment_name=g.get("name") or "Garment",
                        main_category=g.get("main_category") or g.get("category") or "Tops",
                        primary_color=g.get("primary_color") or "Unknown",
                        thumbnail_ref=g.get("thumbnail_ref") or g.get("processed_image_ref") or g.get("image_url"),
                        wear_count=wear_count,
                        status_category=status_cat,
                    )
                )

        return unused

    def get_upcoming_plans(self, limit: int = 10) -> List[OutfitPlanResponse]:
        today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        plans = [
            self._to_plan_response(p, self.outfit_service.get_outfit(p["outfit_id"]))
            for p in self.local_db.list_outfit_plans(self.user_id)
            if p["planned_date"] >= today_str
            and self.outfit_service.get_outfit(p["outfit_id"]) is not None
        ]
        plans.sort(key=lambda x: x.planned_date)
        return plans[:limit]

    def get_outfit_history(self, limit: int = 50) -> List[ActualWearResponse]:
        history = []
        for w in self.local_db.list_calendar_wears(self.user_id):
            outfit_obj = self.outfit_service.get_outfit(w["outfit_id"]) if w.get("outfit_id") != "custom_clothes" else None
            if outfit_obj is None and w.get("outfit_id") == "custom_clothes":
                outfit_obj = self._build_custom_clothes_outfit(w)
            if outfit_obj is not None:
                history.append(self._to_wear_response(w, outfit_obj))
        history.sort(key=lambda x: (x.actual_worn_date, x.worn_at), reverse=True)
        return history[:limit]

    # --- HELPERS ---
    def _to_plan_response(self, plan_data: Dict[str, Any], outfit: OutfitResponse) -> OutfitPlanResponse:
        return OutfitPlanResponse(
            id=plan_data["id"],
            user_id=self.user_id,
            outfit_id=plan_data["outfit_id"],
            outfit_name=outfit.name,
            outfit=outfit,
            planned_date=plan_data["planned_date"],
            occasion=plan_data.get("occasion", "Casual"),
            notes=plan_data.get("notes"),
            is_worn=plan_data.get("is_worn", False),
            is_available=outfit.is_available,
            repetition_warning=plan_data.get("repetition_warning"),
            created_at=plan_data["created_at"],
            updated_at=plan_data["updated_at"],
        )

    def _to_wear_response(self, wear_data: Dict[str, Any], outfit: OutfitResponse) -> ActualWearResponse:
        return ActualWearResponse(
            id=wear_data["id"],
            user_id=self.user_id,
            outfit_id=wear_data["outfit_id"],
            outfit_name=outfit.name,
            outfit=outfit,
            plan_id=wear_data.get("plan_id"),
            actual_worn_date=wear_data["actual_worn_date"],
            worn_at=wear_data["worn_at"],
            garments_updated=wear_data.get("garments_updated", []),
            wear_count=wear_data.get("wear_count", 1),
            notes=wear_data.get("notes"),
            created_at=wear_data["created_at"],
        )
