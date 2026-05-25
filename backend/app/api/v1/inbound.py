import json
from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import require_permission, get_current_user
from app.core.exceptions import BusinessException, ErrorCode, raise_not_found, raise_already_exists, raise_invalid_state
from app.core.response import success, success_page
from app.models.auth import User
from app.models.flower import FlowerBatch, FlowerVariety
from app.models.inventory import Inventory, StockMovement
from app.models.order import InboundOrder, InboundItem
from app.models.system import Staff
from app.models.warehouse import Location
from app.schemas.order import (
    InboundOrderCreate,
    InboundOrderUpdate,
    InboundOrderResponse,
    InboundOrderDetailResponse,
    InboundOrderListResponse,
    InboundItemResponse,
    RejectRequest,
)
from app.services.log import log_operation
from app.services.approval import (
    create_approval_instance,
    is_current_approver,
    approve_step,
    reject_step,
    delete_approval_instance,
    void_approval_instance,
    get_approval_instance,
)

router = APIRouter(prefix="/inbound-orders", tags=["入库单管理"])


def _generate_order_no(db: Session) -> str:
    """生成入库单编号：IN{YYYYMMDD}{4位序号}"""
    today = date.today()
    prefix = f"IN{today.strftime('%Y%m%d')}"
    max_order = db.query(InboundOrder.order_no).filter(
        InboundOrder.order_no.like(f"{prefix}%")
    ).order_by(InboundOrder.order_no.desc()).first()
    if max_order:
        seq = int(max_order[0][-4:]) + 1
    else:
        seq = 1
    return f"{prefix}{seq:04d}"


def _generate_batch_no(db: Session, variety_id: int) -> str:
    """生成批次号：MV{品种ID3位}-{YYYYMMDD}-{4位序号}"""
    today = date.today()
    date_str = today.strftime('%Y%m%d')
    variety_prefix = f"MV{variety_id:03d}"
    prefix = f"{variety_prefix}-{date_str}"
    max_batch = db.query(FlowerBatch.batch_no).filter(
        FlowerBatch.batch_no.like(f"{prefix}%")
    ).order_by(FlowerBatch.batch_no.desc()).first()
    if max_batch:
        seq = int(max_batch[0][-4:]) + 1
    else:
        seq = 1
    return f"{prefix}-{seq:04d}"


def _recalc_order_totals(db: Session, order: InboundOrder):
    """重新计算入库单汇总"""
    items = db.query(InboundItem).filter(InboundItem.order_id == order.id).all()
    order.total_quantity = sum(item.quantity for item in items)
    order.total_price = sum(
        (item.quantity * (item.unit_price or 0)) for item in items
    )


def _update_batch_quantity(db: Session, batch_id: int):
    """从 Inventory 汇总更新批次数量"""
    total = db.query(func.sum(Inventory.quantity)).filter(
        Inventory.batch_id == batch_id
    ).scalar() or 0
    batch = db.query(FlowerBatch).filter(FlowerBatch.id == batch_id).first()
    if batch:
        batch.quantity = total
        if total == 0 and batch.status == "活跃":
            pass


def _resolve_staff(db: Session, staff_id: int | None, handler_name: str) -> int | None:
    """处理经办人：如果 staff_id 为空但 handler_name 不在 Staff 表中，自动创建"""
    if staff_id:
        return staff_id
    existing = db.query(Staff).filter(Staff.name == handler_name).first()
    if existing:
        return existing.id
    new_staff = Staff(name=handler_name, status="在职")
    db.add(new_staff)
    db.flush()
    return new_staff.id


def _build_order_response(order: InboundOrder, db: Session) -> InboundOrderResponse:
    """构建入库单响应"""
    operator_name = None
    if order.operator_id:
        user = db.query(User).filter(User.id == order.operator_id).first()
        operator_name = user.real_name or user.username if user else None
    return InboundOrderResponse(
        id=order.id,
        order_no=order.order_no,
        inbound_type=order.inbound_type,
        operator_id=order.operator_id,
        total_quantity=order.total_quantity,
        total_price=order.total_price,
        supplier=order.supplier,
        status=order.status,
        reject_reason=order.reject_reason,
        remark=order.remark,
        created_at=order.created_at,
        updated_at=order.updated_at,
        operator_name=operator_name,
    )


