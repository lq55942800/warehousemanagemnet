import json

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import require_permission
from app.core.exceptions import BusinessException, ErrorCode
from app.core.response import success, success_page
from app.models.approval import ApprovalChain, ApprovalChainStep, ApprovalInstance
from app.models.auth import User, Role
from app.schemas.approval import (
    ApprovalChainCreate,
    ApprovalChainUpdate,
    ApprovalChainResponse,
    ApprovalChainStepResponse,
)
from app.services.approval import (
    get_active_chain,
    build_instance_response,
    get_pending_approvals,
)
from app.services.log import log_operation

router = APIRouter(prefix="/approval-chains", tags=["审批链管理"])


def _build_chain_response(chain: ApprovalChain, db: Session) -> dict:
    steps = []
    for step in chain.steps:
        approver_name = _get_approver_name(db, step.approver_type, step.approver_id)
        steps.append({
            "id": step.id,
            "chain_id": step.chain_id,
            "step_no": step.step_no,
            "step_name": step.step_name,
            "approver_type": step.approver_type,
            "approver_id": step.approver_id,
            "approver_name": approver_name,
        })
    return {
        "id": chain.id,
        "name": chain.name,
        "order_type": chain.order_type,
        "is_active": chain.is_active,
        "created_at": chain.created_at,
        "updated_at": chain.updated_at,
        "steps": steps,
    }


def _get_approver_name(db: Session, approver_type: str, approver_id: int) -> str | None:
    if approver_type == "role":
        role = db.query(Role).filter(Role.id == approver_id).first()
        return role.name if role else None
    elif approver_type == "user":
        user = db.query(User).filter(User.id == approver_id).first()
        return user.real_name or user.username if user else None
    return None


@router.get("")
def list_approval_chains(
    order_type: str = Query(None, description="按单据类型筛选"),
    current_user: User = Depends(require_permission("system:manage")),
    db: Session = Depends(get_db),
):
    query = db.query(ApprovalChain)
    if order_type:
        query = query.filter(ApprovalChain.order_type == order_type)
    chains = query.order_by(ApprovalChain.id).all()
    return success(data=[_build_chain_response(c, db) for c in chains])


@router.post("")
def create_approval_chain(
    data: ApprovalChainCreate,
    current_user: User = Depends(require_permission("system:manage")),
    db: Session = Depends(get_db),
):
    type_count = db.query(ApprovalChain).filter(
        ApprovalChain.order_type == data.order_type
    ).count()
    if type_count >= 3:
        raise BusinessException(ErrorCode.APPROVAL_CHAIN_TYPE_LIMIT)

    if data.is_active:
        existing = get_active_chain(db, data.order_type)
        if existing:
            raise BusinessException(ErrorCode.APPROVAL_CHAIN_ACTIVE_EXISTS)

    chain = ApprovalChain(
        name=data.name,
        order_type=data.order_type,
        is_active=data.is_active,
    )
    db.add(chain)
    db.flush()

    for step_data in data.steps:
        step = ApprovalChainStep(
            chain_id=chain.id,
            step_no=step_data.step_no,
            step_name=step_data.step_name,
            approver_type=step_data.approver_type,
            approver_id=step_data.approver_id,
        )
        db.add(step)

    db.commit()
    db.refresh(chain)

    log_operation(
        db=db,
        user_id=current_user.id,
        action="create",
        module="approval",
        detail=json.dumps({"chain_id": chain.id, "name": data.name}, ensure_ascii=False),
    )

    return success(data=_build_chain_response(chain, db))


@router.get("/{chain_id}")
def get_approval_chain(
    chain_id: int,
    current_user: User = Depends(require_permission("system:manage")),
    db: Session = Depends(get_db),
):
    chain = db.query(ApprovalChain).filter(ApprovalChain.id == chain_id).first()
    if not chain:
        raise BusinessException(ErrorCode.RESOURCE_NOT_FOUND, "审批链不存在")
    return success(data=_build_chain_response(chain, db))


