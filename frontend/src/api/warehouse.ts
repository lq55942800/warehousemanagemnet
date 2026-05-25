import request from './index'

// ============ 基地 ============

export function getBases(params: { page: number; page_size: number; name?: string }) {
  return request.get('/bases', { params })
}

export function createBase(data: { name: string; address?: string; manager_id?: number; remark?: string }) {
  return request.post('/bases', data)
}

export function getBase(id: number) {
  return request.get(`/bases/${id}`)
}

export function updateBase(id: number, data: { name?: string; address?: string; manager_id?: number; remark?: string }) {
  return request.put(`/bases/${id}`, data)
}

export function deleteBase(id: number) {
  return request.delete(`/bases/${id}`)
}

// ============ 温室 ============

export function getGreenhouses(params?: { page?: number; page_size?: number; base_id?: number; name?: string; status?: string }) {
  return request.get('/greenhouses', { params })
}

export function createGreenhouse(data: { base_id: number; name: string; address?: string; manager_id?: number; remark?: string }) {
  return request.post('/greenhouses', data)
}

export function getGreenhouse(id: number) {
  return request.get(`/greenhouses/${id}`)
}

export function updateGreenhouse(id: number, data: { name?: string; address?: string; manager_id?: number; remark?: string }) {
  return request.put(`/greenhouses/${id}`, data)
}

export function deleteGreenhouse(id: number) {
  return request.delete(`/greenhouses/${id}`)
}

// ============ 区域 ============

export function getZones(greenhouseId: number, params?: { page?: number; page_size?: number }) {
  return request.get(`/greenhouses/${greenhouseId}/zones`, { params })
}

export function createZone(greenhouseId: number, data: { name: string; zone_type: string; area_size?: number; location_count?: number; remark?: string }) {
  return request.post(`/greenhouses/${greenhouseId}/zones`, data)
}

export function updateZone(id: number, data: { name?: string; zone_type?: string; area_size?: number; remark?: string }) {
  return request.put(`/zones/${id}`, data)
}

export function deleteZone(id: number) {
  return request.delete(`/zones/${id}`)
}

// ============ 库位 ============

export function getLocations(zoneId: number, params?: { page?: number; page_size?: number }) {
  return request.get(`/zones/${zoneId}/locations`, { params })
}

export function createLocation(zoneId: number, data: { code: string; name: string; capacity?: number; remark?: string }) {
  return request.post(`/zones/${zoneId}/locations`, data)
}

export function updateLocation(id: number, data: { code?: string; name?: string; capacity?: number; remark?: string }) {
  return request.put(`/locations/${id}`, data)
}

export function deleteLocation(id: number) {
  return request.delete(`/locations/${id}`)
}
