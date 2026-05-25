import json

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import require_permission
from app.core.exceptions import BusinessException, ErrorCode
from app.core.response import success, success_page
from app.models.auth import User
from app.models.system import Staff
from app.schemas.staff import StaffCreate, StaffUpdate, StaffResponse, StaffListResponse
from app.services.log import log_operation

router = APIRouter(prefix="/staff", tags=["员工管理"])


@router.get("")
def list_staff(
    name: str = Query(None, description="按姓名筛选"),
    department: str = Query(None, description="按部门筛选"),
    status_filter: str = Query(None, alias="status", description="按状态筛选"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(require_permission("system:staff")),
    db: Session = Depends(get_db),
):
    query = db.query(Staff)

    if name:
        query = query.filter(Staff.name.contains(name))
    if department:
        query = query.filter(Staff.department.contains(department))
    if status_filter:
        query = query.filter(Staff.status == status_filter)

    total = query.count()
    staff_list = query.order_by(Staff.id.desc()).offset((page - 1) * page_size).limit(page_size).all()

    return success_page(items=[StaffResponse.model_validate(s).model_dump() for s in staff_list], total=total, page=page, page_size=page_size)


@router.post("")
def create_staff(
    data: StaffCreate,
    current_user: User = Depends(require_permission("system:staff")),
    db: Session = Depends(get_db),
):
    staff = Staff(
        name=data.name,
        phone=data.phone,
        department=data.department,
        status=data.status,
        remark=data.remark,
    )
    db.add(staff)
    db.commit()
    db.refresh(staff)

    log_operation(
        db=db,
        user_id=current_user.id,
        action="create",
        module="system",
        detail=json.dumps({"type": "staff", "id": staff.id, "name": staff.name}, ensure_ascii=False),
    )

    return success(data=StaffResponse.model_validate(staff).model_dump())


@router.put("/{staff_id}")
def update_staff(
    staff_id: int,
    data: StaffUpdate,
    current_user: User = Depends(require_permission("system:staff")),
    db: Session = Depends(get_db),
):
    staff = db.query(Staff).filter(Staff.id == staff_id).first()
    if not staff:
        raise BusinessException(ErrorCode.RESOURCE_NOT_FOUND, "员工不存在")

    if data.name is not None:
        staff.name = data.name
    if data.phone is not None:
        staff.phone = data.phone
    if data.department is not None:
        staff.department = data.department
    if data.remark is not None:
        staff.remark = data.remark

    db.commit()
    db.refresh(staff)

    log_operation(
        db=db,
        user_id=current_user.id,
        action="update",
        module="system",
        detail=json.dumps({"type": "staff", "id": staff_id, "name": staff.name}, ensure_ascii=False),
    )

    return success(data=StaffResponse.model_validate(staff).model_dump())


@router.put("/{staff_id}/deactivate")
def deactivate_staff(
    staff_id: int,
    current_user: User = Depends(require_permission("system:staff")),
    db: Session = Depends(get_db),
):
    staff = db.query(Staff).filter(Staff.id == staff_id).first()
    if not staff:
        raise BusinessException(ErrorCode.RESOURCE_NOT_FOUND, "员工不存在")

    if staff.status == "离职":
        raise BusinessException(ErrorCode.INVALID_STATE, "该员工已离职")

    staff.status = "离职"
    db.commit()
    db.refresh(staff)

    log_operation(
        db=db,
        user_id=current_user.id,
        action="deactivate",
        module="system",
        detail=json.dumps({"type": "staff", "id": staff_id, "name": staff.name}, ensure_ascii=False),
    )

    return success(data=StaffResponse.model_validate(staff).model_dump())
