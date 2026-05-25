from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class StaffCreate(BaseModel):
    """创建员工"""
    name: str = Field(..., min_length=1, max_length=50)
    phone: Optional[str] = Field(None, max_length=20)
    department: Optional[str] = Field(None, max_length=50)
    status: str = Field("在职", max_length=20)
    remark: Optional[str] = None


class StaffUpdate(BaseModel):
    """更新员工"""
    name: Optional[str] = Field(None, min_length=1, max_length=50)
    phone: Optional[str] = Field(None, max_length=20)
    department: Optional[str] = Field(None, max_length=50)
    remark: Optional[str] = None


class StaffResponse(BaseModel):
    """员工响应"""
    id: int
    name: str
    phone: Optional[str] = None
    department: Optional[str] = None
    status: str = "在职"
    remark: Optional[str] = None
    created_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class StaffListResponse(BaseModel):
    """员工列表响应"""
    items: list[StaffResponse]
    total: int
    page: int
    page_size: int
