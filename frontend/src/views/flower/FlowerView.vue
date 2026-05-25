<script setup lang="ts">
import { ref, reactive, onMounted, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search, Refresh, Plus, Delete } from '@element-plus/icons-vue'
import {
  getVarieties,
  createVariety,
  getVariety,
  updateVariety,
  deleteVariety,
  getBatches,
  createBatch,
  getBatch,
  updateBatch,
  deleteBatch,
  getSuppliers,
} from '@/api/flower'
import type { FormInstance, FormRules } from 'element-plus'

// ============ 品种列表 ============

// 筛选条件
const filterForm = reactive({
  category: '',
  name: '',
  color: '',
})

// 表格数据
const tableData = ref<any[]>([])
const total = ref(0)
const loading = ref(false)
const currentPage = ref(1)
const pageSize = ref(10)

// 分类选项
const categoryOptions = [
  { label: '鲜切花', value: '鲜切花' },
  { label: '盆花', value: '盆花' },
  { label: '绿植', value: '绿植' },
  { label: '种苗', value: '种苗' },
  { label: '其他', value: '其他' },
]

// 单位选项
const unitOptions = ['株', '盆', '扎', '箱', '其他']

// 规格参数模板
const specTemplates: Record<string, string[]> = {
  '鲜切花': ['枝长', '花苞直径', '枝数'],
  '盆花': ['花盆大小', '株高', '冠幅'],
  '绿植': ['盆径', '株高', '叶型'],
  '种苗': ['苗高', '根长', '苗龄'],
  '其他': [],
}

// 新增/编辑弹窗
const dialogVisible = ref(false)
const dialogTitle = ref('新增品种')
const isEdit = ref(false)
const editId = ref<number | null>(null)
const formRef = ref<FormInstance>()
const submitLoading = ref(false)

const varietyForm = reactive({
  name: '',
  category: '',
  color: '',
  unit: '',
  remark: '',
  specifications: [] as { key: string; value: string }[],
})

const varietyRules = reactive<FormRules>({
  name: [{ required: true, message: '请输入品种名称', trigger: 'blur' }],
  category: [{ required: true, message: '请选择分类', trigger: 'change' }],
  unit: [{ required: true, message: '请选择单位', trigger: 'change' }],
})

// 分类变化时自动填充规格参数模板
watch(() => varietyForm.category, (newCategory) => {
  if (!newCategory) return
  const template = specTemplates[newCategory]
  if (template && template.length > 0) {
    varietyForm.specifications = template.map((key) => ({ key, value: '' }))
  } else {
    varietyForm.specifications = []
  }
})

// 添加规格参数行
const addSpecRow = () => {
  varietyForm.specifications.push({ key: '', value: '' })
}

// 删除规格参数行
const removeSpecRow = (index: number) => {
  varietyForm.specifications.splice(index, 1)
}

