import json
from datetime import date, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from fastapi.responses import JSONResponse

from app.core.exceptions import ErrorCode


class _CustomEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, datetime):
            return obj.strftime("%Y-%m-%d %H:%M:%S")
        if isinstance(obj, date):
            return obj.strftime("%Y-%m-%d")
        if isinstance(obj, Decimal):
            return float(obj)
        if isinstance(obj, UUID):
            return str(obj)
        return super().default(obj)


def _serialize(data: Any) -> Any:
    if data is None:
        return None
    return json.loads(json.dumps(data, cls=_CustomEncoder))


class ApiResponse(JSONResponse):
    def __init__(
        self,
        code: int = ErrorCode.SUCCESS.value,
        message: str = "操作成功",
        data: Any = None,
        request_id: str | None = None,
        status_code: int = 200,
        **kwargs,
    ):
        content = {
            "code": code,
            "message": message,
            "data": _serialize(data),
        }
        if request_id:
            content["request_id"] = request_id
        super().__init__(content=content, status_code=status_code, **kwargs)


def success(data: Any = None, message: str = "操作成功", request_id: str | None = None) -> ApiResponse:
    return ApiResponse(
        code=ErrorCode.SUCCESS.value,
        message=message,
        data=data,
        request_id=request_id,
        status_code=200,
    )


def success_page(
    items: list,
    total: int,
    page: int,
    page_size: int,
    request_id: str | None = None,
) -> ApiResponse:
    return ApiResponse(
        code=ErrorCode.SUCCESS.value,
        message="操作成功",
        data={
            "items": items,
            "total": total,
            "page": page,
            "page_size": page_size,
        },
        request_id=request_id,
        status_code=200,
    )


def error(
    code: ErrorCode,
    message: str | None = None,
    data: Any = None,
    request_id: str | None = None,
) -> ApiResponse:
    from app.core.exceptions import ERROR_HTTP_STATUS

    msg = message or code.value
    http_status = ERROR_HTTP_STATUS.get(code, 400)
    return ApiResponse(
        code=code.value,
        message=msg,
        data=data,
        request_id=request_id,
        status_code=http_status,
    )
