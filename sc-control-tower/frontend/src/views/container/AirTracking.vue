<template>
  <div class="list-page">
    <div class="list-page-card">
      <!-- 查询条件 -->
      <div class="container-filter">
        <div class="filter-grid">
          <div class="filter-item">
            <span class="filter-label">{{ L.businessNumber }}</span>
            <el-input v-model="filters.business_number" :placeholder="L.businessNumber" clearable @keyup.enter="loadData" />
          </div>
          <div class="filter-item">
            <span class="filter-label">{{ L.carrier }}</span>
            <el-input v-model="filters.carrier_code" :placeholder="L.carrier" clearable @keyup.enter="loadData" />
          </div>
          <div class="filter-item">
            <span class="filter-label">{{ L.status }}</span>
            <el-select v-model="filters.status" clearable :placeholder="t('common.pleaseSelect')">
              <el-option :label="L.statusComplete" value="COMPLETE" />
              <el-option :label="L.statusProcess" value="PROCESS" />
            </el-select>
          </div>
          <div class="filter-item">
            <span class="filter-label">{{ L.directFilter }}</span>
            <el-select v-model="filters.is_direct" clearable :placeholder="t('common.pleaseSelect')">
              <el-option :label="L.directYes" :value="1" />
              <el-option :label="L.directNo" :value="0" />
            </el-select>
          </div>
          <div class="filter-item">
            <span class="filter-label">{{ L.origin }}</span>
            <el-input v-model="filters.origin" :placeholder="L.origin" clearable @keyup.enter="loadData" />
          </div>
          <div class="filter-item">
            <span class="filter-label">{{ L.destination }}</span>
            <el-input v-model="filters.dest" :placeholder="L.destination" clearable @keyup.enter="loadData" />
          </div>
        </div>
        <div class="search-card-actions">
          <el-button @click="resetFilters"><el-icon><RefreshLeft /></el-icon> {{ t('common.reset') }}</el-button>
          <el-button v-action="'query'" type="primary" @click="onSearch"><el-icon><Search /></el-icon> {{ t('common.search') }}</el-button>
        </div>
      </div>

      <div class="toolbar">
        <el-button v-action="'create'" type="success" @click="openCreate"><el-icon><Plus /></el-icon> {{ L.create }}</el-button>
        <span class="toolbar-right">{{ t('common.total', { n: total }) }}</span>
      </div>

      <div class="table-flex">
        <el-table :data="rows" v-loading="loading" border stripe size="small" height="100%">
          <el-table-column :label="L.sn" prop="sn" width="70" />
          <el-table-column :label="L.businessNumber" prop="business_number" min-width="150">
            <template #default="{ row }"><span class="mono">{{ row.business_number }}</span></template>
          </el-table-column>
          <el-table-column :label="L.carrier" min-width="150">
            <template #default="{ row }">{{ carrierText(row) }}</template>
          </el-table-column>
          <el-table-column :label="L.cargo" min-width="130">
            <template #default="{ row }">
              {{ row.cargo_pieces ?? '—' }} 件 / {{ row.cargo_weight ?? '—' }} kg / {{ row.cargo_volume ?? '—' }} m³
            </template>
          </el-table-column>
          <el-table-column :label="L.route" min-width="180">
            <template #default="{ row }">{{ routeText(row) }}</template>
          </el-table-column>
          <el-table-column :label="L.status" width="100">
            <template #default="{ row }">
              <el-tag :type="statusType(row.status)" size="small">{{ statusText(row.status) }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column :label="L.direct" width="90">
            <template #default="{ row }">{{ directText(row.is_direct) }}</template>
          </el-table-column>
          <el-table-column :label="L.etd" prop="etd" width="110" />
          <el-table-column :label="L.eta" prop="eta" width="110" />
          <el-table-column :label="L.ata" prop="ata" width="110" />
          <el-table-column :label="L.currentStatus" prop="current_status" min-width="160" show-overflow-tooltip />
          <el-table-column :label="L.modifier" prop="modifier" width="100" />
          <el-table-column :label="L.modifytime" width="160">
            <template #default="{ row }">{{ fmtDateTime(row.modifytime) || '—' }}</template>
          </el-table-column>
          <el-table-column :label="L.operation" width="180" fixed="right">
            <template #default="{ row }">
              <el-button link type="success" size="small" :loading="syncingId === row.id" @click="syncRow(row)" :title="L.syncAction"><el-icon><Refresh /></el-icon></el-button>
              <el-button link type="primary" size="small" @click="openEdit(row)"><el-icon><EditPen /></el-icon></el-button>
              <el-button link type="danger" size="small" @click="handleDelete(row)"><el-icon><Delete /></el-icon></el-button>
              <el-link v-if="row.url" type="primary" :href="row.url" target="_blank" :underline="false" class="op-link">
                <el-icon><Link /></el-icon>
              </el-link>
            </template>
          </el-table-column>
        </el-table>
      </div>

      <div class="pagination">
        <el-pagination background layout="total, sizes, prev, pager, next" :total="total"
                       v-model:current-page="filters.page" v-model:page-size="filters.page_size"
                       :page-sizes="[20, 50, 100]" @current-change="loadData" @size-change="loadData" />
      </div>
    </div>

    <!-- 录入/编辑对话框 -->
    <el-dialog v-model="formVisible" :title="editingId ? L.editTitle : L.createTitle" width="760px" destroy-on-close>
      <el-form :model="form" :label-width="locale === 'enUS' ? '150px' : '110px'" size="default">
        <el-row :gutter="16">
          <el-col :span="12"><el-form-item :label="L.businessNumber" required>
            <el-input v-model="form.business_number" :placeholder="L.businessNumber" />
          </el-form-item></el-col>
          <el-col :span="12"><el-form-item :label="L.status">
            <el-select v-model="form.status" clearable :placeholder="t('common.pleaseSelect')" style="width:100%">
              <el-option :label="L.statusComplete" value="COMPLETE" />
              <el-option :label="L.statusProcess" value="PROCESS" />
            </el-select>
          </el-form-item></el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="12"><el-form-item :label="L.carrierCode"><el-input v-model="form.carrier_code" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item :label="L.carrierName"><el-input v-model="form.carrier_name" /></el-form-item></el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="8"><el-form-item :label="L.pieces"><el-input-number v-model="form.cargo_pieces" :min="0" :controls="false" style="width:100%" /></el-form-item></el-col>
          <el-col :span="8"><el-form-item :label="L.weight"><el-input-number v-model="form.cargo_weight" :min="0" :precision="2" :controls="false" style="width:100%" /></el-form-item></el-col>
          <el-col :span="8"><el-form-item :label="L.volume"><el-input-number v-model="form.cargo_volume" :min="0" :precision="3" :controls="false" style="width:100%" /></el-form-item></el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="12"><el-form-item :label="L.originCode"><el-input v-model="form.origin_code" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item :label="L.originName"><el-input v-model="form.origin_name" /></el-form-item></el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="12"><el-form-item :label="L.destCode"><el-input v-model="form.dest_code" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item :label="L.destName"><el-input v-model="form.dest_name" /></el-form-item></el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="8"><el-form-item :label="L.etd">
            <el-date-picker v-model="form.etd" type="date" value-format="YYYY-MM-DD" style="width:100%" />
          </el-form-item></el-col>
          <el-col :span="8"><el-form-item :label="L.eta">
            <el-date-picker v-model="form.eta" type="date" value-format="YYYY-MM-DD" style="width:100%" />
          </el-form-item></el-col>
          <el-col :span="8"><el-form-item :label="L.ata">
            <el-date-picker v-model="form.ata" type="date" value-format="YYYY-MM-DD" style="width:100%" />
          </el-form-item></el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="12"><el-form-item :label="L.direct">
            <el-select v-model="form.is_direct" clearable :placeholder="t('common.pleaseSelect')" style="width:100%">
              <el-option :label="L.directYes" :value="1" />
              <el-option :label="L.directNo" :value="0" />
            </el-select>
          </el-form-item></el-col>
          <el-col :span="12"><el-form-item :label="L.currentStatus"><el-input v-model="form.current_status" /></el-form-item></el-col>
        </el-row>
        <el-form-item :label="L.url"><el-input v-model="form.url" placeholder="https://..." /></el-form-item>
        <el-form-item :label="L.remark"><el-input v-model="form.remark" type="textarea" :rows="2" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="formVisible=false">{{ t('common.cancel') }}</el-button>
        <el-button v-action="'save'" type="primary" :loading="saving" @click="submitForm">{{ t('common.save') }}</el-button>
      </template>
    </el-dialog>

    <!-- 飞驼返回结果对话框 -->
    <el-dialog v-model="resultVisible" :title="L.resultTitle" width="900px" destroy-on-close>
      <template v-if="resultView">
        <el-descriptions :column="2" border size="small" class="result-desc">
          <el-descriptions-item :label="L.businessNumber">{{ resultView.summary.businessNumber || '—' }}</el-descriptions-item>
          <el-descriptions-item :label="L.carrier">{{ (resultView.summary.carrier && (resultView.summary.carrier.name || resultView.summary.carrier.code)) || '—' }}</el-descriptions-item>
          <el-descriptions-item :label="L.status">{{ resultView.summary.status || '—' }}</el-descriptions-item>
          <el-descriptions-item :label="L.direct">{{ resultView.summary.direct ? L.directYes : L.directNo }}</el-descriptions-item>
          <el-descriptions-item :label="L.cargo">
            {{ (resultView.summary.cargo?.pieces ?? '—') }} 件 / {{ (resultView.summary.cargo?.weight ?? '—') }} kg / {{ (resultView.summary.cargo?.volume ?? '—') }} m³
          </el-descriptions-item>
          <el-descriptions-item :label="L.route">
            {{ (resultView.summary.origin?.name || '—') }} → {{ (resultView.summary.destination?.name || '—') }}
          </el-descriptions-item>
          <el-descriptions-item :label="L.updateTime" :span="2">{{ resultView.summary.updateTime || '—' }}</el-descriptions-item>
        </el-descriptions>

        <div class="result-section-title">{{ L.timelineTitle }}</div>
        <el-table v-if="resultView.timeline && resultView.timeline.length" :data="resultView.timeline" border stripe size="small" max-height="360">
          <el-table-column :label="L.time" prop="time" width="170" />
          <el-table-column :label="L.event" min-width="150">
            <template #default="{ row }">{{ row.labelCn || row.desc || row.code }}</template>
          </el-table-column>
          <el-table-column :label="L.flight" prop="flight" width="110" />
          <el-table-column :label="L.location" min-width="150">
            <template #default="{ row }">{{ [row.locCode, row.locName].filter(Boolean).join(' ') || '—' }}</template>
          </el-table-column>
          <el-table-column :label="L.type" width="80">
            <template #default="{ row }">
              <el-tag :type="row.esti ? 'info' : 'success'" size="small">{{ row.esti ? L.esti : L.actual }}</el-tag>
            </template>
          </el-table-column>
        </el-table>
        <el-empty v-else :description="L.noTrack" :image-size="60" />
      </template>
      <template #footer>
        <el-button type="primary" @click="resultVisible=false">{{ L.close }}</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search, RefreshLeft, Refresh, Plus, EditPen, Delete, Link } from '@element-plus/icons-vue'