@router.put("/{chain_id}")
def update_approval_chain(
    chain_id: int,
    data: ApprovalChainUpdate,
    current_user: User = Depends(require_permission("system:manage")),
    db: Session = Depends(get_db),
):
    chain = db.query(ApprovalChain).filter(ApprovalChain.id == chain_id).first()
    if not chain:
        raise BusinessException(ErrorCode.RESOURCE_NOT_FOUND, "审批链不存在")

    if data.is_active is True and not chain.is_active:
        existing = get_active_chain(db, chain.order_type)
        if existing and existing.id != chain.id:
            raise BusinessException(ErrorCode.APPROVAL_CHAIN_ACTIVE_EXISTS)

    if data.name is not None:
        chain.name = data.name
    if data.is_active is not None:
        chain.is_active = data.is_active

    if data.steps is not None:
        db.query(ApprovalChainStep).filter(ApprovalChainStep.chain_id == chain_id).delete()
        for step_data in data.steps:
            step = ApprovalChainStep(
                chain_id=chain.id,
                step_no=step_data.step_no,
                step_name=step_data.step_name,
                approver_type=step_data.approver_type,
                approver_id=step_data.approver_id,
            )
            db.add(step)

    db.commit()
    db.refresh(chain)

    log_operation(
        db=db,
        user_id=current_user.id,
        action="update",
        module="approval",
        detail=json.dumps({"chain_id": chain.id}, ensure_ascii=False),
    )

    return success(data=_build_chain_response(chain, db))


@router.put("/{chain_id}/toggle-active")
def toggle_active(
    chain_id: int,
    current_user: User = Depends(require_permission("system:manage")),
    db: Session = Depends(get_db),
):
    chain = db.query(ApprovalChain).filter(ApprovalChain.id == chain_id).first()
    if not chain:
        raise BusinessException(ErrorCode.RESOURCE_NOT_FOUND, "审批链不存在")

    if not chain.is_active:
        existing = get_active_chain(db, chain.order_type)
        if existing and existing.id != chain.id:
            raise BusinessException(ErrorCode.APPROVAL_CHAIN_ACTIVE_EXISTS)

    chain.is_active = not chain.is_active
    db.commit()
    db.refresh(chain)

    log_operation(
        db=db,
        user_id=current_user.id,
        action="toggle_active" if chain.is_active else "toggle_inactive",
        module="approval",
        detail=json.dumps({"chain_id": chain.id, "is_active": chain.is_active}, ensure_ascii=False),
    )

    return success(data=_build_chain_response(chain, db))


@router.delete("/{chain_id}")
def delete_approval_chain(
    chain_id: int,
    current_user: User = Depends(require_permission("system:manage")),
    db: Session = Depends(get_db),
):
    chain = db.query(ApprovalChain).filter(ApprovalChain.id == chain_id).first()
    if not chain:
        raise BusinessException(ErrorCode.RESOURCE_NOT_FOUND, "审批链不存在")

    if chain.is_active:
        raise BusinessException(ErrorCode.INVALID_STATE, "启用的审批链不可删除，请先禁用")

    db.query(ApprovalChainStep).filter(ApprovalChainStep.chain_id == chain_id).delete()
    db.delete(chain)
    db.commit()

    log_operation(
        db=db,
        user_id=current_user.id,
        action="delete",
        module="approval",
        detail=json.dumps({"chain_id": chain_id}, ensure_ascii=False),
    )

    return success(message="删除成功")


@router.get("/instances/{order_type}/{order_id}")
def get_approval_instance(
    order_type: str,
    order_id: int,
    current_user: User = Depends(require_permission("inbound:view")),
    db: Session = Depends(get_db),
):
    from app.services.approval import get_approval_instance as get_inst
    instance = get_inst(db, order_type, order_id)
    if not instance:
        return success(data=None)
    return success(data=build_instance_response(instance, db))


@router.get("/pending/list")
def list_pending_approvals(
    current_user: User = Depends(require_permission("inbound:view")),
    db: Session = Depends(get_db),
):
    items = get_pending_approvals(db, current_user)
    return success(data=items)
