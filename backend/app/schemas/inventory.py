from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class InventoryItemResponse(BaseModel):
    """库存列表行"""
    id: int
    variety_name: str
    category: str
    batch_id: int
    batch_no: str
    supplier: Optional[str] = None
    base_id: int
    base_name: str
    greenhouse_id: int
    greenhouse_name: str
    zone_id: int
    zone_name: str
    location_id: int
    location_code: str
    location_name: str
    quantity: int
    unit: str
    unit_price: Optional[float] = None


class BaseDistribution(BaseModel):
    """基地库存分布"""
    base_id: int
    base_name: str
    quantity: int


class CategoryDistribution(BaseModel):
    """分类库存分布"""
    category: str
    quantity: int


class InventorySummaryResponse(BaseModel):
    """库存汇总统计"""
    total_quantity: int
    total_varieties: int
    total_batches: int
    by_base: list[BaseDistribution]
    by_category: list[CategoryDistribution]


class StockMovementResponse(BaseModel):
    """库存流水响应"""
    id: int
    movement_type: str
    item_id: Optional[int] = None
    batch_id: Optional[int] = None
    variety_name: Optional[str] = None
    batch_no: Optional[str] = None
    from_location_id: Optional[int] = None
    to_location_id: Optional[int] = None
    quantity: int
    staff_id: Optional[int] = None
    handler_name: Optional[str] = None
    operator_id: Optional[int] = None
    operator_name: Optional[str] = None
    order_no: Optional[str] = None
    is_reversal: bool = False
    remark: Optional[str] = None
    created_at: Optional[datetime] = None
