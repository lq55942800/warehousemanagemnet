from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import BusinessException, ErrorCode
from app.core.security import decode_access_token
from app.models.auth import User, Permission, RolePermission

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    payload = decode_access_token(token)
    if payload is None:
        raise BusinessException(ErrorCode.TOKEN_INVALID)
    user_id = payload.get("sub")
    if user_id is None:
        raise BusinessException(ErrorCode.TOKEN_INVALID)
    user = db.query(User).filter(User.id == int(user_id)).first()
    if user is None:
        raise BusinessException(ErrorCode.TOKEN_INVALID, "用户不存在")
    if not user.is_active:
        raise BusinessException(ErrorCode.ACCOUNT_DISABLED)
    return user


def require_permission(permission_code: str):
    async def permission_checker(
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db),
    ):
        if current_user.role and current_user.role.code == "admin":
            return current_user
        user_permission = db.query(Permission).join(RolePermission).filter(
            RolePermission.role_id == current_user.role_id,
            Permission.code == permission_code,
        ).first()
        if not user_permission:
            raise BusinessException(ErrorCode.FORBIDDEN)
        return current_user
    return permission_checker
