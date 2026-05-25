<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { getRoles, getPermissions, updateRolePermissions } from '@/api/role'

interface Permission {
  id: number
  code: string
  name: string
  module: string
}

interface Role {
  id: number
  code: string
  name: string
  permissions: Permission[]
}

// 角色列表
const roles = ref<Role[]>([])
const selectedRoleId = ref<number | null>(null)
const loading = ref(false)
const saveLoading = ref(false)

// 权限列表
const permissions = ref<Permission[]>([])

// 当前选中角色
const selectedRole = computed(() => {
  return roles.value.find((r) => r.id === selectedRoleId.value) || null
})

// 当前选中角色的权限ID集合
const checkedPermissionIds = ref<number[]>([])

// 按模块分组的权限
const groupedPermissions = computed(() => {
  const groups: Record<string, Permission[]> = {}
  for (const perm of permissions.value) {
    if (!groups[perm.module]) {
      groups[perm.module] = []
    }
    groups[perm.module].push(perm)
  }
  return groups
})

// 模块名称映射
const moduleNameMap: Record<string, string> = {
  auth: '认证管理',
  warehouse: '仓库管理',
  flower: '花卉管理',
  greenhouse: '温室管理',
  inbound: '入库管理',
  outbound: '出库管理',
  inventory: '库存管理',
  staff: '员工管理',
  log: '操作日志',
  dashboard: '仪表盘',
}

// 获取模块显示名称
const getModuleName = (code: string) => {
  return moduleNameMap[code] || code
}

// 判断模块是否全选
const isModuleAllChecked = (modulePerms: Permission[]) => {
  return modulePerms.every((p) => checkedPermissionIds.value.includes(p.id))
}

// 判断模块是否半选
const isModuleIndeterminate = (modulePerms: Permission[]) => {
  const checkedCount = modulePerms.filter((p) => checkedPermissionIds.value.includes(p.id)).length
  return checkedCount > 0 && checkedCount < modulePerms.length
}

// 切换模块全选
const toggleModuleAll = (modulePerms: Permission[], checked: boolean) => {
  const ids = modulePerms.map((p) => p.id)
  if (checked) {
    // 添加该模块所有权限
    const newIds = new Set([...checkedPermissionIds.value, ...ids])
    checkedPermissionIds.value = Array.from(newIds)
  } else {
    // 移除该模块所有权限
    checkedPermissionIds.value = checkedPermissionIds.value.filter((id) => !ids.includes(id))
  }
}

// 切换单个权限
const togglePermission = (permId: number, checked: boolean) => {
  if (checked) {
    if (!checkedPermissionIds.value.includes(permId)) {
      checkedPermissionIds.value.push(permId)
    }
  } else {
    checkedPermissionIds.value = checkedPermissionIds.value.filter((id) => id !== permId)
  }
}

// 选中角色
const handleSelectRole = (role: Role) => {
  selectedRoleId.value = role.id
  // 初始化当前角色的权限ID
  checkedPermissionIds.value = (role.permissions || []).map((p) => p.id)
}

// 保存权限
const handleSave = async () => {
  if (!selectedRoleId.value) return

  saveLoading.value = true
  try {
    await updateRolePermissions(selectedRoleId.value, checkedPermissionIds.value)
    ElMessage.success('权限保存成功')
    // 刷新角色列表
    await fetchRoles()
    // 重新选中当前角色
    const currentRole = roles.value.find((r) => r.id === selectedRoleId.value)
    if (currentRole) {
      checkedPermissionIds.value = (currentRole.permissions || []).map((p) => p.id)
    }
  } catch {
    // 错误已由拦截器处理
  } finally {
    saveLoading.value = false
  }
}

// 加载角色列表
const fetchRoles = async () => {
  try {
    const res: any = await getRoles()
    roles.value = res || []
  } catch {
    // 错误已由拦截器处理
  }
}

