<template>
  <div class="list-page">
    <div class="search-card">
      <el-form :inline="true" @submit.prevent>
        <el-form-item :label="t('otbPlan.common.fiscalYear')">
          <el-select v-model="fiscalYear" style="width: 130px" @change="loadData">
            <el-option v-for="y in FISCAL_YEARS" :key="y" :label="y" :value="y" />
          </el-select>
        </el-form-item>
        <el-form-item :label="t('otbPlan.salesTarget.colCountry')">
          <el-select v-model="filterCountry" clearable filterable :placeholder="t('otbPlan.common.all')" style="width: 180px">
            <el-option v-for="o in countryOpts" :key="o.value" :label="o.label" :value="o.value" />
          </el-select>
        </el-form-item>
        <el-form-item :label="t('otbPlan.salesTarget.colBrand')">
          <el-select v-model="filterBrand" clearable filterable :placeholder="t('otbPlan.common.all')" style="width: 160px">
            <el-option v-for="o in brandOpts" :key="o.value" :label="o.label" :value="o.value" />
          </el-select>
        </el-form-item>
      </el-form>
      <div class="search-card-actions">
        <el-button :loading="loading" @click="loadData"><el-icon><Refresh /></el-icon> {{ t('otbPlan.common.refresh') }}</el-button>
      </div>
    </div>

    <div class="table-card">
      <div class="table-toolbar">
        <div class="table-toolbar-left">
          <el-button v-action="'import'" type="primary" @click="openImport"><el-icon><Upload /></el-icon> {{ t('otbPlan.salesTarget.btnImport') }}</el-button>
          <el-button v-action="'export'" @click="exportData"><el-icon><Download /></el-icon> {{ t('otbPlan.common.export') }}</el-button>
          <el-button v-action="'country_tax'" @click="openTax"><el-icon><Setting /></el-icon> {{ t('otbPlan.salesTarget.btnCountryTax') }}</el-button>
          <el-button v-action="'confirm'" type="success" :loading="acting" @click="confirmAll"><el-icon><Select /></el-icon> {{ t('otbPlan.common.confirm') }}</el-button>
          <el-button v-action="'gen_total'" type="warning" :loading="acting" @click="generateTotal"><el-icon><Promotion /></el-icon> {{ t('otbPlan.salesTarget.btnGenTotal') }}</el-button>
        </div>
        <div class="table-toolbar-right">
          <span class="legend-tag legend-untaxed">{{ t('otbPlan.salesTarget.legendUntaxed') }}</span>
        </div>
      </div>

      <div class="amount-legend">
        <span class="legend-note">{{ t('otbPlan.salesTarget.note') }}</span>
      </div>

      <div class="table-flex">
        <el-table
          :data="filtered" v-loading="loading" border stripe size="small" height="100%"
          show-summary :summary-method="summaryMethod"
        >
          <el-table-column type="index" :label="t('otbPlan.common.seq')" width="60" align="center" fixed />
          <el-table-column prop="country_name" :label="t('otbPlan.salesTarget.colCountry')" width="120" fixed show-overflow-tooltip>
            <template #default="{ row }">
              <span>{{ row.country_name || row.country || '—' }}</span>
              <div v-if="row.country" class="code-tag">{{ row.country }}</div>
            </template>
          </el-table-column>
          <el-table-column prop="brand_name" :label="t('otbPlan.salesTarget.colBrand')" width="120" fixed show-overflow-tooltip>
            <template #default="{ row }"><span>{{ row.brand_name || row.brand || '—' }}</span></template>
          </el-table-column>
          <el-table-column prop="src_currency" :label="t('otbPlan.salesTarget.colCurrency')" width="80" />
          <!-- 每月仅未税原币：手工导入且未确认时可编辑，其余锁定 -->
          <el-table-column
            v-for="(m, i) in MONTHS" :key="m" :label="m" :prop="`m${i + 1}`"
            width="128" align="right" label-class-name="col-untaxed"
          >
            <template #default="{ row }">
              <el-input-number
                v-if="editable(row)"
                :model-value="Number(row[`m${i + 1}`] || 0)"
                :controls="false" :precision="AMOUNT_DIGITS" size="small" style="width: 100%"
                @change="(v: number | undefined) => editCell(row, `m${i + 1}`, v)"
              />
              <span v-else class="readonly-sub" :title="lockReason(row)">{{ fmt3(row[`m${i + 1}`]) }}</span>
            </template>
          </el-table-column>
          <el-table-column :label="t('otbPlan.salesTarget.colAnnual')" prop="annual_untaxed" width="165" align="right" fixed="right" label-class-name="col-untaxed">
            <template #default="{ row }"><b class="untaxed-text">{{ fmt3(annualUntaxed(row)) }}</b></template>
          </el-table-column>
          <el-table-column :label="t('otbPlan.common.status')" width="120" align="center" fixed="right">
            <template #default="{ row }">
              <el-tag size="small" :type="row.status === 'confirmed' ? 'success' : 'warning'">
                {{ row.status === 'confirmed' ? t('otbPlan.salesTarget.confirmed') : t('otbPlan.common.draft') }}
              </el-tag>
              <div class="source-sub" :title="lockReason(row)">{{ sourceText(row) }}</div>
            </template>
          </el-table-column>
        </el-table>
      </div>

      <div class="totals">
        <span class="total-untaxed">{{ t('otbPlan.salesTarget.totalUntaxed') }}</span>
        <span v-for="(v, cur) in untaxedByCurrency" :key="cur" class="total-untaxed"><b>{{ cur }} {{ fmt3(v) }}</b></span>
        <span class="muted">　{{ t('otbPlan.salesTarget.totalRows', { n: filtered.length }) }}</span>
        <span class="totals-flow">{{ t('otbPlan.salesTarget.flow') }}</span>
      </div>
    </div>

    <el-dialog v-model="importVisible" :title="t('otbPlan.salesTarget.importTitle')" width="560px">
      <div class="import-tip">
        {{ t('otbPlan.salesTarget.importTip1') }}<br />
        {{ t('otbPlan.salesTarget.importTip2') }}
      </div>
      <el-upload drag :auto-upload="false" :limit="1" accept=".xlsx,.xlsm" :on-change="onFileChange" :file-list="[]">
        <el-icon class="el-icon--upload"><UploadFilled /></el-icon>
        <div class="el-upload__text">{{ t('otbPlan.common.uploadDrag') }} <em>{{ t('otbPlan.common.uploadClick') }}</em></div>
      </el-upload>
      <template #footer>
        <el-button @click="importVisible = false">{{ t('otbPlan.common.cancel') }}</el-button>
        <el-button v-action="'start_import'" type="primary" :loading="importing" @click="submitImport">{{ t('otbPlan.common.startImport') }}</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="taxVisible" :title="t('otbPlan.salesTarget.taxTitle')" width="560px">
      <el-table :data="taxRows" border size="small">
        <el-table-column prop="country" :label="t('otbPlan.salesTarget.colTaxCountry')" width="140" />
        <el-table-column prop="currency" :label="t('otbPlan.salesTarget.colTaxCurrency')" width="100" />
        <el-table-column :label="t('otbPlan.salesTarget.colTaxRate')" width="160">
          <template #default="{ row }">
            <el-input-number
              :model-value="Number(row.tax_rate || 0)" :precision="2" :min="0" :max="100"
              :controls="false" size="small" style="width: 100%"
              @change="(v: number | undefined) => saveTax(row, v)"
            />
          </template>
        </el-table-column>
      </el-table>
      <template #footer><el-button @click="taxVisible = false">{{ t('otbPlan.common.close') }}</el-button></template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Refresh, Upload, Download, Setting, Select, Promotion, UploadFilled } from '@element-plus/icons-vue'
