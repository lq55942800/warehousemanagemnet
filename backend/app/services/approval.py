from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.exceptions import BusinessException, ErrorCode
from app.models.approval import ApprovalChain, ApprovalChainStep, ApprovalInstance, ApprovalInstanceStep
from app.models.auth import User, Role


def get_active_chain(db: Session, order_type: str) -> ApprovalChain | None:
    return db.query(ApprovalChain).filter(
        ApprovalChain.order_type == order_type,
        ApprovalChain.is_active == True,
    ).first()


def create_approval_instance(db: Session, order_type: str, order_id: int) -> ApprovalInstance | None:
    chain = get_active_chain(db, order_type)
    if not chain:
        return None

    existing = db.query(ApprovalInstance).filter(
        ApprovalInstance.order_type == order_type,
        ApprovalInstance.order_id == order_id,
    ).first()
    if existing:
        return existing

    chain_steps = db.query(ApprovalChainStep).filter(
        ApprovalChainStep.chain_id == chain.id
    ).order_by(ApprovalChainStep.step_no).all()

    if not chain_steps:
        return None

    instance = ApprovalInstance(
        order_type=order_type,
        order_id=order_id,
        chain_id=chain.id,
        current_step=1,
        total_steps=len(chain_steps),
        status="审批中",
    )
    db.add(instance)
    db.flush()

    for step in chain_steps:
        snapshot = ApprovalInstanceStep(
            instance_id=instance.id,
            step_no=step.step_no,
            step_name=step.step_name,
            approver_type=step.approver_type,
            approver_id=step.approver_id,
            status="待审批",
        )
        db.add(snapshot)

    db.flush()
    return instance


def is_current_approver(db: Session, instance: ApprovalInstance, user: User) -> bool:
    step = db.query(ApprovalInstanceStep).filter(
        ApprovalInstanceStep.instance_id == instance.id,
        ApprovalInstanceStep.step_no == instance.current_step,
    ).first()
    if not step:
        return False

    if step.approver_type == "role":
        return user.role_id == step.approver_id
    elif step.approver_type == "user":
        return user.id == step.approver_id
    return False


def approve_step(db: Session, instance: ApprovalInstance, user: User) -> bool:
    step = db.query(ApprovalInstanceStep).filter(
        ApprovalInstanceStep.instance_id == instance.id,
        ApprovalInstanceStep.step_no == instance.current_step,
    ).first()
    if not step:
        raise BusinessException(ErrorCode.INVALID_STATE, "当前审批步骤不存在")

    step.status = "已通过"
    step.approver_user_id = user.id
    step.approved_at = func.now()

    if instance.current_step >= instance.total_steps:
        instance.status = "已通过"
        instance.updated_at = func.now()
        return True
    else:
        instance.current_step += 1
        instance.updated_at = func.now()
        return False


def reject_step(db: Session, instance: ApprovalInstance, user: User, reason: str):
    step = db.query(ApprovalInstanceStep).filter(
        ApprovalInstanceStep.instance_id == instance.id,
        ApprovalInstanceStep.step_no == instance.current_step,
    ).first()
    if not step:
        raise BusinessException(ErrorCode.INVALID_STATE, "当前审批步骤不存在")

    step.status = "已驳回"
    step.approver_user_id = user.id
    step.approved_at = func.now()

    instance.status = "已驳回"
    instance.updated_at = func.now()


def delete_approval_instance(db: Session, order_type: str, order_id: int):
    instance = db.query(ApprovalInstance).filter(
        ApprovalInstance.order_type == order_type,
        ApprovalInstance.order_id == order_id,
    ).first()
    if instance:
        db.query(ApprovalInstanceStep).filter(
            ApprovalInstanceStep.instance_id == instance.id
        ).delete()
        db.delete(instance)
        db.flush()


def void_approval_instance(db: Session, order_type: str, order_id: int):
    instance = db.query(ApprovalInstance).filter(
        ApprovalInstance.order_type == order_type,
        ApprovalInstance.order_id == order_id,
    ).first()
    if instance:
        instance.status = "已作废"
        instance.updated_at = func.now()
        db.flush()


def get_approval_instance(db: Session, order_type: str, order_id: int) -> ApprovalInstance | None:
    return db.query(ApprovalInstance).filter(
        ApprovalInstance.order_type == order_type,
        ApprovalInstance.order_id == order_id,
    ).first()


def build_instance_response(instance: ApprovalInstance, db: Session) -> dict:
    steps = db.query(ApprovalInstanceStep).filter(
        ApprovalInstanceStep.instance_id == instance.id
    ).order_by(ApprovalInstanceStep.step_no).all()

    step_responses = []
    for step in steps:
        approver_name = _get_approver_name(db, step.approver_type, step.approver_id)
        approver_user_name = None
        if step.approver_user_id:
            user = db.query(User).filter(User.id == step.approver_user_id).first()
            approver_user_name = user.real_name or user.username if user else None
        step_responses.append({
            "id": step.id,
            "step_no": step.step_no,
            "step_name": step.step_name,
            "approver_type": step.approver_type,
            "approver_id": step.approver_id,
            "approver_name": approver_name,
            "status": step.status,
            "approver_user_id": step.approver_user_id,
            "approver_user_name": approver_user_name,
            "approved_at": step.approved_at,
        })

    return {
        "id": instance.id,
        "order_type": instance.order_type,
        "order_id": instance.order_id,
        "chain_id": instance.chain_id,
        "current_step": instance.current_step,
        "total_steps": instance.total_steps,
        "status": instance.status,
        "created_at": instance.created_at,
        "updated_at": instance.updated_at,
        "steps": step_responses,
    }


def get_pending_approvals(db: Session, user: User) -> list[dict]:
    instances = db.query(ApprovalInstance).filter(
        ApprovalInstance.status == "审批中",
    ).all()

    result = []
    for inst in instances:
        step = db.query(ApprovalInstanceStep).filter(
            ApprovalInstanceStep.instance_id == inst.id,
            ApprovalInstanceStep.step_no == inst.current_step,
        ).first()
        if not step:
            continue

        is_approver = False
        if step.approver_type == "role" and user.role_id == step.approver_id:
            is_approver = True
        elif step.approver_type == "user" and user.id == step.approver_id:
            is_approver = True

        if not is_approver:
            continue

        order_no = _get_order_no(db, inst.order_type, inst.order_id)

        result.append({
            "instance_id": inst.id,
            "order_type": inst.order_type,
            "order_id": inst.order_id,
            "step_no": step.step_no,
            "step_name": step.step_name,
            "order_no": order_no,
            "created_at": inst.created_at,
        })

    return result


def _get_approver_name(db: Session, approver_type: str, approver_id: int) -> str | None:
    if approver_type == "role":
        role = db.query(Role).filter(Role.id == approver_id).first()
        return role.name if role else None
    elif approver_type == "user":
        user = db.query(User).filter(User.id == approver_id).first()
        return user.real_name or user.username if user else None
    return None


def _get_order_no(db: Session, order_type: str, order_id: int) -> str | None:
    from app.models.order import InboundOrder, OutboundOrder
    model_map = {
        "入库单": InboundOrder,
        "出库单": OutboundOrder,
    }
    model = model_map.get(order_type)
    if not model:
        return None
    order = db.query(model).filter(model.id == order_id).first()
    return order.order_no if order else None
