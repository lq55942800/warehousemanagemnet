<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search, Refresh, Plus } from '@element-plus/icons-vue'
import { getOutboundOrders, submitOutboundOrder, approveOutboundOrder, rejectOutboundOrder, voidOutboundOrder } from '@/api/outbound'
import { useUserStore } from '@/stores/user'

const router = useRouter()
const userStore = useUserStore()

// 筛选条件
const filterForm = reactive({
  status: '',
  outbound_type: '',
  dateRange: null as [string, string] | null,
})

// 状态选项
const statusOptions = [
  { label: '草稿', value: '草稿' },
  { label: '待审核', value: '待审核' },
  { label: '已审核', value: '已审核' },
  { label: '已驳回', value: '已驳回' },
  { label: '已作废', value: '已作废' },
]

// 出库类型选项
const outboundTypeOptions = [
  { label: '销售出库', value: '销售出库' },
  { label: '其他出库', value: '其他出库' },
]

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

// 出库类型显示名称
const outboundTypeLabel: Record<string, string> = {
  '销售出库': '销售出库',
  '其他出库': '其他出库',
}

// 表格数据
const tableData = ref<any[]>([])
const total = ref(0)
const loading = ref(false)
const currentPage = ref(1)
const pageSize = ref(10)

// 是否管理员
const isAdmin = () => {
  return userStore.userInfo?.role_code === 'admin' || userStore.userInfo?.permissions?.includes('outbound:audit')
}

// 加载列表
const fetchList = async () => {
  loading.value = true
  try {
    const params: any = {
      page: currentPage.value,
      page_size: pageSize.value,
    }
    if (filterForm.status) params.status = filterForm.status
    if (filterForm.outbound_type) params.outbound_type = filterForm.outbound_type
    if (filterForm.dateRange && filterForm.dateRange.length === 2) {
      params.start_date = filterForm.dateRange[0]
      params.end_date = filterForm.dateRange[1]
    }
    const res: any = await getOutboundOrders(params)
    tableData.value = res.items || []
    total.value = res.total || 0
  } catch {
    // 错误已由拦截器处理
  } finally {
    loading.value = false
  }
}

// 查询
const handleSearch = () => {
  currentPage.value = 1
  fetchList()
}

// 重置
const handleReset = () => {
  filterForm.status = ''
  filterForm.outbound_type = ''
  filterForm.dateRange = null
  currentPage.value = 1
  fetchList()
}

// 分页
const handlePageChange = (page: number) => {
  currentPage.value = page
  fetchList()
}

const handleSizeChange = (size: number) => {
  pageSize.value = size
  currentPage.value = 1
  fetchList()
}

// 新建出库单
const handleCreate = () => {
  router.push('/outbound/create')
}

// 编辑
const handleEdit = (row: any) => {
  router.push(`/outbound/create?id=${row.id}`)
}

// 查看详情
const handleDetail = (row: any) => {
  router.push(`/outbound/${row.id}`)
}

// 提交审核
const handleSubmit = async (row: any) => {
  try {
    await ElMessageBox.confirm('确认提交审核？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning',
    })
    await submitOutboundOrder(row.id)
    ElMessage.success('提交成功')
    fetchList()
  } catch {
    // 取消或错误
  }
}

// 审核通过
const handleApprove = async (row: any) => {
  try {
    await ElMessageBox.confirm('确认审核通过？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning',
    })
    await approveOutboundOrder(row.id)
    ElMessage.success('审核通过')
    fetchList()
  } catch {
    // 取消或错误
  }
}

// 审核驳回
const handleReject = (row: any) => {
  ElMessageBox.prompt('请输入驳回原因', '审核驳回', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    inputPattern: /\S+/,
    inputErrorMessage: '驳回原因不能为空',
  }).then(async ({ value }) => {
    try {
      await rejectOutboundOrder(row.id, { reject_reason: value })
      ElMessage.success('已驳回')
      fetchList()
    } catch {
      // 错误已由拦截器处理
    }
  }).catch(() => {})
}

// 作废
const handleVoid = async (row: any) => {
  try {
    await ElMessageBox.confirm('作废后将回退库存变更，确认作废？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning',
    })
    await voidOutboundOrder(row.id)
    ElMessage.success('已作废')
    fetchList()
  } catch {
    // 取消或错误
  }
}

