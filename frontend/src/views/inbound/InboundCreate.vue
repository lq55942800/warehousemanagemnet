<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Plus, Delete, CopyDocument } from '@element-plus/icons-vue'
import { createInboundOrder, updateInboundOrder, submitInboundOrder, getInboundOrder } from '@/api/inbound'
import { getVarieties } from '@/api/flower'
import { getBatches } from '@/api/flower'
import { getSuppliers } from '@/api/flower'
import { getBases, getGreenhouses, getZones, getLocations } from '@/api/warehouse'
import { getUserSimpleList } from '@/api/user'
import type { FormInstance, FormRules } from 'element-plus'

const router = useRouter()
const route = useRoute()

const editId = ref<number | null>(null)
const isEdit = computed(() => !!editId.value)
const pageLoading = ref(false)
const submitLoading = ref(false)

// 单据级信息
const orderForm = reactive({
  inbound_type: '' as string,
  supplier: '' as string,
  remark: '' as string,
})

// 入库类型选项
const inboundTypeOptions = [
  { label: '采购入库', value: '采购入库' },
  { label: '生产入库', value: '生产入库' },
]

// 供应商下拉数据
const supplierOptions = ref<string[]>([])

// 明细行
interface DetailLine {
  variety_id: null | number
  variety_name: string
  variety_unit: string
  batch_id: null | number | string
  batch_no: string
  create_new_batch: boolean
  base_id: null | number
  greenhouse_id: null | number
  zone_id: null | number
  location_id: null | number
  quantity: number | undefined
  unit_price: number | undefined
  handler: string
  remark: string
  varietyOptions: any[]
  batchOptions: any[]
  greenhouseOptions: any[]
  zoneOptions: any[]
  locationOptions: any[]
  varietyLoading: boolean
}

const detailLines = ref<DetailLine[]>([])

const userOptions = ref<any[]>([])

// 基地下拉数据
const baseOptions = ref<any[]>([])

// 创建空明细行
const createEmptyLine = (): DetailLine => ({
  variety_id: null,
  variety_name: '',
  variety_unit: '',
  batch_id: null,
  batch_no: '',
  create_new_batch: false,
  base_id: null,
  greenhouse_id: null,
  zone_id: null,
  location_id: null,
  quantity: undefined,
  unit_price: undefined,
  handler: '',
  remark: '',
  varietyOptions: [],
  batchOptions: [],
  greenhouseOptions: [],
  zoneOptions: [],
  locationOptions: [],
  varietyLoading: false,
})

// 添加明细行
const addLine = () => {
  detailLines.value.push(createEmptyLine())
}

// 删除明细行
const removeLine = (index: number) => {
  detailLines.value.splice(index, 1)
}

// 复制经办人到所有行
const copyHandlerToAll = (index: number) => {
  const handler = detailLines.value[index].handler
  if (!handler) {
    ElMessage.warning('当前行经办人为空')
    return
  }
  detailLines.value.forEach((line) => {
    line.handler = handler
  })
  ElMessage.success('已复制经办人到所有行')
}

// 汇总计算
const totalLines = computed(() => detailLines.value.length)
const totalQuantity = computed(() =>
  detailLines.value.reduce((sum, line) => sum + (line.quantity || 0), 0)
)
const totalAmount = computed(() =>
  detailLines.value.reduce((sum, line) => sum + (line.quantity || 0) * (line.unit_price || 0), 0)
)

// 品种远程搜索
const remoteSearchVariety = async (query: string, line: DetailLine) => {
  if (!query) return
  line.varietyLoading = true
  try {
    const res: any = await getVarieties({ page: 1, page_size: 50, name: query })
    line.varietyOptions = res.items || []
  } catch {
    // 错误已由拦截器处理
  } finally {
    line.varietyLoading = false
  }
}

// 选中品种
const onVarietyChange = async (line: DetailLine) => {
  const variety = line.varietyOptions.find((v: any) => v.id === line.variety_id)
  if (variety) {
    line.variety_name = variety.name
    line.variety_unit = variety.unit || ''
  }
  // 重置批次
  line.batch_id = null
  line.batch_no = ''
  line.unit_price = undefined
  // 加载该品种的活跃批次
  await loadBatchesForLine(line)
}

