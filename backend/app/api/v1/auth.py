import json
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.exceptions import BusinessException, ErrorCode
from app.core.logging_middleware import request_id_ctx
from app.core.rate_limit import limiter
from app.core.response import success, success_page
from app.core.security import verify_password, get_password_hash, create_access_token
from app.models.auth import User, Permission, RolePermission
from app.schemas.auth import (
    LoginRequest,
    PasswordChangeRequest,
    CurrentUserResponse,
)
from app.services.log import log_operation

router = APIRouter(prefix="/auth", tags=["认证"])


@router.post("/login")
@limiter.limit("5/minute")
def login(request: Request, login_data: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == login_data.username).first()

    if not user:
        raise BusinessException(ErrorCode.INVALID_CREDENTIALS)

    if not user.is_active:
        raise BusinessException(ErrorCode.ACCOUNT_DISABLED)

    now = datetime.utcnow()
    if user.lock_until and user.lock_until > now:
        remaining = int((user.lock_until - now).total_seconds() / 60) + 1
        raise BusinessException(ErrorCode.ACCOUNT_LOCKED, f"账号已锁定，请 {remaining} 分钟后重试")

    if not verify_password(login_data.password, user.password_hash):
        user.login_fail_count = (user.login_fail_count or 0) + 1
        if user.login_fail_count >= settings.LOGIN_MAX_FAIL_COUNT:
            user.lock_until = datetime.utcnow() + timedelta(
                minutes=settings.LOGIN_LOCK_MINUTES
            )
        db.commit()
        raise BusinessException(ErrorCode.INVALID_CREDENTIALS)

    user.login_fail_count = 0
    user.lock_until = None
    db.commit()

    access_token = create_access_token(data={"sub": str(user.id)})

    log_operation(
        db=db,
        user_id=user.id,
        action="login",
        module="auth",
        detail=json.dumps({"username": user.username}, ensure_ascii=False),
        ip_address=request.client.host if request.client else None,
    )

    return success(data={"access_token": access_token, "token_type": "bearer", "must_change_password": user.must_change_password})


@router.post("/logout")
def logout(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    log_operation(
        db=db,
        user_id=current_user.id,
        action="logout",
        module="auth",
    )
    return success(message="登出成功")


@router.get("/me")
def get_me(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if current_user.role and current_user.role.code == "admin":
        permission_codes = [p.code for p in db.query(Permission).all()]
    else:
        permission_codes = [
            p.code for p in db.query(Permission)
            .join(RolePermission)
            .filter(RolePermission.role_id == current_user.role_id)
            .all()
        ]

    return success(data=CurrentUserResponse(
        id=current_user.id,
        username=current_user.username,
        real_name=current_user.real_name,
        phone=current_user.phone,
        role_id=current_user.role_id,
        role_name=current_user.role.name if current_user.role else None,
        role_code=current_user.role.code if current_user.role else None,
        is_active=current_user.is_active,
        must_change_password=current_user.must_change_password,
        permissions=permission_codes,
        created_at=current_user.created_at,
    ).model_dump())


@router.put("/me/password")
def change_password(
    request: PasswordChangeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(request.old_password, current_user.password_hash):
        raise BusinessException(ErrorCode.OLD_PASSWORD_INCORRECT)

    current_user.password_hash = get_password_hash(request.new_password)

    if current_user.must_change_password:
        current_user.must_change_password = False

    db.commit()

    log_operation(
        db=db,
        user_id=current_user.id,
        action="update",
        module="auth",
        detail=json.dumps({"action": "change_password"}, ensure_ascii=False),
    )

    return success(message="密码修改成功")