import { otbPlanningApi, downloadBlob } from '../../../api/otbPlanning'
import { FISCAL_YEARS, MONTHS, fmt3, AMOUNT_DIGITS, rawFile } from './shared'

const { t } = useI18n()

const fiscalYear = ref(FISCAL_YEARS[0])
const filterCountry = ref('')
const filterBrand = ref('')
const rows = ref<any[]>([])
const loading = ref(false)
const acting = ref(false)
const importing = ref(false)
const importVisible = ref(false)
const importFile = ref<File | null>(null)
const taxVisible = ref(false)
const taxRows = ref<any[]>([])

/** 国家下拉选项：名称（编码），从当前财年行聚合 */
const countryOpts = computed(() => {
  const map = new Map<string, string>()
  rows.value.forEach((r) => {
    const c = String(r.country || '')
    if (c && !map.has(c)) map.set(c, String(r.country_name || c))
  })
  return [...map].map(([value, label]) => ({ value, label: `${label}（${value}）` }))
})

/** 品牌下拉选项：品牌名称，从当前财年行聚合 */
const brandOpts = computed(() => {
  const map = new Map<string, string>()
  rows.value.forEach((r) => {
    const b = String(r.brand || '')
    if (b && !map.has(b)) map.set(b, String(r.brand_name || b))
  })
  return [...map].map(([value, label]) => ({ value, label }))
})

