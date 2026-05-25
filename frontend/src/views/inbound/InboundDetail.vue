<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { getInboundOrder, submitInboundOrder, approveInboundOrder, rejectInboundOrder, voidInboundOrder } from '@/api/inbound'
import { getApprovalInstance } from '@/api/approval'
import { useUserStore } from '@/stores/user'

const router = useRouter()
const route = useRoute()
const userStore = useUserStore()

const loading = ref(false)
const detailData = ref<any>(null)
const approvalInstance = ref<any>(null)

// 状态Tag类型映射
const statusTagType: Record<string, 'primary' | 'success' | 'warning' | 'info' | 'danger'> = {
  '草稿': 'info',
  '待审核': 'warning',
  '已审核': 'success',
  '已驳回': 'danger',
  '已作废': 'info',
}

// 状态显示名称映射
const statusLabel: Record<string, string> = {
  '草稿': '草稿',
  '待审核': '待审核',
  '已审核': '已审核',
  '已驳回': '已驳回',
  '已作废': '已作废',
}

// 入库类型显示名称
const inboundTypeLabel: Record<string, string> = {
  '采购入库': '采购入库',
  '生产入库': '生产入库',
}

// 是否管理员
const isAdmin = () => {
  return userStore.userInfo?.role_code === 'admin' || userStore.userInfo?.permissions?.includes('inbound:audit')
}

// 加载详情
const fetchDetail = async () => {
  const id = route.params.id
  if (!id) return
  loading.value = true
  try {
    const res: any = await getInboundOrder(Number(id))
    detailData.value = res
    if (res.status === '待审核') {
      fetchApprovalInstance(Number(id))
    }
  } catch {
    // 错误已由拦截器处理
  } finally {
    loading.value = false
  }
}

const fetchApprovalInstance = async (orderId: number) => {
  try {
    const res: any = await getApprovalInstance('入库单', orderId)
    approvalInstance.value = res
  } catch {
    // 错误已由拦截器处理
  }
}

// 编辑
const handleEdit = () => {
  router.push(`/inbound/create?id=${detailData.value.id}`)
}

// 提交审核
const handleSubmit = async () => {
  try {
    await ElMessageBox.confirm('确认提交审核？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning',
    })
    await submitInboundOrder(detailData.value.id)
    ElMessage.success('提交成功')
    fetchDetail()
  } catch {
    // 取消或错误
  }
}

// 审核通过
const handleApprove = async () => {
  try {
    await ElMessageBox.confirm('确认审核通过？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning',
    })
    await approveInboundOrder(detailData.value.id)
    ElMessage.success('审核通过')
    fetchDetail()
  } catch {
    // 取消或错误
  }
}

// 审核驳回
const handleReject = () => {
  ElMessageBox.prompt('请输入驳回原因', '审核驳回', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    inputPattern: /\S+/,
    inputErrorMessage: '驳回原因不能为空',
  }).then(async ({ value }) => {
    try {
      await rejectInboundOrder(detailData.value.id, { reject_reason: value })
      ElMessage.success('已驳回')
      fetchDetail()
    } catch {
      // 错误已由拦截器处理
    }
  }).catch(() => {})
}

// 作废
const handleVoid = async () => {
  try {
    await ElMessageBox.confirm('作废后将回退库存变更，确认作废？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning',
    })
    await voidInboundOrder(detailData.value.id)
    ElMessage.success('已作废')
    fetchDetail()
  } catch {
    // 取消或错误
  }
}

// 返回
const handleBack = () => {
  router.push('/inbound')
}

onMounted(() => {
  fetchDetail()
})
</script>

