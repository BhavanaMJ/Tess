"""Feature 16: Financial Journal Service — private, local-first reflections."""

from __future__ import annotations

import json
from datetime import date
from typing import Any, Dict, List, Optional

from ..repositories.sqlite_repo import PiggySQLiteRepository
from ..schemas.models import (
    JournalEntryCreate,
    JournalEntryResponse,
    JournalEntryUpdate,
    JournalSummaryResponse,
)


def _row_to_entry(row: Dict[str, Any]) -> JournalEntryResponse:
    tags = []
    if row.get("tags_json"):
        try:
            tags = json.loads(row["tags_json"])
        except Exception:
            tags = []
    return JournalEntryResponse(
        id=row["id"],
        user_id=row["user_id"],
        title=row["title"],
        body=row["body"],
        entry_type=row["entry_type"],
        entry_date=row["entry_date"],
        tags=tags,
        mood=row.get("mood"),
        amount=row.get("amount"),
        category=row.get("category"),
        linked_record_type=row.get("linked_record_type"),
        linked_record_id=row.get("linked_record_id"),
        is_archived=bool(row.get("is_archived", 0)),
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )


class PiggyJournalService:
    """Private financial journal with deterministic tag/type summaries."""

    def __init__(self, repository: PiggySQLiteRepository) -> None:
        self._repo = repository

    def list_entries(
        self,
        user_id: str,
        search: Optional[str] = None,
        entry_type: Optional[str] = None,
        tag: Optional[str] = None,
        include_archived: bool = False,
    ) -> List[JournalEntryResponse]:
        rows = self._repo.list_journal_entries(
            user_id,
            search=search,
            entry_type=entry_type,
            tag=tag,
            include_archived=include_archived,
        )
        return [_row_to_entry(r) for r in rows]

    def get_entry(
        self, user_id: str, entry_id: str
    ) -> Optional[JournalEntryResponse]:
        row = self._repo.get_journal_entry(user_id, entry_id)
        return _row_to_entry(row) if row else None

    def create_entry(
        self, user_id: str, payload: JournalEntryCreate
    ) -> JournalEntryResponse:
        e_date = payload.entry_date or date.today().isoformat()
        clean_tags = list(dict.fromkeys(t.strip() for t in payload.tags if t.strip()))
        row = self._repo.create_journal_entry(
            user_id,
            {
                "title": payload.title.strip(),
                "body": payload.body.strip(),
                "entry_type": payload.entry_type.value,
                "entry_date": e_date,
                "tags": clean_tags,
                "mood": payload.mood.strip() if payload.mood else None,
                "amount": payload.amount,
                "category": payload.category,
                "linked_record_type": payload.linked_record_type,
                "linked_record_id": payload.linked_record_id,
            },
        )
        return _row_to_entry(row)

    def update_entry(
        self, user_id: str, entry_id: str, payload: JournalEntryUpdate
    ) -> Optional[JournalEntryResponse]:
        updates: Dict[str, Any] = {}
        if payload.title is not None:
            updates["title"] = payload.title.strip()
        if payload.body is not None:
            updates["body"] = payload.body.strip()
        if payload.entry_type is not None:
            updates["entry_type"] = payload.entry_type.value
        if payload.entry_date is not None:
            updates["entry_date"] = payload.entry_date
        if payload.tags is not None:
            updates["tags"] = list(
                dict.fromkeys(t.strip() for t in payload.tags if t.strip())
            )
        if payload.mood is not None:
            updates["mood"] = payload.mood.strip() or None
        if payload.amount is not None:
            updates["amount"] = payload.amount
        if payload.category is not None:
            updates["category"] = payload.category
        row = self._repo.update_journal_entry(user_id, entry_id, updates)
        return _row_to_entry(row) if row else None

    def set_archived(
        self, user_id: str, entry_id: str, archived: bool
    ) -> Optional[JournalEntryResponse]:
        row = self._repo.update_journal_entry(
            user_id, entry_id, {"is_archived": archived}
        )
        return _row_to_entry(row) if row else None

    def delete_entry(self, user_id: str, entry_id: str) -> bool:
        return self._repo.delete_journal_entry(user_id, entry_id)

    def get_summary(
        self, user_id: str, reference_date: Optional[date] = None
    ) -> JournalSummaryResponse:
        ref = reference_date or date.today()
        month_prefix = ref.strftime("%Y-%m")
        entries = self.list_entries(user_id, include_archived=False)
        type_counts: Dict[str, int] = {}
        tag_counts: Dict[str, int] = {}
        this_month = 0
        for e in entries:
            if e.entry_date.startswith(month_prefix):
                this_month += 1
            type_counts[e.entry_type.value] = type_counts.get(e.entry_type.value, 0) + 1
            for t in e.tags:
                tag_counts[t] = tag_counts.get(t, 0) + 1
        return JournalSummaryResponse(
            total_entries=len(entries),
            entries_this_month=this_month,
            entry_type_counts=type_counts,
            top_tags=tag_counts,
        )

