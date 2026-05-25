<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search, Refresh, Plus } from '@element-plus/icons-vue'
import {
  getBases,
  getGreenhouses,
  createGreenhouse,
  getGreenhouse,
  updateGreenhouse,
  deleteGreenhouse,
  getZones,
  createZone,
  updateZone,
  deleteZone,
  getLocations,
  createLocation,
  updateLocation,
  deleteLocation,
} from '@/api/warehouse'
import type { FormInstance, FormRules } from 'element-plus'

const route = useRoute()

// ============ 温室列表 ============

// 筛选条件
const filterForm = reactive({
  base_id: undefined as number | undefined,
  name: '',
})

// 表格数据
const tableData = ref<any[]>([])
const total = ref(0)
const loading = ref(false)
const currentPage = ref(1)
const pageSize = ref(10)

// 基地下拉数据
const baseOptions = ref<any[]>([])

// 新增/编辑弹窗
const dialogVisible = ref(false)
const dialogTitle = ref('新增温室')
const isEdit = ref(false)
const editId = ref<number | null>(null)
const formRef = ref<FormInstance>()
const submitLoading = ref(false)

const greenhouseForm = reactive({
  name: '',
  base_id: undefined as number | undefined,
  address: '',
  remark: '',
})

const greenhouseRules = reactive<FormRules>({
  name: [{ required: true, message: '请输入温室名称', trigger: 'blur' }],
  base_id: [{ required: true, message: '请选择所属基地', trigger: 'change' }],
})

// 加载温室列表
const fetchGreenhouses = async () => {
  loading.value = true
  try {
    const params: any = {
      page: currentPage.value,
      page_size: pageSize.value,
    }
    if (filterForm.base_id) params.base_id = filterForm.base_id
    if (filterForm.name) params.name = filterForm.name
    const res: any = await getGreenhouses(params)
    tableData.value = res.items || []
    total.value = res.total || 0
  } catch {
    // 错误已由拦截器处理
  } finally {
    loading.value = false
  }
}

// 加载基地列表
const fetchBases = async () => {
  try {
    const res: any = await getBases({ page: 1, page_size: 100 })
    baseOptions.value = res.items || []
  } catch {
    // 错误已由拦截器处理
  }
}

// 查询
const handleSearch = () => {
  currentPage.value = 1
  fetchGreenhouses()
}

// 重置
const handleReset = () => {
  filterForm.base_id = undefined
  filterForm.name = ''
  currentPage.value = 1
  fetchGreenhouses()
}

// 分页
const handlePageChange = (page: number) => {
  currentPage.value = page
  fetchGreenhouses()
}

const handleSizeChange = (size: number) => {
  pageSize.value = size
  currentPage.value = 1
  fetchGreenhouses()
}

// 新增温室
const handleAdd = () => {
  isEdit.value = false
  editId.value = null
  dialogTitle.value = '新增温室'
  Object.assign(greenhouseForm, { name: '', base_id: undefined, address: '', remark: '' })
  dialogVisible.value = true
}

// 编辑温室
const handleEdit = (row: any) => {
  isEdit.value = true
  editId.value = row.id
  dialogTitle.value = '编辑温室'
  Object.assign(greenhouseForm, {
    name: row.name,
    base_id: row.base_id,
    address: row.address || '',
    remark: row.remark || '',
  })
  dialogVisible.value = true
}

// 提交温室表单
const handleSubmit = async () => {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return

  submitLoading.value = true
  try {
    const data: any = {
      name: greenhouseForm.name,
      base_id: greenhouseForm.base_id,
      address: greenhouseForm.address || undefined,
      remark: greenhouseForm.remark || undefined,
    }
    if (isEdit.value && editId.value) {
      await updateGreenhouse(editId.value, data)
      ElMessage.success('更新成功')
    } else {
      await createGreenhouse(data)
      ElMessage.success('创建成功')
    }
    dialogVisible.value = false
    fetchGreenhouses()
  } catch {
    // 错误已由拦截器处理
  } finally {
    submitLoading.value = false
  }
}

// 删除温室
const handleDelete = (row: any) => {
  ElMessageBox.confirm('确认删除该温室？删除后不可恢复', '提示', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning',
  }).then(async () => {
    try {
      await deleteGreenhouse(row.id)
      ElMessage.success('删除成功')
      fetchGreenhouses()
    } catch {
      // 错误已由拦截器处理
    }
  }).catch(() => {})
}

// ============ 温室详情 ============

const detailVisible = ref(false)
const detailData = ref<any>(null)
const detailLoading = ref(false)