// 加载品种的活跃批次
const loadBatchesForLine = async (line: DetailLine) => {
  if (!line.variety_id) {
    line.batchOptions = []
    return
  }
  try {
    const res: any = await getBatches({ page: 1, page_size: 100, variety_id: line.variety_id, status: '活跃' })
    line.batchOptions = res.items || []
  } catch {
    // 错误已由拦截器处理
  }
}

// 选中批次
const onBatchChange = (line: DetailLine) => {
  if (line.batch_id === '__new__') {
    line.create_new_batch = true
    line.batch_no = '自动生成'
    line.unit_price = undefined
  } else {
    line.create_new_batch = false
    const batch = line.batchOptions.find((b: any) => b.id === line.batch_id)
    if (batch) {
      line.batch_no = batch.batch_no
      line.unit_price = batch.unit_price
    }
  }
}

// 加载基地列表
const loadBases = async () => {
  try {
    const res: any = await getBases({ page: 1, page_size: 100 })
    baseOptions.value = res.items || []
  } catch {
    // 错误已由拦截器处理
  }
}

// 选择基地后加载温室
const onBaseChange = async (line: DetailLine) => {
  line.greenhouse_id = null
  line.zone_id = null
  line.location_id = null
  line.zoneOptions = []
  line.locationOptions = []
  if (!line.base_id) {
    line.greenhouseOptions = []
    return
  }
  try {
    const res: any = await getGreenhouses(line.base_id!)
    line.greenhouseOptions = res || []
  } catch {
    // 错误已由拦截器处理
  }
}

// 选择温室后加载区域
const onGreenhouseChange = async (line: DetailLine) => {
  line.zone_id = null
  line.location_id = null
  line.locationOptions = []
  if (!line.greenhouse_id) {
    line.zoneOptions = []
    return
  }
  try {
    const res: any = await getZones(line.greenhouse_id!)
    line.zoneOptions = res.items || res || []
  } catch {
    // 错误已由拦截器处理
  }
}

// 选择区域后加载库位
const onZoneChange = async (line: DetailLine) => {
  line.location_id = null
  if (!line.zone_id) {
    line.locationOptions = []
    return
  }
  try {
    const res: any = await getLocations(line.zone_id!)
    line.locationOptions = res.items || res || []
  } catch {
    // 错误已由拦截器处理
  }
}

// 加载供应商
const loadSuppliers = async () => {
  try {
    const res: any = await getSuppliers()
    supplierOptions.value = res || []
  } catch {
    // 错误已由拦截器处理
  }
}

// 加载员工列表
const loadUsers = async () => {
  try {
    const res: any = await getUserSimpleList()
    userOptions.value = res || []
  } catch {
    // 错误已由拦截器处理
  }
}

// 表单校验
const formRef = ref<FormInstance>()

const orderRules = reactive<FormRules>({
  inbound_type: [{ required: true, message: '请选择入库类型', trigger: 'change' }],
})

// 自定义校验明细行
const validateLines = (): boolean => {
  if (detailLines.value.length === 0) {
    ElMessage.warning('请至少添加一条明细行')
    return false
  }
  for (let i = 0; i < detailLines.value.length; i++) {
    const line = detailLines.value[i]
    if (!line.variety_id) {
      ElMessage.warning(`第${i + 1}行：请选择品种`)
      return false
    }
    if (!line.batch_id) {
      ElMessage.warning(`第${i + 1}行：请选择批次`)
      return false
    }
    if (line.batch_id === '__new__' && !line.batch_no_new.trim()) {
      ElMessage.warning(`第${i + 1}行：请输入新批次号`)
      return false
    }
    if (!line.base_id || !line.greenhouse_id || !line.zone_id || !line.location_id) {
      ElMessage.warning(`第${i + 1}行：请选择完整的库位信息`)
      return false
    }
    if (!line.quantity || line.quantity <= 0) {
      ElMessage.warning(`第${i + 1}行：请输入有效数量`)
      return false
    }
    if (!line.handler.trim()) {
      ElMessage.warning(`第${i + 1}行：请输入经办人`)
      return false
    }
  }
  // 采购入库时校验供应商
  if (orderForm.inbound_type === '采购入库' && !orderForm.supplier.trim()) {
    ElMessage.warning('采购入库时供应商为必填')
    return false
  }
  return true
}

