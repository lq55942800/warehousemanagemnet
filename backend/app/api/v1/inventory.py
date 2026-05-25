from fastapi import APIRouter, Depends, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import require_permission
from app.core.response import success, success_page
from app.models.auth import User
from app.models.flower import FlowerBatch, FlowerVariety
from app.models.inventory import Inventory, StockMovement
from app.models.warehouse import Base_, Greenhouse, Location, Zone
from app.schemas.inventory import (
    BaseDistribution,
    CategoryDistribution,
    InventoryItemResponse,
    InventorySummaryResponse,
    StockMovementResponse,
)

router = APIRouter(prefix="/inventory", tags=["库存管理"])


@router.get("")
def list_inventory(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    base_id: int = Query(None, description="基地ID"),
    greenhouse_id: int = Query(None, description="温室ID"),
    zone_id: int = Query(None, description="区域ID"),
    location_id: int = Query(None, description="库位ID"),
    variety_id: int = Query(None, description="品种ID"),
    batch_id: int = Query(None, description="批次ID"),
    current_user: User = Depends(require_permission("inventory:view")),
    db: Session = Depends(get_db),
):
    """库存列表（分页、多维度筛选）"""
    query = (
        db.query(Inventory)
        .join(Location, Inventory.location_id == Location.id)
        .join(Zone, Location.zone_id == Zone.id)
        .join(Greenhouse, Zone.greenhouse_id == Greenhouse.id)
        .join(Base_, Greenhouse.base_id == Base_.id)
        .join(FlowerBatch, Inventory.batch_id == FlowerBatch.id)
        .join(FlowerVariety, FlowerBatch.variety_id == FlowerVariety.id)
    )

    if base_id is not None:
        query = query.filter(Base_.id == base_id)
    if greenhouse_id is not None:
        query = query.filter(Greenhouse.id == greenhouse_id)
    if zone_id is not None:
        query = query.filter(Zone.id == zone_id)
    if location_id is not None:
        query = query.filter(Location.id == location_id)
    if variety_id is not None:
        query = query.filter(FlowerVariety.id == variety_id)
    if batch_id is not None:
        query = query.filter(FlowerBatch.id == batch_id)

    total = query.count()
    rows = query.order_by(Inventory.id.desc()).offset((page - 1) * page_size).limit(page_size).all()

    items = []
    for inv in rows:
        location = db.query(Location).filter(Location.id == inv.location_id).first()
        zone = db.query(Zone).filter(Zone.id == location.zone_id).first() if location else None
        greenhouse = db.query(Greenhouse).filter(Greenhouse.id == zone.greenhouse_id).first() if zone else None
        base = db.query(Base_).filter(Base_.id == greenhouse.base_id).first() if greenhouse else None
        batch = db.query(FlowerBatch).filter(FlowerBatch.id == inv.batch_id).first()
        variety = db.query(FlowerVariety).filter(FlowerVariety.id == batch.variety_id).first() if batch else None

        items.append(InventoryItemResponse(
            id=inv.id,
            variety_name=variety.name if variety else "",
            category=variety.category if variety else "",
            batch_id=inv.batch_id,
            batch_no=batch.batch_no if batch else "",
            supplier=batch.supplier if batch else None,
            base_id=base.id if base else 0,
            base_name=base.name if base else "",
            greenhouse_id=greenhouse.id if greenhouse else 0,
            greenhouse_name=greenhouse.name if greenhouse else "",
            zone_id=zone.id if zone else 0,
            zone_name=zone.name if zone else "",
            location_id=inv.location_id,
            location_code=location.code if location else "",
            location_name=location.name if location else "",
            quantity=inv.quantity,
            unit=variety.unit if variety else "",
            unit_price=batch.unit_price if batch else None,
        ).model_dump())

    return success_page(items=items, total=total, page=page, page_size=page_size)


