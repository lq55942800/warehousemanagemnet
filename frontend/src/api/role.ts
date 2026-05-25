import request from './index'

export function getRoles() {
  return request.get('/roles')
}

export function getPermissions() {
  return request.get('/permissions')
}

export function updateRolePermissions(roleId: number, permissionIds: number[]) {
  return request.put(`/roles/${roleId}/permissions`, { permission_ids: permissionIds })
}