// 构建提交数据
const buildSubmitData = () => {
  const lines = detailLines.value.map((line) => {
    const item: any = {
      location_id: line.location_id,
      quantity: line.quantity,
      unit_price: line.unit_price || 0,
      handler_name: line.handler,
      remark: line.remark || undefined,
    }
    if (line.create_new_batch) {
      item.batch_id = null
      item.create_new_batch = true
      item.new_batch_variety_id = line.variety_id
    } else {
      item.batch_id = line.batch_id
      item.create_new_batch = false
    }
    return item
  })

  return {
    inbound_type: orderForm.inbound_type,
    supplier: orderForm.supplier || undefined,
    remark: orderForm.remark || undefined,
    items: lines,
  }
}

// 存草稿
const handleSaveDraft = async () => {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return
  if (!validateLines()) return

  submitLoading.value = true
  try {
    const data = buildSubmitData()
    if (isEdit.value && editId.value) {
      await updateInboundOrder(editId.value, data)
      ElMessage.success('保存成功')
    } else {
      await createInboundOrder(data)
      ElMessage.success('创建成功')
    }
    router.push('/inbound')
  } catch {
    // 错误已由拦截器处理
  } finally {
    submitLoading.value = false
  }
}

// 提交审核
const handleSubmit = async () => {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return
  if (!validateLines()) return

  submitLoading.value = true
  try {
    const data = buildSubmitData()
    let orderId: number
    if (isEdit.value && editId.value) {
      await updateInboundOrder(editId.value, data)
      orderId = editId.value
    } else {
      const res: any = await createInboundOrder(data)
      orderId = res.id || res
    }
    await submitInboundOrder(orderId)
    ElMessage.success('提交审核成功')
    router.push('/inbound')
  } catch {
    // 错误已由拦截器处理
  } finally {
    submitLoading.value = false
  }
}

// 取消
const handleCancel = () => {
  router.push('/inbound')
}

// 加载编辑数据
const loadEditData = async (id: number) => {
  pageLoading.value = true
  try {
    const res: any = await getInboundOrder(id)
    orderForm.inbound_type = res.inbound_type || ''
    orderForm.supplier = res.supplier || ''
    orderForm.remark = res.remark || ''

    // 加载明细行
    if (res.items && res.items.length > 0) {
      detailLines.value = await Promise.all(res.items.map(async (item: any) => {
        const line = createEmptyLine()
        line.variety_id = item.variety_id
        line.variety_name = item.variety_name || ''
        line.variety_unit = item.variety_unit || ''
        line.batch_id = item.batch_id
        line.batch_no = item.batch_no || ''
        line.quantity = item.quantity
        line.unit_price = item.unit_price
        line.handler = item.handler_name || ''
        line.remark = item.remark || ''
        line.location_id = item.location_id

        await remoteSearchVariety(item.variety_name || '', line)
        await loadBatchesForLine(line)

        if (item.base_id) {
          line.base_id = item.base_id
          const ghRes: any = await getGreenhouses(item.base_id)
          line.greenhouseOptions = ghRes || []
        }
        if (item.greenhouse_id) {
          line.greenhouse_id = item.greenhouse_id
          const zRes: any = await getZones(item.greenhouse_id)
          line.zoneOptions = zRes.items || zRes || []
        }
        if (item.zone_id) {
          line.zone_id = item.zone_id
          const lRes: any = await getLocations(item.zone_id)
          line.locationOptions = lRes.items || lRes || []
        }

        return line
      }))
    }
  } catch {
    // 错误已由拦截器处理
  } finally {
    pageLoading.value = false
  }
}

onMounted(async () => {
  await loadBases()
  await loadSuppliers()
  await loadUsers()

  // 检查是否编辑模式
  const id = route.query.id
  if (id) {
    editId.value = Number(id)
    await loadEditData(editId.value)
  } else {
    // 默认添加一行
    addLine()
  }
})
</script>