const filtered = computed(() => rows.value
  .filter((r) => !filterCountry.value || String(r.country || '') === filterCountry.value)
  .filter((r) => !filterBrand.value || String(r.brand || '') === filterBrand.value))

/** 仅手工导入（source=manual）且未确认的数据允许改月值 */
function editable(row: any): boolean {
  return row.source === 'manual' && row.status !== 'confirmed'
}
function sourceText(row: any): string {
  return row.source === 'manual' ? t('otbPlan.salesTarget.sourceManual') : t('otbPlan.salesTarget.sourceGenerated')
}
function lockReason(row: any): string {
  if (row.status === 'confirmed') return t('otbPlan.salesTarget.lockConfirmed')
  if (row.source !== 'manual') return t('otbPlan.salesTarget.lockGenerated')
  return t('otbPlan.salesTarget.lockManual')
}

/** 单国家年度未税额（原币）= 12 个月未税之和 */
function annualUntaxed(row: any): number {
  let sum = 0
  for (let i = 1; i <= 12; i++) sum += Number(row[`m${i}`] || 0)
  return sum
}

/** 表格底部汇总行：每月未税合计、年度未税合计 */
function summaryMethod({ columns, data }: { columns: any[]; data: any[] }) {
  return columns.map((col) => {
    // 合计标签放在「国家」列，与 fixed 列重排无关
    const prop = String(col.property || '')
    if (prop === 'country_name') return t('otbPlan.salesTarget.subtotal')
    if (/^m(\d{1,2})$/.test(prop)) return fmt3(data.reduce((s, r) => s + Number(r[prop] || 0), 0))
    if (prop === 'annual_untaxed') return fmt3(data.reduce((s, r) => s + annualUntaxed(r), 0))
    return ''
  })
}

/** 未税金额跨币种不能直接相加，合计按币种分组展示 */
const untaxedByCurrency = computed(() => {
  const map: Record<string, number> = {}
  filtered.value.forEach((r) => {
    const cur = String(r.src_currency || '—')
    map[cur] = (map[cur] || 0) + annualUntaxed(r)
  })
  return map
})

async function loadData() {
  loading.value = true
  try {
    const res = await otbPlanningApi.salesStep1(fiscalYear.value)
    rows.value = res.items || []
  } finally { loading.value = false }
}

async function editCell(row: any, field: string, value: number | undefined) {
  if (value === undefined || value === null) return
  if (!editable(row)) { ElMessage.warning(lockReason(row)); return }
  const res = await otbPlanningApi.cell({ id: row.id, field: `country.${field}`, value })
  Object.assign(row, res.row || {})
}

function openImport() {
  importFile.value = null
  importVisible.value = true
}

function onFileChange(file: any) {
  importFile.value = rawFile(file)
}

