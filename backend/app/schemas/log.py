from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class OperationLogResponse(BaseModel):
    """操作日志响应"""
    id: int
    user_id: Optional[int] = None
    username: Optional[str] = None
    action: str
    module: str
    detail: Optional[str] = None
    ip_address: Optional[str] = None
    created_at: Optional[datetime] = None
