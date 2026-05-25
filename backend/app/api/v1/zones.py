import json

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import require_permission
from app.core.exceptions import BusinessException, ErrorCode
from app.core.response import success, success_page
from app.models.auth import User
from app.models.warehouse import Greenhouse, Zone, Location
from app.schemas.warehouse import ZoneCreate, ZoneUpdate, ZoneResponse
from app.services.log import log_operation

router = APIRouter(tags=["区域管理"])


@router.get("/greenhouses/{gh_id}/zones")
def list_zones(
    gh_id: int,
    zone_type: str = Query(None, description="按区域类型筛选"),
    current_user: User = Depends(require_permission("warehouse:view")),
    db: Session = Depends(get_db),
):
    greenhouse = db.query(Greenhouse).filter(Greenhouse.id == gh_id).first()
    if not greenhouse:
        raise BusinessException(ErrorCode.RESOURCE_NOT_FOUND, "温室不存在")

    query = db.query(Zone).filter(Zone.greenhouse_id == gh_id)
    if zone_type:
        query = query.filter(Zone.zone_type == zone_type)

    zones = query.order_by(Zone.id.desc()).all()

    return success(data=[ZoneResponse(
        id=z.id,
        greenhouse_id=z.greenhouse_id,
        name=z.name,
        zone_type=z.zone_type,
        area_size=z.area_size,
        remark=z.remark,
        created_at=z.created_at,
        updated_at=z.updated_at,
    ).model_dump() for z in zones])


@router.post("/greenhouses/{gh_id}/zones")
def create_zone(
    gh_id: int,
    data: ZoneCreate,
    current_user: User = Depends(require_permission("warehouse:manage")),
    db: Session = Depends(get_db),
):
    greenhouse = db.query(Greenhouse).filter(Greenhouse.id == gh_id).first()
    if not greenhouse:
        raise BusinessException(ErrorCode.RESOURCE_NOT_FOUND, "温室不存在")

    existing = db.query(Zone).filter(
        Zone.greenhouse_id == gh_id,
        Zone.name == data.name,
    ).first()
    if existing:
        raise BusinessException(ErrorCode.RESOURCE_ALREADY_EXISTS, "该温室下区域名称已存在")

    zone = Zone(
        greenhouse_id=gh_id,
        name=data.name,
        zone_type=data.zone_type,
        area_size=data.area_size,
        remark=data.remark,
    )
    db.add(zone)
    db.flush()

    if data.location_count and data.location_count > 0:
        existing_count = db.query(Location).filter(Location.zone_id == zone.id).count()
        for i in range(1, data.location_count + 1):
            seq = existing_count + i
            code = f"{data.name}-L{seq:03d}"
            name = f"{data.name}-L{seq:03d}"
            location = Location(
                zone_id=zone.id,
                code=code,
                name=name,
                capacity=0,
            )
            db.add(location)

    db.commit()
    db.refresh(zone)

    log_operation(
        db=db,
        user_id=current_user.id,
        action="create",
        module="warehouse",
        detail=json.dumps({"type": "zone", "name": zone.name, "greenhouse_id": gh_id}, ensure_ascii=False),
    )

    return success(data=ZoneResponse(
        id=zone.id,
        greenhouse_id=zone.greenhouse_id,
        name=zone.name,
        zone_type=zone.zone_type,
        area_size=zone.area_size,
        remark=zone.remark,
        created_at=zone.created_at,
        updated_at=zone.updated_at,
    ).model_dump())


@router.put("/zones/{zone_id}")
def update_zone(
    zone_id: int,
    data: ZoneUpdate,
    current_user: User = Depends(require_permission("warehouse:manage")),
    db: Session = Depends(get_db),
):
    zone = db.query(Zone).filter(Zone.id == zone_id).first()
    if not zone:
        raise BusinessException(ErrorCode.RESOURCE_NOT_FOUND, "区域不存在")

    if data.name is not None and data.name != zone.name:
        existing = db.query(Zone).filter(
            Zone.greenhouse_id == zone.greenhouse_id,
            Zone.name == data.name,
        ).first()
        if existing:
            raise BusinessException(ErrorCode.RESOURCE_ALREADY_EXISTS, "该温室下区域名称已存在")
        zone.name = data.name
    if data.zone_type is not None:
        zone.zone_type = data.zone_type
    if data.area_size is not None:
        zone.area_size = data.area_size
    if data.remark is not None:
        zone.remark = data.remark

    db.commit()
    db.refresh(zone)

    log_operation(
        db=db,
        user_id=current_user.id,
        action="update",
        module="warehouse",
        detail=json.dumps({"type": "zone", "id": zone_id, "name": zone.name}, ensure_ascii=False),
    )

    return success(data=ZoneResponse(
        id=zone.id,
        greenhouse_id=zone.greenhouse_id,
        name=zone.name,
        zone_type=zone.zone_type,
        area_size=zone.area_size,
        remark=zone.remark,
        created_at=zone.created_at,
        updated_at=zone.updated_at,
    ).model_dump())


@router.delete("/zones/{zone_id}")
def delete_zone(
    zone_id: int,
    current_user: User = Depends(require_permission("warehouse:manage")),
    db: Session = Depends(get_db),
):
    zone = db.query(Zone).filter(Zone.id == zone_id).first()
    if not zone:
        raise BusinessException(ErrorCode.RESOURCE_NOT_FOUND, "区域不存在")

    location_count = db.query(Location).filter(Location.zone_id == zone_id).count()
    if location_count > 0:
        raise BusinessException(ErrorCode.CANNOT_DELETE_WITH_CHILDREN, f"该区域下有 {location_count} 个库位，无法删除")

    db.delete(zone)
    db.commit()

    log_operation(
        db=db,
        user_id=current_user.id,
        action="delete",
        module="warehouse",
        detail=json.dumps({"type": "zone", "id": zone_id, "name": zone.name}, ensure_ascii=False),
    )

    return success(message="删除成功")
