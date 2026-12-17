<template>
  <div class="list-page">
    <div class="search-card">
      <el-form :inline="true" @submit.prevent>
        <el-form-item :label="wt('期间','Period')">
          <el-date-picker v-model="period" type="month" value-format="YYYY-MM" :placeholder="wt('选择月份','Pick month')" style="width:160px" />
        </el-form-item>
        <el-form-item :label="'BU'">
          <el-select v-model="buCode" clearable :placeholder="wt('全部','All')" style="width:180px">
            <el-option v-for="b in buList" :key="b.bu_code" :label="b.label || b.bu_code" :value="b.bu_code" />
          </el-select>
        </el-form-item>
      </el-form>
      <div class="search-card-actions">
        <el-button v-action="'query'" type="primary" @click="loadData"><el-icon><Search /></el-icon> {{ wt('查询','Search') }}</el-button>
        <el-button @click="reset"><el-icon><Refresh /></el-icon> {{ wt('重置','Reset') }}</el-button>
      </div>
    </div>

    <div class="table-card">
      <div class="table-toolbar">
        <div class="table-toolbar-left">
          <el-button type="primary" @click="openUpsert"><el-icon><Plus /></el-icon> {{ wt('录入绩效池','Enter Pool') }}</el-button>
          <el-button v-action="'sync'" @click="doSync"><el-icon><RefreshRight /></el-icon> {{ wt('从 WMS 同步','Sync from WMS') }}</el-button>
          <el-button @click="openK0">{{
            wt('主体系数 k₀ 设置','Set k₀') }}</el-button>
        </div>
        <div class="table-toolbar-right">
          <span class="muted">{{ wt('池合计(AED)','Total Pool (AED)') }}: <b>{{ fmt(totalPool) }}</b></span>
        </div>
      </div>
      <el-alert v-if="notReady" type="warning" :closable="false" show-icon :title="message" style="margin:8px 12px" />
      <div class="table-flex">
        <el-table :data="rows" v-loading="loading" border stripe size="small" height="100%">
          <el-table-column prop="period" :label="wt('期间','Period')" width="110" />
          <el-table-column prop="bu_code" :label="'BU'" width="110" />
          <el-table-column prop="bu_name" :label="wt('BU名称','BU Name')" min-width="120" />
          <el-table-column prop="delivery_amount" :label="wt('配送额(AED)','Delivery (AED)')" min-width="150" align="right">
            <template #default="{ row }">{{ fmt(row.delivery_amount) }}</template>
          </el-table-column>
          <el-table-column prop="k0" :label="'k₀'" width="120" align="right">
            <template #default="{ row }">{{ Number(row.k0 || 0).toFixed(6) }}</template>
          </el-table-column>
          <el-table-column prop="pool_amount" :label="wt('绩效池(AED)','Pool (AED)')" min-width="150" align="right">
            <template #default="{ row }"><b>{{ fmt(row.pool_amount) }}</b></template>
          </el-table-column>
          <el-table-column prop="calc_source" :label="wt('来源','Source')" width="100" align="center" />
          <el-table-column prop="status" :label="wt('状态','Status')" width="100" align="center">
            <template #default="{ row }"><el-tag size="small" :type="row.status === '已确认' ? 'success' : (row.status === '已锁定' ? 'warning' : 'info')">{{ row.status }}</el-tag></template>
          </el-table-column>
        </el-table>
      </div>
    </div>

    <!-- 录入 / 编辑 -->
    <el-dialog v-model="dialogVisible" :title="wt('录入月度绩效池','Enter Monthly Pool')" width="520px" destroy-on-close>
      <el-form :model="form" label-width="130px">
        <el-form-item :label="wt('期间','Period')" required>
          <el-date-picker v-model="form.period" type="month" value-format="YYYY-MM" style="width:100%" />
        </el-form-item>
        <el-form-item :label="'BU'" required>
          <el-select v-model="form.bu_code" filterable style="width:100%" @change="onBuChange">
            <el-option v-for="b in buList" :key="b.bu_code" :label="b.label || b.bu_code" :value="b.bu_code" />
          </el-select>
        </el-form-item>
        <el-form-item :label="'k₀ (' + wt('主体系数','Coef') + ')'">
          <el-input-number v-model="form.k0" :min="0" :precision="6" :step="0.00001" style="width:100%" />
        </el-form-item>
        <el-form-item :label="wt('配送额(AED)','Delivery (AED)')">
          <el-input-number v-model="form.delivery_amount" :min="0" :precision="2" style="width:100%" @change="doPreview" />
        </el-form-item>
        <el-form-item :label="wt('绩效池(AED)','Pool (AED)')">
          <el-input :model-value="fmt(previewPool)" readonly />
        </el-form-item>
      </el-form>
      <el-alert type="info" :closable="false" :title="wt('绩效池 = 配送额 × k₀（不封顶）。保存后按人工来源落库。','Pool = Delivery × k₀ (no cap). Saved as manual source.')" />
      <template #footer>
        <el-button @click="dialogVisible=false">{{ wt('取消','Cancel') }}</el-button>
        <el-button v-action="'save'" type="primary" :loading="saving" @click="save">{{ wt('保存','Save') }}</el-button>
      </template>
    </el-dialog>

    <!-- k0 设置 -->
    <el-dialog v-model="k0Visible" :title="wt('主体系数 k₀ 设置','Set BU Coefficient k₀')" width="560px">
      <el-alert type="info" :closable="false" :title="wt('k₀ 决定配送额→绩效池比例（示例：MMS 0.00085，DZL 0.00025）。修改后仅对新生成的池生效。','k₀ maps delivery to pool (e.g. MMS 0.00085, DZL 0.00025). Takes effect for new pools only.')" style="margin-bottom:10px" />
      <el-table :data="buList" v-loading="k0Loading" border size="small" max-height="360">
        <el-table-column prop="bu_code" :label="'BU'" width="120" />
        <el-table-column prop="bu_name" :label="wt('名称','Name')" min-width="140" />
        <el-table-column :label="'k₀'" width="220">
          <template #default="{ row }">
            <el-input-number v-model="row.k0" :min="0" :precision="6" :step="0.00001" size="small" style="width:150px" />
          </template>
        </el-table-column>
        <el-table-column :label="wt('操作','Actions')" width="100" align="center">
          <template #default="{ row }">
            <el-button v-action="'save'" size="small" type="primary" @click="saveK0(row)">{{ wt('保存','Save') }}</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Search, Refresh, Plus, RefreshRight } from '@element-plus/icons-vue'