// 加载品种列表
const fetchVarieties = async () => {
  loading.value = true
  try {
    const params: any = {
      page: currentPage.value,
      page_size: pageSize.value,
    }
    if (filterForm.category) params.category = filterForm.category
    if (filterForm.name) params.name = filterForm.name
    if (filterForm.color) params.color = filterForm.color
    const res: any = await getVarieties(params)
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
  fetchVarieties()
}

// 重置
const handleReset = () => {
  filterForm.category = ''
  filterForm.name = ''
  filterForm.color = ''
  currentPage.value = 1
  fetchVarieties()
}

// 分页
const handlePageChange = (page: number) => {
  currentPage.value = page
  fetchVarieties()
}

const handleSizeChange = (size: number) => {
  pageSize.value = size
  currentPage.value = 1
  fetchVarieties()
}

// 新增品种
const handleAdd = () => {
  isEdit.value = false
  editId.value = null
  dialogTitle.value = '新增品种'
  Object.assign(varietyForm, {
    name: '',
    category: '',
    color: '',
    unit: '',
    remark: '',
    specifications: [],
  })
  dialogVisible.value = true
}

// 编辑品种
const handleEdit = (row: any) => {
  isEdit.value = true
  editId.value = row.id
  dialogTitle.value = '编辑品种'
  // 解析规格参数
  let specs: { key: string; value: string }[] = []
  if (row.specifications) {
    if (typeof row.specifications === 'string') {
      try {
        const parsed = JSON.parse(row.specifications)
        specs = Object.entries(parsed).map(([key, value]) => ({ key, value: String(value) }))
      } catch {
        specs = []
      }
    } else if (typeof row.specifications === 'object') {
      specs = Object.entries(row.specifications).map(([key, value]) => ({ key, value: String(value) }))
    }
  }
  Object.assign(varietyForm, {
    name: row.name,
    category: row.category,
    color: row.color || '',
    unit: row.unit,
    remark: row.remark || '',
    specifications: specs,
  })
  dialogVisible.value = true
}

// 提交品种表单
const handleSubmit = async () => {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return

  submitLoading.value = true
  try {
    // 构建规格参数对象
    const specsObj: Record<string, string> = {}
    for (const spec of varietyForm.specifications) {
      if (spec.key.trim()) {
        specsObj[spec.key.trim()] = spec.value.trim()
      }
    }
    const data: any = {
      name: varietyForm.name,
      category: varietyForm.category,
      color: varietyForm.color || undefined,
      unit: varietyForm.unit,
      remark: varietyForm.remark || undefined,
      specifications: Object.keys(specsObj).length > 0 ? specsObj : undefined,
    }
    if (isEdit.value && editId.value) {
      await updateVariety(editId.value, data)
      ElMessage.success('更新成功')
    } else {
      await createVariety(data)
      ElMessage.success('创建成功')
    }
    dialogVisible.value = false
    fetchVarieties()
  } catch {
    // 错误已由拦截器处理
  } finally {
    submitLoading.value = false
  }
}

// 删除品种
const handleDelete = (row: any) => {
  ElMessageBox.confirm('确认删除该品种？删除后不可恢复', '提示', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning',
  }).then(async () => {
    try {
      await deleteVariety(row.id)
      ElMessage.success('删除成功')
      fetchVarieties()
    } catch {
      // 错误已由拦截器处理
    }
  }).catch(() => {})
}

// ============ 品种详情 ============

const detailVisible = ref(false)
const detailData = ref<any>(null)
const detailLoading = ref(false)

// 批次列表
const batchList = ref<any[]>([])
const batchTotal = ref(0)
const batchLoading = ref(false)
const batchCurrentPage = ref(1)
const batchPageSize = ref(10)

// 解析规格参数
const parseSpecs = (specs: any): Record<string, string> => {
  if (!specs) return {}
  if (typeof specs === 'string') {
    try {
      return JSON.parse(specs)
    } catch {
      return {}
    }
  }
  return specs
}

// 查看详情
const handleDetail = async (row: any) => {
  detailVisible.value = true
  detailLoading.value = true
  try {
    const res: any = await getVariety(row.id)
    detailData.value = res
    batchCurrentPage.value = 1
    await fetchBatches(row.id)
  } catch {
    // 错误已由拦截器处理
  } finally {
    detailLoading.value = false
  }
}

// 加载批次列表
const fetchBatches = async (varietyId: number) => {
  batchLoading.value = true
  try {
    const res: any = await getBatches({
      page: batchCurrentPage.value,
      page_size: batchPageSize.value,
      variety_id: varietyId,
    })
    batchList.value = res.items || []
    batchTotal.value = res.total || 0
  } catch {
    // 错误已由拦截器处理
  } finally {
    batchLoading.value = false
  }
}

// 批次分页
const handleBatchPageChange = (page: number) => {
  batchCurrentPage.value = page
  if (detailData.value) {
    fetchBatches(detailData.value.id)
  }
}

const handleBatchSizeChange = (size: number) => {
  batchPageSize.value = size
  batchCurrentPage.value = 1
  if (detailData.value) {
    fetchBatches(detailData.value.id)
  }
}