import api from '../../api'

const { t, locale } = useI18n()

const ZH = {
  businessNumber: '运单号', carrier: '航司', carrierCode: '航司代码', carrierName: '航司名称',
  cargo: '货物(件/重/体积)', pieces: '件数', weight: '重量(kg)', volume: '体积(m³)',
  route: '起运地 → 目的地', origin: '起运地', destination: '目的地',
  originCode: '起运地代码', originName: '起运地名称', destCode: '目的地代码', destName: '目的地名称',
  status: '状态', statusComplete: '已完成', statusProcess: '进行中',
  direct: '直达/中转', directFilter: '是否直达', directYes: '直达', directNo: '中转',
  etd: '预计起飞', eta: '预计到达', ata: '实际到达', currentStatus: '当前状态',
  url: '详情链接', remark: '备注', sn: '序号',
  modifier: '更新人员', modifytime: '更新时间', operation: '操作',
  create: '新增录入', createTitle: '录入空运票', editTitle: '编辑空运票',
  needAwb: '请输入运单号', createSuccess: '录入成功', editSuccess: '保存成功', deleteSuccess: '删除成功',
  deleteConfirm: '确认删除运单 {no}？',
  syncAction: '调用飞驼', syncOk: '飞驼返回成功，已回写', syncFail: '调用失败',
  resultTitle: '飞驼返回结果', timelineTitle: '轨迹时间线', noTrack: '未查询到轨迹数据',
  time: '时间', event: '事件', flight: '航班', location: '地点', type: '类型', esti: '预计', actual: '实际',
  close: '关闭',
}
const EN: typeof ZH = {
  businessNumber: 'AWB No.', carrier: 'Carrier', carrierCode: 'Carrier Code', carrierName: 'Carrier Name',
  cargo: 'Cargo (pcs/wt/vol)', pieces: 'Pieces', weight: 'Weight(kg)', volume: 'Volume(m³)',
  route: 'Origin → Destination', origin: 'Origin', destination: 'Destination',
  originCode: 'Origin Code', originName: 'Origin Name', destCode: 'Dest Code', destName: 'Dest Name',
  status: 'Status', statusComplete: 'Completed', statusProcess: 'In Progress',
  direct: 'Direct/Transship', directFilter: 'Direct?', directYes: 'Direct', directNo: 'Transship',
  etd: 'ETD', eta: 'ETA', ata: 'ATA', currentStatus: 'Current Status',
  url: 'Details URL', remark: 'Remark', sn: 'No.',
  modifier: 'Modified By', modifytime: 'Modified At', operation: 'Actions',
  create: 'New', createTitle: 'New Air Shipment', editTitle: 'Edit Air Shipment',
  needAwb: 'Please enter AWB No.', createSuccess: 'Created', editSuccess: 'Saved', deleteSuccess: 'Deleted',
  deleteConfirm: 'Delete shipment {no}?',
  syncAction: 'Query Flytower', syncOk: 'Flytower data saved', syncFail: 'Query failed',
  resultTitle: 'Flytower Result', timelineTitle: 'Timeline', noTrack: 'No tracking data',
  time: 'Time', event: 'Event', flight: 'Flight', location: 'Location', type: 'Type', esti: 'Est.', actual: 'Actual',
  close: 'Close',
}
const L = computed(() => (locale.value === 'zhCN' ? ZH : EN))

