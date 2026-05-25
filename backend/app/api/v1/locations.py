import json

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import require_permission
from app.core.exceptions import BusinessException, ErrorCode
from app.core.response import success, success_page
from app.models.auth import User
from app.models.inventory import Inventory
from app.models.warehouse import Zone, Location
from app.schemas.warehouse import LocationCreate, LocationUpdate, LocationResponse
from app.services.log import log_operation

router = APIRouter(tags=["库位管理"])


@router.get("/zones/{zone_id}/locations")
def list_locations(
    zone_id: int,
    current_user: User = Depends(require_permission("warehouse:view")),
    db: Session = Depends(get_db),
):
    zone = db.query(Zone).filter(Zone.id == zone_id).first()
    if not zone:
        raise BusinessException(ErrorCode.RESOURCE_NOT_FOUND, "区域不存在")

    locations = db.query(Location).filter(Location.zone_id == zone_id).order_by(Location.id.desc()).all()

    location_ids = [loc.id for loc in locations]
    location_counts = {}
    if location_ids:
        counts = db.query(
            Inventory.location_id,
            func.sum(Inventory.quantity).label('current_count')
        ).filter(Inventory.location_id.in_(location_ids)).group_by(Inventory.location_id).all()
        location_counts = {c.location_id: c.current_count for c in counts}

    result = []
    for loc in locations:
        current_count = location_counts.get(loc.id, 0) or 0
        usage_rate = round(current_count / loc.capacity * 100, 2) if loc.capacity and loc.capacity > 0 else 0.0
        result.append(LocationResponse(
            id=loc.id,
            zone_id=loc.zone_id,
            code=loc.code,
            name=loc.name,
            capacity=loc.capacity,
            remark=loc.remark,
            created_at=loc.created_at,
            updated_at=loc.updated_at,
            current_count=current_count,
            usage_rate=usage_rate,
        ))

    return success(data=[r.model_dump() for r in result])


@router.post("/zones/{zone_id}/locations")
def create_location(
    zone_id: int,
    data: LocationCreate,
    current_user: User = Depends(require_permission("warehouse:manage")),
    db: Session = Depends(get_db),
):
    zone = db.query(Zone).filter(Zone.id == zone_id).first()
    if not zone:
        raise BusinessException(ErrorCode.RESOURCE_NOT_FOUND, "区域不存在")

    existing = db.query(Location).filter(Location.code == data.code).first()
    if existing:
        raise BusinessException(ErrorCode.RESOURCE_ALREADY_EXISTS, "库位编码已存在")

    location = Location(
        zone_id=zone_id,
        code=data.code,
        name=data.name,
        capacity=data.capacity,
        remark=data.remark,
    )
    db.add(location)
    db.commit()
    db.refresh(location)

    log_operation(
        db=db,
        user_id=current_user.id,
        action="create",
        module="warehouse",
        detail=json.dumps({"type": "location", "code": location.code, "zone_id": zone_id}, ensure_ascii=False),
    )

    return success(data=LocationResponse(
        id=location.id,
        zone_id=location.zone_id,
        code=location.code,
        name=location.name,
        capacity=location.capacity,
        remark=location.remark,
        created_at=location.created_at,
        updated_at=location.updated_at,
        current_count=0,
        usage_rate=0.0,
    ).model_dump())


@router.put("/locations/{location_id}")
def update_location(
    location_id: int,
    data: LocationUpdate,
    current_user: User = Depends(require_permission("warehouse:manage")),
    db: Session = Depends(get_db),
):
    location = db.query(Location).filter(Location.id == location_id).first()
    if not location:
        raise BusinessException(ErrorCode.RESOURCE_NOT_FOUND, "库位不存在")

    if data.code is not None and data.code != location.code:
        existing = db.query(Location).filter(Location.code == data.code).first()
        if existing:
            raise BusinessException(ErrorCode.RESOURCE_ALREADY_EXISTS, "库位编码已存在")
        location.code = data.code
    if data.name is not None:
        location.name = data.name
    if data.capacity is not None:
        location.capacity = data.capacity
    if data.remark is not None:
        location.remark = data.remark

    db.commit()
    db.refresh(location)

    current_count = db.query(func.sum(Inventory.quantity)).filter(
        Inventory.location_id == location_id
    ).scalar() or 0
    usage_rate = round(current_count / location.capacity * 100, 2) if location.capacity and location.capacity > 0 else 0.0

    log_operation(
        db=db,
        user_id=current_user.id,
        action="update",
        module="warehouse",
        detail=json.dumps({"type": "location", "id": location_id, "code": location.code}, ensure_ascii=False),
    )

    return success(data=LocationResponse(
        id=location.id,
        zone_id=location.zone_id,
        code=location.code,
        name=location.name,
        capacity=location.capacity,
        remark=location.remark,
        created_at=location.created_at,
        updated_at=location.updated_at,
        current_count=current_count,
        usage_rate=usage_rate,
    ).model_dump())


@router.delete("/locations/{location_id}")
def delete_location(
    location_id: int,
    current_user: User = Depends(require_permission("warehouse:manage")),
    db: Session = Depends(get_db),
):
    location = db.query(Location).filter(Location.id == location_id).first()
    if not location:
        raise BusinessException(ErrorCode.RESOURCE_NOT_FOUND, "库位不存在")

    current_count = db.query(func.sum(Inventory.quantity)).filter(
        Inventory.location_id == location_id
    ).scalar() or 0
    if current_count > 0:
        raise BusinessException(ErrorCode.CANNOT_DELETE_WITH_STOCK, f"该库位当前库存为 {current_count}，无法删除")

    db.delete(location)
    db.commit()

    log_operation(
        db=db,
        user_id=current_user.id,
        action="delete",
        module="warehouse",
        detail=json.dumps({"type": "location", "id": location_id, "code": location.code}, ensure_ascii=False),
    )

    return success(message="删除成功")
