<script setup lang="ts">
import { ref, reactive, onMounted, watch } from 'vue'
import { Search, Refresh, Box, Cherry, Tickets, OfficeBuilding } from '@element-plus/icons-vue'
import { getInventory, getInventorySummary, getStockMovements } from '@/api/inventory'
import { getBases, getGreenhouses, getZones, getLocations } from '@/api/warehouse'
import { getVarieties, getBatches } from '@/api/flower'

// ============ 统计卡片 ============
const summary = reactive({
  total_quantity: 0,
  variety_count: 0,
  batch_count: 0,
  base_count: 0,
})
const summaryLoading = ref(false)

const fetchSummary = async () => {
  summaryLoading.value = true
  try {
    const res: any = await getInventorySummary()
    summary.total_quantity = res.total_quantity ?? 0
    summary.variety_count = res.variety_count ?? 0
    summary.batch_count = res.batch_count ?? 0
    summary.base_count = res.base_count ?? 0
  } catch {
    // 错误已由拦截器处理
  } finally {
    summaryLoading.value = false
  }
}

// ============ 筛选条件 ============
const filterForm = reactive({
  base_id: undefined as number | undefined,
  greenhouse_id: undefined as number | undefined,
  zone_id: undefined as number | undefined,
  location_id: undefined as number | undefined,
  variety_id: undefined as number | undefined,
  batch_id: undefined as number | undefined,
})

// 级联下拉数据
const baseOptions = ref<any[]>([])
const greenhouseOptions = ref<any[]>([])
const zoneOptions = ref<any[]>([])
const locationOptions = ref<any[]>([])
const varietyOptions = ref<any[]>([])
const batchOptions = ref<any[]>([])

// 加载基地列表
const fetchBases = async () => {
  try {
    const res: any = await getBases({ page: 1, page_size: 100 })
    baseOptions.value = res.items || []
  } catch {
    // 错误已由拦截器处理
  }
}

// 基地变更时加载温室
const handleBaseChange = async (baseId: number | undefined) => {
  filterForm.greenhouse_id = undefined
  filterForm.zone_id = undefined
  filterForm.location_id = undefined
  greenhouseOptions.value = []
  zoneOptions.value = []
  locationOptions.value = []
  if (!baseId) return
  try {
    const res: any = await getGreenhouses({ page: 1, page_size: 100, base_id: baseId })
    greenhouseOptions.value = res.items || []
  } catch {
    // 错误已由拦截器处理
  }
}

// 温室变更时加载区域
const handleGreenhouseChange = async (greenhouseId: number | undefined) => {
  filterForm.zone_id = undefined
  filterForm.location_id = undefined
  zoneOptions.value = []
  locationOptions.value = []
  if (!greenhouseId) return
  try {
    const res: any = await getZones(greenhouseId, { page: 1, page_size: 100 })
    zoneOptions.value = res.items || []
  } catch {
    // 错误已由拦截器处理
  }
}

// 区域变更时加载库位
const handleZoneChange = async (zoneId: number | undefined) => {
  filterForm.location_id = undefined
  locationOptions.value = []
  if (!zoneId) return
  try {
    const res: any = await getLocations(zoneId, { page: 1, page_size: 100 })
    locationOptions.value = res.items || []
  } catch {
    // 错误已由拦截器处理
  }
}

// 加载品种列表
const fetchVarieties = async () => {
  try {
    const res: any = await getVarieties({ page: 1, page_size: 100 })
    varietyOptions.value = res.items || []
  } catch {
    // 错误已由拦截器处理
  }
}

// 加载批次列表
const fetchBatches = async () => {
  try {
    const res: any = await getBatches({ page: 1, page_size: 100 })
    batchOptions.value = res.items || []
  } catch {
    // 错误已由拦截器处理
  }
}

// ============ Tab 切换 ============
const activeTab = ref('inventory')

// ============ 库存列表 ============
const inventoryData = ref<any[]>([])
const inventoryTotal = ref(0)
const inventoryLoading = ref(false)
const inventoryPage = ref(1)
const inventoryPageSize = ref(10)

const fetchInventory = async () => {
  inventoryLoading.value = true
  try {
    const params: any = {
      page: inventoryPage.value,
      page_size: inventoryPageSize.value,
    }
    if (filterForm.base_id) params.base_id = filterForm.base_id
    if (filterForm.greenhouse_id) params.greenhouse_id = filterForm.greenhouse_id
    if (filterForm.zone_id) params.zone_id = filterForm.zone_id
    if (filterForm.location_id) params.location_id = filterForm.location_id
    if (filterForm.variety_id) params.variety_id = filterForm.variety_id
    if (filterForm.batch_id) params.batch_id = filterForm.batch_id
    const res: any = await getInventory(params)
    inventoryData.value = res.items || []
    inventoryTotal.value = res.total || 0
  } catch {
    // 错误已由拦截器处理
  } finally {
    inventoryLoading.value = false
  }
}