// 区域列表
const zoneList = ref<any[]>([])
const zoneLoading = ref(false)

// 查看详情
const handleDetail = async (row: any) => {
  detailVisible.value = true
  detailLoading.value = true
  try {
    const res: any = await getGreenhouse(row.id)
    detailData.value = res
    // 加载区域列表
    await fetchZones(row.id)
  } catch {
    // 错误已由拦截器处理
  } finally {
    detailLoading.value = false
  }
}

// 加载区域列表
const fetchZones = async (greenhouseId: number) => {
  zoneLoading.value = true
  try {
    const res: any = await getZones(greenhouseId, { page: 1, page_size: 100 })
    zoneList.value = res.items || res || []
  } catch {
    // 错误已由拦截器处理
  } finally {
    zoneLoading.value = false
  }
}

// ============ 区域管理 ============

const zoneDialogVisible = ref(false)
const zoneDialogTitle = ref('新增区域')
const isZoneEdit = ref(false)
const editZoneId = ref<number | null>(null)
const zoneFormRef = ref<FormInstance>()
const zoneSubmitLoading = ref(false)

const zoneTypeOptions = [
  { label: '种植区', value: '种植区' },
  { label: '暂存区', value: '暂存区' },
  { label: '出货区', value: '出货区' },
  { label: '其他', value: '其他' },
]

const zoneForm = reactive({
  name: '',
  zone_type: '',
  area_size: undefined as number | undefined,
  location_count: undefined as number | undefined,
  remark: '',
})

const zoneRules = reactive<FormRules>({
  name: [{ required: true, message: '请输入区域名称', trigger: 'blur' }],
  zone_type: [{ required: true, message: '请选择区域类型', trigger: 'change' }],
})

// 新增区域
const handleAddZone = () => {
  isZoneEdit.value = false
  editZoneId.value = null
  zoneDialogTitle.value = '新增区域'
  Object.assign(zoneForm, { name: '', zone_type: '', area_size: undefined, location_count: undefined, remark: '' })
  zoneDialogVisible.value = true
}

// 编辑区域
const handleEditZone = (row: any) => {
  isZoneEdit.value = true
  editZoneId.value = row.id
  zoneDialogTitle.value = '编辑区域'
  Object.assign(zoneForm, {
    name: row.name,
    zone_type: row.zone_type,
    area_size: row.area_size,
    location_count: undefined,
    remark: row.remark || '',
  })
  zoneDialogVisible.value = true
}

// 提交区域表单
const handleZoneSubmit = async () => {
  const valid = await zoneFormRef.value?.validate().catch(() => false)
  if (!valid) return

  zoneSubmitLoading.value = true
  try {
    const data: any = {
      name: zoneForm.name,
      zone_type: zoneForm.zone_type,
      area_size: zoneForm.area_size || undefined,
      location_count: zoneForm.location_count || undefined,
      remark: zoneForm.remark || undefined,
    }
    if (isZoneEdit.value && editZoneId.value) {
      await updateZone(editZoneId.value, data)
      ElMessage.success('更新成功')
    } else {
      await createZone(detailData.value.id, data)
      ElMessage.success('创建成功')
    }
    zoneDialogVisible.value = false
    fetchZones(detailData.value.id)
  } catch {
    // 错误已由拦截器处理
  } finally {
    zoneSubmitLoading.value = false
  }
}

// 删除区域
const handleDeleteZone = (row: any) => {
  ElMessageBox.confirm('确认删除该区域？删除后不可恢复', '提示', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning',
  }).then(async () => {
    try {
      await deleteZone(row.id)
      ElMessage.success('删除成功')
      fetchZones(detailData.value.id)
    } catch {
      // 错误已由拦截器处理
    }
  }).catch(() => {})
}

// ============ 库位管理 ============

// 展开的区域行
const expandedZoneIds = ref<string[]>([])

// 库位数据缓存（按区域ID）
const locationMap = ref<Record<number, any[]>>({})
const locationLoadingMap = ref<Record<number, boolean>>({})

// 库位弹窗
const locationDialogVisible = ref(false)
const locationDialogTitle = ref('新增库位')
const isLocationEdit = ref(false)
const editLocationId = ref<number | null>(null)
const locationFormRef = ref<FormInstance>()
const locationSubmitLoading = ref(false)
const currentZoneId = ref<number | null>(null)

const locationForm = reactive({
  code: '',
  name: '',
  capacity: 0,
  remark: '',
})

