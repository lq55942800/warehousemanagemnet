import request from './index'

export function getApprovalChains(params?: { order_type?: string }) {
  return request.get('/approval-chains', { params })
}

export function getApprovalChain(id: number) {
  return request.get(`/approval-chains/${id}`)
}

export function createApprovalChain(data: any) {
  return request.post('/approval-chains', data)
}

export function updateApprovalChain(id: number, data: any) {
  return request.put(`/approval-chains/${id}`, data)
}

export function toggleApprovalChainActive(id: number) {
  return request.put(`/approval-chains/${id}/toggle-active`)
}

export function deleteApprovalChain(id: number) {
  return request.delete(`/approval-chains/${id}`)
}

export function getApprovalInstance(orderType: string, orderId: number) {
  return request.get(`/approval-chains/instances/${orderType}/${orderId}`)
}

export function getPendingApprovals() {
  return request.get('/approval-chains/pending/list')
}
