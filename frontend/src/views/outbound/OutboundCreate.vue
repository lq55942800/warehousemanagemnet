<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Plus, Delete, CopyDocument } from '@element-plus/icons-vue'
import { createOutboundOrder, updateOutboundOrder, submitOutboundOrder, getOutboundOrder } from '@/api/outbound'
import { getVarieties, getBatches } from '@/api/flower'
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
  outbound_type: '' as string,
  customer: '' as string,
  remark: '' as string,
})

// 出库类型选项
const outboundTypeOptions = [
  { label: '销售出库', value: 'sale' },
  { label: '其他出库', value: 'other' },
]

// 明细行
interface DetailLine {
  variety_id: null | number
  variety_name: string
  variety_unit: string
  batch_id: null | number
  batch_no: string
  base_id: null | number
  greenhouse_id: null | number
  zone_id: null | number
  location_id: null | number
  quantity: number | undefined
  unit_price: number | undefined
  handler: string
  remark: string
  current_stock: number | null
  // 下拉数据
  varietyOptions: any[]
  batchOptions: any[]
  greenhouseOptions: any[]
  zoneOptions: any[]
  locationOptions: any[]
  varietyLoading: boolean
}

const detailLines = ref<DetailLine[]>([])

// 员工下拉数据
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
  base_id: null,
  greenhouse_id: null,
  zone_id: null,
  location_id: null,
  quantity: undefined,
  unit_price: undefined,
  handler: '',
  remark: '',
  current_stock: null,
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
  // 重置批次和库位
  line.batch_id = null
  line.batch_no = ''
  line.unit_price = undefined
  line.current_stock = null
  line.base_id = null
  line.greenhouse_id = null
  line.zone_id = null
  line.location_id = null
  // 加载该品种有库存的活跃批次
  await loadBatchesForLine(line)
}

// 加载品种有库存的活跃批次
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
  const batch = line.batchOptions.find((b: any) => b.id === line.batch_id)
  if (batch) {
    line.batch_no = batch.batch_no
    line.unit_price = batch.unit_price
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
  line.current_stock = null
  if (!line.base_id) {
    line.greenhouseOptions = []
    return
  }
  try {
    const res: any = await getGreenhouses({ page: 1, page_size: 100, base_id: line.base_id })
    line.greenhouseOptions = res.items || []
  } catch {
    // 错误已由拦截器处理
  }
}

// 选择温室后加载区域
const onGreenhouseChange = async (line: DetailLine) => {
  line.zone_id = null
  line.location_id = null
  line.locationOptions = []
  line.current_stock = null
  if (!line.greenhouse_id) {
    line.zoneOptions = []
    return
  }
  try {
    const res: any = await getZones(line.greenhouse_id, { page: 1, page_size: 100 })
    line.zoneOptions = res.items || []
  } catch {
    // 错误已由拦截器处理
  }
}

// 选择区域后加载库位
const onZoneChange = async (line: DetailLine) => {
  line.location_id = null
  line.current_stock = null
  if (!line.zone_id) {
    line.locationOptions = []
    return
  }
  try {
    const res: any = await getLocations(line.zone_id, { page: 1, page_size: 100 })
    line.locationOptions = res.items || []
  } catch {
    // 错误已由拦截器处理
  }
}

// 选择库位后查询当前库存
const onLocationChange = (line: DetailLine) => {
  // 库存信息由后端在批次+库位维度返回
  // 这里从批次选项中查找对应库存
  if (line.batch_id && line.location_id) {
    const batch = line.batchOptions.find((b: any) => b.id === line.batch_id)
    if (batch && batch.inventory_distribution) {
      const inv = batch.inventory_distribution.find((i: any) => i.location_id === line.location_id)
      line.current_stock = inv ? inv.quantity : null
    } else {
      line.current_stock = null
    }
  } else {
    line.current_stock = null
  }
}

// 数量校验
const validateQuantity = (line: DetailLine): boolean => {
  if (line.current_stock !== null && line.quantity && line.quantity > line.current_stock) {
    ElMessage.warning(`出库数量不能超过当前库存(${line.current_stock})`)
    return false
  }
  return true
}

// 加载员工列表
const loadUsers = async () => {
  try {
    const res: any = await getUserSimpleList()
    userOptions.value = res || []
  } catch {
    userOptions.value = []
  }
}

// 表单校验
const formRef = ref<FormInstance>()