import { whperfApi } from '../../api/whperf'
import { useWt } from './useWt'

const { wt } = useWt()
const rows = ref<any[]>([])
const buList = ref<any[]>([])
const loading = ref(false)
const saving = ref(false)
const period = ref('')
const buCode = ref('')
const notReady = ref(false)
const message = ref('')
const totalPool = ref(0)
const dialogVisible = ref(false)
const form = ref<any>({})
const previewPool = ref(0)
const k0Visible = ref(false)
const k0Loading = ref(false)

function fmt(v: any) { return Number(v || 0).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) }

async function loadBu() {
  try { const res: any = await whperfApi.buOptions(false); buList.value = res.items || [] } catch { buList.value = [] }
}
async function loadData() {
  loading.value = true
  try {
    const res: any = await whperfApi.poolList({ period: period.value || undefined, bu_code: buCode.value || undefined })
    rows.value = res.items || []
    totalPool.value = res.total_pool || 0
    notReady.value = res.tableReady === false
    message.value = res.message || ''
  } finally { loading.value = false }
}
function reset() { period.value = ''; buCode.value = ''; loadData() }

function openUpsert() {
  form.value = { bu_code: '', period: period.value || new Date().toISOString().slice(0, 7), k0: 0, delivery_amount: 0 }
  previewPool.value = 0
  dialogVisible.value = true
}
function onBuChange(code: string) {
  const b = buList.value.find((x) => x.bu_code === code)
  if (b) form.value.k0 = b.k0 || 0
  doPreview()
}
async function doPreview() {
  if (!form.value.bu_code) return
  try {
    const res: any = await whperfApi.poolPreview({ bu_code: form.value.bu_code, period: form.value.period, delivery_amount: form.value.delivery_amount, k0: form.value.k0 })
    previewPool.value = res.pool_amount || 0
  } catch { previewPool.value = Number(form.value.delivery_amount || 0) * Number(form.value.k0 || 0) }
}
async function save() {
  if (!form.value.bu_code || !form.value.period) { ElMessage.warning(wt('期间与BU必填', 'Period and BU are required')); return }
  saving.value = true
  try {
    await whperfApi.poolUpsert(form.value)
    ElMessage.success(wt('已保存', 'Saved'))
    dialogVisible.value = false
    await loadData()
  } finally { saving.value = false }
}
async function doSync() {
  if (!period.value) { ElMessage.warning(wt('请先选择期间', 'Please pick a period first')); return }
  const res: any = await whperfApi.poolSync({ bu_code: buCode.value || '', period: period.value, delivery_amount: 0 })
  ElMessage.warning(res.message || wt('WMS 取数未配置', 'WMS not configured'))
}
async function openK0() { k0Visible.value = true; k0Loading.value = true; try { await loadBu() } finally { k0Loading.value = false } }
async function saveK0(row: any) {
  await whperfApi.setK0(row.bu_code, row.k0)
  ElMessage.success(wt('k₀ 已保存', 'k₀ saved'))
}

onMounted(async () => { await loadBu(); await loadData() })
</script>

<style scoped>
.muted { color: var(--el-text-color-secondary); font-size: 12px; }
</style>
