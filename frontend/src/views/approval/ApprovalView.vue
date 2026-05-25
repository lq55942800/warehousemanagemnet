<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Top, Bottom, Delete } from '@element-plus/icons-vue'
import {
  getApprovalChains,
  createApprovalChain,
  updateApprovalChain,
  toggleApprovalChainActive,
  deleteApprovalChain,
} from '@/api/approval'
import { getRoles } from '@/api/role'
import { getUserSimpleList } from '@/api/user'
import type { FormInstance, FormRules } from 'element-plus'

interface Step {
  step_order: number
  step_name: string
  approver_type: 'role' | 'user'
  approver_id: number | undefined
}

interface ApprovalChain {
  id: number
  name: string
  order_type: string
  is_active: boolean
  steps: Step[]
}

const MAX_CHAINS_PER_TYPE = 3

const orderTypes = [
  { key: '入库单', label: '入库单' },
  { key: '出库单', label: '出库单' },
  { key: '调拨单', label: '调拨单' },
  { key: '报损单', label: '报损单' },
]

const activeTab = ref('入库单')
const loading = ref(false)
const chains = ref<ApprovalChain[]>([])

const roleOptions = ref<{ id: number; code: string; name: string }[]>([])
const userOptions = ref<{ id: number; username: string; real_name: string }[]>([])

const dialogVisible = ref(false)
const dialogTitle = ref('新增审批链')
const isEdit = ref(false)
const editChainId = ref<number | null>(null)
const formRef = ref<FormInstance>()
const submitLoading = ref(false)

const chainForm = reactive({
  name: '',
  order_type: '入库单',
  is_active: true,
  steps: [] as Step[],
})

const chainRules = reactive<FormRules>({
  name: [{ required: true, message: '请输入审批链名称', trigger: 'blur' }],
  order_type: [{ required: true, message: '请选择单据类型', trigger: 'change' }],
})

const currentChains = computed(() => {
  return chains.value.filter((c) => c.order_type === activeTab.value)
})

const currentTypeCount = computed(() => {
  return chains.value.filter((c) => c.order_type === activeTab.value).length
})

const canAddChain = computed(() => {
  return currentTypeCount.value < MAX_CHAINS_PER_TYPE
})

const getApproverName = (step: Step) => {
  if (step.approver_type === 'role') {
    const role = roleOptions.value.find((r) => r.id === step.approver_id)
    return role ? role.name : '-'
  }
  const user = userOptions.value.find((u) => u.id === step.approver_id)
  return user ? (user.real_name || user.username) : '-'
}

const fetchChains = async () => {
  loading.value = true
  try {
    const res: any = await getApprovalChains()
    chains.value = res || []
  } catch {
  } finally {
    loading.value = false
  }
}

const fetchRoles = async () => {
  try {
    const res: any = await getRoles()
    roleOptions.value = res || []
  } catch {
  }
}

const fetchUsers = async () => {
  try {
    const res: any = await getUserSimpleList()
    userOptions.value = res || []
  } catch {
  }
}

const handleAdd = () => {
  if (!canAddChain.value) {
    ElMessage.warning(`该类型审批链已达上限(${MAX_CHAINS_PER_TYPE}个)`)
    return
  }
  isEdit.value = false
  editChainId.value = null
  dialogTitle.value = '新增审批链'
  Object.assign(chainForm, {
    name: '',
    order_type: activeTab.value,
    is_active: true,
    steps: [],
  })
  dialogVisible.value = true
}

const handleEdit = (chain: ApprovalChain) => {
  isEdit.value = true
  editChainId.value = chain.id
  dialogTitle.value = '编辑审批链'
  Object.assign(chainForm, {
    name: chain.name,
    order_type: chain.order_type,
    is_active: chain.is_active,
    steps: (chain.steps || []).map((s) => ({ ...s })),
  })
  dialogVisible.value = true
}