const filters = reactive<any>({
  business_number: '', carrier_code: '', status: '', is_direct: '', origin: '', dest: '',
  page: 1, page_size: 20,
})
const rows = ref<any[]>([])
const total = ref(0)
const loading = ref(false)

const formVisible = ref(false)
const editingId = ref<number | null>(null)
const saving = ref(false)
const form = reactive<any>({})

const syncingId = ref<number | null>(null)
const resultVisible = ref(false)
const resultView = ref<any>(null)

function fmtDateTime(v: any) {
  if (!v) return ''
  return String(v).replace('T', ' ').slice(0, 19)
}
function carrierText(row: any) {
  const name = row.carrier_name || ''
  const code = row.carrier_code || ''
  if (name && code) return `${name} (${code})`
  return name || code || '—'
}
function routeText(row: any) {
  const o = [row.origin_code, row.origin_name].filter(Boolean).join(' ')
  const d = [row.dest_code, row.dest_name].filter(Boolean).join(' ')
  if (!o && !d) return '—'
  return `${o || '—'} → ${d || '—'}`
}
function statusText(s: string) {
  if (s === 'COMPLETE') return L.value.statusComplete
  if (s === 'PROCESS') return L.value.statusProcess
  return s || '—'
}
function statusType(s: string) {
  return s === 'COMPLETE' ? 'success' : (s === 'PROCESS' ? 'warning' : 'info')
}
function directText(v: any) {
  if (v === 1 || v === '1') return L.value.directYes
  if (v === 0 || v === '0') return L.value.directNo
  return '—'
}