onMounted(() => {
  fetchList()
})
</script>

<template>
  <div class="outbound-view">
    <!-- 筛选区 -->
    <el-card class="filter-card" shadow="never">
      <el-form :model="filterForm" inline>
        <el-form-item label="状态">
          <el-select v-model="filterForm.status" placeholder="全部状态" clearable>
            <el-option
              v-for="opt in statusOptions"
              :key="opt.value"
              :label="opt.label"
              :value="opt.value"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="出库类型">
          <el-select v-model="filterForm.outbound_type" placeholder="全部类型" clearable>
            <el-option
              v-for="opt in outboundTypeOptions"
              :key="opt.value"
              :label="opt.label"
              :value="opt.value"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="日期范围">
          <el-date-picker
            v-model="filterForm.dateRange"
            type="daterange"
            range-separator="至"
            start-placeholder="开始日期"
            end-placeholder="结束日期"
            value-format="YYYY-MM-DD"
          />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :icon="Search" @click="handleSearch">查询</el-button>
          <el-button :icon="Refresh" @click="handleReset">重置</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 表格区 -->
    <el-card shadow="never" class="table-card">
      <template #header>
        <div class="table-header">
          <span class="table-title">出库单列表</span>
          <el-button type="primary" :icon="Plus" @click="handleCreate">新建出库单</el-button>
        </div>
      </template>

      <el-table :data="tableData" v-loading="loading" stripe border>
        <el-table-column prop="order_no" label="单据编号" min-width="150">
          <template #default="{ row }">
            <el-button link type="primary" @click="handleDetail(row)">{{ row.order_no }}</el-button>
          </template>
        </el-table-column>
        <el-table-column prop="outbound_type" label="出库类型" min-width="100" align="center">
          <template #default="{ row }">
            {{ outboundTypeLabel[row.outbound_type] || row.outbound_type }}
          </template>
        </el-table-column>
        <el-table-column prop="customer" label="客户" min-width="120">
          <template #default="{ row }">
            {{ row.customer || '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="total_quantity" label="总数量" min-width="90" align="center" />
        <el-table-column prop="total_amount" label="总金额" min-width="100" align="right">
          <template #default="{ row }">
            {{ row.total_amount != null ? '¥' + Number(row.total_amount).toFixed(2) : '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="status" label="状态" min-width="90" align="center">
          <template #default="{ row }">
            <el-tag :type="statusTagType[row.status] || 'info'" size="small">
              {{ statusLabel[row.status] || row.status }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_by" label="创建人" min-width="90" />
        <el-table-column prop="created_at" label="创建时间" min-width="160" />
        <el-table-column label="操作" min-width="220" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" size="small" @click="handleDetail(row)">详情</el-button>
            <template v-if="row.status === '草稿' || row.status === '已驳回'">
              <el-button link type="primary" size="small" @click="handleEdit(row)">编辑</el-button>
              <el-button link type="warning" size="small" @click="handleSubmit(row)">提交</el-button>
              <el-button link type="danger" size="small" @click="handleVoid(row)">作废</el-button>
            </template>
            <template v-if="row.status === '待审核' && isAdmin()">
              <el-button link type="success" size="small" @click="handleApprove(row)">通过</el-button>
              <el-button link type="danger" size="small" @click="handleReject(row)">驳回</el-button>
            </template>
            <template v-if="row.status === '已审核' && isAdmin()">
              <el-button link type="danger" size="small" @click="handleVoid(row)">作废</el-button>
            </template>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页 -->
      <div class="pagination-wrapper">
        <el-pagination
          v-model:current-page="currentPage"
          v-model:page-size="pageSize"
          :page-sizes="[10, 20, 50]"
          :total="total"
          layout="total, sizes, prev, pager, next, jumper"
          @current-change="handlePageChange"
          @size-change="handleSizeChange"
        />
      </div>
    </el-card>
  </div>
</template>

<style scoped lang="scss">
.outbound-view {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.filter-card {
  :deep(.el-card__body) {
    padding-bottom: 2px;
  }
}

.table-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.table-title {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

.pagination-wrapper {
  display: flex;
  justify-content: flex-end;
  margin-top: 16px;
}
</style>