def _build_item_response(item: InboundItem, db: Session) -> InboundItemResponse:
    """构建入库单明细响应"""
    from app.models.flower import FlowerVariety
    from app.models.warehouse import Zone, Greenhouse

    batch = db.query(FlowerBatch).filter(FlowerBatch.id == item.batch_id).first()
    location = db.query(Location).filter(Location.id == item.location_id).first()

    variety_id = None
    variety_name = None
    variety_unit = None
    if batch:
        variety = db.query(FlowerVariety).filter(FlowerVariety.id == batch.variety_id).first()
        if variety:
            variety_id = variety.id
            variety_name = variety.name
            variety_unit = variety.unit

    base_id = None
    greenhouse_id = None
    zone_id = None
    if location:
        zone = db.query(Zone).filter(Zone.id == location.zone_id).first()
        if zone:
            zone_id = zone.id
            greenhouse = db.query(Greenhouse).filter(Greenhouse.id == zone.greenhouse_id).first()
            if greenhouse:
                greenhouse_id = greenhouse.id
                base_id = greenhouse.base_id

    return InboundItemResponse(
        id=item.id,
        order_id=item.order_id,
        batch_id=item.batch_id,
        location_id=item.location_id,
        quantity=item.quantity,
        unit_price=item.unit_price,
        staff_id=item.staff_id,
        handler_name=item.handler_name,
        remark=item.remark,
        batch_no=batch.batch_no if batch else None,
        location_code=location.code if location else None,
        variety_id=variety_id,
        variety_name=variety_name,
        variety_unit=variety_unit,
        base_id=base_id,
        greenhouse_id=greenhouse_id,
        zone_id=zone_id,
    )