// 加载权限列表
const fetchPermissions = async () => {
  try {
    const res: any = await getPermissions()
    permissions.value = res || []
  } catch {
    // 错误已由拦截器处理
  }
}

onMounted(async () => {
  loading.value = true
  try {
    await Promise.all([fetchRoles(), fetchPermissions()])
    // 默认选中第一个角色
    if (roles.value.length > 0) {
      handleSelectRole(roles.value[0])
    }
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <div class="role-view" v-loading="loading">
    <el-card shadow="never" class="role-card">
      <div class="role-layout">
        <!-- 左侧：角色列表 -->
        <div class="role-list">
          <div class="role-list-title">角色列表</div>
          <div
            v-for="role in roles"
            :key="role.id"
            class="role-item"
            :class="{ active: selectedRoleId === role.id }"
            @click="handleSelectRole(role)"
          >
            <span class="role-name">{{ role.name }}</span>
            <span class="role-code">{{ role.code }}</span>
          </div>
        </div>

        <!-- 右侧：权限分配 -->
        <div class="permission-area">
          <template v-if="selectedRole">
            <div class="permission-header">
              <span class="permission-title">{{ selectedRole.name }} - 权限分配</span>
              <el-button type="primary" :loading="saveLoading" @click="handleSave">
                保存
              </el-button>
            </div>
            <div class="permission-content">
              <div
                v-for="(modulePerms, moduleCode) in groupedPermissions"
                :key="moduleCode"
                class="permission-group"
              >
                <div class="group-header">
                  <el-checkbox
                    :model-value="isModuleAllChecked(modulePerms)"
                    :indeterminate="isModuleIndeterminate(modulePerms)"
                    @change="(val: any) => toggleModuleAll(modulePerms, !!val)"
                  >
                    {{ getModuleName(moduleCode as string) }}
                  </el-checkbox>
                </div>
                <div class="group-items">
                  <el-checkbox
                    v-for="perm in modulePerms"
                    :key="perm.id"
                    :model-value="checkedPermissionIds.includes(perm.id)"
                    @change="(val: any) => togglePermission(perm.id, !!val)"
                  >
                    {{ perm.name }}
                  </el-checkbox>
                </div>
              </div>
            </div>
          </template>
          <div v-else class="empty-tip">请选择左侧角色</div>
        </div>
      </div>
    </el-card>
  </div>
</template>

<style scoped lang="scss">
.role-view {
  height: 100%;
}

.role-card {
  height: 100%;
}

.role-layout {
  display: flex;
  gap: 20px;
  min-height: 500px;
}

.role-list {
  width: 240px;
  flex-shrink: 0;
  border-right: 1px solid #e6e6e6;
  padding-right: 20px;
}

.role-list-title {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 12px;
}

.role-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 10px 12px;
  border-radius: 6px;
  cursor: pointer;
  transition: background-color 0.2s;
  margin-bottom: 4px;

  &:hover {
    background-color: #f5f7fa;
  }

  &.active {
    background-color: #ecf5ff;
    color: #409eff;
  }
}

.role-name {
  font-size: 14px;
  font-weight: 500;
}

.role-code {
  font-size: 12px;
  color: #909399;
}

.permission-area {
  flex: 1;
  min-width: 0;
}

.permission-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.permission-title {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

.permission-content {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.permission-group {
  border: 1px solid #ebeef5;
  border-radius: 6px;
  padding: 12px 16px;
}

.group-header {
  margin-bottom: 8px;
  padding-bottom: 8px;
  border-bottom: 1px solid #ebeef5;

  :deep(.el-checkbox__label) {
    font-weight: 600;
    font-size: 14px;
    color: #303133;
  }
}

.group-items {
  display: flex;
  flex-wrap: wrap;
  gap: 8px 24px;
  padding-top: 4px;
}

.empty-tip {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 300px;
  color: #909399;
  font-size: 14px;
}
</style>