// ============ 库存流水 ============
const movementData = ref<any[]>([])
const movementTotal = ref(0)
const movementLoading = ref(false)
const movementPage = ref(1)
const movementPageSize = ref(10)

const movementFilter = reactive({
  movement_type: '',
  dateRange: null as [string, string] | null,
  order_no: '',
  variety_id: undefined as number | undefined,
})

// 流水类型选项
const movementTypeOptions = [
  { label: '入库', value: 'inbound' },
  { label: '出库', value: 'outbound' },
  { label: '作废回退', value: 'void_rollback' },
]

const movementTypeLabel: Record<string, string> = {
  inbound: '入库',
  outbound: '出库',
  void_rollback: '作废回退',
}

const fetchMovements = async () => {
  movementLoading.value = true
  try {
    const params: any = {
      page: movementPage.value,
      page_size: movementPageSize.value,
    }
    if (movementFilter.movement_type) params.movement_type = movementFilter.movement_type
    if (movementFilter.dateRange && movementFilter.dateRange.length === 2) {
      params.start_date = movementFilter.dateRange[0]
      params.end_date = movementFilter.dateRange[1]
    }
    if (movementFilter.order_no) params.order_no = movementFilter.order_no
    if (movementFilter.variety_id) params.variety_id = movementFilter.variety_id
    const res: any = await getStockMovements(params)
    movementData.value = res.items || []
    movementTotal.value = res.total || 0
  } catch {
    // 错误已由拦截器处理
  } finally {
    movementLoading.value = false
  }
}

// ============ 查询/重置 ============
const handleSearch = () => {
  if (activeTab.value === 'inventory') {
    inventoryPage.value = 1
    fetchInventory()
  } else {
    movementPage.value = 1
    fetchMovements()
  }
}

const handleReset = () => {
  filterForm.base_id = undefined
  filterForm.greenhouse_id = undefined
  filterForm.zone_id = undefined
  filterForm.location_id = undefined
  filterForm.variety_id = undefined
  filterForm.batch_id = undefined
  greenhouseOptions.value = []
  zoneOptions.value = []
  locationOptions.value = []
  movementFilter.movement_type = ''
  movementFilter.dateRange = null
  movementFilter.order_no = ''
  movementFilter.variety_id = undefined
  inventoryPage.value = 1
  movementPage.value = 1
  fetchInventory()
  fetchMovements()
}

// 流水单独查询
const handleMovementSearch = () => {
  movementPage.value = 1
  fetchMovements()
}

const handleMovementReset = () => {
  movementFilter.movement_type = ''
  movementFilter.dateRange = null
  movementFilter.order_no = ''
  movementFilter.variety_id = undefined
  movementPage.value = 1
  fetchMovements()
}

// ============ 分页 ============
const handleInventoryPageChange = (page: number) => {
  inventoryPage.value = page
  fetchInventory()
}

const handleInventorySizeChange = (size: number) => {
  inventoryPageSize.value = size
  inventoryPage.value = 1
  fetchInventory()
}

const handleMovementPageChange = (page: number) => {
  movementPage.value = page
  fetchMovements()
}

const handleMovementSizeChange = (size: number) => {
  movementPageSize.value = size
  movementPage.value = 1
  fetchMovements()
}

// Tab 切换时加载数据
watch(activeTab, (val) => {
  if (val === 'inventory' && inventoryData.value.length === 0) {
    fetchInventory()
  } else if (val === 'movement' && movementData.value.length === 0) {
    fetchMovements()
  }
})

onMounted(() => {
  fetchSummary()
  fetchBases()
  fetchVarieties()
  fetchBatches()
  fetchInventory()
})
</script>

