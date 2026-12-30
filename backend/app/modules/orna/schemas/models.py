from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class OrnaCategoryCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=50)
    icon_name: Optional[str] = None


class OrnaCategoryUpdate(BaseModel):
    name: str = Field(..., min_length=1, max_length=50)


class OrnaCategoryResponse(BaseModel):
    id: str
    user_id: str
    name: str
    icon_name: Optional[str] = None
    is_default: bool = False
    order_index: int = 0
    created_at: str
    updated_at: str


class OrnaMetalInput(BaseModel):
    metal_type: str = Field(..., min_length=1, max_length=50)
    purity: Optional[str] = Field(default=None, max_length=40)
    weight_grams: Optional[float] = Field(default=None, ge=0)
    hallmark: Optional[str] = Field(default=None, max_length=60)
    finish: Optional[str] = Field(default=None, max_length=60)
    notes: Optional[str] = None


class OrnaMetalResponse(OrnaMetalInput):
    id: str
    item_id: str
    created_at: str
    updated_at: str


class OrnaGemstoneInput(BaseModel):
    stone_type: str = Field(..., min_length=1, max_length=50)
    cut: Optional[str] = Field(default=None, max_length=40)
    carat_weight: Optional[float] = Field(default=None, ge=0)
    color: Optional[str] = Field(default=None, max_length=40)
    clarity: Optional[str] = Field(default=None, max_length=40)
    stone_count: Optional[int] = Field(default=None, ge=1)
    setting: Optional[str] = Field(default=None, max_length=60)
    notes: Optional[str] = None


class OrnaGemstoneResponse(OrnaGemstoneInput):
    id: str
    item_id: str
    created_at: str
    updated_at: str


class OrnaPhotoResponse(BaseModel):
    id: str
    item_id: str
    storage_key: str
    sort_order: int = 0
    created_at: str


class OrnaItemCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    category_id: Optional[str] = None
    notes: Optional[str] = None
    purchase_date: Optional[str] = None
    purchase_price: Optional[str] = None
    estimated_value: Optional[str] = None
    currency: str = "INR"
    metal_details: Optional[OrnaMetalInput] = None
    gemstone_details: List[OrnaGemstoneInput] = Field(default_factory=list)


class OrnaItemUpdate(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    category_id: Optional[str] = None
    notes: Optional[str] = None
    purchase_date: Optional[str] = None
    purchase_price: Optional[str] = None
    estimated_value: Optional[str] = None
    clear_metal_details: bool = False
    metal_details: Optional[OrnaMetalInput] = None
    replace_gemstones: bool = False
    gemstone_details: List[OrnaGemstoneInput] = Field(default_factory=list)


class OrnaItemResponse(BaseModel):
    id: str
    user_id: str
    name: str
    category_id: Optional[str] = None
    category_name: Optional[str] = None
    notes: Optional[str] = None
    purchase_date: Optional[str] = None
    purchase_price: Optional[str] = None
    estimated_value: Optional[str] = None
    currency: str = "INR"
    photos: List[OrnaPhotoResponse] = Field(default_factory=list)
    metal_details: Optional[OrnaMetalResponse] = None
    gemstone_details: List[OrnaGemstoneResponse] = Field(default_factory=list)
    created_at: str
    updated_at: str


class OrnaCategoryCount(BaseModel):
    category_id: Optional[str] = None
    category_name: str
    count: int


class OrnaMetalSummary(BaseModel):
    metal_type: str
    item_count: int
    total_weight_grams: Optional[float] = None


class OrnaDashboardSummary(BaseModel):
    total_items: int
    category_counts: List[OrnaCategoryCount]
    items_with_purchase_price_count: int
    total_purchase_value: Optional[str] = None
    items_with_estimated_value_count: int
    total_estimated_value: Optional[str] = None
    metal_summaries: List[OrnaMetalSummary]
    items_with_photos_count: int
    items_with_gemstones_count: int



class OrnaWearCreate(BaseModel):
    event_id: str = Field(..., min_length=1, max_length=128)
    item_ids: List[str] = Field(..., min_length=1, max_length=100)
    worn_at: datetime


class OrnaWearUpdate(BaseModel):
    worn_at: datetime


class OrnaWearResponse(BaseModel):
    event_id: str
    item_id: str
    item_name: str
    worn_at: str
    created_at: str
    updated_at: str