const handleToggleActive = (chain: ApprovalChain) => {
  const action = chain.is_active ? '禁用' : '启用'
  ElMessageBox.confirm(`确认${action}审批链「${chain.name}」？`, '提示', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning',
  }).then(async () => {
    try {
      await toggleApprovalChainActive(chain.id)
      ElMessage.success(`${action}成功`)
      fetchChains()
    } catch {
    }
  }).catch(() => {})
}

const handleDelete = (chain: ApprovalChain) => {
  ElMessageBox.confirm(`确认删除审批链「${chain.name}」？此操作不可恢复。`, '提示', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning',
  }).then(async () => {
    try {
      await deleteApprovalChain(chain.id)
      ElMessage.success('删除成功')
      fetchChains()
    } catch {
    }
  }).catch(() => {})
}

const addStep = () => {
  chainForm.steps.push({
    step_order: chainForm.steps.length + 1,
    step_name: '',
    approver_type: 'role',
    approver_id: undefined,
  })
}

const removeStep = (index: number) => {
  chainForm.steps.splice(index, 1)
  chainForm.steps.forEach((s, i) => {
    s.step_order = i + 1
  })
}

const moveStepUp = (index: number) => {
  if (index <= 0) return
  const temp = chainForm.steps[index]
  chainForm.steps[index] = chainForm.steps[index - 1]
  chainForm.steps[index - 1] = temp
  chainForm.steps.forEach((s, i) => {
    s.step_order = i + 1
  })
}

const moveStepDown = (index: number) => {
  if (index >= chainForm.steps.length - 1) return
  const temp = chainForm.steps[index]
  chainForm.steps[index] = chainForm.steps[index + 1]
  chainForm.steps[index + 1] = temp
  chainForm.steps.forEach((s, i) => {
    s.step_order = i + 1
  })
}

const handleSubmit = async () => {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return

  if (chainForm.steps.length === 0) {
    ElMessage.warning('请至少添加一个审批步骤')
    return
  }

  for (let i = 0; i < chainForm.steps.length; i++) {
    const step = chainForm.steps[i]
    if (!step.step_name) {
      ElMessage.warning(`请填写第${i + 1}步的步骤名称`)
      return
    }
    if (!step.approver_id) {
      ElMessage.warning(`请选择第${i + 1}步的审批人`)
      return
    }
  }

  submitLoading.value = true
  try {
    const payload = {
      name: chainForm.name,
      order_type: chainForm.order_type,
      is_active: chainForm.is_active,
      steps: chainForm.steps.map((s) => ({
        step_order: s.step_order,
        step_name: s.step_name,
        approver_type: s.approver_type,
        approver_id: s.approver_id,
      })),
    }

    if (isEdit.value && editChainId.value) {
      await updateApprovalChain(editChainId.value, payload)
      ElMessage.success('更新成功')
    } else {
      await createApprovalChain(payload)
      ElMessage.success('创建成功')
    }
    dialogVisible.value = false
    fetchChains()
  } catch {
  } finally {
    submitLoading.value = false
  }
}

onMounted(() => {
  fetchChains()
  fetchRoles()
  fetchUsers()
})
</script>