const locationRules = reactive<FormRules>({
  code: [{ required: true, message: '请输入库位编码', trigger: 'blur' }],
  name: [{ required: true, message: '请输入库位名称', trigger: 'blur' }],
})

// 区域展开时加载库位
const handleZoneExpand = (row: any, expanded: boolean) => {
  if (expanded) {
    fetchLocations(row.id)
  }
}

// 加载库位列表
const fetchLocations = async (zoneId: number) => {
  locationLoadingMap.value[zoneId] = true
  try {
    const res: any = await getLocations(zoneId, { page: 1, page_size: 100 })
    locationMap.value[zoneId] = res.items || res || []
  } catch {
    // 错误已由拦截器处理
  } finally {
    locationLoadingMap.value[zoneId] = false
  }
}

// 新增库位
const handleAddLocation = (zoneId: number) => {
  currentZoneId.value = zoneId
  isLocationEdit.value = false
  editLocationId.value = null
  locationDialogTitle.value = '新增库位'
  Object.assign(locationForm, { code: '', name: '', capacity: 0, remark: '' })
  locationDialogVisible.value = true
}

// 编辑库位
const handleEditLocation = (row: any, zoneId: number) => {
  currentZoneId.value = zoneId
  isLocationEdit.value = true
  editLocationId.value = row.id
  locationDialogTitle.value = '编辑库位'
  Object.assign(locationForm, {
    code: row.code,
    name: row.name,
    capacity: row.capacity || 0,
    remark: row.remark || '',
  })
  locationDialogVisible.value = true
}

// 提交库位表单
const handleLocationSubmit = async () => {
  const valid = await locationFormRef.value?.validate().catch(() => false)
  if (!valid) return

  locationSubmitLoading.value = true
  try {
    const data: any = {
      code: locationForm.code,
      name: locationForm.name,
      capacity: locationForm.capacity || undefined,
      remark: locationForm.remark || undefined,
    }
    if (isLocationEdit.value && editLocationId.value) {
      await updateLocation(editLocationId.value, data)
      ElMessage.success('更新成功')
    } else {
      await createLocation(currentZoneId.value!, data)
      ElMessage.success('创建成功')
    }
    locationDialogVisible.value = false
    fetchLocations(currentZoneId.value!)
  } catch {
    // 错误已由拦截器处理
  } finally {
    locationSubmitLoading.value = false
  }
}

// 删除库位
const handleDeleteLocation = (row: any, zoneId: number) => {
  ElMessageBox.confirm('确认删除该库位？删除后不可恢复', '提示', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning',
  }).then(async () => {
    try {
      await deleteLocation(row.id)
      ElMessage.success('删除成功')
      fetchLocations(zoneId)
    } catch {
      // 错误已由拦截器处理
    }
  }).catch(() => {})
}

// 使用率进度条颜色
const usageColor = (rate: number) => {
  if (rate >= 90) return '#F56C6C'
  if (rate >= 70) return '#E6A23C'
  return '#67C23A'
}

// 获取基地名称
const getBaseName = (baseId: number) => {
  const base = baseOptions.value.find((b) => b.id === baseId)
  return base?.name || '-'
}

// 状态标签类型
const statusTagType = (status: string) => {
  return status === '启用' ? 'success' : 'danger'
}

onMounted(() => {
  fetchBases()
  fetchGreenhouses()
  // 从基地详情跳转过来时自动筛选
  if (route.query.base_id) {
    filterForm.base_id = Number(route.query.base_id)
    fetchGreenhouses()
  }
})
</script>

