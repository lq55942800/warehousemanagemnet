from enum import Enum
from typing import Any

from fastapi import HTTPException


class ErrorCode(Enum):
    SUCCESS = 0

    PARAM_VALIDATION_FAILED = 40001
    RESOURCE_NOT_FOUND = 40002
    RESOURCE_ALREADY_EXISTS = 40003
    INVALID_STATE = 40004
    INSUFFICIENT_STOCK = 40005
    LOCATION_CAPACITY_EXCEEDED = 40006
    CANNOT_AUDIT_OWN_ORDER = 40007
    NOT_ORDER_CREATOR = 40008
    ACCOUNT_DISABLED = 40009
    ACCOUNT_LOCKED = 40010
    INVALID_CREDENTIALS = 40011
    OLD_PASSWORD_INCORRECT = 40012
    CANNOT_DISABLE_SELF = 40013
    SUPPLIER_REQUIRED = 40014
    CUSTOMER_REQUIRED = 40015
    LOSS_REASON_TOO_SHORT = 40016
    SOURCE_TARGET_SAME = 40017
    CANNOT_DELETE_WITH_CHILDREN = 40018
    CANNOT_DELETE_WITH_STOCK = 40019
    CANNOT_VOID_COMPLETED = 40020
    ORDER_ALREADY_VOIDED = 40021
    CANNOT_ROLLBACK_NO_INVENTORY = 40022
    CANNOT_ROLLBACK_NEGATIVE = 40023
    BATCH_NOT_FOUND_IN_LOCATION = 40024
    STAFF_REFERENCED_CANNOT_DELETE = 40025
    AT_LEAST_ONE_ADMIN = 40026
    PASSWORD_REQUIREMENT_NOT_MET = 40027
    APPROVAL_CHAIN_ACTIVE_EXISTS = 40028
    APPROVAL_CHAIN_TYPE_LIMIT = 40031
    NOT_CURRENT_APPROVER = 40029
    APPROVAL_REJECT_REASON_REQUIRED = 40030

    UNAUTHORIZED = 40100
    TOKEN_INVALID = 40101
    TOKEN_EXPIRED = 40102
    FORBIDDEN = 40300

    INTERNAL_ERROR = 50001
    DATABASE_ERROR = 50002


ERROR_HTTP_STATUS = {
    ErrorCode.SUCCESS: 200,
    ErrorCode.PARAM_VALIDATION_FAILED: 400,
    ErrorCode.RESOURCE_NOT_FOUND: 404,
    ErrorCode.RESOURCE_ALREADY_EXISTS: 409,
    ErrorCode.INVALID_STATE: 400,
    ErrorCode.INSUFFICIENT_STOCK: 400,
    ErrorCode.LOCATION_CAPACITY_EXCEEDED: 400,
    ErrorCode.CANNOT_AUDIT_OWN_ORDER: 400,
    ErrorCode.NOT_ORDER_CREATOR: 403,
    ErrorCode.ACCOUNT_DISABLED: 403,
    ErrorCode.ACCOUNT_LOCKED: 403,
    ErrorCode.INVALID_CREDENTIALS: 401,
    ErrorCode.OLD_PASSWORD_INCORRECT: 400,
    ErrorCode.CANNOT_DISABLE_SELF: 400,
    ErrorCode.SUPPLIER_REQUIRED: 400,
    ErrorCode.CUSTOMER_REQUIRED: 400,
    ErrorCode.LOSS_REASON_TOO_SHORT: 400,
    ErrorCode.SOURCE_TARGET_SAME: 400,
    ErrorCode.CANNOT_DELETE_WITH_CHILDREN: 400,
    ErrorCode.CANNOT_DELETE_WITH_STOCK: 400,
    ErrorCode.CANNOT_VOID_COMPLETED: 400,
    ErrorCode.ORDER_ALREADY_VOIDED: 400,
    ErrorCode.CANNOT_ROLLBACK_NO_INVENTORY: 400,
    ErrorCode.CANNOT_ROLLBACK_NEGATIVE: 400,
    ErrorCode.BATCH_NOT_FOUND_IN_LOCATION: 400,
    ErrorCode.STAFF_REFERENCED_CANNOT_DELETE: 400,
    ErrorCode.AT_LEAST_ONE_ADMIN: 400,
    ErrorCode.PASSWORD_REQUIREMENT_NOT_MET: 400,
    ErrorCode.APPROVAL_CHAIN_ACTIVE_EXISTS: 409,
    ErrorCode.APPROVAL_CHAIN_TYPE_LIMIT: 400,
    ErrorCode.NOT_CURRENT_APPROVER: 403,
    ErrorCode.APPROVAL_REJECT_REASON_REQUIRED: 400,
    ErrorCode.UNAUTHORIZED: 401,
    ErrorCode.TOKEN_INVALID: 401,
    ErrorCode.TOKEN_EXPIRED: 401,
    ErrorCode.FORBIDDEN: 403,
    ErrorCode.INTERNAL_ERROR: 500,
    ErrorCode.DATABASE_ERROR: 500,
}


