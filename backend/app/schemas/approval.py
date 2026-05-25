from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class ApprovalChainStepCreate(BaseModel):
    step_no: int = Field(..., gt=0)
    step_name: str = Field(..., min_length=1, max_length=50)
    approver_type: str = Field(..., pattern="^(role|user)$")
    approver_id: int = Field(..., gt=0)


class ApprovalChainStepResponse(BaseModel):
    id: int
    chain_id: int
    step_no: int
    step_name: str
    approver_type: str
    approver_id: int
    approver_name: Optional[str] = None

    model_config = {"from_attributes": True}


class ApprovalChainCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=50)
    order_type: str = Field(..., pattern="^(入库单|出库单|调拨单|报损单)$")
    is_active: bool = False
    steps: list[ApprovalChainStepCreate] = Field(..., min_length=1)


class ApprovalChainUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=50)
    is_active: Optional[bool] = None
    steps: Optional[list[ApprovalChainStepCreate]] = None


class ApprovalChainResponse(BaseModel):
    id: int
    name: str
    order_type: str
    is_active: bool
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    steps: list[ApprovalChainStepResponse] = []

    model_config = {"from_attributes": True}


class ApprovalInstanceStepResponse(BaseModel):
    id: int
    step_no: int
    step_name: str
    approver_type: str
    approver_id: int
    approver_name: Optional[str] = None
    status: str
    approver_user_id: Optional[int] = None
    approver_user_name: Optional[str] = None
    approved_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class ApprovalInstanceResponse(BaseModel):
    id: int
    order_type: str
    order_id: int
    chain_id: int
    current_step: int
    total_steps: int
    status: str
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    steps: list[ApprovalInstanceStepResponse] = []

    model_config = {"from_attributes": True}


class PendingApprovalItem(BaseModel):
    instance_id: int
    order_type: str
    order_id: int
    step_no: int
    step_name: str
    order_no: Optional[str] = None
    created_at: Optional[datetime] = None

    model_config = {"from_attributes": True}