async function loadData() {
  loading.value = true
  try {
    const params: any = {}
    Object.keys(filters).forEach(k => {
      if (filters[k] !== '' && filters[k] !== null && filters[k] !== undefined) params[k] = filters[k]
    })
    const res: any = await api.get('/air-shipments', { params })
    rows.value = res.items || []
    total.value = res.total || 0
  } catch (e: any) {
    rows.value = []
    total.value = 0
    ElMessage.error(e?.response?.data?.detail || e?.message || '加载失败')
  } finally {
    loading.value = false
  }
}
function onSearch() { filters.page = 1; loadData() }
function resetFilters() {
  Object.assign(filters, {
    business_number: '', carrier_code: '', status: '', is_direct: '', origin: '', dest: '', page: 1,
  })
  loadData()
}

function openCreate() {
  editingId.value = null
  Object.keys(form).forEach(k => delete form[k])
  formVisible.value = true
}
function openEdit(row: any) {
  editingId.value = row.id
  Object.keys(form).forEach(k => delete form[k])
  Object.assign(form, row)
  formVisible.value = true
}
async function submitForm() {
  if (!form.business_number) { ElMessage.warning(L.value.needAwb); return }
  saving.value = true
  try {
    const payload = { ...form }
    // 剔除只读字段
    ;['id', 'flag', 'creator', 'createtime', 'modifier', 'modifytime'].forEach(k => delete payload[k])
    if (editingId.value) {
      await api.put(`/air-shipments/${editingId.value}`, payload)
      ElMessage.success(L.value.editSuccess)
    } else {
      await api.post('/air-shipments', payload)
      ElMessage.success(L.value.createSuccess)
    }
    formVisible.value = false
    loadData()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || e?.message || '保存失败')
  } finally {
    saving.value = false
  }
}
async function syncRow(row: any) {
  syncingId.value = row.id
  try {
    const res: any = await api.post(`/air-shipments/${row.id}/sync`)
    if (res && res.success) {
      ElMessage.success(L.value.syncOk)
      resultView.value = res.view
      resultVisible.value = true
      loadData()
    } else {
      ElMessage.warning((res && res.message) || L.value.syncFail)
    }
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || e?.message || L.value.syncFail)
  } finally {
    syncingId.value = null
  }
}
async function handleDelete(row: any) {
  try {
    await ElMessageBox.confirm(L.value.deleteConfirm.replace('{no}', row.business_number), t('common.tip'), { type: 'warning' })
    await api.delete(`/air-shipments/${row.id}`)
    ElMessage.success(L.value.deleteSuccess)
    loadData()
  } catch (e) { /* 取消 */ }
}

onMounted(loadData)
</script>

<style scoped>
.container-filter { padding: 4px 4px 0; }
.filter-grid {
  display: grid;
  grid-template-columns: repeat(6, minmax(0, 1fr));
  gap: 10px 14px;
  align-items: end;
}
@media (max-width: 1200px) { .filter-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); } }
@media (max-width: 760px) { .filter-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
.filter-item { display: flex; flex-direction: column; gap: 4px; min-width: 0; }
.filter-item :deep(.el-select),
.filter-item :deep(.el-input) { width: 100%; }
.filter-label { font-size: 12px; color: var(--el-text-color-secondary, #909399); }
.filter-actions { display: flex; gap: 8px; align-items: flex-end; }
.mono { font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }
.op-link { margin-left: 8px; }
.toolbar-right { margin-left: auto; font-size: 13px; color: var(--el-text-color-secondary, #909399); }
.result-desc { margin-bottom: 12px; }
.result-section-title { font-size: 14px; font-weight: 600; margin: 6px 0 10px; color: var(--el-text-color-primary, #303133); }
</style>