class BusinessException(Exception):
    def __init__(
        self,
        error_code: ErrorCode,
        message: str | None = None,
        data: Any = None,
    ):
        self.error_code = error_code
        self.message = message or self._default_message(error_code)
        self.data = data
        self.http_status = ERROR_HTTP_STATUS.get(error_code, 400)
        super().__init__(self.message)

    @staticmethod
    def _default_message(code: ErrorCode) -> str:
        _MESSAGES = {
            ErrorCode.SUCCESS: "操作成功",
            ErrorCode.PARAM_VALIDATION_FAILED: "参数校验失败",
            ErrorCode.RESOURCE_NOT_FOUND: "资源不存在",
            ErrorCode.RESOURCE_ALREADY_EXISTS: "资源已存在",
            ErrorCode.INVALID_STATE: "当前状态不允许此操作",
            ErrorCode.INSUFFICIENT_STOCK: "库存不足",
            ErrorCode.LOCATION_CAPACITY_EXCEEDED: "库位容量不足",
            ErrorCode.CANNOT_AUDIT_OWN_ORDER: "不能审核自己创建的单据",
            ErrorCode.NOT_ORDER_CREATOR: "仅创建人可操作",
            ErrorCode.ACCOUNT_DISABLED: "账号已被禁用",
            ErrorCode.ACCOUNT_LOCKED: "账号已锁定",
            ErrorCode.INVALID_CREDENTIALS: "用户名或密码错误",
            ErrorCode.OLD_PASSWORD_INCORRECT: "旧密码错误",
            ErrorCode.CANNOT_DISABLE_SELF: "不能禁用自己",
            ErrorCode.SUPPLIER_REQUIRED: "采购入库时供应商必填",
            ErrorCode.CUSTOMER_REQUIRED: "销售出库时客户必填",
            ErrorCode.LOSS_REASON_TOO_SHORT: "报损原因至少5个字符",
            ErrorCode.SOURCE_TARGET_SAME: "源库位和目标库位不能相同",
            ErrorCode.CANNOT_DELETE_WITH_CHILDREN: "存在关联数据，无法删除",
            ErrorCode.CANNOT_DELETE_WITH_STOCK: "存在库存，无法删除",
            ErrorCode.CANNOT_VOID_COMPLETED: "已完成的单据不可作废",
            ErrorCode.ORDER_ALREADY_VOIDED: "该单据已作废",
            ErrorCode.CANNOT_ROLLBACK_NO_INVENTORY: "无库存记录，无法回退",
            ErrorCode.CANNOT_ROLLBACK_NEGATIVE: "当前库存不足，无法回退",
            ErrorCode.BATCH_NOT_FOUND_IN_LOCATION: "该批次在此库位无库存",
            ErrorCode.STAFF_REFERENCED_CANNOT_DELETE: "员工已被引用，无法删除",
            ErrorCode.AT_LEAST_ONE_ADMIN: "系统至少保留一个活跃管理员",
            ErrorCode.PASSWORD_REQUIREMENT_NOT_MET: "密码需包含字母和数字，长度6-32位",
            ErrorCode.APPROVAL_CHAIN_ACTIVE_EXISTS: "该单据类型已存在启用的审批链",
            ErrorCode.APPROVAL_CHAIN_TYPE_LIMIT: "该单据类型审批链数量已达上限(3个)",
            ErrorCode.NOT_CURRENT_APPROVER: "您不是当前步骤的审批人",
            ErrorCode.APPROVAL_REJECT_REASON_REQUIRED: "驳回原因必填",
            ErrorCode.UNAUTHORIZED: "未认证",
            ErrorCode.TOKEN_INVALID: "无效的认证凭据",
            ErrorCode.TOKEN_EXPIRED: "认证已过期",
            ErrorCode.FORBIDDEN: "无权限访问",
            ErrorCode.INTERNAL_ERROR: "服务器内部错误",
            ErrorCode.DATABASE_ERROR: "数据库操作失败",
        }
        return _MESSAGES.get(code, "未知错误")


def raise_not_found(resource: str = "资源", resource_id: int | str | None = None):
    msg = f"{resource}不存在" if not resource_id else f"{resource} ID={resource_id} 不存在"
    raise BusinessException(ErrorCode.RESOURCE_NOT_FOUND, msg)


def raise_already_exists(resource: str = "资源", name: str | None = None):
    msg = f"{resource}已存在" if not name else f"{resource}「{name}」已存在"
    raise BusinessException(ErrorCode.RESOURCE_ALREADY_EXISTS, msg)


def raise_invalid_state(detail: str):
    raise BusinessException(ErrorCode.INVALID_STATE, detail)