async function submitImport() {
  if (!importFile.value) { ElMessage.warning(t('otbPlan.salesTarget.msgFile')); return }
  importing.value = true
  try {
    const res = await otbPlanningApi.salesImport(importFile.value, fiscalYear.value)
    ElMessage.success(t('otbPlan.salesTarget.importOk', { n: res.imported }))
    importVisible.value = false
    await loadData()
  } finally { importing.value = false }
}

async function exportData() {
  const blob = await otbPlanningApi.salesExport(fiscalYear.value, filterBrand.value)
  downloadBlob(blob, t('otbPlan.salesTarget.exportFileName', { y: fiscalYear.value }))
}

async function confirmAll() {
  await ElMessageBox.confirm(t('otbPlan.salesTarget.confirmMsg', { year: fiscalYear.value }), t('otbPlan.common.tip'), { type: 'warning' })
  acting.value = true
  try {
    const res = await otbPlanningApi.salesConfirm(fiscalYear.value)
    ElMessage.success(t('otbPlan.salesTarget.confirmOk', { n: res.confirmed }))
    await loadData()
  } finally { acting.value = false }
}

async function generateTotal() {
  acting.value = true
  try {
    const res = await otbPlanningApi.salesGenerateTotal(fiscalYear.value)
    ElMessage.success(t('otbPlan.salesTarget.genOk', { n: res.generated, c: res.created }))
  } finally { acting.value = false }
}

async function openTax() {
  const res = await otbPlanningApi.taxList()
  taxRows.value = res.items || []
  taxVisible.value = true
}

async function saveTax(row: any, value: number | undefined) {
  if (value === undefined || value === null) return
  await otbPlanningApi.taxUpdate(row.id, { tax_rate: value })
  row.tax_rate = value
  ElMessage.success(t('otbPlan.salesTarget.taxOk'))
}

onMounted(loadData)
</script>

<style scoped>
.muted { color: var(--el-text-color-secondary); font-size: 12px; }
.totals { padding: 8px 12px; border-top: 1px solid var(--el-border-color-lighter); font-size: 13px; display: flex; align-items: center; gap: 4px; }
.totals-flow { margin-left: auto; color: var(--el-text-color-secondary); font-size: 12px; }
.import-tip { font-size: 12px; color: var(--el-text-color-secondary); line-height: 1.8; margin-bottom: 10px; }

/* 未税图例 */
.legend-tag {
  display: inline-flex; align-items: center; gap: 5px;
  font-size: 12px; padding: 3px 9px; border-radius: 4px; line-height: 1.4;
}
.legend-tag::before { content: ''; width: 8px; height: 8px; border-radius: 2px; flex: 0 0 8px; }
.legend-untaxed { color: #0f766e; background: #f0fdfa; border: 1px solid #99f6e4; }
.legend-untaxed::before { background: #14b8a6; }
.amount-legend { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; padding: 6px 2px 8px; font-size: 12px; }
.legend-note { color: var(--el-text-color-secondary); }

:deep(.el-table__header th.col-untaxed) { background: #f0fdfa !important; color: #0f766e; font-weight: 600; }
:deep(.el-table__header th.col-untaxed .cell) { color: inherit; }

/* 锁定态显示纯文本 */
.dual-cell { display: flex; flex-direction: column; align-items: stretch; gap: 2px; padding: 2px 0; }
.readonly-sub {
  display: block; text-align: right; line-height: 24px; padding: 0 4px;
  color: var(--el-text-color-regular); font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
}
.source-sub { font-size: 11px; color: var(--el-text-color-secondary); margin-top: 2px; }
.code-tag { font-size: 11px; color: var(--el-text-color-secondary); }
.untaxed-text { color: #0f766e; }
.total-untaxed { color: #0f766e; }

/* 汇总行 */
:deep(.el-table__footer .sum-cell) { display: flex; flex-direction: column; align-items: flex-end; gap: 2px; line-height: 16px; }
:deep(.el-table__footer .sum-untaxed) { color: #0f766e; font-weight: 600; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; }
:deep(.el-table__footer ) { color: #b45309; font-size: 11px; background: #fffbeb; border-radius: 3px; padding: 0 4px; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; }
:deep(.el-table__footer td) { background: #f8fafc !important; }
</style>
