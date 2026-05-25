import json

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import require_permission
from app.core.exceptions import BusinessException, ErrorCode, raise_not_found, raise_already_exists, raise_invalid_state
from app.core.response import success, success_page
from app.models.auth import User
from app.models.inventory import Inventory
from app.models.warehouse import Base_, Greenhouse, Zone, Location
from app.schemas.warehouse import (
    GreenhouseCreate,
    GreenhouseUpdate,
    GreenhouseResponse,
    GreenhouseDetailResponse,
    ZoneResponse,
)
from app.services.log import log_operation

router = APIRouter(tags=["温室管理"])


@router.get("/greenhouses")
def list_all_greenhouses(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(10, ge=1, le=100, description="每页数量"),
    base_id: int = Query(None, description="按基地筛选"),
    name: str = Query(None, description="按名称筛选"),
    status: str = Query(None, description="按状态筛选"),
    current_user: User = Depends(require_permission("warehouse:view")),
    db: Session = Depends(get_db),
):
    query = db.query(Greenhouse)
    
    if base_id:
        query = query.filter(Greenhouse.base_id == base_id)
    if name:
        query = query.filter(Greenhouse.name.contains(name))
    if status:
        query = query.filter(Greenhouse.status == status)
    
    total = query.count()
    greenhouses = query.order_by(Greenhouse.id.desc()).offset((page - 1) * page_size).limit(page_size).all()
    
    items = []
    for g in greenhouses:
        zones = db.query(Zone).filter(Zone.greenhouse_id == g.id).all()
        zone_ids = [z.id for z in zones]
        total_area = sum(z.area_size or 0 for z in zones)
        
        if zone_ids:
            locations = db.query(Location).filter(Location.zone_id.in_(zone_ids)).all()
            location_ids = [loc.id for loc in locations]
            total_capacity = sum(loc.capacity or 0 for loc in locations)
            
            if location_ids:
                stock_quantity = db.query(func.coalesce(func.sum(Inventory.quantity), 0)).filter(
                    Inventory.location_id.in_(location_ids)
                ).scalar() or 0
                remaining_capacity = total_capacity - stock_quantity
            else:
                remaining_capacity = total_capacity
        else:
            total_capacity = 0
            remaining_capacity = 0
        
        items.append(GreenhouseResponse(
            id=g.id,
            base_id=g.base_id,
            name=g.name,
            address=g.address,
            manager_id=g.manager_id,
            status=g.status,
            remark=g.remark,
            created_at=g.created_at,
            updated_at=g.updated_at,
            total_area=round(total_area, 2) if total_area else 0,
            total_capacity=total_capacity,
            remaining_capacity=remaining_capacity,
        ).model_dump())
    
    return success_page(items=items, total=total, page=page, page_size=page_size)


@router.get("/bases/{base_id}/greenhouses")
def list_greenhouses(
    base_id: int,
    status: str = Query(None, description="按状态筛选"),
    current_user: User = Depends(require_permission("warehouse:view")),
    db: Session = Depends(get_db),
):
    base = db.query(Base_).filter(Base_.id == base_id).first()
    if not base:
        raise BusinessException(ErrorCode.RESOURCE_NOT_FOUND, "基地不存在")

    query = db.query(Greenhouse).filter(Greenhouse.base_id == base_id)
    if status:
        query = query.filter(Greenhouse.status == status)

    greenhouses = query.order_by(Greenhouse.id.desc()).all()

    return success(data=[GreenhouseResponse(
        id=g.id,
        base_id=g.base_id,
        name=g.name,
        address=g.address,
        manager_id=g.manager_id,
        status=g.status,
        remark=g.remark,
        created_at=g.created_at,
        updated_at=g.updated_at,
    ).model_dump() for g in greenhouses])


@router.post("/bases/{base_id}/greenhouses")
def create_greenhouse(
    base_id: int,
    data: GreenhouseCreate,
    current_user: User = Depends(require_permission("warehouse:manage")),
    db: Session = Depends(get_db),
):
    base = db.query(Base_).filter(Base_.id == base_id).first()
    if not base:
        raise BusinessException(ErrorCode.RESOURCE_NOT_FOUND, "基地不存在")

    existing = db.query(Greenhouse).filter(Greenhouse.name == data.name).first()
    if existing:
        raise BusinessException(ErrorCode.RESOURCE_ALREADY_EXISTS, "温室名称已存在")

    greenhouse = Greenhouse(
        base_id=base_id,
        name=data.name,
        address=data.address,
        manager_id=data.manager_id,
        status=data.status,
        remark=data.remark,
    )
    db.add(greenhouse)
    db.commit()
    db.refresh(greenhouse)

    log_operation(
        db=db,
        user_id=current_user.id,
        action="create",
        module="warehouse",
        detail=json.dumps({"type": "greenhouse", "name": greenhouse.name, "base_id": base_id}, ensure_ascii=False),
    )

    return success(data=GreenhouseResponse(
        id=greenhouse.id,
        base_id=greenhouse.base_id,
        name=greenhouse.name,
        address=greenhouse.address,
        manager_id=greenhouse.manager_id,
        status=greenhouse.status,
        remark=greenhouse.remark,
        created_at=greenhouse.created_at,
        updated_at=greenhouse.updated_at,
    ).model_dump())


