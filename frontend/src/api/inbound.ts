import request from './index'

export function getInboundOrders(params: { page: number; page_size: number; status?: string; inbound_type?: string; start_date?: string; end_date?: string }) {
  return request.get('/inbound-orders', { params })
}

export function getInboundOrder(id: number) {
  return request.get(`/inbound-orders/${id}`)
}

export function createInboundOrder(data: any) {
  return request.post('/inbound-orders', data)
}

export function updateInboundOrder(id: number, data: any) {
  return request.put(`/inbound-orders/${id}`, data)
}

export function submitInboundOrder(id: number) {
  return request.post(`/inbound-orders/${id}/submit`)
}

export function approveInboundOrder(id: number) {
  return request.post(`/inbound-orders/${id}/approve`)
}

export function rejectInboundOrder(id: number, data: { reject_reason: string }) {
  return request.post(`/inbound-orders/${id}/reject`, data)
}

export function voidInboundOrder(id: number) {
  return request.post(`/inbound-orders/${id}/void`)
}