const orderRules = reactive<FormRules>({
  outbound_type: [{ required: true, message: '请选择出库类型', trigger: 'change' }],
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
    if (!line.base_id || !line.greenhouse_id || !line.zone_id || !line.location_id) {
      ElMessage.warning(`第${i + 1}行：请选择完整的库位信息`)
      return false
    }
    if (!line.quantity || line.quantity <= 0) {
      ElMessage.warning(`第${i + 1}行：请输入有效数量`)
      return false
    }
    if (!validateQuantity(line)) return false
    if (!line.handler.trim()) {
      ElMessage.warning(`第${i + 1}行：请输入经办人`)
      return false
    }
  }
  // 销售出库时校验客户
  if (orderForm.outbound_type === 'sale' && !orderForm.customer.trim()) {
    ElMessage.warning('销售出库时客户为必填')
    return false
  }
  return true
}

// 构建提交数据
const buildSubmitData = () => {
  const lines = detailLines.value.map((line) => ({
    variety_id: line.variety_id,
    batch_id: line.batch_id,
    location_id: line.location_id,
    quantity: line.quantity,
    unit_price: line.unit_price || 0,
    handler: line.handler,
    remark: line.remark || undefined,
  }))

  return {
    outbound_type: orderForm.outbound_type,
    customer: orderForm.customer || undefined,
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
      await updateOutboundOrder(editId.value, data)
      ElMessage.success('保存成功')
    } else {
      await createOutboundOrder(data)
      ElMessage.success('创建成功')
    }
    router.push('/outbound')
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
      await updateOutboundOrder(editId.value, data)
      orderId = editId.value
    } else {
      const res: any = await createOutboundOrder(data)
      orderId = res.id || res
    }
    await submitOutboundOrder(orderId)
    ElMessage.success('提交审核成功')
    router.push('/outbound')
  } catch {
    // 错误已由拦截器处理
  } finally {
    submitLoading.value = false
  }
}

// 取消
const handleCancel = () => {
  router.push('/outbound')
}

// 加载编辑数据
const loadEditData = async (id: number) => {
  pageLoading.value = true
  try {
    const res: any = await getOutboundOrder(id)
    orderForm.outbound_type = res.outbound_type || ''
    orderForm.customer = res.customer || ''
    orderForm.remark = res.remark || ''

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
        line.handler = item.handler || ''
        line.remark = item.remark || ''
        line.location_id = item.location_id

        // 加载品种选项
        await remoteSearchVariety(item.variety_name || '', line)
        // 加载批次选项
        await loadBatchesForLine(line)

        // 加载库位级联数据
        if (item.base_id) {
          line.base_id = item.base_id
          const ghRes: any = await getGreenhouses({ page: 1, page_size: 100, base_id: item.base_id })
          line.greenhouseOptions = ghRes.items || []
        }
        if (item.greenhouse_id) {
          line.greenhouse_id = item.greenhouse_id
          const zRes: any = await getZones(item.greenhouse_id, { page: 1, page_size: 100 })
          line.zoneOptions = zRes.items || []
        }
        if (item.zone_id) {
          line.zone_id = item.zone_id
          const lRes: any = await getLocations(item.zone_id, { page: 1, page_size: 100 })
          line.locationOptions = lRes.items || []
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
  await loadUsers()

  // 检查是否编辑模式
  const id = route.query.id
  if (id) {
    editId.value = Number(id)
    await loadEditData(editId.value)
  } else {
    addLine()
  }
})
</script>

<template>
  <div class="outbound-create" v-loading="pageLoading">
    <el-card shadow="never">
      <template #header>
        <div class="page-header">
          <span class="page-title">{{ isEdit ? '编辑出库单' : '新建出库单' }}</span>
        </div>
      </template>

      <el-form ref="formRef" :model="orderForm" :rules="orderRules" label-width="100px">
        <!-- 单据级信息 -->
        <el-row :gutter="20">
          <el-col :span="8">
            <el-form-item label="出库类型" prop="outbound_type">
              <el-select v-model="orderForm.outbound_type" placeholder="请选择出库类型" style="width: 100%">
                <el-option
                  v-for="opt in outboundTypeOptions"
                  :key="opt.value"
                  :label="opt.label"
                  :value="opt.value"
                />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="客户" :required="orderForm.outbound_type === 'sale'">
              <el-input v-model="orderForm.customer" placeholder="请输入客户名称" />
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
              </el-select>
            </el-form-item>
          </el-col>

          <!-- 数量 -->
          <el-col :span="3">
            <el-form-item label="数量">
              <el-input-number
                v-model="line.quantity"
                :min="1"
                :max="line.current_stock ?? undefined"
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
        <el-row :gutter="16">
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
                @change="onLocationChange(line)"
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

        <!-- 当前库存提示 -->
        <el-row v-if="line.current_stock !== null" :gutter="16">
          <el-col :span="24">
            <div class="stock-tip">
              当前库存：<span class="stock-value">{{ line.current_stock }}</span>
            </div>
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
.outbound-create {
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

.stock-tip {
  padding: 4px 0;
  font-size: 13px;
  color: #909399;
}

.stock-value {
  color: #e6a23c;
  font-weight: 600;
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
