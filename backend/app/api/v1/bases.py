import json

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import require_permission
from app.core.exceptions import BusinessException, ErrorCode, raise_not_found, raise_already_exists, raise_invalid_state
from app.core.response import success, success_page
from app.models.auth import User
from app.models.warehouse import Base_ as Base, Greenhouse
from app.schemas.warehouse import (
    BaseCreate,
    BaseUpdate,
    BaseResponse,
    BaseDetailResponse,
    BaseListResponse,
    GreenhouseResponse,
)
from app.services.log import log_operation

router = APIRouter(prefix="/bases", tags=["基地管理"])


@router.get("")
def list_bases(
    name: str = Query(None, description="按名称筛选"),
    status: str = Query(None, description="按状态筛选"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(require_permission("warehouse:view")),
    db: Session = Depends(get_db),
):
    query = db.query(Base)

    if name:
        query = query.filter(Base.name.contains(name))
    if status:
        query = query.filter(Base.status == status)

    total = query.count()
    bases = query.order_by(Base.id.desc()).offset((page - 1) * page_size).limit(page_size).all()

    items = [BaseResponse(
        id=b.id,
        name=b.name,
        address=b.address,
        manager_id=b.manager_id,
        status=b.status,
        remark=b.remark,
        created_at=b.created_at,
        updated_at=b.updated_at,
    ) for b in bases]

    return success_page(items=[x.model_dump() for x in items], total=total, page=page, page_size=page_size)


@router.post("")
def create_base(
    data: BaseCreate,
    current_user: User = Depends(require_permission("warehouse:manage")),
    db: Session = Depends(get_db),
):
    existing = db.query(Base).filter(Base.name == data.name).first()
    if existing:
        raise BusinessException(ErrorCode.RESOURCE_ALREADY_EXISTS, "基地名称已存在")

    base = Base(
        name=data.name,
        address=data.address,
        manager_id=data.manager_id,
        status=data.status,
        remark=data.remark,
    )
    db.add(base)
    db.commit()
    db.refresh(base)

    log_operation(
        db=db,
        user_id=current_user.id,
        action="create",
        module="warehouse",
        detail=json.dumps({"type": "base", "name": base.name}, ensure_ascii=False),
    )

    return success(data=BaseResponse(
        id=base.id,
        name=base.name,
        address=base.address,
        manager_id=base.manager_id,
        status=base.status,
        remark=base.remark,
        created_at=base.created_at,
        updated_at=base.updated_at,
    ).model_dump())


@router.get("/{base_id}")
def get_base(
    base_id: int,
    current_user: User = Depends(require_permission("warehouse:view")),
    db: Session = Depends(get_db),
):
    base = db.query(Base).filter(Base.id == base_id).first()
    if not base:
        raise BusinessException(ErrorCode.RESOURCE_NOT_FOUND, "基地不存在")

    greenhouses = db.query(Greenhouse).filter(Greenhouse.base_id == base_id).all()
    gh_list = [GreenhouseResponse(
        id=g.id,
        base_id=g.base_id,
        name=g.name,
        address=g.address,
        manager_id=g.manager_id,
        status=g.status,
        remark=g.remark,
        created_at=g.created_at,
        updated_at=g.updated_at,
    ) for g in greenhouses]

    return success(data=BaseDetailResponse(
        id=base.id,
        name=base.name,
        address=base.address,
        manager_id=base.manager_id,
        status=base.status,
        remark=base.remark,
        created_at=base.created_at,
        updated_at=base.updated_at,
        greenhouses=gh_list,
        greenhouse_count=len(greenhouses),
    ).model_dump())


@router.put("/{base_id}")
def update_base(
    base_id: int,
    data: BaseUpdate,
    current_user: User = Depends(require_permission("warehouse:manage")),
    db: Session = Depends(get_db),
):
    base = db.query(Base).filter(Base.id == base_id).first()
    if not base:
        raise BusinessException(ErrorCode.RESOURCE_NOT_FOUND, "基地不存在")

    if data.name is not None and data.name != base.name:
        existing = db.query(Base).filter(Base.name == data.name).first()
        if existing:
            raise BusinessException(ErrorCode.RESOURCE_ALREADY_EXISTS, "基地名称已存在")
        base.name = data.name
    if data.address is not None:
        base.address = data.address
    if data.manager_id is not None:
        base.manager_id = data.manager_id
    if data.status is not None:
        base.status = data.status
    if data.remark is not None:
        base.remark = data.remark

    db.commit()
    db.refresh(base)

    log_operation(
        db=db,
        user_id=current_user.id,
        action="update",
        module="warehouse",
        detail=json.dumps({"type": "base", "id": base_id, "name": base.name}, ensure_ascii=False),
    )

    return success(data=BaseResponse(
        id=base.id,
        name=base.name,
        address=base.address,
        manager_id=base.manager_id,
        status=base.status,
        remark=base.remark,
        created_at=base.created_at,
        updated_at=base.updated_at,
    ).model_dump())


@router.delete("/{base_id}")
def delete_base(
    base_id: int,
    current_user: User = Depends(require_permission("warehouse:manage")),
    db: Session = Depends(get_db),
):
    base = db.query(Base).filter(Base.id == base_id).first()
    if not base:
        raise BusinessException(ErrorCode.RESOURCE_NOT_FOUND, "基地不存在")

    greenhouse_count = db.query(Greenhouse).filter(Greenhouse.base_id == base_id).count()
    if greenhouse_count > 0:
        raise BusinessException(ErrorCode.CANNOT_DELETE_WITH_CHILDREN, f"该基地下有 {greenhouse_count} 个温室，无法删除")

    db.delete(base)
    db.commit()

    log_operation(
        db=db,
        user_id=current_user.id,
        action="delete",
        module="warehouse",
        detail=json.dumps({"type": "base", "id": base_id, "name": base.name}, ensure_ascii=False),
    )

    return success(message="删除成功")