<template>
  <div class="greenhouse-view">
    <!-- 筛选区 -->
    <el-card class="filter-card" shadow="never">
      <el-form :model="filterForm" inline>
        <el-form-item label="所属基地">
          <el-select v-model="filterForm.base_id" placeholder="全部基地" clearable>
            <el-option
              v-for="base in baseOptions"
              :key="base.id"
              :label="base.name"
              :value="base.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="名称">
          <el-input
            v-model="filterForm.name"
            placeholder="请输入温室名称"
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
          <span class="table-title">温室列表</span>
          <el-button type="primary" :icon="Plus" @click="handleAdd">新增温室</el-button>
        </div>
      </template>

      <el-table :data="tableData" v-loading="loading" stripe border>
        <el-table-column prop="name" label="名称" min-width="140" />
        <el-table-column label="所属基地" min-width="120">
          <template #default="{ row }">
            {{ getBaseName(row.base_id) }}
          </template>
        </el-table-column>
        <el-table-column label="区域总面积" min-width="100" align="center">
          <template #default="{ row }">
            {{ row.total_area ? row.total_area + ' ㎡' : '-' }}
          </template>
        </el-table-column>
        <el-table-column label="库位数量" min-width="90" align="center">
          <template #default="{ row }">
            {{ row.total_capacity ?? 0 }}
          </template>
        </el-table-column>
        <el-table-column label="剩余库位" min-width="90" align="center">
          <template #default="{ row }">
            <span :class="(row.remaining_capacity ?? 0) <= 0 ? 'text-danger' : ''">
              {{ row.remaining_capacity ?? 0 }}
            </span>
          </template>
        </el-table-column>
        <el-table-column label="状态" min-width="80" align="center">
          <template #default="{ row }">
            <el-tag :type="statusTagType(row.status)" size="small">
              {{ row.status || '启用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" min-width="160" fixed="right">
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

    <!-- 新增/编辑温室弹窗 -->
    <el-dialog v-model="dialogVisible" :title="dialogTitle" width="500px" destroy-on-close>
      <el-form ref="formRef" :model="greenhouseForm" :rules="greenhouseRules" label-width="80px">
        <el-form-item label="名称" prop="name">
          <el-input v-model="greenhouseForm.name" placeholder="请输入温室名称" />
        </el-form-item>
        <el-form-item label="所属基地" prop="base_id">
          <el-select v-model="greenhouseForm.base_id" placeholder="请选择所属基地" style="width: 100%">
            <el-option
              v-for="base in baseOptions"
              :key="base.id"
              :label="base.name"
              :value="base.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="地址" prop="address">
          <el-input v-model="greenhouseForm.address" placeholder="请输入地址" />
        </el-form-item>
        <el-form-item label="备注" prop="remark">
          <el-input v-model="greenhouseForm.remark" type="textarea" :rows="3" placeholder="请输入备注" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitLoading" @click="handleSubmit">确定</el-button>
      </template>
    </el-dialog>

    <!-- 温室详情抽屉 -->
    <el-drawer v-model="detailVisible" title="温室详情" size="70%" destroy-on-close>
      <div v-loading="detailLoading" class="detail-content">
        <template v-if="detailData">
          <!-- 基本信息 -->
          <el-descriptions :column="2" border class="detail-section">
            <el-descriptions-item label="名称">{{ detailData.name }}</el-descriptions-item>
            <el-descriptions-item label="所属基地">{{ getBaseName(detailData.base_id) }}</el-descriptions-item>
            <el-descriptions-item label="地址">{{ detailData.address || '-' }}</el-descriptions-item>
            <el-descriptions-item label="状态">
              <el-tag :type="statusTagType(detailData.status)" size="small">
                {{ detailData.status || '启用' }}
              </el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="区域数量">{{ detailData.zone_count ?? 0 }}</el-descriptions-item>
            <el-descriptions-item label="备注">{{ detailData.remark || '-' }}</el-descriptions-item>
          </el-descriptions>

          <!-- 区域列表 -->
          <div class="detail-section">
            <div class="section-header">
              <span class="section-title">区域列表</span>
              <el-button type="primary" size="small" :icon="Plus" @click="handleAddZone">新增区域</el-button>
            </div>

            <el-table
              :data="zoneList"
              v-loading="zoneLoading"
              stripe
              border
              row-key="id"
              :expand-row-keys="expandedZoneIds"
              @expand-change="handleZoneExpand"
            >
              <el-table-column type="expand">
                <template #default="{ row }">
                  <div class="location-expand">
                    <div class="expand-header">
                      <span class="expand-title">库位列表</span>
                      <el-button type="primary" size="small" :icon="Plus" @click="handleAddLocation(row.id)">新增库位</el-button>
                    </div>
                    <el-table
                      :data="locationMap[row.id] || []"
                      v-loading="locationLoadingMap[row.id]"
                      stripe
                      border
                      size="small"
                    >
                      <el-table-column prop="code" label="编码" min-width="100" />
                      <el-table-column prop="name" label="名称" min-width="120" />
                      <el-table-column label="容量" min-width="80" align="center">
                        <template #default="{ row: loc }">
                          {{ loc.capacity || '不限' }}
                        </template>
                      </el-table-column>
                      <el-table-column label="当前数量" min-width="90" align="center">
                        <template #default="{ row: loc }">
                          {{ loc.current_count ?? 0 }}
                        </template>
                      </el-table-column>
                      <el-table-column label="使用率" min-width="150">
                        <template #default="{ row: loc }">
                          <div class="usage-bar">
                            <el-progress
                              :percentage="loc.capacity ? Math.min(Math.round(loc.usage_rate ?? 0), 100) : 0"
                              :color="usageColor(loc.usage_rate ?? 0)"
                              :stroke-width="14"
                              :text-inside="true"
                            />
                          </div>
                        </template>
                      </el-table-column>
                      <el-table-column label="操作" min-width="120" fixed="right">
                        <template #default="{ row: loc }">
                          <el-button link type="primary" size="small" @click="handleEditLocation(loc, row.id)">编辑</el-button>
                          <el-button link type="danger" size="small" @click="handleDeleteLocation(loc, row.id)">删除</el-button>
                        </template>
                      </el-table-column>
                    </el-table>
                  </div>
                </template>
              </el-table-column>
              <el-table-column prop="name" label="区域名称" min-width="140" />
              <el-table-column prop="zone_type" label="区域类型" min-width="100" align="center">
                <template #default="{ row }">
                  <el-tag size="small">{{ row.zone_type }}</el-tag>
                </template>
              </el-table-column>
              <el-table-column label="面积" min-width="80" align="center">
                <template #default="{ row }">
                  {{ row.area_size ? row.area_size + ' ㎡' : '-' }}
                </template>
              </el-table-column>
              <el-table-column label="操作" min-width="120" fixed="right">
                <template #default="{ row }">
                  <el-button link type="primary" size="small" @click="handleEditZone(row)">编辑</el-button>
                  <el-button link type="danger" size="small" @click="handleDeleteZone(row)">删除</el-button>
                </template>
              </el-table-column>
            </el-table>
          </div>
        </template>
      </div>
    </el-drawer>

    <!-- 新增/编辑区域弹窗 -->
    <el-dialog v-model="zoneDialogVisible" :title="zoneDialogTitle" width="500px" destroy-on-close>
      <el-form ref="zoneFormRef" :model="zoneForm" :rules="zoneRules" label-width="80px">
        <el-form-item label="名称" prop="name">
          <el-input v-model="zoneForm.name" placeholder="请输入区域名称" />
        </el-form-item>
        <el-form-item label="区域类型" prop="zone_type">
          <el-select v-model="zoneForm.zone_type" placeholder="请选择区域类型" style="width: 100%">
            <el-option
              v-for="opt in zoneTypeOptions"
              :key="opt.value"
              :label="opt.label"
              :value="opt.value"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="面积" prop="area_size">
          <el-input-number v-model="zoneForm.area_size" :min="0" :precision="2" placeholder="请输入面积" style="width: 100%" />
        </el-form-item>
        <el-form-item v-if="!isZoneEdit" label="库位数量" prop="location_count">
          <el-input-number v-model="zoneForm.location_count" :min="0" :precision="0" placeholder="0表示不自动创建" style="width: 100%" />
        </el-form-item>
        <el-form-item label="备注" prop="remark">
          <el-input v-model="zoneForm.remark" type="textarea" :rows="3" placeholder="请输入备注" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="zoneDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="zoneSubmitLoading" @click="handleZoneSubmit">确定</el-button>
      </template>
    </el-dialog>

    <!-- 新增/编辑库位弹窗 -->
    <el-dialog v-model="locationDialogVisible" :title="locationDialogTitle" width="500px" destroy-on-close>
      <el-form ref="locationFormRef" :model="locationForm" :rules="locationRules" label-width="80px">
        <el-form-item label="编码" prop="code">
          <el-input v-model="locationForm.code" placeholder="请输入库位编码" />
        </el-form-item>
        <el-form-item label="名称" prop="name">
          <el-input v-model="locationForm.name" placeholder="请输入库位名称" />
        </el-form-item>
        <el-form-item label="容量" prop="capacity">
          <el-input-number v-model="locationForm.capacity" :min="0" placeholder="0表示不限" style="width: 100%" />
        </el-form-item>
        <el-form-item label="备注" prop="remark">
          <el-input v-model="locationForm.remark" type="textarea" :rows="3" placeholder="请输入备注" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="locationDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="locationSubmitLoading" @click="handleLocationSubmit">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped lang="scss">
.greenhouse-view {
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

.text-danger {
  color: #f56c6c;
  font-weight: 600;
}

.section-title {
  font-size: 15px;
  font-weight: 600;
  color: #303133;
}

.location-expand {
  padding: 12px 20px;
}

.expand-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 10px;
}

.expand-title {
  font-size: 14px;
  font-weight: 600;
  color: #303133;
}

.usage-bar {
  width: 100%;
}
</style>
