<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search, Refresh, Plus } from '@element-plus/icons-vue'
import { getBases, createBase, getBase, updateBase, deleteBase } from '@/api/warehouse'
import type { FormInstance, FormRules } from 'element-plus'

const router = useRouter()

// 筛选条件
const filterForm = reactive({
  name: '',
})

// 表格数据
const tableData = ref<any[]>([])
const total = ref(0)
const loading = ref(false)
const currentPage = ref(1)
const pageSize = ref(10)

// 新增/编辑弹窗
const dialogVisible = ref(false)
const dialogTitle = ref('新增基地')
const isEdit = ref(false)
const editId = ref<number | null>(null)
const formRef = ref<FormInstance>()
const submitLoading = ref(false)

const baseForm = reactive({
  name: '',
  address: '',
  remark: '',
})

const baseRules = reactive<FormRules>({
  name: [{ required: true, message: '请输入基地名称', trigger: 'blur' }],
})

// 详情抽屉
const detailVisible = ref(false)
const detailData = ref<any>(null)
const detailLoading = ref(false)

// 加载基地列表
const fetchBases = async () => {
  loading.value = true
  try {
    const params: any = {
      page: currentPage.value,
      page_size: pageSize.value,
    }
    if (filterForm.name) params.name = filterForm.name
    const res: any = await getBases(params)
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
  fetchBases()
}

// 重置
const handleReset = () => {
  filterForm.name = ''
  currentPage.value = 1
  fetchBases()
}

// 分页
const handlePageChange = (page: number) => {
  currentPage.value = page
  fetchBases()
}

const handleSizeChange = (size: number) => {
  pageSize.value = size
  currentPage.value = 1
  fetchBases()
}

// 新增基地
const handleAdd = () => {
  isEdit.value = false
  editId.value = null
  dialogTitle.value = '新增基地'
  Object.assign(baseForm, { name: '', address: '', remark: '' })
  dialogVisible.value = true
}

// 编辑基地
const handleEdit = (row: any) => {
  isEdit.value = true
  editId.value = row.id
  dialogTitle.value = '编辑基地'
  Object.assign(baseForm, {
    name: row.name,
    address: row.address || '',
    remark: row.remark || '',
  })
  dialogVisible.value = true
}

// 提交表单
const handleSubmit = async () => {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return

  submitLoading.value = true
  try {
    const data: any = {
      name: baseForm.name,
      address: baseForm.address || undefined,
      remark: baseForm.remark || undefined,
    }
    if (isEdit.value && editId.value) {
      await updateBase(editId.value, data)
      ElMessage.success('更新成功')
    } else {
      await createBase(data)
      ElMessage.success('创建成功')
    }
    dialogVisible.value = false
    fetchBases()
  } catch {
    // 错误已由拦截器处理
  } finally {
    submitLoading.value = false
  }
}

// 查看详情
const handleDetail = async (row: any) => {
  detailLoading.value = true
  detailVisible.value = true
  try {
    const res: any = await getBase(row.id)
    detailData.value = res
  } catch {
    // 错误已由拦截器处理
  } finally {
    detailLoading.value = false
  }
}

// 删除基地
const handleDelete = (row: any) => {
  ElMessageBox.confirm('确认删除该基地？删除后不可恢复', '提示', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning',
  }).then(async () => {
    try {
      await deleteBase(row.id)
      ElMessage.success('删除成功')
      fetchBases()
    } catch {
      // 错误已由拦截器处理
    }
  }).catch(() => {})
}

// 跳转温室管理
const goToGreenhouse = (baseId: number) => {
  router.push({ path: '/greenhouses', query: { base_id: String(baseId) } })
}

// 状态标签类型
const statusTagType = (status: string) => {
  return status === '启用' ? 'success' : 'danger'
}

onMounted(() => {
  fetchBases()
})
</script>