// ============ 批次管理 ============

const batchDialogVisible = ref(false)
const batchDialogTitle = ref('新增批次')
const isBatchEdit = ref(false)
const editBatchId = ref<number | null>(null)
const batchFormRef = ref<FormInstance>()
const batchSubmitLoading = ref(false)

// 品种下拉数据
const varietyOptions = ref<any[]>([])

// 供应商下拉数据
const supplierOptions = ref<string[]>([])

const batchForm = reactive({
  variety_id: undefined as number | undefined,
  batch_no: '',
  supplier: '' as string,
  production_date: '',
  unit_price: undefined as number | undefined,
  remark: '',
})

const batchRules = reactive<FormRules>({
  variety_id: [{ required: true, message: '请选择品种', trigger: 'change' }],
  batch_no: [{ required: true, message: '请输入批次号', trigger: 'blur' }],
})

// 加载品种下拉数据
const fetchVarietyOptions = async () => {
  try {
    const res: any = await getVarieties({ page: 1, page_size: 100 })
    varietyOptions.value = res.items || []
  } catch {
    // 错误已由拦截器处理
  }
}

// 加载供应商数据
const fetchSupplierOptions = async () => {
  try {
    const res: any = await getSuppliers()
    supplierOptions.value = res || []
  } catch {
    // 错误已由拦截器处理
  }
}

// 新增批次
const handleAddBatch = () => {
  isBatchEdit.value = false
  editBatchId.value = null
  batchDialogTitle.value = '新增批次'
  Object.assign(batchForm, {
    variety_id: detailData.value?.id,
    batch_no: '',
    supplier: '',
    production_date: '',
    unit_price: undefined,
    remark: '',
  })
  fetchSupplierOptions()
  batchDialogVisible.value = true
}

// 编辑批次
const handleEditBatch = (row: any) => {
  isBatchEdit.value = true
  editBatchId.value = row.id
  batchDialogTitle.value = '编辑批次'
  Object.assign(batchForm, {
    variety_id: row.variety_id,
    batch_no: row.batch_no,
    supplier: row.supplier || '',
    production_date: row.production_date || '',
    unit_price: row.unit_price,
    remark: row.remark || '',
  })
  fetchSupplierOptions()
  batchDialogVisible.value = true
}

// 提交批次表单
const handleBatchSubmit = async () => {
  const valid = await batchFormRef.value?.validate().catch(() => false)
  if (!valid) return

  batchSubmitLoading.value = true
  try {
    const data: any = {
      variety_id: batchForm.variety_id,
      batch_no: batchForm.batch_no,
      supplier: batchForm.supplier || undefined,
      production_date: batchForm.production_date || undefined,
      unit_price: batchForm.unit_price || undefined,
      remark: batchForm.remark || undefined,
    }
    if (isBatchEdit.value && editBatchId.value) {
      await updateBatch(editBatchId.value, data)
      ElMessage.success('更新成功')
    } else {
      await createBatch(data)
      ElMessage.success('创建成功')
    }
    batchDialogVisible.value = false
    if (detailData.value) {
      fetchBatches(detailData.value.id)
    }
  } catch {
    // 错误已由拦截器处理
  } finally {
    batchSubmitLoading.value = false
  }
}

// 删除批次
const handleDeleteBatch = (row: any) => {
  ElMessageBox.confirm('确认删除该批次？删除后不可恢复', '提示', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning',
  }).then(async () => {
    try {
      await deleteBatch(row.id)
      ElMessage.success('删除成功')
      if (detailData.value) {
        fetchBatches(detailData.value.id)
      }
    } catch {
      // 错误已由拦截器处理
    }
  }).catch(() => {})
}

// ============ 批次详情 ============

const batchDetailVisible = ref(false)
const batchDetailData = ref<any>(null)
const batchDetailLoading = ref(false)