<template>
  <div class="approval-view">
    <el-card shadow="never">
      <template #header>
        <div class="card-header">
          <span class="card-title">审批链管理</span>
          <div class="card-header-right">
            <span class="chain-count-hint">
              {{ activeTab }}：{{ currentTypeCount }}/{{ MAX_CHAINS_PER_TYPE }}
            </span>
            <el-button
              type="primary"
              :icon="Plus"
              :disabled="!canAddChain"
              @click="handleAdd"
            >
              新增审批链
            </el-button>
          </div>
        </div>
      </template>

      <el-tabs v-model="activeTab">
        <el-tab-pane
          v-for="ot in orderTypes"
          :key="ot.key"
          :label="ot.label"
          :name="ot.key"
        />
      </el-tabs>

      <div v-loading="loading" class="chain-list">
        <template v-if="currentChains.length > 0">
          <div
            v-for="chain in currentChains"
            :key="chain.id"
            class="chain-card"
            :class="{ 'chain-card--active': chain.is_active, 'chain-card--inactive': !chain.is_active }"
          >
            <div class="chain-card-header">
              <div class="chain-info">
                <span class="chain-name">{{ chain.name }}</span>
                <el-tag
                  :type="chain.is_active ? 'success' : 'info'"
                  size="small"
                  effect="dark"
                >
                  {{ chain.is_active ? '启用中' : '已禁用' }}
                </el-tag>
              </div>
              <div class="chain-actions">
                <el-button link type="primary" size="small" @click="handleEdit(chain)">编辑</el-button>
                <el-button
                  link
                  :type="chain.is_active ? 'warning' : 'success'"
                  size="small"
                  @click="handleToggleActive(chain)"
                >
                  {{ chain.is_active ? '禁用' : '启用' }}
                </el-button>
                <el-button link type="danger" size="small" @click="handleDelete(chain)">删除</el-button>
              </div>
            </div>

            <div class="chain-steps" v-if="chain.steps && chain.steps.length > 0">
              <div class="steps-flow">
                <div
                  v-for="(step, idx) in chain.steps"
                  :key="step.step_order"
                  class="step-node"
                >
                  <div class="step-node__number">{{ idx + 1 }}</div>
                  <div class="step-node__content">
                    <div class="step-node__name">{{ step.step_name }}</div>
                    <div class="step-node__approver">
                      <el-tag size="small" :type="step.approver_type === 'role' ? '' : 'warning'" effect="plain">
                        {{ step.approver_type === 'role' ? '角色' : '用户' }}
                      </el-tag>
                      <span class="step-node__approver-name">{{ getApproverName(step) }}</span>
                    </div>
                  </div>
                  <div v-if="idx < chain.steps.length - 1" class="step-node__arrow">
                    <svg width="24" height="24" viewBox="0 0 24 24" fill="none">
                      <path d="M9 6L15 12L9 18" stroke="#C0C4CC" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
                    </svg>
                  </div>
                </div>
              </div>
            </div>
            <div v-else class="no-steps">暂无审批步骤</div>
          </div>
        </template>
        <el-empty v-else description="暂无审批链配置" />
      </div>
    </el-card>

    <el-dialog v-model="dialogVisible" :title="dialogTitle" width="700px" destroy-on-close>
      <el-form
        ref="formRef"
        :model="chainForm"
        :rules="chainRules"
        label-width="100px"
      >
        <el-form-item label="审批链名称" prop="name">
          <el-input v-model="chainForm.name" placeholder="请输入审批链名称" />
        </el-form-item>
        <el-form-item label="单据类型" prop="order_type">
          <el-select
            v-model="chainForm.order_type"
            placeholder="请选择单据类型"
            :disabled="isEdit"
            style="width: 100%"
          >
            <el-option
              v-for="ot in orderTypes"
              :key="ot.key"
              :label="ot.label"
              :value="ot.key"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="是否启用">
          <el-switch v-model="chainForm.is_active" />
        </el-form-item>

        <el-divider content-position="left">审批步骤</el-divider>

        <div class="step-list">
          <div
            v-for="(step, index) in chainForm.steps"
            :key="index"
            class="step-item"
          >
            <div class="step-item-header">
              <div class="step-item-left">
                <span class="step-order-badge">{{ index + 1 }}</span>
                <span class="step-order-text">第{{ index + 1 }}步</span>
              </div>
              <div class="step-item-actions">
                <el-button
                  :icon="Top"
                  link
                  size="small"
                  :disabled="index === 0"
                  @click="moveStepUp(index)"
                />
                <el-button
                  :icon="Bottom"
                  link
                  size="small"
                  :disabled="index === chainForm.steps.length - 1"
                  @click="moveStepDown(index)"
                />
                <el-button
                  :icon="Delete"
                  link
                  type="danger"
                  size="small"
                  @click="removeStep(index)"
                />
              </div>
            </div>
            <el-form-item label="步骤名称" :prop="`steps.${index}.step_name`">
              <el-input v-model="step.step_name" placeholder="请输入步骤名称" />
            </el-form-item>
            <el-form-item label="审批人类型">
              <el-radio-group v-model="step.approver_type">
                <el-radio value="role">角色</el-radio>
                <el-radio value="user">指定用户</el-radio>
              </el-radio-group>
            </el-form-item>
            <el-form-item label="审批人">
              <el-select
                v-model="step.approver_id"
                :placeholder="step.approver_type === 'role' ? '请选择角色' : '请选择用户'"
                style="width: 100%"
              >
                <template v-if="step.approver_type === 'role'">
                  <el-option
                    v-for="role in roleOptions"
                    :key="role.id"
                    :label="role.name"
                    :value="role.id"
                  />
                </template>
                <template v-else>
                  <el-option
                    v-for="user in userOptions"
                    :key="user.id"
                    :label="user.real_name || user.username"
                    :value="user.id"
                  />
                </template>
              </el-select>
            </el-form-item>
          </div>
        </div>

        <el-button type="primary" plain @click="addStep" style="width: 100%">
          + 添加审批步骤
        </el-button>
      </el-form>

      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitLoading" @click="handleSubmit">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped lang="scss">
