import request from './index'

// ============ 品种 ============

export function getVarieties(params: { page: number; page_size: number; name?: string; category?: string; color?: string }) {
  return request.get('/flower-varieties', { params })
}

export function createVariety(data: { name: string; category: string; color?: string; specifications?: Record<string, string>; unit: string; remark?: string }) {
  return request.post('/flower-varieties', data)
}

export function getVariety(id: number) {
  return request.get(`/flower-varieties/${id}`)
}

export function updateVariety(id: number, data: { name?: string; category?: string; color?: string; specifications?: Record<string, string>; unit?: string; remark?: string }) {
  return request.put(`/flower-varieties/${id}`, data)
}

export function deleteVariety(id: number) {
  return request.delete(`/flower-varieties/${id}`)
}

// ============ 批次 ============

export function getBatches(params: { page: number; page_size: number; variety_id?: number; supplier?: string; status?: string }) {
  return request.get('/flower-batches', { params })
}

export function createBatch(data: { variety_id: number; batch_no: string; supplier?: string; production_date?: string; unit_price?: number; remark?: string }) {
  return request.post('/flower-batches', data)
}

export function getBatch(id: number) {
  return request.get(`/flower-batches/${id}`)
}

export function updateBatch(id: number, data: { variety_id?: number; batch_no?: string; supplier?: string; production_date?: string; unit_price?: number; remark?: string }) {
  return request.put(`/flower-batches/${id}`, data)
}

export function deleteBatch(id: number) {
  return request.delete(`/flower-batches/${id}`)
}

export function getSuppliers() {
  return request.get('/flower-batches/suppliers')
}