@router.get("")
def list_inbound_orders(
    status_filter: str = Query(None, alias="status", description="按状态筛选"),
    start_date: str = Query(None, description="开始日期 YYYY-MM-DD"),
    end_date: str = Query(None, description="结束日期 YYYY-MM-DD"),
    inbound_type: str = Query(None, description="按类型筛选"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(require_permission("inbound:view")),
    db: Session = Depends(get_db),
):
    """入库单列表（分页、按状态/日期/类型筛选）"""
    query = db.query(InboundOrder)

    if status_filter:
        query = query.filter(InboundOrder.status == status_filter)
    if inbound_type:
        query = query.filter(InboundOrder.inbound_type == inbound_type)
    if start_date:
        query = query.filter(InboundOrder.created_at >= start_date)
    if end_date:
        query = query.filter(InboundOrder.created_at <= end_date + " 23:59:59")

    total = query.count()
    orders = query.order_by(InboundOrder.id.desc()).offset((page - 1) * page_size).limit(page_size).all()

    items = [_build_order_response(o, db) for o in orders]
    return success_page(items=[x.model_dump() for x in items], total=total, page=page, page_size=page_size)


@router.post("")
def create_inbound_order(
    data: InboundOrderCreate,
    current_user: User = Depends(require_permission("inbound:create")),
    db: Session = Depends(get_db),
):
    """创建入库单（含明细行）"""
    if data.inbound_type == "采购入库" and not data.supplier:
        raise BusinessException(ErrorCode.SUPPLIER_REQUIRED)

    order_no = _generate_order_no(db)

    order = InboundOrder(
        order_no=order_no,
        inbound_type=data.inbound_type,
        operator_id=current_user.id,
        supplier=data.supplier,
        remark=data.remark,
    )
    db.add(order)
    db.flush()

    for item_data in data.items:
        batch_id = item_data.batch_id
        if item_data.create_new_batch:
            variety_id = item_data.new_batch_variety_id
            if not variety_id:
                raise BusinessException(ErrorCode.RESOURCE_NOT_FOUND, "新建批次时品种ID不能为空")
            variety = db.query(FlowerVariety).filter(FlowerVariety.id == variety_id).first()
            if not variety:
                raise BusinessException(ErrorCode.RESOURCE_NOT_FOUND, f"品种 {variety_id} 不存在")
            batch_no = _generate_batch_no(db, variety_id)
            new_batch = FlowerBatch(
                variety_id=variety_id,
                batch_no=batch_no,
                supplier=data.supplier,
                quantity=0,
                unit_price=item_data.unit_price,
                status="活跃",
            )
            db.add(new_batch)
            db.flush()
            batch_id = new_batch.id
        else:
            if not batch_id:
                raise BusinessException(ErrorCode.RESOURCE_NOT_FOUND, "请选择批次或新建批次")
            batch = db.query(FlowerBatch).filter(FlowerBatch.id == batch_id).first()
            if not batch:
                raise BusinessException(ErrorCode.RESOURCE_NOT_FOUND, f"批次 {batch_id} 不存在")

        location = db.query(Location).filter(Location.id == item_data.location_id).first()
        if not location:
            raise BusinessException(ErrorCode.RESOURCE_NOT_FOUND, f"库位 {item_data.location_id} 不存在")

        staff_id = _resolve_staff(db, item_data.staff_id, item_data.handler_name)
        item = InboundItem(
            order_id=order.id,
            batch_id=batch_id,
            location_id=item_data.location_id,
            quantity=item_data.quantity,
            unit_price=item_data.unit_price,
            staff_id=staff_id,
            handler_name=item_data.handler_name,
            remark=item_data.remark,
        )
        db.add(item)

    db.flush()

    _recalc_order_totals(db, order)
    db.commit()
    db.refresh(order)

    log_operation(
        db=db,
        user_id=current_user.id,
        action="create",
        module="inbound",
        detail=json.dumps({"order_no": order.order_no, "type": data.inbound_type}, ensure_ascii=False),
    )

    items = db.query(InboundItem).filter(InboundItem.order_id == order.id).all()
    operator_name = current_user.real_name or current_user.username
    return success(data=InboundOrderDetailResponse(
        id=order.id,
        order_no=order.order_no,
        inbound_type=order.inbound_type,
        operator_id=order.operator_id,
        total_quantity=order.total_quantity,
        total_price=order.total_price,
        supplier=order.supplier,
        status=order.status,
        reject_reason=order.reject_reason,
        remark=order.remark,
        created_at=order.created_at,
        updated_at=order.updated_at,
        operator_name=operator_name,
        items=[_build_item_response(i, db) for i in items],
    ).model_dump())


@router.get("/{order_id}")
def get_inbound_order(
    order_id: int,
    current_user: User = Depends(require_permission("inbound:view")),
    db: Session = Depends(get_db),
):
    """入库单详情"""
    order = db.query(InboundOrder).filter(InboundOrder.id == order_id).first()
    if not order:
        raise BusinessException(ErrorCode.RESOURCE_NOT_FOUND, "入库单不存在")

    items = db.query(InboundItem).filter(InboundItem.order_id == order_id).all()
    operator_name = None
    if order.operator_id:
        user = db.query(User).filter(User.id == order.operator_id).first()
        operator_name = user.real_name or user.username if user else None

    return success(data=InboundOrderDetailResponse(
        id=order.id,
        order_no=order.order_no,
        inbound_type=order.inbound_type,
        operator_id=order.operator_id,
        total_quantity=order.total_quantity,
        total_price=order.total_price,
        supplier=order.supplier,
        status=order.status,
        reject_reason=order.reject_reason,
        remark=order.remark,
        created_at=order.created_at,
        updated_at=order.updated_at,
        operator_name=operator_name,
        items=[_build_item_response(i, db) for i in items],
    ).model_dump())


@router.put("/{order_id}")
def update_inbound_order(
    order_id: int,
    data: InboundOrderUpdate,
    current_user: User = Depends(require_permission("inbound:create")),
    db: Session = Depends(get_db),
):
    """更新入库单（仅草稿/已驳回状态，且仅创建人本人可编辑）"""
    order = db.query(InboundOrder).filter(InboundOrder.id == order_id).first()
    if not order:
        raise BusinessException(ErrorCode.RESOURCE_NOT_FOUND, "入库单不存在")

    if order.status not in ("草稿", "已驳回"):
        raise BusinessException(ErrorCode.INVALID_STATE, "仅草稿/已驳回状态可编辑")

    if order.status == "已驳回":
        delete_approval_instance(db, "入库单", order.id)

    if order.operator_id != current_user.id:
        raise BusinessException(ErrorCode.NOT_ORDER_CREATOR, "仅创建人可编辑")

    if data.inbound_type is not None:
        if data.inbound_type == "采购入库" and not (data.supplier or order.supplier):
            raise BusinessException(ErrorCode.SUPPLIER_REQUIRED)
        order.inbound_type = data.inbound_type
    if data.supplier is not None:
        order.supplier = data.supplier
    if data.remark is not None:
        order.remark = data.remark

    if data.items is not None:
        for item_data in data.items:
            batch = db.query(FlowerBatch).filter(FlowerBatch.id == item_data.batch_id).first()
            if not batch:
                raise BusinessException(ErrorCode.RESOURCE_NOT_FOUND, f"批次 {item_data.batch_id} 不存在")
            location = db.query(Location).filter(Location.id == item_data.location_id).first()
            if not location:
                raise BusinessException(ErrorCode.RESOURCE_NOT_FOUND, f"库位 {item_data.location_id} 不存在")

        db.query(InboundItem).filter(InboundItem.order_id == order_id).delete()

        for item_data in data.items:
            staff_id = _resolve_staff(db, item_data.staff_id, item_data.handler_name)
            item = InboundItem(
                order_id=order.id,
                batch_id=item_data.batch_id,
                location_id=item_data.location_id,
                quantity=item_data.quantity,
                unit_price=item_data.unit_price,
                staff_id=staff_id,
                handler_name=item_data.handler_name,
                remark=item_data.remark,
            )
            db.add(item)

    db.flush()
    _recalc_order_totals(db, order)
    db.commit()
    db.refresh(order)

    log_operation(
        db=db,
        user_id=current_user.id,
        action="update",
        module="inbound",
        detail=json.dumps({"order_no": order.order_no}, ensure_ascii=False),
    )

    items = db.query(InboundItem).filter(InboundItem.order_id == order.id).all()
    operator_name = None
    if order.operator_id:
        user = db.query(User).filter(User.id == order.operator_id).first()
        operator_name = user.real_name or user.username if user else None

    return success(data=InboundOrderDetailResponse(
        id=order.id,
        order_no=order.order_no,
        inbound_type=order.inbound_type,
        operator_id=order.operator_id,
        total_quantity=order.total_quantity,
        total_price=order.total_price,
        supplier=order.supplier,
        status=order.status,
        reject_reason=order.reject_reason,
        remark=order.remark,
        created_at=order.created_at,
        updated_at=order.updated_at,
        operator_name=operator_name,
        items=[_build_item_response(i, db) for i in items],
    ).model_dump())


@router.post("/{order_id}/submit")
def submit_inbound_order(
    order_id: int,
    current_user: User = Depends(require_permission("inbound:create")),
    db: Session = Depends(get_db),
):
    """提交审核"""
    order = db.query(InboundOrder).filter(InboundOrder.id == order_id).first()
    if not order:
        raise BusinessException(ErrorCode.RESOURCE_NOT_FOUND, "入库单不存在")

    if order.status not in ("草稿", "已驳回"):
        raise BusinessException(ErrorCode.INVALID_STATE, "仅草稿/已驳回状态可提交")

    if order.operator_id != current_user.id:
        raise BusinessException(ErrorCode.NOT_ORDER_CREATOR, "仅创建人可提交")

    order.status = "待审核"
    create_approval_instance(db, "入库单", order.id)
    db.commit()
    db.refresh(order)

    log_operation(
        db=db,
        user_id=current_user.id,
        action="submit",
        module="inbound",
        detail=json.dumps({"order_no": order.order_no}, ensure_ascii=False),
    )

    return success(data=_build_order_response(order, db).model_dump())


@router.post("/{order_id}/approve")
def approve_inbound_order(
    order_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """审核通过（支持审批链多级审批）"""
    order = db.query(InboundOrder).filter(InboundOrder.id == order_id).first()
    if not order:
        raise BusinessException(ErrorCode.RESOURCE_NOT_FOUND, "入库单不存在")

    if order.status != "待审核":
        raise BusinessException(ErrorCode.INVALID_STATE, "仅待审核状态可审核")

    if order.operator_id == current_user.id:
        raise BusinessException(ErrorCode.CANNOT_AUDIT_OWN_ORDER)

    instance = get_approval_instance(db, "入库单", order.id)

    if instance:
        if instance.status != "审批中":
            raise BusinessException(ErrorCode.INVALID_STATE, "审批实例状态异常")
        if not is_current_approver(db, instance, current_user):
            raise BusinessException(ErrorCode.NOT_CURRENT_APPROVER)

        is_final = approve_step(db, instance, current_user)

        if not is_final:
            db.commit()
            log_operation(
                db=db,
                user_id=current_user.id,
                action="approve_step",
                module="inbound",
                detail=json.dumps({"order_no": order.order_no, "step": instance.current_step}, ensure_ascii=False),
            )
            return success(data=_build_order_response(order, db).model_dump())
    else:
        if current_user.role and current_user.role.code != "admin":
            from app.models.auth import Permission, RolePermission
            perm = db.query(Permission).join(RolePermission).filter(
                RolePermission.role_id == current_user.role_id,
                Permission.code == "inbound:audit",
            ).first()
            if not perm:
                raise BusinessException(ErrorCode.FORBIDDEN)

    items = db.query(InboundItem).filter(InboundItem.order_id == order_id).all()

    for item in items:
        inv = db.query(Inventory).with_for_update().filter(
            Inventory.batch_id == item.batch_id,
            Inventory.location_id == item.location_id,
        ).first()

        if inv:
            location = db.query(Location).filter(Location.id == item.location_id).first()
            if location and location.capacity > 0:
                current_count = db.query(func.sum(Inventory.quantity)).filter(
                    Inventory.location_id == item.location_id
                ).scalar() or 0
                if current_count + item.quantity > location.capacity:
                    raise BusinessException(
                        ErrorCode.LOCATION_CAPACITY_EXCEEDED,
                        f"库位 {location.code} 容量不足，当前 {current_count}，入库 {item.quantity}，容量 {location.capacity}",
                    )
            inv.quantity += item.quantity
        else:
            location = db.query(Location).filter(Location.id == item.location_id).first()
            if location and location.capacity > 0:
                current_count = db.query(func.sum(Inventory.quantity)).filter(
                    Inventory.location_id == item.location_id
                ).scalar() or 0
                if current_count + item.quantity > location.capacity:
                    raise BusinessException(
                        ErrorCode.LOCATION_CAPACITY_EXCEEDED,
                        f"库位 {location.code} 容量不足，当前 {current_count}，入库 {item.quantity}，容量 {location.capacity}",
                    )
            inv = Inventory(
                batch_id=item.batch_id,
                location_id=item.location_id,
                quantity=item.quantity,
            )
            db.add(inv)
            db.flush()

        movement = StockMovement(
            movement_type="入库",
            item_id=item.id,
            batch_id=item.batch_id,
            to_location_id=item.location_id,
            quantity=item.quantity,
            staff_id=item.staff_id,
            handler_name=item.handler_name,
            operator_id=current_user.id,
            order_no=order.order_no,
            is_reversal=False,
        )
        db.add(movement)

    db.flush()

    batch_ids = list(set(item.batch_id for item in items))
    for bid in batch_ids:
        _update_batch_quantity(db, bid)

    order.status = "已审核"
    db.commit()
    db.refresh(order)

    log_operation(
        db=db,
        user_id=current_user.id,
        action="approve",
        module="inbound",
        detail=json.dumps({"order_no": order.order_no}, ensure_ascii=False),
    )

    return success(data=_build_order_response(order, db).model_dump())


@router.post("/{order_id}/reject")
def reject_inbound_order(
    order_id: int,
    data: RejectRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """审核驳回（支持审批链）"""
    order = db.query(InboundOrder).filter(InboundOrder.id == order_id).first()
    if not order:
        raise BusinessException(ErrorCode.RESOURCE_NOT_FOUND, "入库单不存在")

    if order.status != "待审核":
        raise BusinessException(ErrorCode.INVALID_STATE, "仅待审核状态可驳回")

    if order.operator_id == current_user.id:
        raise BusinessException(ErrorCode.CANNOT_AUDIT_OWN_ORDER)

    instance = get_approval_instance(db, "入库单", order.id)

    if instance:
        if instance.status != "审批中":
            raise BusinessException(ErrorCode.INVALID_STATE, "审批实例状态异常")
        if not is_current_approver(db, instance, current_user):
            raise BusinessException(ErrorCode.NOT_CURRENT_APPROVER)
        reject_step(db, instance, current_user, data.reject_reason)
    else:
        if current_user.role and current_user.role.code != "admin":
            from app.models.auth import Permission, RolePermission
            perm = db.query(Permission).join(RolePermission).filter(
                RolePermission.role_id == current_user.role_id,
                Permission.code == "inbound:audit",
            ).first()
            if not perm:
                raise BusinessException(ErrorCode.FORBIDDEN)

    order.status = "已驳回"
    order.reject_reason = data.reject_reason
    db.commit()
    db.refresh(order)

    log_operation(
        db=db,
        user_id=current_user.id,
        action="reject",
        module="inbound",
        detail=json.dumps({"order_no": order.order_no, "reason": data.reject_reason}, ensure_ascii=False),
    )

    return success(data=_build_order_response(order, db).model_dump())


@router.post("/{order_id}/void")
def void_inbound_order(
    order_id: int,
    current_user: User = Depends(require_permission("inbound:audit")),
    db: Session = Depends(get_db),
):
    """作废"""
    order = db.query(InboundOrder).filter(InboundOrder.id == order_id).first()
    if not order:
        raise BusinessException(ErrorCode.RESOURCE_NOT_FOUND, "入库单不存在")

    if order.status == "已作废":
        raise BusinessException(ErrorCode.ORDER_ALREADY_VOIDED)

    if order.status in ("草稿", "待审核", "已驳回"):
        order.status = "已作废"
        void_approval_instance(db, "入库单", order.id)
        db.commit()
        db.refresh(order)

        log_operation(
            db=db,
            user_id=current_user.id,
            action="void",
            module="inbound",
            detail=json.dumps({"order_no": order.order_no, "from_status": order.status}, ensure_ascii=False),
        )

        return success(data=_build_order_response(order, db).model_dump())

    if order.status == "已审核":
        items = db.query(InboundItem).filter(InboundItem.order_id == order_id).all()

        for item in items:
            inv = db.query(Inventory).with_for_update().filter(
                Inventory.batch_id == item.batch_id,
                Inventory.location_id == item.location_id,
            ).first()

            if not inv:
                raise BusinessException(
                    ErrorCode.CANNOT_ROLLBACK_NO_INVENTORY,
                    f"批次 {item.batch_id} 在库位 {item.location_id} 无库存记录，无法回退",
                )

            if inv.quantity - item.quantity < 0:
                raise BusinessException(ErrorCode.CANNOT_ROLLBACK_NEGATIVE)

            inv.quantity -= item.quantity
            if inv.quantity == 0:
                db.delete(inv)

            movement = StockMovement(
                movement_type="作废回退",
                item_id=item.id,
                batch_id=item.batch_id,
                from_location_id=item.location_id,
                quantity=item.quantity,
                staff_id=item.staff_id,
                handler_name=item.handler_name,
                operator_id=current_user.id,
                order_no=order.order_no,
                is_reversal=True,
            )
            db.add(movement)

        db.flush()

        batch_ids = list(set(item.batch_id for item in items))
        for bid in batch_ids:
            _update_batch_quantity(db, bid)

        order.status = "已作废"
        db.commit()
        db.refresh(order)

        log_operation(
            db=db,
            user_id=current_user.id,
            action="void",
            module="inbound",
            detail=json.dumps({"order_no": order.order_no, "from_status": "已审核"}, ensure_ascii=False),
        )

        return success(data=_build_order_response(order, db).model_dump())

    raise BusinessException(ErrorCode.INVALID_STATE, "当前状态不允许作废")
