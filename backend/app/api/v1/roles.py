from collections import defaultdict

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_permission
from app.core.exceptions import BusinessException, ErrorCode
from app.core.response import success, success_page
from app.models.auth import User, Role, Permission, RolePermission
from app.schemas.auth import (
    RoleResponse,
    RolePermissionUpdate,
    PermissionResponse,
    PermissionGroupResponse,
)

router = APIRouter(prefix="/roles", tags=["角色权限"])


@router.get("")
def list_roles(
    current_user: User = Depends(require_permission("auth:role:list")),
    db: Session = Depends(get_db),
):
    roles = db.query(Role).order_by(Role.id).all()
    return success(data=[RoleResponse.model_validate(r).model_dump() for r in roles])


@router.put("/{role_id}/permissions")
def update_role_permissions(
    role_id: int,
    data: RolePermissionUpdate,
    current_user: User = Depends(require_permission("auth:role:update")),
    db: Session = Depends(get_db),
):
    role = db.query(Role).filter(Role.id == role_id).first()
    if not role:
        raise BusinessException(ErrorCode.RESOURCE_NOT_FOUND, "角色不存在")

    db.query(RolePermission).filter(RolePermission.role_id == role_id).delete()

    for perm_id in data.permission_ids:
        rp = RolePermission(role_id=role_id, permission_id=perm_id)
        db.add(rp)

    db.commit()

    return success(message="权限更新成功")


@router.get("/permissions")
def list_permissions(
    current_user: User = Depends(require_permission("auth:role:list")),
    db: Session = Depends(get_db),
):
    permissions = db.query(Permission).order_by(Permission.id).all()

    groups = defaultdict(list)
    for p in permissions:
        groups[p.module].append(PermissionResponse(
            id=p.id,
            code=p.code,
            name=p.name,
            module=p.module,
            created_at=p.created_at,
        ))

    result = []
    for module, perms in groups.items():
        result.append(PermissionGroupResponse(module=module, permissions=perms))

    return success(data=[PermissionGroupResponse(module=g.module, permissions=[p.model_dump() for p in g.permissions]).model_dump() for g in result])
