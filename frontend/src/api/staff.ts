import request from './index'

export function getStaffList(params: { page: number; page_size: number; name?: string; department?: string; status?: string }) {
  return request.get('/staff', { params })
}

export function createStaff(data: { name: string; phone?: string; department?: string; remark?: string }) {
  return request.post('/staff', data)
}

export function updateStaff(id: number, data: any) {
  return request.put(`/staff/${id}`, data)
}

export function deactivateStaff(id: number) {
  return request.post(`/staff/${id}/deactivate`)
}
