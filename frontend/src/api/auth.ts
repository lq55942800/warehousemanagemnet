import request from './index'

export function login(data: { username: string; password: string }) {
  return request.post('/auth/login', data)
}

export function logout() {
  return request.post('/auth/logout')
}

export function getMe() {
  return request.get('/auth/me')
}

export function changePassword(data: { old_password: string; new_password: string }) {
  return request.put('/auth/me/password', data)
}
