import json

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import require_permission
from app.core.exceptions import BusinessException, ErrorCode
from app.core.response import success, success_page
from app.models.auth import User
from app.models.flower import FlowerVariety, FlowerBatch
from app.models.inventory import Inventory
from app.models.warehouse import Location
from app.schemas.flower import (
    FlowerBatchCreate,
    FlowerBatchUpdate,
    FlowerBatchResponse,
    FlowerBatchDetailResponse,
    InventoryDistribution,
)
from app.services.log import log_operation

router = APIRouter(prefix="/flower-batches", tags=["花卉批次管理"])


@router.get("/suppliers")
def list_suppliers(
    current_user: User = Depends(require_permission("flower:view")),
    db: Session = Depends(get_db),
):
    """供应商列表（去重）"""
    suppliers = db.query(FlowerBatch.supplier).filter(
        FlowerBatch.supplier.isnot(None),
        FlowerBatch.supplier != "",
    ).distinct().all()
    return success(data=[s[0] for s in suppliers if s[0]])


@router.get("")
def list_batches(
    variety_id: int = Query(None, description="按品种筛选"),
    supplier: str = Query(None, description="按供应商筛选"),
    status: str = Query(None, description="按状态筛选"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(require_permission("flower:view")),
    db: Session = Depends(get_db),
):
    """批次列表（分页、按品种/供应商/状态筛选）"""
    query = db.query(FlowerBatch)

    if variety_id is not None:
        query = query.filter(FlowerBatch.variety_id == variety_id)
    if supplier:
        query = query.filter(FlowerBatch.supplier.contains(supplier))
    if status:
        query = query.filter(FlowerBatch.status == status)

    total = query.count()
    batches = query.order_by(FlowerBatch.id.desc()).offset((page - 1) * page_size).limit(page_size).all()

    items = []
    for b in batches:
        variety_name = b.variety.name if b.variety else None
        items.append(FlowerBatchResponse(
            id=b.id,
            variety_id=b.variety_id,
            batch_no=b.batch_no,
            supplier=b.supplier,
            production_date=b.production_date,
            quantity=b.quantity,
            unit_price=b.unit_price,
            status=b.status,
            remark=b.remark,
            created_at=b.created_at,
            updated_at=b.updated_at,
            variety_name=variety_name,
        ))

    return success_page(items=[x.model_dump() for x in items], total=total, page=page, page_size=page_size)


@router.post("")
def create_batch(
    data: FlowerBatchCreate,
    current_user: User = Depends(require_permission("flower:manage")),
    db: Session = Depends(get_db),
):
    """创建批次"""
    variety = db.query(FlowerVariety).filter(FlowerVariety.id == data.variety_id).first()
    if not variety:
        raise BusinessException(ErrorCode.RESOURCE_NOT_FOUND, "品种不存在")

    existing = db.query(FlowerBatch).filter(FlowerBatch.batch_no == data.batch_no).first()
    if existing:
        raise BusinessException(ErrorCode.RESOURCE_ALREADY_EXISTS, "批次号已存在")

    batch = FlowerBatch(
        variety_id=data.variety_id,
        batch_no=data.batch_no,
        supplier=data.supplier,
        production_date=data.production_date,
        unit_price=data.unit_price,
        status=data.status,
        remark=data.remark,
    )
    db.add(batch)
    db.commit()
    db.refresh(batch)

    log_operation(
        db=db,
        user_id=current_user.id,
        action="create",
        module="flower",
        detail=json.dumps({"type": "batch", "batch_no": batch.batch_no, "variety_id": data.variety_id}, ensure_ascii=False),
    )

    return success(data=FlowerBatchResponse(
        id=batch.id,
        variety_id=batch.variety_id,
        batch_no=batch.batch_no,
        supplier=batch.supplier,
        production_date=batch.production_date,
        quantity=batch.quantity,
        unit_price=batch.unit_price,
        status=batch.status,
        remark=batch.remark,
        created_at=batch.created_at,
        updated_at=batch.updated_at,
        variety_name=variety.name,
    ).model_dump())


@router.get("/{batch_id}")
def get_batch(
    batch_id: int,
    current_user: User = Depends(require_permission("flower:view")),
    db: Session = Depends(get_db),
):
    """批次详情（含各库位库存分布）"""
    batch = db.query(FlowerBatch).filter(FlowerBatch.id == batch_id).first()
    if not batch:
        raise BusinessException(ErrorCode.RESOURCE_NOT_FOUND, "批次不存在")

    inventory_list = db.query(Inventory).filter(Inventory.batch_id == batch_id).all()
    distribution = []
    for inv in inventory_list:
        location = db.query(Location).filter(Location.id == inv.location_id).first()
        distribution.append(InventoryDistribution(
            location_id=inv.location_id,
            location_code=location.code if location else "",
            location_name=location.name if location else None,
            quantity=inv.quantity,
        ))

    variety_name = batch.variety.name if batch.variety else None

    return success(data=FlowerBatchDetailResponse(
        id=batch.id,
        variety_id=batch.variety_id,
        batch_no=batch.batch_no,
        supplier=batch.supplier,
        production_date=batch.production_date,
        quantity=batch.quantity,
        unit_price=batch.unit_price,
        status=batch.status,
        remark=batch.remark,
        created_at=batch.created_at,
        updated_at=batch.updated_at,
        variety_name=variety_name,
        distribution=distribution,
    ).model_dump())


@router.put("/{batch_id}")
def update_batch(
    batch_id: int,
    data: FlowerBatchUpdate,
    current_user: User = Depends(require_permission("flower:manage")),
    db: Session = Depends(get_db),
):
    """更新批次"""
    batch = db.query(FlowerBatch).filter(FlowerBatch.id == batch_id).first()
    if not batch:
        raise BusinessException(ErrorCode.RESOURCE_NOT_FOUND, "批次不存在")

    if data.variety_id is not None and data.variety_id != batch.variety_id:
        variety = db.query(FlowerVariety).filter(FlowerVariety.id == data.variety_id).first()
        if not variety:
            raise BusinessException(ErrorCode.RESOURCE_NOT_FOUND, "品种不存在")
        batch.variety_id = data.variety_id
    if data.batch_no is not None and data.batch_no != batch.batch_no:
        existing = db.query(FlowerBatch).filter(FlowerBatch.batch_no == data.batch_no).first()
        if existing:
            raise BusinessException(ErrorCode.RESOURCE_ALREADY_EXISTS, "批次号已存在")
        batch.batch_no = data.batch_no
    if data.supplier is not None:
        batch.supplier = data.supplier
    if data.production_date is not None:
        batch.production_date = data.production_date
    if data.unit_price is not None:
        batch.unit_price = data.unit_price
    if data.status is not None:
        batch.status = data.status
    if data.remark is not None:
        batch.remark = data.remark

    db.commit()
    db.refresh(batch)

    variety_name = batch.variety.name if batch.variety else None

    log_operation(
        db=db,
        user_id=current_user.id,
        action="update",
        module="flower",
        detail=json.dumps({"type": "batch", "id": batch_id, "batch_no": batch.batch_no}, ensure_ascii=False),
    )

    return success(data=FlowerBatchResponse(
        id=batch.id,
        variety_id=batch.variety_id,
        batch_no=batch.batch_no,
        supplier=batch.supplier,
        production_date=batch.production_date,
        quantity=batch.quantity,
        unit_price=batch.unit_price,
        status=batch.status,
        remark=batch.remark,
        created_at=batch.created_at,
        updated_at=batch.updated_at,
        variety_name=variety_name,
    ).model_dump())


@router.delete("/{batch_id}")
def delete_batch(
    batch_id: int,
    current_user: User = Depends(require_permission("flower:manage")),
    db: Session = Depends(get_db),
):
    """删除批次（校验无库存）"""
    batch = db.query(FlowerBatch).filter(FlowerBatch.id == batch_id).first()
    if not batch:
        raise BusinessException(ErrorCode.RESOURCE_NOT_FOUND, "批次不存在")

    inventory_count = db.query(func.sum(Inventory.quantity)).filter(
        Inventory.batch_id == batch_id
    ).scalar() or 0
    if inventory_count > 0:
        raise BusinessException(ErrorCode.CANNOT_DELETE_WITH_STOCK, f"该批次当前库存为 {inventory_count}，无法删除")

    db.delete(batch)
    db.commit()

    log_operation(
        db=db,
        user_id=current_user.id,
        action="delete",
        module="flower",
        detail=json.dumps({"type": "batch", "id": batch_id, "batch_no": batch.batch_no}, ensure_ascii=False),
    )

    return success(message="删除成功")