<template>
  <div class="inventory-view">
    <!-- 统计卡片区 -->
    <div class="stat-cards" v-loading="summaryLoading">
      <el-card shadow="never" class="stat-card">
        <div class="stat-content">
          <div class="stat-info">
            <div class="stat-label">总库存数量</div>
            <div class="stat-value">{{ summary.total_quantity }}</div>
          </div>
          <el-icon class="stat-icon" :size="40" color="#409EFF"><Box /></el-icon>
        </div>
      </el-card>
      <el-card shadow="never" class="stat-card">
        <div class="stat-content">
          <div class="stat-info">
            <div class="stat-label">品种数</div>
            <div class="stat-value">{{ summary.variety_count }}</div>
          </div>
          <el-icon class="stat-icon" :size="40" color="#67C23A"><Cherry /></el-icon>
        </div>
      </el-card>
      <el-card shadow="never" class="stat-card">
        <div class="stat-content">
          <div class="stat-info">
            <div class="stat-label">批次数</div>
            <div class="stat-value">{{ summary.batch_count }}</div>
          </div>
          <el-icon class="stat-icon" :size="40" color="#E6A23C"><Tickets /></el-icon>
        </div>
      </el-card>
      <el-card shadow="never" class="stat-card">
        <div class="stat-content">
          <div class="stat-info">
            <div class="stat-label">基地数</div>
            <div class="stat-value">{{ summary.base_count }}</div>
          </div>
          <el-icon class="stat-icon" :size="40" color="#909399"><OfficeBuilding /></el-icon>
        </div>
      </el-card>
    </div>

    <!-- 筛选区 -->
    <el-card class="filter-card" shadow="never">
      <el-form :model="filterForm" inline>
        <el-form-item label="基地">
          <el-select
            v-model="filterForm.base_id"
            placeholder="全部基地"
            clearable
            @change="handleBaseChange"
          >
            <el-option
              v-for="item in baseOptions"
              :key="item.id"
              :label="item.name"
              :value="item.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="温室">
          <el-select
            v-model="filterForm.greenhouse_id"
            placeholder="全部温室"
            clearable
            :disabled="!filterForm.base_id"
            @change="handleGreenhouseChange"
          >
            <el-option
              v-for="item in greenhouseOptions"
              :key="item.id"
              :label="item.name"
              :value="item.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="区域">
          <el-select
            v-model="filterForm.zone_id"
            placeholder="全部区域"
            clearable
            :disabled="!filterForm.greenhouse_id"
            @change="handleZoneChange"
          >
            <el-option
              v-for="item in zoneOptions"
              :key="item.id"
              :label="item.name"
              :value="item.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="库位">
          <el-select
            v-model="filterForm.location_id"
            placeholder="全部库位"
            clearable
            :disabled="!filterForm.zone_id"
          >
            <el-option
              v-for="item in locationOptions"
              :key="item.id"
              :label="item.name"
              :value="item.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="品种">
          <el-select
            v-model="filterForm.variety_id"
            placeholder="全部品种"
            clearable
            filterable
          >
            <el-option
              v-for="item in varietyOptions"
              :key="item.id"
              :label="item.name"
              :value="item.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="批次">
          <el-select
            v-model="filterForm.batch_id"
            placeholder="全部批次"
            clearable
            filterable
          >
            <el-option
              v-for="item in batchOptions"
              :key="item.id"
              :label="item.batch_no"
              :value="item.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :icon="Search" @click="handleSearch">查询</el-button>
          <el-button :icon="Refresh" @click="handleReset">重置</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- Tab 切换区 -->
    <el-card shadow="never">
      <el-tabs v-model="activeTab">
        <!-- Tab 1：库存列表 -->
        <el-tab-pane label="库存列表" name="inventory">
          <el-table :data="inventoryData" v-loading="inventoryLoading" stripe border>
            <el-table-column prop="variety_name" label="品种名称" min-width="120" />
            <el-table-column prop="category" label="分类" min-width="80" align="center">
              <template #default="{ row }">
                {{ row.category || '-' }}
              </template>
            </el-table-column>
            <el-table-column prop="color" label="颜色" min-width="80" align="center">
              <template #default="{ row }">
                {{ row.color || '-' }}
              </template>
            </el-table-column>
            <el-table-column prop="unit" label="单位" min-width="60" align="center" />
            <el-table-column prop="batch_no" label="批次号" min-width="130" />
            <el-table-column prop="supplier" label="供应商" min-width="100">
              <template #default="{ row }">
                {{ row.supplier || '-' }}
              </template>
            </el-table-column>
            <el-table-column prop="base_name" label="基地" min-width="100" />
            <el-table-column prop="greenhouse_name" label="温室" min-width="100" />
            <el-table-column prop="zone_name" label="区域" min-width="80" />
            <el-table-column prop="location_name" label="库位" min-width="80" />
            <el-table-column prop="quantity" label="库存数量" min-width="90" align="center" />
            <el-table-column prop="unit_price" label="单价" min-width="90" align="right">
              <template #default="{ row }">
                {{ row.unit_price != null ? '¥' + Number(row.unit_price).toFixed(2) : '-' }}
              </template>
            </el-table-column>
            <el-table-column prop="amount" label="金额" min-width="100" align="right">
              <template #default="{ row }">
                {{ row.amount != null ? '¥' + Number(row.amount).toFixed(2) : '-' }}
              </template>
            </el-table-column>
          </el-table>

          <div class="pagination-wrapper">
            <el-pagination
              v-model:current-page="inventoryPage"
              v-model:page-size="inventoryPageSize"
              :page-sizes="[10, 20, 50]"
              :total="inventoryTotal"
              layout="total, sizes, prev, pager, next, jumper"
              @current-change="handleInventoryPageChange"
              @size-change="handleInventorySizeChange"
            />
          </div>
        </el-tab-pane>

        <!-- Tab 2：库存流水 -->
        <el-tab-pane label="库存流水" name="movement">
          <!-- 流水筛选 -->
          <el-form :model="movementFilter" inline class="movement-filter">
            <el-form-item label="类型">
              <el-select v-model="movementFilter.movement_type" placeholder="全部类型" clearable>
                <el-option
                  v-for="opt in movementTypeOptions"
                  :key="opt.value"
                  :label="opt.label"
                  :value="opt.value"
                />
              </el-select>
            </el-form-item>
            <el-form-item label="日期范围">
              <el-date-picker
                v-model="movementFilter.dateRange"
                type="daterange"
                range-separator="至"
                start-placeholder="开始日期"
                end-placeholder="结束日期"
                value-format="YYYY-MM-DD"
              />
            </el-form-item>
            <el-form-item label="单据号">
              <el-input
                v-model="movementFilter.order_no"
                placeholder="请输入单据编号"
                clearable
                @keyup.enter="handleMovementSearch"
              />
            </el-form-item>
            <el-form-item label="品种">
              <el-select
                v-model="movementFilter.variety_id"
                placeholder="全部品种"
                clearable
                filterable
              >
                <el-option
                  v-for="v in varietyOptions"
                  :key="v.id"
                  :label="v.name"
                  :value="v.id"
                />
              </el-select>
            </el-form-item>
            <el-form-item>
              <el-button type="primary" :icon="Search" @click="handleMovementSearch">查询</el-button>
              <el-button :icon="Refresh" @click="handleMovementReset">重置</el-button>
            </el-form-item>
          </el-form>

          <el-table :data="movementData" v-loading="movementLoading" stripe border>
            <el-table-column prop="created_at" label="时间" min-width="160" />
            <el-table-column prop="order_no" label="单据编号" min-width="150" />
            <el-table-column prop="movement_type" label="类型" min-width="100" align="center">
              <template #default="{ row }">
                <el-tag
                  :type="row.movement_type === 'inbound' ? 'success' : row.movement_type === 'outbound' ? 'warning' : 'info'"
                  size="small"
                >
                  {{ movementTypeLabel[row.movement_type] || row.movement_type }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="variety_name" label="品种" min-width="120" />
            <el-table-column prop="batch_no" label="批次号" min-width="130" />
            <el-table-column prop="location_name" label="库位" min-width="80" />
            <el-table-column prop="quantity" label="数量" min-width="80" align="center">
              <template #default="{ row }">
                <span :class="row.quantity >= 0 ? 'quantity-positive' : 'quantity-negative'">
                  {{ row.quantity >= 0 ? '+' : '' }}{{ row.quantity }}
                </span>
              </template>
            </el-table-column>
            <el-table-column prop="handler" label="经办人" min-width="80">
              <template #default="{ row }">
                {{ row.handler || '-' }}
              </template>
            </el-table-column>
            <el-table-column prop="operator" label="操作人" min-width="80">
              <template #default="{ row }">
                {{ row.operator || '-' }}
              </template>
            </el-table-column>
            <el-table-column prop="is_rollback" label="是否回退" min-width="80" align="center">
              <template #default="{ row }">
                <el-tag v-if="row.is_rollback" type="danger" size="small">是</el-tag>
                <span v-else>-</span>
              </template>
            </el-table-column>
          </el-table>

          <div class="pagination-wrapper">
            <el-pagination
              v-model:current-page="movementPage"
              v-model:page-size="movementPageSize"
              :page-sizes="[10, 20, 50]"
              :total="movementTotal"
              layout="total, sizes, prev, pager, next, jumper"
              @current-change="handleMovementPageChange"
              @size-change="handleMovementSizeChange"
            />
          </div>
        </el-tab-pane>
      </el-tabs>
    </el-card>
  </div>
</template>

<style scoped lang="scss">
.inventory-view {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.stat-cards {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
}

.stat-card {
  .stat-content {
    display: flex;
    justify-content: space-between;
    align-items: center;
  }

  .stat-info {
    .stat-label {
      font-size: 14px;
      color: #909399;
      margin-bottom: 8px;
    }

    .stat-value {
      font-size: 28px;
      font-weight: 700;
      color: #303133;
    }
  }

  .stat-icon {
    opacity: 0.8;
  }
}

.filter-card {
  :deep(.el-card__body) {
    padding-bottom: 2px;
  }
}

.movement-filter {
  margin-bottom: 16px;
}

.pagination-wrapper {
  display: flex;
  justify-content: flex-end;
  margin-top: 16px;
}

.quantity-positive {
  color: #67C23A;
  font-weight: 600;
}

.quantity-negative {
  color: #F56C6C;
  font-weight: 600;
}
</style>