// 查看批次详情
const handleBatchDetail = async (row: any) => {
  batchDetailVisible.value = true
  batchDetailLoading.value = true
  try {
    const res: any = await getBatch(row.id)
    batchDetailData.value = res
  } catch {
    // 错误已由拦截器处理
  } finally {
    batchDetailLoading.value = false
  }
}

// 获取品种名称
const getVarietyName = (varietyId: number) => {
  const variety = varietyOptions.value.find((v) => v.id === varietyId)
  return variety?.name || '-'
}

onMounted(() => {
  fetchVarieties()
  fetchVarietyOptions()
})
</script>

<template>
  <div class="flower-view">
    <!-- 筛选区 -->
    <el-card class="filter-card" shadow="never">
      <el-form :model="filterForm" inline>
        <el-form-item label="分类">
          <el-select v-model="filterForm.category" placeholder="全部分类" clearable>
            <el-option
              v-for="opt in categoryOptions"
              :key="opt.value"
              :label="opt.label"
              :value="opt.value"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="名称">
          <el-input
            v-model="filterForm.name"
            placeholder="请输入品种名称"
            clearable
            :prefix-icon="Search"
            @keyup.enter="handleSearch"
          />
        </el-form-item>
        <el-form-item label="颜色">
          <el-input
            v-model="filterForm.color"
            placeholder="请输入颜色"
            clearable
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
          <span class="table-title">品种列表</span>
          <el-button type="primary" :icon="Plus" @click="handleAdd">新增品种</el-button>
        </div>
      </template>

      <el-table :data="tableData" v-loading="loading" stripe border>
        <el-table-column prop="id" label="编号" width="70" align="center" />
        <el-table-column prop="name" label="品种名称" min-width="140" />
        <el-table-column prop="category" label="分类" min-width="90" align="center">
          <template #default="{ row }">
            <el-tag size="small">{{ row.category }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="color" label="颜色" min-width="80">
          <template #default="{ row }">
            {{ row.color || '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="unit" label="单位" min-width="70" align="center" />
        <el-table-column label="批次数" min-width="80" align="center">
          <template #default="{ row }">
            {{ row.batch_count ?? 0 }}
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

    <!-- 新增/编辑品种弹窗 -->
    <el-dialog v-model="dialogVisible" :title="dialogTitle" width="600px" destroy-on-close>
      <el-form ref="formRef" :model="varietyForm" :rules="varietyRules" label-width="90px">
        <el-form-item label="品种名称" prop="name">
          <el-input v-model="varietyForm.name" placeholder="请输入品种名称" />
        </el-form-item>
        <el-form-item label="分类" prop="category">
          <el-select v-model="varietyForm.category" placeholder="请选择分类" style="width: 100%">
            <el-option
              v-for="opt in categoryOptions"
              :key="opt.value"
              :label="opt.label"
              :value="opt.value"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="颜色" prop="color">
          <el-input v-model="varietyForm.color" placeholder="请输入颜色" />
        </el-form-item>
        <el-form-item label="单位" prop="unit">
          <el-select v-model="varietyForm.unit" placeholder="请选择单位" style="width: 100%">
            <el-option
              v-for="u in unitOptions"
              :key="u"
              :label="u"
              :value="u"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="规格参数">
          <div class="spec-list">
            <div v-for="(spec, index) in varietyForm.specifications" :key="index" class="spec-row">
              <el-input v-model="spec.key" placeholder="参数名" class="spec-input" />
              <el-input v-model="spec.value" placeholder="参数值" class="spec-input" />
              <el-button :icon="Delete" type="danger" link @click="removeSpecRow(index)" />
            </div>
            <el-button type="primary" link :icon="Plus" @click="addSpecRow">添加参数</el-button>
          </div>
        </el-form-item>
        <el-form-item label="备注" prop="remark">
          <el-input v-model="varietyForm.remark" type="textarea" :rows="3" placeholder="请输入备注" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitLoading" @click="handleSubmit">确定</el-button>
      </template>
    </el-dialog>

    <!-- 品种详情抽屉 -->
    <el-drawer v-model="detailVisible" title="品种详情" size="65%" destroy-on-close>
      <div v-loading="detailLoading" class="detail-content">
        <template v-if="detailData">
          <!-- 基本信息 -->
          <el-descriptions :column="2" border class="detail-section">
            <el-descriptions-item label="品种名称">{{ detailData.name }}</el-descriptions-item>
            <el-descriptions-item label="分类">
              <el-tag size="small">{{ detailData.category }}</el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="颜色">{{ detailData.color || '-' }}</el-descriptions-item>
            <el-descriptions-item label="单位">{{ detailData.unit }}</el-descriptions-item>
            <el-descriptions-item label="备注" :span="2">{{ detailData.remark || '-' }}</el-descriptions-item>
          </el-descriptions>

          <!-- 规格参数 -->
          <div class="detail-section" v-if="Object.keys(parseSpecs(detailData.specifications)).length > 0">
            <div class="section-header">
              <span class="section-title">规格参数</span>
            </div>
            <el-descriptions :column="2" border>
              <el-descriptions-item
                v-for="(value, key) in parseSpecs(detailData.specifications)"
                :key="key"
                :label="String(key)"
              >
                {{ value || '-' }}
              </el-descriptions-item>
            </el-descriptions>
          </div>

          <!-- 批次列表 -->
          <div class="detail-section">
            <div class="section-header">
              <span class="section-title">批次列表</span>
              <el-button type="primary" size="small" :icon="Plus" @click="handleAddBatch">新增批次</el-button>
            </div>
            <el-table :data="batchList" v-loading="batchLoading" stripe border>
              <el-table-column prop="batch_no" label="批次号" min-width="120" />
              <el-table-column prop="supplier" label="供应商" min-width="120">
                <template #default="{ row }">
                  {{ row.supplier || '-' }}
                </template>
              </el-table-column>
              <el-table-column prop="production_date" label="生产日期" min-width="110">
                <template #default="{ row }">
                  {{ row.production_date || '-' }}
                </template>
              </el-table-column>
              <el-table-column label="单价" min-width="80" align="right">
                <template #default="{ row }">
                  {{ row.unit_price != null ? '¥' + row.unit_price : '-' }}
                </template>
              </el-table-column>
              <el-table-column prop="status" label="状态" min-width="80" align="center">
                <template #default="{ row }">
                  <el-tag :type="row.status === '活跃' ? 'success' : 'info'" size="small">
                    {{ row.status || '活跃' }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column label="操作" min-width="160" fixed="right">
                <template #default="{ row }">
                  <el-button link type="primary" size="small" @click="handleBatchDetail(row)">详情</el-button>
                  <el-button link type="primary" size="small" @click="handleEditBatch(row)">编辑</el-button>
                  <el-button link type="danger" size="small" @click="handleDeleteBatch(row)">删除</el-button>
                </template>
              </el-table-column>
            </el-table>
            <div class="pagination-wrapper">
              <el-pagination
                v-model:current-page="batchCurrentPage"
                v-model:page-size="batchPageSize"
                :page-sizes="[10, 20, 50]"
                :total="batchTotal"
                layout="total, sizes, prev, pager, next, jumper"
                @current-change="handleBatchPageChange"
                @size-change="handleBatchSizeChange"
              />
            </div>
          </div>

          <!-- 库存分布 -->
          <div class="detail-section" v-if="detailData.inventory_distribution && detailData.inventory_distribution.length > 0">
            <div class="section-header">
              <span class="section-title">库存分布</span>
            </div>
            <el-table :data="detailData.inventory_distribution" stripe border>
              <el-table-column prop="location_name" label="库位" min-width="140" />
              <el-table-column prop="zone_name" label="区域" min-width="120" />
              <el-table-column prop="greenhouse_name" label="温室" min-width="120" />
              <el-table-column prop="base_name" label="基地" min-width="120" />
              <el-table-column prop="quantity" label="数量" min-width="80" align="center" />
            </el-table>
          </div>
        </template>
      </div>
    </el-drawer>

    <!-- 新增/编辑批次弹窗 -->
    <el-dialog v-model="batchDialogVisible" :title="batchDialogTitle" width="550px" destroy-on-close>
      <el-form ref="batchFormRef" :model="batchForm" :rules="batchRules" label-width="90px">
        <el-form-item label="品种" prop="variety_id">
          <el-select
            v-model="batchForm.variety_id"
            placeholder="请选择品种"
            filterable
            style="width: 100%"
          >
            <el-option
              v-for="v in varietyOptions"
              :key="v.id"
              :label="v.name"
              :value="v.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="批次号" prop="batch_no">
          <el-input v-model="batchForm.batch_no" placeholder="请输入批次号" />
        </el-form-item>
        <el-form-item label="供应商" prop="supplier">
          <el-select
            v-model="batchForm.supplier"
            placeholder="请选择或输入供应商"
            filterable
            allow-create
            clearable
            style="width: 100%"
          >
            <el-option
              v-for="s in supplierOptions"
              :key="s"
              :label="s"
              :value="s"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="生产日期" prop="production_date">
          <el-date-picker
            v-model="batchForm.production_date"
            type="date"
            placeholder="请选择生产日期"
            value-format="YYYY-MM-DD"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="单价" prop="unit_price">
          <el-input-number v-model="batchForm.unit_price" :min="0" :precision="2" placeholder="请输入单价" style="width: 100%" />
        </el-form-item>
        <el-form-item label="备注" prop="remark">
          <el-input v-model="batchForm.remark" type="textarea" :rows="3" placeholder="请输入备注" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="batchDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="batchSubmitLoading" @click="handleBatchSubmit">确定</el-button>
      </template>
    </el-dialog>

    <!-- 批次详情抽屉 -->
    <el-drawer v-model="batchDetailVisible" title="批次详情" size="50%" destroy-on-close>
      <div v-loading="batchDetailLoading" class="detail-content">
        <template v-if="batchDetailData">
          <el-descriptions :column="2" border class="detail-section">
            <el-descriptions-item label="批次号">{{ batchDetailData.batch_no }}</el-descriptions-item>
            <el-descriptions-item label="品种">{{ getVarietyName(batchDetailData.variety_id) }}</el-descriptions-item>
            <el-descriptions-item label="供应商">{{ batchDetailData.supplier || '-' }}</el-descriptions-item>
            <el-descriptions-item label="生产日期">{{ batchDetailData.production_date || '-' }}</el-descriptions-item>
            <el-descriptions-item label="单价">{{ batchDetailData.unit_price != null ? '¥' + batchDetailData.unit_price : '-' }}</el-descriptions-item>
            <el-descriptions-item label="状态">
              <el-tag :type="batchDetailData.status === '活跃' ? 'success' : 'info'" size="small">
                {{ batchDetailData.status || '活跃' }}
              </el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="备注" :span="2">{{ batchDetailData.remark || '-' }}</el-descriptions-item>
          </el-descriptions>

          <!-- 库存分布 -->
          <div class="detail-section" v-if="batchDetailData.inventory_distribution && batchDetailData.inventory_distribution.length > 0">
            <div class="section-header">
              <span class="section-title">库存分布</span>
            </div>
            <el-table :data="batchDetailData.inventory_distribution" stripe border>
              <el-table-column prop="location_name" label="库位" min-width="140" />
              <el-table-column prop="zone_name" label="区域" min-width="120" />
              <el-table-column prop="greenhouse_name" label="温室" min-width="120" />
              <el-table-column prop="base_name" label="基地" min-width="120" />
              <el-table-column prop="quantity" label="数量" min-width="80" align="center" />
            </el-table>
          </div>
        </template>
      </div>
    </el-drawer>
  </div>
</template>

<style scoped lang="scss">
.flower-view {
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

.spec-list {
  width: 100%;
}

.spec-row {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
}

.spec-input {
  flex: 1;
}
</style>
