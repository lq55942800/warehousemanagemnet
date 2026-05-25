import json

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_permission
from app.core.exceptions import BusinessException, ErrorCode
from app.core.logging_middleware import request_id_ctx
from app.core.response import success, success_page
from app.core.security import get_password_hash
from app.models.auth import User, Role
from app.schemas.auth import UserCreate, UserUpdate, UserResponse, UserListResponse
from app.services.log import log_operation

router = APIRouter(prefix="/users", tags=["用户管理"])


@router.get("")
def list_users(
    username: str = Query(None, description="按用户名筛选"),
    role_id: int = Query(None, description="按角色筛选"),
    is_active: bool = Query(None, description="按状态筛选"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(require_permission("auth:user:list")),
    db: Session = Depends(get_db),
):
    query = db.query(User)

    if username:
        query = query.filter(User.username.contains(username))
    if role_id is not None:
        query = query.filter(User.role_id == role_id)
    if is_active is not None:
        query = query.filter(User.is_active == is_active)

    total = query.count()
    users = query.order_by(User.id.desc()).offset((page - 1) * page_size).limit(page_size).all()

    items = []
    for u in users:
        items.append(UserResponse(
            id=u.id,
            username=u.username,
            real_name=u.real_name,
            phone=u.phone,
            role_id=u.role_id,
            role_name=u.role.name if u.role else None,
            role_code=u.role.code if u.role else None,
            is_active=u.is_active,
            must_change_password=u.must_change_password,
            created_at=u.created_at,
            updated_at=u.updated_at,
        ))

    return success_page(items=[x.model_dump() for x in items], total=total, page=page, page_size=page_size)


@router.get("/simple-list")
def simple_list_users(
    current_user: User = Depends(require_permission("auth:user:list")),
    db: Session = Depends(get_db),
):
    users = db.query(User).filter(User.is_active == True).all()
    data = [{"id": u.id, "username": u.username, "real_name": u.real_name or u.username} for u in users]
    return success(data=data)


@router.post("", status_code=201)
def create_user(
    data: UserCreate,
    current_user: User = Depends(require_permission("auth:user:create")),
    db: Session = Depends(get_db),
):
    existing = db.query(User).filter(User.username == data.username).first()
    if existing:
        raise BusinessException(ErrorCode.RESOURCE_ALREADY_EXISTS, "用户名已存在")

    role = db.query(Role).filter(Role.id == data.role_id).first()
    if not role:
        raise BusinessException(ErrorCode.RESOURCE_NOT_FOUND, "角色不存在")

    user = User(
        username=data.username,
        password_hash=get_password_hash(data.password),
        real_name=data.real_name,
        phone=data.phone,
        role_id=data.role_id,
        must_change_password=data.must_change_password,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    log_operation(
        db=db,
        user_id=current_user.id,
        action="create",
        module="auth",
        detail=json.dumps({"username": user.username}, ensure_ascii=False),
    )

    return success(data=UserResponse(
        id=user.id,
        username=user.username,
        real_name=user.real_name,
        phone=user.phone,
        role_id=user.role_id,
        role_name=role.name,
        role_code=role.code,
        is_active=user.is_active,
        must_change_password=user.must_change_password,
        created_at=user.created_at,
        updated_at=user.updated_at,
    ).model_dump())


@router.get("/{user_id}")
def get_user(
    user_id: int,
    current_user: User = Depends(require_permission("auth:user:list")),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise BusinessException(ErrorCode.RESOURCE_NOT_FOUND, "用户不存在")

    return success(data=UserResponse(
        id=user.id,
        username=user.username,
        real_name=user.real_name,
        phone=user.phone,
        role_id=user.role_id,
        role_name=user.role.name if user.role else None,
        role_code=user.role.code if user.role else None,
        is_active=user.is_active,
        must_change_password=user.must_change_password,
        created_at=user.created_at,
        updated_at=user.updated_at,
    ).model_dump())


@router.put("/{user_id}")
def update_user(
    user_id: int,
    data: UserUpdate,
    current_user: User = Depends(require_permission("auth:user:update")),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise BusinessException(ErrorCode.RESOURCE_NOT_FOUND, "用户不存在")

    if data.real_name is not None:
        user.real_name = data.real_name
    if data.phone is not None:
        user.phone = data.phone
    if data.role_id is not None:
        role = db.query(Role).filter(Role.id == data.role_id).first()
        if not role:
            raise BusinessException(ErrorCode.RESOURCE_NOT_FOUND, "角色不存在")
        user.role_id = data.role_id
    if data.is_active is not None:
        user.is_active = data.is_active

    db.commit()
    db.refresh(user)

    log_operation(
        db=db,
        user_id=current_user.id,
        action="update",
        module="auth",
        detail=json.dumps({"user_id": user_id, "username": user.username}, ensure_ascii=False),
    )

    return success(data=UserResponse(
        id=user.id,
        username=user.username,
        real_name=user.real_name,
        phone=user.phone,
        role_id=user.role_id,
        role_name=user.role.name if user.role else None,
        role_code=user.role.code if user.role else None,
        is_active=user.is_active,
        must_change_password=user.must_change_password,
        created_at=user.created_at,
        updated_at=user.updated_at,
    ).model_dump())


@router.put("/{user_id}/reset-password")
def reset_password(
    user_id: int,
    current_user: User = Depends(require_permission("auth:user:update")),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise BusinessException(ErrorCode.RESOURCE_NOT_FOUND, "用户不存在")

    user.password_hash = get_password_hash("123456")
    user.must_change_password = True
    db.commit()

    log_operation(
        db=db,
        user_id=current_user.id,
        action="update",
        module="auth",
        detail=json.dumps({"action": "reset_password", "user_id": user_id}, ensure_ascii=False),
    )

    return success(message="密码已重置为 123456")


@router.put("/{user_id}/toggle-active")
def toggle_active(
    user_id: int,
    current_user: User = Depends(require_permission("auth:user:update")),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise BusinessException(ErrorCode.RESOURCE_NOT_FOUND, "用户不存在")

    if user.id == current_user.id:
        raise BusinessException(ErrorCode.CANNOT_DISABLE_SELF)

    user.is_active = not user.is_active
    db.commit()

    action_text = "启用" if user.is_active else "禁用"
    log_operation(
        db=db,
        user_id=current_user.id,
        action="update",
        module="auth",
        detail=json.dumps({"action": "toggle_active", "user_id": user_id, "is_active": user.is_active}, ensure_ascii=False),
    )

    return success(message=f"用户已{action_text}")