@router.get("/greenhouses/{greenhouse_id}")
def get_greenhouse(
    greenhouse_id: int,
    current_user: User = Depends(require_permission("warehouse:view")),
    db: Session = Depends(get_db),
):
    greenhouse = db.query(Greenhouse).filter(Greenhouse.id == greenhouse_id).first()
    if not greenhouse:
        raise BusinessException(ErrorCode.RESOURCE_NOT_FOUND, "温室不存在")

    zones = db.query(Zone).filter(Zone.greenhouse_id == greenhouse_id).all()
    zone_list = [ZoneResponse(
        id=z.id,
        greenhouse_id=z.greenhouse_id,
        name=z.name,
        zone_type=z.zone_type,
        area_size=z.area_size,
        remark=z.remark,
        created_at=z.created_at,
        updated_at=z.updated_at,
    ) for z in zones]

    location_count = db.query(Location).join(Zone).filter(Zone.greenhouse_id == greenhouse_id).count()

    return success(data=GreenhouseDetailResponse(
        id=greenhouse.id,
        base_id=greenhouse.base_id,
        name=greenhouse.name,
        address=greenhouse.address,
        manager_id=greenhouse.manager_id,
        status=greenhouse.status,
        remark=greenhouse.remark,
        created_at=greenhouse.created_at,
        updated_at=greenhouse.updated_at,
        zones=zone_list,
        zone_count=len(zones),
        location_count=location_count,
    ).model_dump())


@router.put("/greenhouses/{greenhouse_id}")
def update_greenhouse(
    greenhouse_id: int,
    data: GreenhouseUpdate,
    current_user: User = Depends(require_permission("warehouse:manage")),
    db: Session = Depends(get_db),
):
    greenhouse = db.query(Greenhouse).filter(Greenhouse.id == greenhouse_id).first()
    if not greenhouse:
        raise BusinessException(ErrorCode.RESOURCE_NOT_FOUND, "温室不存在")

    if data.name is not None and data.name != greenhouse.name:
        existing = db.query(Greenhouse).filter(Greenhouse.name == data.name).first()
        if existing:
            raise BusinessException(ErrorCode.RESOURCE_ALREADY_EXISTS, "温室名称已存在")
        greenhouse.name = data.name
    if data.address is not None:
        greenhouse.address = data.address
    if data.manager_id is not None:
        greenhouse.manager_id = data.manager_id
    if data.status is not None:
        greenhouse.status = data.status
    if data.remark is not None:
        greenhouse.remark = data.remark

    db.commit()
    db.refresh(greenhouse)

    log_operation(
        db=db,
        user_id=current_user.id,
        action="update",
        module="warehouse",
        detail=json.dumps({"type": "greenhouse", "id": greenhouse_id, "name": greenhouse.name}, ensure_ascii=False),
    )

    return success(data=GreenhouseResponse(
        id=greenhouse.id,
        base_id=greenhouse.base_id,
        name=greenhouse.name,
        address=greenhouse.address,
        manager_id=greenhouse.manager_id,
        status=greenhouse.status,
        remark=greenhouse.remark,
        created_at=greenhouse.created_at,
        updated_at=greenhouse.updated_at,
    ).model_dump())


@router.delete("/greenhouses/{greenhouse_id}")
def delete_greenhouse(
    greenhouse_id: int,
    current_user: User = Depends(require_permission("warehouse:manage")),
    db: Session = Depends(get_db),
):
    greenhouse = db.query(Greenhouse).filter(Greenhouse.id == greenhouse_id).first()
    if not greenhouse:
        raise BusinessException(ErrorCode.RESOURCE_NOT_FOUND, "温室不存在")

    zone_count = db.query(Zone).filter(Zone.greenhouse_id == greenhouse_id).count()
    if zone_count > 0:
        raise BusinessException(ErrorCode.CANNOT_DELETE_WITH_CHILDREN, f"该温室下有 {zone_count} 个区域，无法删除")

    db.delete(greenhouse)
    db.commit()

    log_operation(
        db=db,
        user_id=current_user.id,
        action="delete",
        module="warehouse",
        detail=json.dumps({"type": "greenhouse", "id": greenhouse_id, "name": greenhouse.name}, ensure_ascii=False),
    )

    return success(message="删除成功")