<template>
  <div class="base-view">
    <!-- 筛选区 -->
    <el-card class="filter-card" shadow="never">
      <el-form :model="filterForm" inline>
        <el-form-item label="名称">
          <el-input
            v-model="filterForm.name"
            placeholder="请输入基地名称"
            clearable
            :prefix-icon="Search"
            @keyup.enter="handleSearch"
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
          <span class="table-title">基地列表</span>
          <el-button type="primary" :icon="Plus" @click="handleAdd">新增基地</el-button>
        </div>
      </template>

      <el-table :data="tableData" v-loading="loading" stripe border>
        <el-table-column prop="name" label="名称" min-width="140" />
        <el-table-column prop="address" label="地址" min-width="180">
          <template #default="{ row }">
            {{ row.address || '-' }}
          </template>
        </el-table-column>
        <el-table-column label="温室数量" min-width="100" align="center">
          <template #default="{ row }">
            {{ row.greenhouse_count ?? 0 }}
          </template>
        </el-table-column>
        <el-table-column label="库存总量" min-width="100" align="center">
          <template #default="{ row }">
            {{ row.inventory_total ?? 0 }}
          </template>
        </el-table-column>
        <el-table-column label="状态" min-width="80" align="center">
          <template #default="{ row }">
            <el-tag :type="statusTagType(row.status)" size="small">
              {{ row.status || '启用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" min-width="200" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" size="small" @click="handleDetail(row)">详情</el-button>
            <el-button link type="primary" size="small" @click="handleEdit(row)">编辑</el-button>
            <el-button link type="danger" size="small" @click="handleDelete(row)">删除</el-button>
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

    <!-- 新增/编辑弹窗 -->
    <el-dialog v-model="dialogVisible" :title="dialogTitle" width="500px" destroy-on-close>
      <el-form ref="formRef" :model="baseForm" :rules="baseRules" label-width="80px">
        <el-form-item label="名称" prop="name">
          <el-input v-model="baseForm.name" placeholder="请输入基地名称" />
        </el-form-item>
        <el-form-item label="地址" prop="address">
          <el-input v-model="baseForm.address" placeholder="请输入地址" />
        </el-form-item>
        <el-form-item label="备注" prop="remark">
          <el-input v-model="baseForm.remark" type="textarea" :rows="3" placeholder="请输入备注" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitLoading" @click="handleSubmit">确定</el-button>
      </template>
    </el-dialog>

    <!-- 详情抽屉 -->
    <el-drawer v-model="detailVisible" title="基地详情" size="60%" destroy-on-close>
      <div v-loading="detailLoading" class="detail-content">
        <template v-if="detailData">
          <!-- 基本信息 -->
          <el-descriptions :column="2" border class="detail-section">
            <el-descriptions-item label="名称">{{ detailData.name }}</el-descriptions-item>
            <el-descriptions-item label="状态">
              <el-tag :type="statusTagType(detailData.status)" size="small">
                {{ detailData.status || '启用' }}
              </el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="地址">{{ detailData.address || '-' }}</el-descriptions-item>
            <el-descriptions-item label="温室数量">{{ detailData.greenhouse_count ?? 0 }}</el-descriptions-item>
            <el-descriptions-item label="备注" :span="2">{{ detailData.remark || '-' }}</el-descriptions-item>
          </el-descriptions>

          <!-- 温室列表 -->
          <div class="detail-section">
            <div class="section-header">
              <span class="section-title">温室列表</span>
            </div>
            <el-table :data="detailData.greenhouses || []" stripe border>
              <el-table-column prop="name" label="名称" min-width="140" />
              <el-table-column prop="address" label="地址" min-width="160">
                <template #default="{ row }">
                  {{ row.address || '-' }}
                </template>
              </el-table-column>
              <el-table-column label="状态" min-width="80" align="center">
                <template #default="{ row }">
                  <el-tag :type="statusTagType(row.status)" size="small">
                    {{ row.status || '启用' }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column label="操作" min-width="100" fixed="right">
                <template #default="{ row }">
                  <el-button link type="primary" size="small" @click="goToGreenhouse(row.base_id)">进入管理</el-button>
                </template>
              </el-table-column>
            </el-table>
          </div>
        </template>
      </div>
    </el-drawer>
  </div>
</template>

<style scoped lang="scss">
.base-view {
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

.detail-content {
  padding: 0 8px;
}

.detail-section {
  margin-bottom: 24px;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.section-title {
  font-size: 15px;
  font-weight: 600;
  color: #303133;
}
</style>
