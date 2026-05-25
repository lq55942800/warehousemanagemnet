from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import require_permission
from app.core.response import success_page
from app.models.auth import User
from app.models.system import OperationLog
from app.schemas.system import OperationLogResponse

router = APIRouter(prefix="/operation-logs", tags=["操作日志"])


@router.get("")
def list_operation_logs(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    module: str = Query(None, description="模块"),
    action: str = Query(None, description="操作类型"),
    user_id: int = Query(None, description="用户ID"),
    start_date: str = Query(None, description="开始日期 YYYY-MM-DD"),
    end_date: str = Query(None, description="结束日期 YYYY-MM-DD"),
    current_user: User = Depends(require_permission("system:log")),
    db: Session = Depends(get_db),
):
    """操作日志列表（分页、筛选）"""
    query = db.query(OperationLog)

    if module:
        query = query.filter(OperationLog.module == module)
    if action:
        query = query.filter(OperationLog.action == action)
    if user_id is not None:
        query = query.filter(OperationLog.user_id == user_id)
    if start_date:
        query = query.filter(OperationLog.created_at >= start_date)
    if end_date:
        query = query.filter(OperationLog.created_at <= end_date + " 23:59:59")

    total = query.count()
    rows = query.order_by(OperationLog.id.desc()).offset((page - 1) * page_size).limit(page_size).all()

    items = []
    for log in rows:
        username = None
        if log.user_id:
            user = db.query(User).filter(User.id == log.user_id).first()
            if user:
                username = user.real_name or user.username

        items.append(OperationLogResponse(
            id=log.id,
            user_id=log.user_id,
            username=username,
            action=log.action,
            module=log.module,
            detail=log.detail,
            ip_address=log.ip_address,
            created_at=log.created_at,
        ).model_dump())

    return success_page(items=items, total=total, page=page, page_size=page_size)
