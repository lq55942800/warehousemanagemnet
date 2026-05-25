<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { Search, Refresh } from '@element-plus/icons-vue'
import { getOperationLogs } from '@/api/log'

// 筛选条件
const filterForm = reactive({
  module: '',
  action: '',
  user_id: undefined as number | undefined,
  user_keyword: '',
  dateRange: null as [string, string] | null,
})

// 模块选项
const moduleOptions = [
  { label: '认证', value: 'auth' },
  { label: '仓库', value: 'warehouse' },
  { label: '花卉', value: 'flower' },
  { label: '入库', value: 'inbound' },
  { label: '出库', value: 'outbound' },
  { label: '系统', value: 'system' },
]

// 操作类型选项
const actionOptions = [
  { label: '登录', value: 'login' },
  { label: '创建', value: 'create' },
  { label: '更新', value: 'update' },
  { label: '删除', value: 'delete' },
  { label: '审核', value: 'approve' },
  { label: '作废', value: 'void' },
]

// 模块显示名称
const moduleLabel: Record<string, string> = {
  auth: '认证',
  warehouse: '仓库',
  flower: '花卉',
  inbound: '入库',
  outbound: '出库',
  system: '系统',
}

// 操作类型显示名称
const actionLabel: Record<string, string> = {
  login: '登录',
  create: '创建',
  update: '更新',
  delete: '删除',
  approve: '审核',
  void: '作废',
}

// 操作类型Tag颜色
const actionTagType: Record<string, 'primary' | 'success' | 'warning' | 'info' | 'danger'> = {
  login: 'primary',
  create: 'success',
  update: 'warning',
  delete: 'danger',
  approve: 'success',
  void: 'danger',
}

// 表格数据
const tableData = ref<any[]>([])
const total = ref(0)
const loading = ref(false)
const currentPage = ref(1)
const pageSize = ref(10)

// 加载列表
const fetchList = async () => {
  loading.value = true
  try {
    const params: any = {
      page: currentPage.value,
      page_size: pageSize.value,
    }
    if (filterForm.module) params.module = filterForm.module
    if (filterForm.action) params.action = filterForm.action
    if (filterForm.user_id) params.user_id = filterForm.user_id
    if (filterForm.dateRange && filterForm.dateRange.length === 2) {
      params.start_date = filterForm.dateRange[0]
      params.end_date = filterForm.dateRange[1]
    }
    const res: any = await getOperationLogs(params)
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
  filterForm.module = ''
  filterForm.action = ''
  filterForm.user_id = undefined
  filterForm.user_keyword = ''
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

onMounted(() => {
  fetchList()
})
</script>

<template>
  <div class="log-view">
    <!-- 筛选区 -->
    <el-card class="filter-card" shadow="never">
      <el-form :model="filterForm" inline>
        <el-form-item label="模块">
          <el-select v-model="filterForm.module" placeholder="全部模块" clearable>
            <el-option
              v-for="opt in moduleOptions"
              :key="opt.value"
              :label="opt.label"
              :value="opt.value"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="操作类型">
          <el-select v-model="filterForm.action" placeholder="全部类型" clearable>
            <el-option
              v-for="opt in actionOptions"
              :key="opt.value"
              :label="opt.label"
              :value="opt.value"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="操作人">
          <el-input
            v-model="filterForm.user_keyword"
            placeholder="请输入操作人"
            clearable
            @keyup.enter="handleSearch"
          />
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
    <el-card shadow="never">
      <el-table :data="tableData" v-loading="loading" stripe border>
        <el-table-column prop="created_at" label="时间" min-width="160" />
        <el-table-column prop="username" label="操作人" min-width="100" />
        <el-table-column prop="module" label="模块" min-width="80" align="center">
          <template #default="{ row }">
            <el-tag size="small">{{ moduleLabel[row.module] || row.module }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="action" label="操作类型" min-width="90" align="center">
          <template #default="{ row }">
            <el-tag :type="actionTagType[row.action] || 'info'" size="small">
              {{ actionLabel[row.action] || row.action }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="detail" label="详情" min-width="250" show-overflow-tooltip>
          <template #default="{ row }">
            {{ row.detail || '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="ip_address" label="IP 地址" min-width="130">
          <template #default="{ row }">
            {{ row.ip_address || '-' }}
          </template>
        </el-table-column>
      </el-table>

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
.log-view {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.filter-card {
  :deep(.el-card__body) {
    padding-bottom: 2px;
  }
}

.pagination-wrapper {
  display: flex;
  justify-content: flex-end;
  margin-top: 16px;
}
</style>
