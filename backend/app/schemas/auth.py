from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


# ============ 登录 ============

class LoginRequest(BaseModel):
    """登录请求"""
    username: str = Field(..., min_length=1, max_length=50)
    password: str = Field(..., min_length=1, max_length=128)


class LoginResponse(BaseModel):
    """登录响应"""
    access_token: str
    token_type: str = "bearer"
    must_change_password: bool


# ============ 密码修改 ============

class PasswordChangeRequest(BaseModel):
    """修改密码请求"""
    old_password: str = Field(..., min_length=1)
    new_password: str = Field(..., min_length=6, max_length=128)


# ============ 用户 ============

class UserCreate(BaseModel):
    """创建用户"""
    username: str = Field(..., min_length=2, max_length=50)
    password: str = Field(..., min_length=6, max_length=128)
    real_name: Optional[str] = Field(None, max_length=50)
    phone: Optional[str] = Field(None, max_length=20)
    role_id: int
    must_change_password: bool = True


class UserUpdate(BaseModel):
    """更新用户"""
    real_name: Optional[str] = Field(None, max_length=50)
    phone: Optional[str] = Field(None, max_length=20)
    role_id: Optional[int] = None
    is_active: Optional[bool] = None


class UserResponse(BaseModel):
    """用户响应"""
    id: int
    username: str
    real_name: Optional[str] = None
    phone: Optional[str] = None
    role_id: int
    role_name: Optional[str] = None
    role_code: Optional[str] = None
    is_active: bool
    must_change_password: bool
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class UserListResponse(BaseModel):
    """用户列表响应"""
    items: list[UserResponse]
    total: int
    page: int
    page_size: int


# ============ 角色 ============

class RoleResponse(BaseModel):
    """角色响应"""
    id: int
    code: str
    name: str
    description: Optional[str] = None
    is_preset: bool
    created_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class RolePermissionUpdate(BaseModel):
    """更新角色权限"""
    permission_ids: list[int]


# ============ 权限 ============

class PermissionResponse(BaseModel):
    """权限响应"""
    id: int
    code: str
    name: str
    module: str
    created_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class PermissionGroupResponse(BaseModel):
    """按模块分组的权限响应"""
    module: str
    permissions: list[PermissionResponse]


# ============ 当前用户信息 ============

class CurrentUserResponse(BaseModel):
    """当前用户信息响应（含角色和权限）"""
    id: int
    username: str
    real_name: Optional[str] = None
    phone: Optional[str] = None
    role_id: int
    role_name: Optional[str] = None
    role_code: Optional[str] = None
    is_active: bool
    must_change_password: bool
    permissions: list[str] = []  # 权限码列表
    created_at: Optional[datetime] = None
