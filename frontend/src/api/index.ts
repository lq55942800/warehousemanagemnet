import axios, { type AxiosResponse } from 'axios'
import axiosRetry from 'axios-retry'
import { ElMessage, ElNotification } from 'element-plus'
import { useUserStore } from '@/stores/user'
import router from '@/router'
import { ErrorCode } from './errorCodes'

interface ApiResponse<T = any> {
  code: number
  message: string
  data: T
  request_id?: string
}

interface BusinessError {
  code: number
  message: string
  requestId?: string
}

class BusinessErrorClass extends Error {
  code: number
  requestId?: string

  constructor(err: BusinessError) {
    super(err.message)
    this.code = err.code
    this.requestId = err.requestId
    this.name = 'BusinessError'
  }
}

const getErrorSuggestion = (code: number): string => {
  const suggestions: Record<number, string> = {
    [ErrorCode.PARAM_VALIDATION_FAILED]: '请检查输入内容是否正确',
    [ErrorCode.RESOURCE_NOT_FOUND]: '请确认数据是否存在或已被删除',
    [ErrorCode.RESOURCE_ALREADY_EXISTS]: '请检查是否重复提交',
    [ErrorCode.INVALID_STATE]: '请刷新页面后重试',
    [ErrorCode.INSUFFICIENT_STOCK]: '请检查库存数量是否充足',
    [ErrorCode.LOCATION_CAPACITY_EXCEEDED]: '请选择其他库位或减少数量',
    [ErrorCode.CANNOT_AUDIT_OWN_ORDER]: '需由其他审批人审核',
    [ErrorCode.NOT_ORDER_CREATOR]: '只有单据创建人可操作',
    [ErrorCode.ACCOUNT_DISABLED]: '请联系管理员启用账户',
    [ErrorCode.ACCOUNT_LOCKED]: '请稍后再试或联系管理员',
    [ErrorCode.INVALID_CREDENTIALS]: '请检查用户名和密码',
    [ErrorCode.OLD_PASSWORD_INCORRECT]: '请确认原密码是否正确',
    [ErrorCode.CANNOT_DISABLE_SELF]: '不能禁用当前登录账户',
    [ErrorCode.SUPPLIER_REQUIRED]: '入库单需要选择供应商',
    [ErrorCode.CUSTOMER_REQUIRED]: '出库单需要选择客户',
    [ErrorCode.APPROVAL_CHAIN_ACTIVE_EXISTS]: '该类型已存在启用的审批链，请先禁用',
    [ErrorCode.APPROVAL_CHAIN_TYPE_LIMIT]: '该类型审批链已达上限(3个)',
    [ErrorCode.NOT_CURRENT_APPROVER]: '您不是当前步骤的审批人',
    [ErrorCode.APPROVAL_REJECT_REASON_REQUIRED]: '驳回时必须填写原因',
    [ErrorCode.FORBIDDEN]: '请联系管理员分配权限',
  }
  return suggestions[code] || '请稍后重试或联系管理员'
}

const getErrorSeverity = (code: number): 'error' | 'warning' | 'info' => {
  if ([ErrorCode.UNAUTHORIZED, ErrorCode.TOKEN_INVALID, ErrorCode.TOKEN_EXPIRED].includes(code)) {
    return 'error'
  }
  if ([ErrorCode.ACCOUNT_LOCKED, ErrorCode.FORBIDDEN, ErrorCode.INTERNAL_ERROR, ErrorCode.DATABASE_ERROR].includes(code)) {
    return 'error'
  }
  if ([ErrorCode.INSUFFICIENT_STOCK, ErrorCode.LOCATION_CAPACITY_EXCEEDED, ErrorCode.APPROVAL_CHAIN_TYPE_LIMIT].includes(code)) {
    return 'warning'
  }
  return 'warning'
}

const showError = (message: string, code: number, requestId?: string) => {
  const severity = getErrorSeverity(code)
  const suggestion = getErrorSuggestion(code)
  const fullMessage = suggestion ? `${message}。${suggestion}` : message

  if (severity === 'error') {
    ElNotification({
      title: '操作失败',
      message: fullMessage,
      type: 'error',
      duration: 5000,
    })
  } else {
    ElMessage({
      message: fullMessage,
      type: severity,
      duration: 4000,
      showClose: true,
    })
  }
}

const request = axios.create({
  baseURL: '/api/v1',
  timeout: 15000,
})

axiosRetry(request, {
  retries: 3,
  retryDelay: axiosRetry.exponentialDelay,
  retryCondition: (error) => {
    return axiosRetry.isNetworkError(error) || axiosRetry.isRetryableError(error)
  },
  onRetry: (retryCount, error, requestConfig) => {
    console.log(`重试请求 (${retryCount}/3): ${requestConfig.url}`)
  },
})

request.interceptors.request.use(
  (config) => {
    const userStore = useUserStore()
    if (userStore.token) {
      config.headers.Authorization = `Bearer ${userStore.token}`
    }
    return config
  },
  (error) => {
    return Promise.reject(error)
  }
)

request.interceptors.response.use(
  (response: AxiosResponse<ApiResponse>) => {
    const res = response.data
    if (res.code === ErrorCode.SUCCESS) {
      return res.data
    }

    const authErrorCodes: number[] = [
      ErrorCode.UNAUTHORIZED,
      ErrorCode.TOKEN_INVALID,
      ErrorCode.TOKEN_EXPIRED,
    ]
    if (authErrorCodes.includes(res.code)) {
      const userStore = useUserStore()
      userStore.logout()
      router.push('/login')
      ElNotification({
        title: '登录已过期',
        message: '请重新登录',
        type: 'error',
        duration: 3000,
      })
      return Promise.reject(new BusinessErrorClass({
        code: res.code,
        message: res.message,
        requestId: res.request_id,
      }))
    }

    if (res.code === ErrorCode.ACCOUNT_LOCKED) {
      ElNotification({
        title: '账户已锁定',
        message: res.message,
        type: 'error',
        duration: 5000,
      })
      return Promise.reject(new BusinessErrorClass({
        code: res.code,
        message: res.message,
        requestId: res.request_id,
      }))
    }

    showError(res.message || '请求失败', res.code, res.request_id)
    return Promise.reject(new BusinessErrorClass({
      code: res.code,
      message: res.message,
      requestId: res.request_id,
    }))
  },
  (error) => {
    if (!error.response) {
      ElNotification({
        title: '网络异常',
        message: '请检查网络连接后重试',
        type: 'error',
        duration: 5000,
      })
    } else {
      const status = error.response?.status
      if (status === 500) {
        ElNotification({
          title: '服务器错误',
          message: '服务器内部错误，请稍后重试',
          type: 'error',
          duration: 5000,
        })
      } else if (status === 404) {
        ElMessage.error('请求的资源不存在')
      } else {
        ElMessage.error(error.response?.data?.message || '请求失败')
      }
    }
    return Promise.reject(error)
  }
)

export default request
export type { ApiResponse, BusinessError, BusinessErrorClass }