<template>
  <div class="inbound-create" v-loading="pageLoading">
    <el-card shadow="never">
      <template #header>
        <div class="page-header">
          <span class="page-title">{{ isEdit ? '编辑入库单' : '新建入库单' }}</span>
        </div>
      </template>

      <el-form ref="formRef" :model="orderForm" :rules="orderRules" label-width="100px">
        <!-- 单据级信息 -->
        <el-row :gutter="20">
          <el-col :span="8">
            <el-form-item label="入库类型" prop="inbound_type">
              <el-select v-model="orderForm.inbound_type" placeholder="请选择入库类型" style="width: 100%">
                <el-option
                  v-for="opt in inboundTypeOptions"
                  :key="opt.value"
                  :label="opt.label"
                  :value="opt.value"
                />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="供应商" :required="orderForm.inbound_type === '采购入库'">
              <el-select
                v-model="orderForm.supplier"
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
          </el-col>
          <el-col :span="8">
            <el-form-item label="备注">
              <el-input v-model="orderForm.remark" placeholder="请输入备注" />
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
    </el-card>

    <!-- 明细行区 -->
    <el-card shadow="never" class="detail-card">
      <template #header>
        <div class="table-header">
          <span class="section-title">明细行</span>
          <div class="header-actions">
            <el-button type="primary" :icon="Plus" size="small" @click="addLine">添加明细行</el-button>
          </div>
        </div>
      </template>

      <div v-for="(line, index) in detailLines" :key="index" class="detail-line">
        <div class="line-header">
          <span class="line-index">第{{ index + 1 }}行</span>
          <el-button :icon="Delete" type="danger" link size="small" @click="removeLine(index)">删除</el-button>
        </div>

        <el-row :gutter="12">
          <!-- 品种 -->
          <el-col :span="5">
            <el-form-item label="品种">
              <el-select
                v-model="line.variety_id"
                placeholder="搜索品种"
                filterable
                remote
                :remote-method="(query: string) => remoteSearchVariety(query, line)"
                :loading="line.varietyLoading"
                style="width: 100%"
                @change="onVarietyChange(line)"
              >
                <el-option
                  v-for="v in line.varietyOptions"
                  :key="v.id"
                  :label="`${v.name}(${v.unit || '-'})`"
                  :value="v.id"
                />
              </el-select>
            </el-form-item>
          </el-col>

          <!-- 批次 -->
          <el-col :span="5">
            <el-form-item label="批次">
              <el-select
                v-model="line.batch_id"
                placeholder="请选择批次"
                style="width: 100%"
                @change="onBatchChange(line)"
              >
                <el-option
                  v-for="b in line.batchOptions"
                  :key="b.id"
                  :label="b.batch_no"
                  :value="b.id"
                />
                <el-option key="__new__" label="+ 新建批次(自动生成批次号)" value="__new__" />
              </el-select>
            </el-form-item>
          </el-col>

          <!-- 数量 -->
          <el-col :span="3">
            <el-form-item label="数量">
              <el-input-number
                v-model="line.quantity"
                :min="1"
                :precision="0"
                controls-position="right"
                placeholder="数量"
                style="width: 100%"
              />
            </el-form-item>
          </el-col>

          <!-- 单价 -->
          <el-col :span="3">
            <el-form-item label="单价">
              <el-input-number
                v-model="line.unit_price"
                :min="0"
                :precision="2"
                controls-position="right"
                placeholder="单价"
                style="width: 100%"
              />
            </el-form-item>
          </el-col>

          <!-- 经办人 -->
          <el-col :span="5">
            <el-form-item label="经办人">
              <el-select
                v-model="line.handler"
                placeholder="选择经办人"
                filterable
                allow-create
                default-first-option
                style="width: 100%"
              >
                <el-option
                  v-for="u in userOptions"
                  :key="u.id"
                  :label="u.real_name"
                  :value="u.real_name"
                />
              </el-select>
            </el-form-item>
          </el-col>

          <!-- 复制经办人 -->
          <el-col :span="3">
            <el-form-item label=" ">
              <el-tooltip content="复制经办人到所有行" placement="top">
                <el-button :icon="CopyDocument" link @click="copyHandlerToAll(index)" />
              </el-tooltip>
            </el-form-item>
          </el-col>
        </el-row>

        <!-- 库位四级级联 -->
        <el-row :gutter="12">
          <el-col :span="6">
            <el-form-item label="基地">
              <el-select
                v-model="line.base_id"
                placeholder="请选择基地"
                style="width: 100%"
                @change="onBaseChange(line)"
              >
                <el-option
                  v-for="b in baseOptions"
                  :key="b.id"
                  :label="b.name"
                  :value="b.id"
                />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="6">
            <el-form-item label="温室">
              <el-select
                v-model="line.greenhouse_id"
                placeholder="请选择温室"
                style="width: 100%"
                @change="onGreenhouseChange(line)"
              >
                <el-option
                  v-for="g in line.greenhouseOptions"
                  :key="g.id"
                  :label="g.name"
                  :value="g.id"
                />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="6">
            <el-form-item label="区域">
              <el-select
                v-model="line.zone_id"
                placeholder="请选择区域"
                style="width: 100%"
                @change="onZoneChange(line)"
              >
                <el-option
                  v-for="z in line.zoneOptions"
                  :key="z.id"
                  :label="z.name"
                  :value="z.id"
                />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="6">
            <el-form-item label="库位">
              <el-select
                v-model="line.location_id"
                placeholder="请选择库位"
                style="width: 100%"
              >
                <el-option
                  v-for="l in line.locationOptions"
                  :key="l.id"
                  :label="l.name"
                  :value="l.id"
                />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>

        <!-- 备注 -->
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="行备注">
              <el-input v-model="line.remark" placeholder="请输入备注" />
            </el-form-item>
          </el-col>
        </el-row>
      </div>

      <!-- 空状态 -->
      <div v-if="detailLines.length === 0" class="empty-lines">
        <el-empty description="暂无明细行，请点击「添加明细行」" :image-size="80" />
      </div>
    </el-card>

    <!-- 汇总区 -->
    <el-card shadow="never" class="summary-card">
      <div class="summary-content">
        <div class="summary-item">
          <span class="summary-label">明细行数：</span>
          <span class="summary-value">{{ totalLines }}</span>
        </div>
        <div class="summary-item">
          <span class="summary-label">总数量：</span>
          <span class="summary-value">{{ totalQuantity }}</span>
        </div>
        <div class="summary-item">
          <span class="summary-label">总金额：</span>
          <span class="summary-value">¥{{ totalAmount.toFixed(2) }}</span>
        </div>
      </div>
    </el-card>

    <!-- 操作按钮 -->
    <div class="action-bar">
      <el-button @click="handleCancel">取消</el-button>
      <el-button type="info" :loading="submitLoading" @click="handleSaveDraft">存草稿</el-button>
      <el-button type="primary" :loading="submitLoading" @click="handleSubmit">提交审核</el-button>
    </div>
  </div>
</template>

<style scoped lang="scss">
.inbound-create {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.page-title {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

.detail-card {
  :deep(.el-card__body) {
    padding: 16px;
  }
}

.table-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.section-title {
  font-size: 15px;
  font-weight: 600;
  color: #303133;
}

.header-actions {
  display: flex;
  gap: 8px;
}

.detail-line {
  border: 1px solid #ebeef5;
  border-radius: 4px;
  padding: 16px;
  margin-bottom: 16px;
  background-color: #fafafa;

  &:last-child {
    margin-bottom: 0;
  }
}

.line-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.line-index {
  font-weight: 600;
  color: #409eff;
  font-size: 14px;
}

.new-batch-row {
  background-color: #ecf5ff;
  padding: 8px;
  border-radius: 4px;
  margin-bottom: 8px;
}

.empty-lines {
  padding: 20px 0;
}

.summary-card {
  :deep(.el-card__body) {
    padding: 12px 20px;
  }
}

.summary-content {
  display: flex;
  gap: 40px;
  align-items: center;
}

.summary-item {
  display: flex;
  align-items: center;
  gap: 4px;
}

.summary-label {
  color: #909399;
  font-size: 14px;
}

.summary-value {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

.action-bar {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
  padding: 8px 0;
}
</style>
