import request from './index'

// 获取操作日志列表
export function getOperationLogs(params: {
  page: number
  page_size: number
  module?: string
  action?: string
  user_id?: number
  start_date?: string
  end_date?: string
}) {
  return request.get('/operation-logs', { params })
}