<template>
  <div class="inbound-detail" v-loading="loading">
    <template v-if="detailData">
      <!-- 基本信息 -->
      <el-card shadow="never">
        <template #header>
          <div class="card-header">
            <span class="card-title">入库单详情</span>
            <el-button @click="handleBack">返回列表</el-button>
          </div>
        </template>

        <el-descriptions :column="3" border>
          <el-descriptions-item label="单据编号">{{ detailData.order_no }}</el-descriptions-item>
          <el-descriptions-item label="入库类型">{{ inboundTypeLabel[detailData.inbound_type] || detailData.inbound_type }}</el-descriptions-item>
          <el-descriptions-item label="供应商">{{ detailData.supplier || '-' }}</el-descriptions-item>
          <el-descriptions-item label="状态">
            <el-tag :type="statusTagType[detailData.status] || 'info'" size="small">
              {{ statusLabel[detailData.status] || detailData.status }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="创建人">{{ detailData.operator_name || '-' }}</el-descriptions-item>
          <el-descriptions-item label="创建时间">{{ detailData.created_at || '-' }}</el-descriptions-item>
          <el-descriptions-item label="总数量">{{ detailData.total_quantity ?? '-' }}</el-descriptions-item>
          <el-descriptions-item label="总金额">{{ detailData.total_price != null ? '¥' + Number(detailData.total_price).toFixed(2) : '-' }}</el-descriptions-item>
          <el-descriptions-item label="备注">{{ detailData.remark || '-' }}</el-descriptions-item>
        </el-descriptions>

        <!-- 驳回原因 -->
        <div v-if="detailData.status === '已驳回' && detailData.reject_reason" class="reject-reason">
          <el-alert
            title="驳回原因"
            :description="detailData.reject_reason"
            type="error"
            :closable="false"
            show-icon
          />
        </div>
      </el-card>

      <!-- 审批进度 -->
      <el-card v-if="approvalInstance && approvalInstance.steps && approvalInstance.steps.length > 0" shadow="never">
        <template #header>
          <span class="card-title">审批进度</span>
        </template>
        <el-timeline>
          <el-timeline-item
            v-for="(step, idx) in approvalInstance.steps"
            :key="idx"
            :type="step.status === '已通过' ? 'success' : step.status === '已驳回' ? 'danger' : step.status === '待审批' ? 'primary' : 'info'"
            :hollow="step.status === '待审批'"
            :timestamp="step.approved_at || ''"
            placement="top"
          >
            <div class="approval-step">
              <span class="approval-step-name">{{ step.step_name }}</span>
              <el-tag
                :type="step.status === '已通过' ? 'success' : step.status === '已驳回' ? 'danger' : step.status === '待审批' ? 'warning' : 'info'"
                size="small"
              >
                {{ step.status === '已通过' ? '已通过' : step.status === '已驳回' ? '已驳回' : step.status === '待审批' ? '待审批' : '未开始' }}
              </el-tag>
              <span v-if="step.approver_name" class="approval-step-approver">审批人：{{ step.approver_name }}</span>
            </div>
          </el-timeline-item>
        </el-timeline>
      </el-card>

      <!-- 明细行 -->
      <el-card shadow="never" class="detail-card">
        <template #header>
          <span class="card-title">明细行</span>
        </template>

        <el-table :data="detailData.items || []" stripe border>
          <el-table-column type="index" label="序号" width="60" align="center" />
          <el-table-column prop="variety_name" label="品种" min-width="120" />
          <el-table-column prop="batch_no" label="批次号" min-width="120" />
          <el-table-column prop="location_name" label="库位" min-width="140">
            <template #default="{ row }">
              {{ row.location_name || row.location_code || '-' }}
            </template>
          </el-table-column>
          <el-table-column prop="quantity" label="数量" min-width="80" align="center" />
          <el-table-column prop="unit_price" label="单价" min-width="90" align="right">
            <template #default="{ row }">
              {{ row.unit_price != null ? '¥' + Number(row.unit_price).toFixed(2) : '-' }}
            </template>
          </el-table-column>
          <el-table-column label="金额" min-width="100" align="right">
            <template #default="{ row }">
              {{ row.unit_price != null && row.quantity != null ? '¥' + (row.quantity * row.unit_price).toFixed(2) : '-' }}
            </template>
          </el-table-column>
          <el-table-column prop="handler_name" label="经办人" min-width="90" />
          <el-table-column prop="remark" label="备注" min-width="120">
            <template #default="{ row }">
              {{ row.remark || '-' }}
            </template>
          </el-table-column>
        </el-table>
      </el-card>

      <!-- 操作按钮 -->
      <div class="action-bar">
        <template v-if="detailData.status === '草稿' || detailData.status === '已驳回'">
          <el-button type="primary" @click="handleEdit">编辑</el-button>
          <el-button type="warning" @click="handleSubmit">提交审核</el-button>
          <el-button type="danger" @click="handleVoid">作废</el-button>
        </template>
        <template v-if="detailData.status === '待审核' && isAdmin()">
          <el-button type="success" @click="handleApprove">审核通过</el-button>
          <el-button type="danger" @click="handleReject">审核驳回</el-button>
        </template>
        <template v-if="detailData.status === '已审核' && isAdmin()">
          <el-button type="danger" @click="handleVoid">作废</el-button>
        </template>
      </div>
    </template>
  </div>
</template>

<style scoped lang="scss">
.inbound-detail {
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

.reject-reason {
  margin-top: 16px;
}

.approval-step {
  display: flex;
  align-items: center;
  gap: 8px;
}

.approval-step-name {
  font-size: 14px;
  font-weight: 500;
  color: #303133;
}

.approval-step-approver {
  font-size: 12px;
  color: #909399;
}

.action-bar {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
  padding: 8px 0;
}
</style>
