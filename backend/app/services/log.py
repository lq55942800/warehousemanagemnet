from sqlalchemy.orm import Session

from app.models.system import OperationLog


def log_operation(
    db: Session,
    user_id: int,
    action: str,
    module: str,
    detail: str = None,
    ip_address: str = None,
):
    """记录操作日志"""
    log = OperationLog(
        user_id=user_id,
        action=action,
        module=module,
        detail=detail,
        ip_address=ip_address,
    )
    db.add(log)
    db.commit()
