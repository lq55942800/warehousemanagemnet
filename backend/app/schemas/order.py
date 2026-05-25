from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


# ============ 入库单明细 ============

class InboundItemCreate(BaseModel):
    """创建入库单明细"""
    batch_id: Optional[int] = None
    create_new_batch: bool = Field(False, description="是否新建批次")
    new_batch_variety_id: Optional[int] = Field(None, description="新建批次的品种ID")
    location_id: int
    quantity: int = Field(..., gt=0)
    unit_price: Optional[float] = None
    staff_id: Optional[int] = None
    handler_name: str = Field(..., min_length=1, max_length=50)
    remark: Optional[str] = None


class InboundItemResponse(BaseModel):
    """入库单明细响应"""
    id: int
    order_id: int
    batch_id: int
    location_id: int
    quantity: int
    unit_price: Optional[float] = None
    staff_id: Optional[int] = None
    handler_name: str
    remark: Optional[str] = None
    batch_no: Optional[str] = None
    location_code: Optional[str] = None
    variety_id: Optional[int] = None
    variety_name: Optional[str] = None
    variety_unit: Optional[str] = None
    base_id: Optional[int] = None
    greenhouse_id: Optional[int] = None
    zone_id: Optional[int] = None

    model_config = {"from_attributes": True}


# ============ 入库单 ============

class InboundOrderCreate(BaseModel):
    """创建入库单"""
    inbound_type: str = Field(..., min_length=1, max_length=20)
    supplier: Optional[str] = Field(None, max_length=100)
    remark: Optional[str] = None
    items: list[InboundItemCreate] = Field(..., min_length=1)


class InboundOrderUpdate(BaseModel):
    """更新入库单"""
    inbound_type: Optional[str] = Field(None, max_length=20)
    supplier: Optional[str] = Field(None, max_length=100)
    remark: Optional[str] = None
    items: Optional[list[InboundItemCreate]] = None


class InboundOrderResponse(BaseModel):
    """入库单响应"""
    id: int
    order_no: str
    inbound_type: str
    operator_id: int
    total_quantity: int = 0
    total_price: float = 0
    supplier: Optional[str] = None
    status: str = "草稿"
    reject_reason: Optional[str] = None
    remark: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    operator_name: Optional[str] = None

    model_config = {"from_attributes": True}


class InboundOrderDetailResponse(BaseModel):
    """入库单详情响应（含明细行）"""
    id: int
    order_no: str
    inbound_type: str
    operator_id: int
    total_quantity: int = 0
    total_price: float = 0
    supplier: Optional[str] = None
    status: str = "草稿"
    reject_reason: Optional[str] = None
    remark: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    operator_name: Optional[str] = None
    items: list[InboundItemResponse] = []

    model_config = {"from_attributes": True}


class InboundOrderListResponse(BaseModel):
    """入库单列表响应"""
    items: list[InboundOrderResponse]
    total: int
    page: int
    page_size: int


class RejectRequest(BaseModel):
    """驳回请求"""
    reject_reason: str = Field(..., min_length=1)


# ============ 出库单明细 ============

class OutboundItemCreate(BaseModel):
    """创建出库单明细"""
    batch_id: int
    location_id: int
    quantity: int = Field(..., gt=0)
    unit_price: Optional[float] = None
    staff_id: Optional[int] = None
    handler_name: str = Field(..., min_length=1, max_length=50)
    remark: Optional[str] = None


class OutboundItemResponse(BaseModel):
    """出库单明细响应"""
    id: int
    order_id: int
    batch_id: int
    location_id: int
    quantity: int
    unit_price: Optional[float] = None
    staff_id: Optional[int] = None
    handler_name: str
    remark: Optional[str] = None
    batch_no: Optional[str] = None
    location_code: Optional[str] = None

    model_config = {"from_attributes": True}


# ============ 出库单 ============

class OutboundOrderCreate(BaseModel):
    """创建出库单"""
    outbound_type: str = Field(..., min_length=1, max_length=20)
    customer: Optional[str] = Field(None, max_length=100)
    remark: Optional[str] = None
    items: list[OutboundItemCreate] = Field(..., min_length=1)


class OutboundOrderUpdate(BaseModel):
    """更新出库单"""
    outbound_type: Optional[str] = Field(None, max_length=20)
    customer: Optional[str] = Field(None, max_length=100)
    remark: Optional[str] = None
    items: Optional[list[OutboundItemCreate]] = None


class OutboundOrderResponse(BaseModel):
    """出库单响应"""
    id: int
    order_no: str
    outbound_type: str
    operator_id: int
    total_quantity: int = 0
    total_price: float = 0
    customer: Optional[str] = None
    status: str = "草稿"
    reject_reason: Optional[str] = None
    remark: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    operator_name: Optional[str] = None

    model_config = {"from_attributes": True}


class OutboundOrderDetailResponse(BaseModel):
    """出库单详情响应（含明细行）"""
    id: int
    order_no: str
    outbound_type: str
    operator_id: int
    total_quantity: int = 0
    total_price: float = 0
    customer: Optional[str] = None
    status: str = "草稿"
    reject_reason: Optional[str] = None
    remark: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    operator_name: Optional[str] = None
    items: list[OutboundItemResponse] = []

    model_config = {"from_attributes": True}


class OutboundOrderListResponse(BaseModel):
    """出库单列表响应"""
    items: list[OutboundOrderResponse]
    total: int
    page: int
    page_size: int
