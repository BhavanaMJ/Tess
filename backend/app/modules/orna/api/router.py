from typing import Any, List, Optional
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status

from app.core.auth import get_current_user, get_user_id
from app.platform.storage import StorageError
from fastapi.responses import Response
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
    OrnaWearCreate,
    OrnaWearUpdate,
    OrnaWearResponse,
)
from ..services.service import OrnaService

router = APIRouter(tags=["orna"])
_default_repo = OrnaSQLiteRepository()


def get_orna_service(user: Any = Depends(get_current_user)) -> OrnaService:
    return OrnaService(user_id=get_user_id(user), repository=_default_repo)


@router.get("/health")
def orna_health() -> dict:
    return {"status": "ok", "module": "orna"}


@router.get("/dashboard", response_model=OrnaDashboardSummary)
def get_dashboard(service: OrnaService = Depends(get_orna_service)) -> OrnaDashboardSummary:
    return service.get_dashboard()


@router.get("/categories", response_model=List[OrnaCategoryResponse])
def list_categories(service: OrnaService = Depends(get_orna_service)) -> List[OrnaCategoryResponse]:
    return service.list_categories()


@router.post("/categories", response_model=OrnaCategoryResponse, status_code=status.HTTP_201_CREATED)
def create_category(
    payload: OrnaCategoryCreate,
    service: OrnaService = Depends(get_orna_service),
) -> OrnaCategoryResponse:
    try:
        return service.create_category(payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.patch("/categories/{category_id}", response_model=OrnaCategoryResponse)
def update_category(
    category_id: str,
    payload: OrnaCategoryUpdate,
    service: OrnaService = Depends(get_orna_service),
) -> OrnaCategoryResponse:
    try:
        return service.update_category(category_id, payload)
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.delete("/categories/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_category(category_id: str, service: OrnaService = Depends(get_orna_service)) -> None:
    try:
        service.delete_category(category_id)
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/items", response_model=List[OrnaItemResponse])
def list_items(
    category_id: Optional[str] = Query(default=None),
    service: OrnaService = Depends(get_orna_service),
) -> List[OrnaItemResponse]:
    return service.list_items(category_id=category_id)


@router.post("/items", response_model=OrnaItemResponse, status_code=status.HTTP_201_CREATED)
def create_item(
    payload: OrnaItemCreate,
    service: OrnaService = Depends(get_orna_service),
) -> OrnaItemResponse:
    try:
        return service.create_item(payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get("/items/{item_id}", response_model=OrnaItemResponse)
def get_item(item_id: str, service: OrnaService = Depends(get_orna_service)) -> OrnaItemResponse:
    try:
        return service.get_item(item_id)
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.patch("/items/{item_id}", response_model=OrnaItemResponse)
def update_item(
    item_id: str,
    payload: OrnaItemUpdate,
    service: OrnaService = Depends(get_orna_service),
) -> OrnaItemResponse:
    try:
        return service.update_item(item_id, payload)
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.delete("/items/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_item(item_id: str, service: OrnaService = Depends(get_orna_service)) -> None:
    try:
        service.delete_item(item_id)
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post("/items/{item_id}/photos", response_model=OrnaPhotoResponse, status_code=status.HTTP_201_CREATED)
async def upload_photo(
    item_id: str,
    file: UploadFile = File(...),
    service: OrnaService = Depends(get_orna_service),
) -> OrnaPhotoResponse:
    try:
        content = await file.read(25 * 1024 * 1024 + 1)
        return service.upload_photo(
            item_id=item_id,
            filename=file.filename or "photo.jpg",
            content=content,
            content_type=file.content_type or "image/jpeg",
        )
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except StorageError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.delete("/items/{item_id}/photos/{photo_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_photo(
    item_id: str,
    photo_id: str,
    service: OrnaService = Depends(get_orna_service),
) -> None:
    try:
        service.remove_photo(item_id, photo_id)
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc



@router.get("/items/{item_id}/photos/{photo_id}/content")
def get_photo_content(item_id: str, photo_id: str, service: OrnaService = Depends(get_orna_service)) -> Response:
    try:
        data, media_type = service.retrieve_photo(item_id, photo_id)
        return Response(content=data, media_type=media_type, headers={"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"})
    except (KeyError, StorageError) as exc:
        raise HTTPException(status_code=404, detail="Photo not found.") from exc


@router.get("/wear-history", response_model=List[OrnaWearResponse])
def list_wears(item_id: Optional[str] = None, service: OrnaService = Depends(get_orna_service)):
    return service.list_wears(item_id)


@router.post("/wear-history", response_model=List[OrnaWearResponse], status_code=201)
def create_wear(payload: OrnaWearCreate, service: OrnaService = Depends(get_orna_service)):
    try:
        return service.record_wear(payload.event_id, payload.item_ids, payload.worn_at)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Jewellery item not found.") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.patch("/wear-history/{event_id}", response_model=List[OrnaWearResponse])
def update_wear(event_id: str, payload: OrnaWearUpdate, service: OrnaService = Depends(get_orna_service)):
    try:
        return service.update_wear(event_id, payload.worn_at)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Wear event not found.") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.delete("/wear-history/{event_id}", status_code=204)
def delete_wear(event_id: str, service: OrnaService = Depends(get_orna_service)) -> None:
    try:
        service.undo_wear(event_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Wear event not found.") from exc
