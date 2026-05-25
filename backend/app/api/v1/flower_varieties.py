import json

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import require_permission
from app.core.exceptions import BusinessException, ErrorCode
from app.core.response import success, success_page
from app.models.auth import User
from app.models.flower import FlowerVariety, FlowerBatch
from app.schemas.flower import (
    FlowerVarietyCreate,
    FlowerVarietyUpdate,
    FlowerVarietyResponse,
    FlowerVarietyDetailResponse,
    FlowerBatchResponse,
)
from app.services.log import log_operation

router = APIRouter(prefix="/flower-varieties", tags=["花卉品种管理"])


@router.get("")
def list_varieties(
    name: str = Query(None, description="按名称筛选"),
    category: str = Query(None, description="按分类筛选"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(require_permission("flower:view")),
    db: Session = Depends(get_db),
):
    """品种列表（分页、按分类/名称筛选）"""
    query = db.query(FlowerVariety)

    if name:
        query = query.filter(FlowerVariety.name.contains(name))
    if category:
        query = query.filter(FlowerVariety.category == category)

    total = query.count()
    varieties = query.order_by(FlowerVariety.id.desc()).offset((page - 1) * page_size).limit(page_size).all()

    items = [FlowerVarietyResponse(
        id=v.id,
        name=v.name,
        category=v.category,
        color=v.color,
        specifications=v.specifications,
        unit=v.unit,
        remark=v.remark,
        created_at=v.created_at,
        updated_at=v.updated_at,
    ) for v in varieties]

    return success_page(items=[x.model_dump() for x in items], total=total, page=page, page_size=page_size)


@router.post("")
def create_variety(
    data: FlowerVarietyCreate,
    current_user: User = Depends(require_permission("flower:manage")),
    db: Session = Depends(get_db),
):
    """创建品种"""
    existing = db.query(FlowerVariety).filter(FlowerVariety.name == data.name).first()
    if existing:
        raise BusinessException(ErrorCode.RESOURCE_ALREADY_EXISTS, "品种名称已存在")

    variety = FlowerVariety(
        name=data.name,
        category=data.category,
        color=data.color,
        specifications=data.specifications,
        unit=data.unit,
        remark=data.remark,
    )
    db.add(variety)
    db.commit()
    db.refresh(variety)

    log_operation(
        db=db,
        user_id=current_user.id,
        action="create",
        module="flower",
        detail=json.dumps({"type": "variety", "name": variety.name}, ensure_ascii=False),
    )

    return success(data=FlowerVarietyResponse(
        id=variety.id,
        name=variety.name,
        category=variety.category,
        color=variety.color,
        specifications=variety.specifications,
        unit=variety.unit,
        remark=variety.remark,
        created_at=variety.created_at,
        updated_at=variety.updated_at,
    ).model_dump())


@router.get("/{variety_id}")
def get_variety(
    variety_id: int,
    current_user: User = Depends(require_permission("flower:view")),
    db: Session = Depends(get_db),
):
    """品种详情（含关联批次列表）"""
    variety = db.query(FlowerVariety).filter(FlowerVariety.id == variety_id).first()
    if not variety:
        raise BusinessException(ErrorCode.RESOURCE_NOT_FOUND, "品种不存在")

    batches = db.query(FlowerBatch).filter(FlowerBatch.variety_id == variety_id).all()
    batch_list = [FlowerBatchResponse(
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
        variety_name=variety.name,
    ) for b in batches]

    return success(data=FlowerVarietyDetailResponse(
        id=variety.id,
        name=variety.name,
        category=variety.category,
        color=variety.color,
        specifications=variety.specifications,
        unit=variety.unit,
        remark=variety.remark,
        created_at=variety.created_at,
        updated_at=variety.updated_at,
        batches=batch_list,
    ).model_dump())


@router.put("/{variety_id}")
def update_variety(
    variety_id: int,
    data: FlowerVarietyUpdate,
    current_user: User = Depends(require_permission("flower:manage")),
    db: Session = Depends(get_db),
):
    """更新品种"""
    variety = db.query(FlowerVariety).filter(FlowerVariety.id == variety_id).first()
    if not variety:
        raise BusinessException(ErrorCode.RESOURCE_NOT_FOUND, "品种不存在")

    if data.name is not None and data.name != variety.name:
        existing = db.query(FlowerVariety).filter(FlowerVariety.name == data.name).first()
        if existing:
            raise BusinessException(ErrorCode.RESOURCE_ALREADY_EXISTS, "品种名称已存在")
        variety.name = data.name
    if data.category is not None:
        variety.category = data.category
    if data.color is not None:
        variety.color = data.color
    if data.specifications is not None:
        variety.specifications = data.specifications
    if data.unit is not None:
        variety.unit = data.unit
    if data.remark is not None:
        variety.remark = data.remark

    db.commit()
    db.refresh(variety)

    log_operation(
        db=db,
        user_id=current_user.id,
        action="update",
        module="flower",
        detail=json.dumps({"type": "variety", "id": variety_id, "name": variety.name}, ensure_ascii=False),
    )

    return success(data=FlowerVarietyResponse(
        id=variety.id,
        name=variety.name,
        category=variety.category,
        color=variety.color,
        specifications=variety.specifications,
        unit=variety.unit,
        remark=variety.remark,
        created_at=variety.created_at,
        updated_at=variety.updated_at,
    ).model_dump())


@router.delete("/{variety_id}")
def delete_variety(
    variety_id: int,
    current_user: User = Depends(require_permission("flower:manage")),
    db: Session = Depends(get_db),
):
    """删除品种（校验无批次）"""
    variety = db.query(FlowerVariety).filter(FlowerVariety.id == variety_id).first()
    if not variety:
        raise BusinessException(ErrorCode.RESOURCE_NOT_FOUND, "品种不存在")

    batch_count = db.query(FlowerBatch).filter(FlowerBatch.variety_id == variety_id).count()
    if batch_count > 0:
        raise BusinessException(ErrorCode.CANNOT_DELETE_WITH_CHILDREN, f"该品种下有 {batch_count} 个批次，无法删除")

    db.delete(variety)
    db.commit()

    log_operation(
        db=db,
        user_id=current_user.id,
        action="delete",
        module="flower",
        detail=json.dumps({"type": "variety", "id": variety_id, "name": variety.name}, ensure_ascii=False),
    )

    return success(message="删除成功")
