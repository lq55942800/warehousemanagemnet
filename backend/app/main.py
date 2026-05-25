import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1.router import router as v1_router
from app.core.exceptions import BusinessException, ErrorCode, ERROR_HTTP_STATUS
from app.core.logging_middleware import RequestLoggingMiddleware, setup_logging, request_id_ctx
from app.core.rate_limit import setup_rate_limiting
from app.core.response import ApiResponse

setup_logging()
logger = logging.getLogger("app")

app = FastAPI(
    title="花卉温室出入库管理系统",
    description="花卉温室出入库管理系统后端 API",
    version="1.0.0",
)

setup_rate_limiting(app)

app.add_middleware(RequestLoggingMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(v1_router, prefix="/api/v1")


@app.exception_handler(BusinessException)
async def business_exception_handler(request: Request, exc: BusinessException):
    rid = request_id_ctx.get("")
    logger.warning(f"[{rid}] BusinessException: code={exc.error_code.value}, message={exc.message}")
    return ApiResponse(
        code=exc.error_code.value,
        message=exc.message,
        data=exc.data,
        request_id=rid,
        status_code=exc.http_status,
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    rid = request_id_ctx.get("")
    errors = []
    for err in exc.errors():
        loc = ".".join(str(l) for l in err.get("loc", []))
        msg = err.get("msg", "")
        errors.append(f"{loc}: {msg}" if loc else msg)
    detail = "; ".join(errors)
    logger.warning(f"[{rid}] ValidationError: {detail}")
    return ApiResponse(
        code=ErrorCode.PARAM_VALIDATION_FAILED.value,
        message=detail,
        data=None,
        request_id=rid,
        status_code=400,
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    rid = request_id_ctx.get("")
    logger.error(f"[{rid}] UnhandledException: {type(exc).__name__}: {exc}", exc_info=True)
    return ApiResponse(
        code=ErrorCode.INTERNAL_ERROR.value,
        message="服务器内部错误",
        data=None,
        request_id=rid,
        status_code=500,
    )


@app.get("/")
async def root():
    return ApiResponse(data={"message": "花卉温室出入库系统 API"})