@router.get("/summary")
def inventory_summary(
    current_user: User = Depends(require_permission("inventory:view")),
    db: Session = Depends(get_db),
):
    """库存汇总统计"""
    base_query = (
        db.query(Inventory)
        .join(Location, Inventory.location_id == Location.id)
        .join(Zone, Location.zone_id == Zone.id)
        .join(Greenhouse, Zone.greenhouse_id == Greenhouse.id)
        .join(Base_, Greenhouse.base_id == Base_.id)
        .join(FlowerBatch, Inventory.batch_id == FlowerBatch.id)
        .join(FlowerVariety, FlowerBatch.variety_id == FlowerVariety.id)
    )

    total_quantity = base_query.with_entities(func.sum(Inventory.quantity)).scalar() or 0
    total_varieties = base_query.with_entities(func.count(FlowerVariety.id.distinct())).scalar() or 0
    total_batches = base_query.with_entities(func.count(FlowerBatch.id.distinct())).scalar() or 0

    # 按基地分组统计
    by_base_rows = (
        db.query(Base_.id, Base_.name, func.sum(Inventory.quantity).label("quantity"))
        .join(Greenhouse, Greenhouse.base_id == Base_.id)
        .join(Zone, Zone.greenhouse_id == Greenhouse.id)
        .join(Location, Location.zone_id == Zone.id)
        .join(Inventory, Inventory.location_id == Location.id)
        .group_by(Base_.id, Base_.name)
        .all()
    )
    by_base = [BaseDistribution(base_id=r.id, base_name=r.name, quantity=r.quantity).model_dump() for r in by_base_rows]

    # 按品种分类分组统计
    by_category_rows = (
        db.query(FlowerVariety.category, func.sum(Inventory.quantity).label("quantity"))
        .join(FlowerBatch, FlowerBatch.variety_id == FlowerVariety.id)
        .join(Inventory, Inventory.batch_id == FlowerBatch.id)
        .group_by(FlowerVariety.category)
        .all()
    )
    by_category = [CategoryDistribution(category=r.category, quantity=r.quantity).model_dump() for r in by_category_rows]

    return success(data=InventorySummaryResponse(
        total_quantity=total_quantity,
        total_varieties=total_varieties,
        total_batches=total_batches,
        by_base=by_base,
        by_category=by_category,
    ).model_dump())


@router.get("/movements")
def list_stock_movements(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    movement_type: str = Query(None, description="流水类型"),
    start_date: str = Query(None, description="开始日期 YYYY-MM-DD"),
    end_date: str = Query(None, description="结束日期 YYYY-MM-DD"),
    order_no: str = Query(None, description="单据编号（模糊搜索）"),
    variety_id: int = Query(None, description="品种ID筛选"),
    current_user: User = Depends(require_permission("inventory:view")),
    db: Session = Depends(get_db),
):
    """库存流水列表（分页、筛选）"""
    query = db.query(StockMovement)

    if movement_type:
        query = query.filter(StockMovement.movement_type == movement_type)
    if start_date:
        query = query.filter(StockMovement.created_at >= start_date)
    if end_date:
        query = query.filter(StockMovement.created_at <= end_date + " 23:59:59")
    if order_no:
        query = query.filter(StockMovement.order_no.like(f"%{order_no}%"))
    if variety_id:
        batch_ids = db.query(FlowerBatch.id).filter(FlowerBatch.variety_id == variety_id).subquery()
        query = query.filter(StockMovement.batch_id.in_(batch_ids))

    total = query.count()
    rows = query.order_by(StockMovement.id.desc()).offset((page - 1) * page_size).limit(page_size).all()

    items = []
    for mv in rows:
        variety_name = None
        batch_no = None
        if mv.batch_id:
            batch = db.query(FlowerBatch).filter(FlowerBatch.id == mv.batch_id).first()
            if batch:
                batch_no = batch.batch_no
                variety = db.query(FlowerVariety).filter(FlowerVariety.id == batch.variety_id).first()
                if variety:
                    variety_name = variety.name

        operator_name = None
        if mv.operator_id:
            user = db.query(User).filter(User.id == mv.operator_id).first()
            if user:
                operator_name = user.real_name or user.username

        items.append(StockMovementResponse(
            id=mv.id,
            movement_type=mv.movement_type,
            item_id=mv.item_id,
            batch_id=mv.batch_id,
            variety_name=variety_name,
            batch_no=batch_no,
            from_location_id=mv.from_location_id,
            to_location_id=mv.to_location_id,
            quantity=mv.quantity,
            staff_id=mv.staff_id,
            handler_name=mv.handler_name,
            operator_id=mv.operator_id,
            operator_name=operator_name,
            order_no=mv.order_no,
            is_reversal=mv.is_reversal,
            remark=mv.remark,
            created_at=mv.created_at,
        ).model_dump())

    return success_page(items=items, total=total, page=page, page_size=page_size)
