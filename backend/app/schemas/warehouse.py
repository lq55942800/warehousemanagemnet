from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


# ============ 基地 ============

class BaseCreate(BaseModel):
    """创建基地"""
    name: str = Field(..., min_length=1, max_length=100)
    address: Optional[str] = Field(None, max_length=200)
    manager_id: Optional[int] = None
    status: str = Field("启用", max_length=20)
    remark: Optional[str] = None


class BaseUpdate(BaseModel):
    """更新基地"""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    address: Optional[str] = Field(None, max_length=200)
    manager_id: Optional[int] = None
    status: Optional[str] = Field(None, max_length=20)
    remark: Optional[str] = None


class BaseResponse(BaseModel):
    """基地响应"""
    id: int
    name: str
    address: Optional[str] = None
    manager_id: Optional[int] = None
    status: str = "启用"
    remark: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class BaseDetailResponse(BaseModel):
    """基地详情响应（含温室列表和库存统计）"""
    id: int
    name: str
    address: Optional[str] = None
    manager_id: Optional[int] = None
    status: str = "启用"
    remark: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    greenhouses: list["GreenhouseResponse"] = []
    greenhouse_count: int = 0

    model_config = {"from_attributes": True}


class BaseListResponse(BaseModel):
    """基地列表响应"""
    items: list[BaseResponse]
    total: int
    page: int
    page_size: int


# ============ 温室 ============

class GreenhouseCreate(BaseModel):
    """创建温室"""
    name: str = Field(..., min_length=1, max_length=100)
    address: Optional[str] = Field(None, max_length=200)
    manager_id: Optional[int] = None
    status: str = Field("启用", max_length=20)
    remark: Optional[str] = None


class GreenhouseUpdate(BaseModel):
    """更新温室"""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    address: Optional[str] = Field(None, max_length=200)
    manager_id: Optional[int] = None
    status: Optional[str] = Field(None, max_length=20)
    remark: Optional[str] = None


class GreenhouseResponse(BaseModel):
    """温室响应"""
    id: int
    base_id: int
    name: str
    address: Optional[str] = None
    manager_id: Optional[int] = None
    status: str = "启用"
    remark: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    total_area: Optional[float] = None
    total_capacity: Optional[int] = None
    remaining_capacity: Optional[int] = None

    model_config = {"from_attributes": True}


class GreenhouseDetailResponse(BaseModel):
    """温室详情响应（含区域和库位统计）"""
    id: int
    base_id: int
    name: str
    address: Optional[str] = None
    manager_id: Optional[int] = None
    status: str = "启用"
    remark: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    zones: list["ZoneResponse"] = []
    zone_count: int = 0
    location_count: int = 0

    model_config = {"from_attributes": True}


# ============ 区域 ============

class ZoneCreate(BaseModel):
    """创建区域"""
    name: str = Field(..., min_length=1, max_length=100)
    zone_type: str = Field(..., min_length=1, max_length=20)
    area_size: Optional[float] = None
    location_count: Optional[int] = Field(None, ge=0, description="自动创建的库位数量")
    remark: Optional[str] = None


class ZoneUpdate(BaseModel):
    """更新区域"""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    zone_type: Optional[str] = Field(None, max_length=20)
    area_size: Optional[float] = None
    remark: Optional[str] = None


class ZoneResponse(BaseModel):
    """区域响应"""
    id: int
    greenhouse_id: int
    name: str
    zone_type: str
    area_size: Optional[float] = None
    remark: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


# ============ 库位 ============

class LocationCreate(BaseModel):
    """创建库位"""
    code: str = Field(..., min_length=1, max_length=50)
    name: str = Field(..., min_length=1, max_length=100)
    capacity: int = Field(0, ge=0)
    remark: Optional[str] = None


class LocationUpdate(BaseModel):
    """更新库位"""
    code: Optional[str] = Field(None, min_length=1, max_length=50)
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    capacity: Optional[int] = Field(None, ge=0)
    remark: Optional[str] = None


class LocationResponse(BaseModel):
    """库位响应（含当前数量和使用率）"""
    id: int
    zone_id: int
    code: str
    name: str
    capacity: int = 0
    remark: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    current_count: int = 0
    usage_rate: float = 0.0

    model_config = {"from_attributes": True}
