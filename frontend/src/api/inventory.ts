import request from './index'

// 获取库存列表
export function getInventory(params: {
  page: number
  page_size: number
  base_id?: number
  greenhouse_id?: number
  zone_id?: number
  location_id?: number
  variety_id?: number
  batch_id?: number
  keyword?: string
}) {
  return request.get('/inventory', { params })
}

// 获取库存汇总
export function getInventorySummary() {
  return request.get('/inventory/summary')
}

// 获取库存流水
export function getStockMovements(params: {
  page: number
  page_size: number
  movement_type?: string
  start_date?: string
  end_date?: string
  order_no?: string
  variety_id?: number
}) {
  return request.get('/inventory/movements', { params })
}
