from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, Field


# ============ 花卉品种 ============

class FlowerVarietyCreate(BaseModel):
    """创建花卉品种"""
    name: str = Field(..., min_length=1, max_length=100)
    category: str = Field(..., min_length=1, max_length=20)
    color: Optional[str] = Field(None, max_length=50)
    specifications: Optional[str] = None
    unit: str = Field(..., min_length=1, max_length=20)
    remark: Optional[str] = None


class FlowerVarietyUpdate(BaseModel):
    """更新花卉品种"""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    category: Optional[str] = Field(None, max_length=20)
    color: Optional[str] = Field(None, max_length=50)
    specifications: Optional[str] = None
    unit: Optional[str] = Field(None, max_length=20)
    remark: Optional[str] = None


class FlowerVarietyResponse(BaseModel):
    """花卉品种响应"""
    id: int
    name: str
    category: str
    color: Optional[str] = None
    specifications: Optional[str] = None
    unit: str
    remark: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class FlowerVarietyDetailResponse(BaseModel):
    """花卉品种详情响应（含关联批次列表）"""
    id: int
    name: str
    category: str
    color: Optional[str] = None
    specifications: Optional[str] = None
    unit: str
    remark: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    batches: list["FlowerBatchResponse"] = []

    model_config = {"from_attributes": True}


class FlowerVarietyListResponse(BaseModel):
    """花卉品种列表响应"""
    items: list[FlowerVarietyResponse]
    total: int
    page: int
    page_size: int


# ============ 花卉批次 ============

class FlowerBatchCreate(BaseModel):
    """创建花卉批次"""
    variety_id: int
    batch_no: str = Field(..., min_length=1, max_length=50)
    supplier: Optional[str] = Field(None, max_length=100)
    production_date: Optional[date] = None
    unit_price: Optional[float] = None
    status: str = Field("活跃", max_length=20)
    remark: Optional[str] = None


class FlowerBatchUpdate(BaseModel):
    """更新花卉批次"""
    variety_id: Optional[int] = None
    batch_no: Optional[str] = Field(None, min_length=1, max_length=50)
    supplier: Optional[str] = Field(None, max_length=100)
    production_date: Optional[date] = None
    unit_price: Optional[float] = None
    status: Optional[str] = Field(None, max_length=20)
    remark: Optional[str] = None


class FlowerBatchResponse(BaseModel):
    """花卉批次响应"""
    id: int
    variety_id: int
    batch_no: str
    supplier: Optional[str] = None
    production_date: Optional[date] = None
    quantity: int = 0
    unit_price: Optional[float] = None
    status: str = "活跃"
    remark: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    variety_name: Optional[str] = None

    model_config = {"from_attributes": True}


class InventoryDistribution(BaseModel):
    """库存分布"""
    location_id: int
    location_code: str
    location_name: Optional[str] = None
    quantity: int


class FlowerBatchDetailResponse(BaseModel):
    """花卉批次详情响应（含各库位库存分布）"""
    id: int
    variety_id: int
    batch_no: str
    supplier: Optional[str] = None
    production_date: Optional[date] = None
    quantity: int = 0
    unit_price: Optional[float] = None
    status: str = "活跃"
    remark: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    variety_name: Optional[str] = None
    distribution: list[InventoryDistribution] = []

    model_config = {"from_attributes": True}


class FlowerBatchListResponse(BaseModel):
    """花卉批次列表响应"""
    items: list[FlowerBatchResponse]
    total: int
    page: int
    page_size: int
