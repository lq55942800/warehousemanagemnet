import request from './index'

export function getOutboundOrders(params: { page: number; page_size: number; status?: string; outbound_type?: string; start_date?: string; end_date?: string }) {
  return request.get('/outbound-orders', { params })
}

export function getOutboundOrder(id: number) {
  return request.get(`/outbound-orders/${id}`)
}

export function createOutboundOrder(data: any) {
  return request.post('/outbound-orders', data)
}

export function updateOutboundOrder(id: number, data: any) {
  return request.put(`/outbound-orders/${id}`, data)
}

export function submitOutboundOrder(id: number) {
  return request.post(`/outbound-orders/${id}/submit`)
}

export function approveOutboundOrder(id: number) {
  return request.post(`/outbound-orders/${id}/approve`)
}

export function rejectOutboundOrder(id: number, data: { reject_reason: string }) {
  return request.post(`/outbound-orders/${id}/reject`, data)
}

export function voidOutboundOrder(id: number) {
  return request.post(`/outbound-orders/${id}/void`)
}