.approval-view {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.card-title {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

.card-header-right {
  display: flex;
  align-items: center;
  gap: 12px;
}

.chain-count-hint {
  font-size: 13px;
  color: #909399;
  background: #f4f4f5;
  padding: 4px 10px;
  border-radius: 4px;
}

.chain-list {
  min-height: 200px;
}

.chain-card {
  margin-bottom: 16px;
  border: 1px solid #ebeef5;
  border-radius: 8px;
  padding: 16px 20px;
  transition: all 0.2s;

  &:last-child {
    margin-bottom: 0;
  }

  &--active {
    border-color: #67c23a;
    background: linear-gradient(135deg, #f0f9eb 0%, #ffffff 100%);
  }

  &--inactive {
    border-color: #e4e7ed;
    background: #fafafa;
  }
}

.chain-card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.chain-info {
  display: flex;
  align-items: center;
  gap: 10px;
}

.chain-name {
  font-size: 15px;
  font-weight: 600;
  color: #303133;
}

.chain-actions {
  display: flex;
  align-items: center;
  gap: 4px;
}

.chain-steps {
  padding: 4px 0;
}

.steps-flow {
  display: flex;
  align-items: flex-start;
  flex-wrap: wrap;
  gap: 0;
}

.step-node {
  display: flex;
  align-items: flex-start;
  gap: 0;

  &__number {
    width: 28px;
    height: 28px;
    border-radius: 50%;
    background: #409eff;
    color: #fff;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 13px;
    font-weight: 700;
    flex-shrink: 0;
  }

  &__content {
    margin-left: 10px;
    min-width: 100px;
  }

  &__name {
    font-size: 14px;
    font-weight: 600;
    color: #303133;
    line-height: 28px;
  }

  &__approver {
    display: flex;
    align-items: center;
    gap: 6px;
    margin-top: 4px;
  }

  &__approver-name {
    font-size: 12px;
    color: #606266;
  }

  &__arrow {
    display: flex;
    align-items: center;
    margin: 0 8px;
    padding-top: 2px;
  }
}

.chain-card--inactive .step-node__number {
  background: #c0c4cc;
}

.no-steps {
  color: #909399;
  font-size: 13px;
  padding: 8px 0;
}

.step-list {
  display: flex;
  flex-direction: column;
  gap: 16px;
  margin-bottom: 16px;
}

.step-item {
  border: 1px solid #e4e7ed;
  border-radius: 8px;
  padding: 14px 16px;
  background-color: #fafbfc;
}

.step-item-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.step-item-left {
  display: flex;
  align-items: center;
  gap: 8px;
}

.step-order-badge {
  width: 24px;
  height: 24px;
  border-radius: 50%;
  background: #409eff;
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  font-weight: 700;
}

.step-order-text {
  font-size: 14px;
  font-weight: 600;
  color: #409eff;
}

.step-item-actions {
  display: flex;
  align-items: center;
  gap: 4px;
}
</style>
