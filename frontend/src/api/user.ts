import request from './index'

export function getUsers(params: { page: number; page_size: number; username?: string; role_id?: number; is_active?: boolean }) {
  return request.get('/users', { params })
}

export function getUserSimpleList() {
  return request.get('/users/simple-list')
}

export function createUser(data: { username: string; password: string; real_name?: string; phone?: string; role_id: number }) {
  return request.post('/users', data)
}

export function updateUser(id: number, data: { real_name?: string; phone?: string; role_id?: number }) {
  return request.put(`/users/${id}`, data)
}

export function resetPassword(id: number) {
  return request.put(`/users/${id}/reset-password`)
}

export function toggleActive(id: number) {
  return request.put(`/users/${id}/toggle-active`)
}
