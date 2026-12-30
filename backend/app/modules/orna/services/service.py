from typing import List, Optional
from datetime import datetime
from mimetypes import guess_type

from app.platform.storage import LocalDiskStorage
from ..config import orna_settings
from ..repositories.sqlite_repo import OrnaSQLiteRepository
from ..schemas.models import (
    OrnaCategoryCreate,
    OrnaCategoryResponse,
    OrnaCategoryUpdate,
    OrnaDashboardSummary,
    OrnaItemCreate,
    OrnaItemResponse,
    OrnaItemUpdate,
    OrnaPhotoResponse,
)


class OrnaService:
    def __init__(
        self,
        user_id: str,
        repository: OrnaSQLiteRepository,
        storage: Optional[LocalDiskStorage] = None,
    ) -> None:
        self.user_id = user_id
        self.repository = repository
        self.storage = storage or LocalDiskStorage(allowed_extensions={".jpg", ".jpeg", ".png", ".webp"})

    def get_dashboard(self) -> OrnaDashboardSummary:
        return self.repository.get_dashboard_summary(self.user_id)

    def list_categories(self) -> List[OrnaCategoryResponse]:
        return self.repository.list_categories(self.user_id)

    def create_category(self, payload: OrnaCategoryCreate) -> OrnaCategoryResponse:
        return self.repository.create_category(self.user_id, payload)

    def update_category(self, category_id: str, payload: OrnaCategoryUpdate) -> OrnaCategoryResponse:
        return self.repository.update_category(self.user_id, category_id, payload)

    def delete_category(self, category_id: str) -> None:
        self.repository.delete_category(self.user_id, category_id)

    def create_item(self, payload: OrnaItemCreate) -> OrnaItemResponse:
        return self.repository.create_item(self.user_id, payload)

    def list_items(self, category_id: Optional[str] = None) -> List[OrnaItemResponse]:
        return self.repository.list_items(self.user_id, category_id=category_id)

    def get_item(self, item_id: str) -> OrnaItemResponse:
        return self.repository.get_item(self.user_id, item_id)

    def update_item(self, item_id: str, payload: OrnaItemUpdate) -> OrnaItemResponse:
        return self.repository.update_item(self.user_id, item_id, payload)

    def delete_item(self, item_id: str) -> None:
        self.repository.delete_item(self.user_id, item_id)

    def upload_photo(self, item_id: str, filename: str, content: bytes, content_type: str) -> OrnaPhotoResponse:
        self.repository.get_item(self.user_id, item_id)
        meta = self.storage.save(
            namespace=orna_settings.storage_namespace,
            user_id=self.user_id,
            filename=filename,
            data=content,
            content_type=content_type,
        )
        return self.repository.add_photo_record(self.user_id, item_id, meta.key)

    def remove_photo(self, item_id: str, photo_id: str) -> None:
        orphan_key = self.repository.remove_photo_record(self.user_id, item_id, photo_id)
        if orphan_key:
            self.storage.delete(orna_settings.storage_namespace, self.user_id, orphan_key)



    def retrieve_photo(self, item_id: str, photo_id: str) -> tuple[bytes, str]:
        item = self.repository.get_item(self.user_id, item_id)
        photo = next((p for p in item.photos if p.id == photo_id), None)
        if photo is None:
            raise KeyError("Photo not found.")
        data = self.storage.retrieve(orna_settings.storage_namespace, self.user_id, photo.storage_key)
        mime = guess_type(photo.storage_key)[0] or "application/octet-stream"
        return data, mime

    def list_wears(self, item_id: Optional[str] = None) -> List[dict]:
        return self.repository.list_wears(self.user_id, item_id)

    def record_wear(self, event_id: str, item_ids: List[str], worn_at: datetime) -> List[dict]:
        return self.repository.record_wear(self.user_id, event_id, item_ids, worn_at)

    def update_wear(self, event_id: str, worn_at: datetime) -> List[dict]:
        return self.repository.update_wear(self.user_id, event_id, worn_at)

    def undo_wear(self, event_id: str) -> None:
        self.repository.undo_wear(self.user_id, event_id)
