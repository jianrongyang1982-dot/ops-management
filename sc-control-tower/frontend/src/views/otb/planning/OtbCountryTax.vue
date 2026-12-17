<template>
  <div class="list-page">
    <div class="search-card">
      <el-form @submit.prevent>
        <div class="search-grid search-grid-2">
          <el-form-item :label="t('otbPlan.tax.colCountry')">
            <el-select v-model="filterCountry" clearable filterable :placeholder="t('otbPlan.common.all')" @change="applyFilter">
              <el-option v-for="o in countryOpts" :key="o.value" :label="o.label" :value="o.value" />
            </el-select>
          </el-form-item>
          <el-form-item :label="t('otbPlan.common.status')">
            <el-select v-model="filterStatus" clearable :placeholder="t('otbPlan.common.all')" @change="applyFilter">
              <el-option :label="t('otbPlan.common.enabled')" :value="1" />
              <el-option :label="t('otbPlan.common.disabled')" :value="0" />
            </el-select>
          </el-form-item>
        </div>
      </el-form>
      <div class="search-card-actions">
        <el-button @click="reset"><el-icon><RefreshRight /></el-icon> {{ t('otbPlan.common.reset') }}</el-button>
        <el-button v-action="'query'" type="primary" @click="applyFilter"><el-icon><Search /></el-icon> {{ t('otbPlan.common.search') }}</el-button>
      </div>
    </div>

    <div class="table-card">
      <div class="table-toolbar">
        <div class="table-toolbar-left">
          <el-button v-action="'create'" type="primary" @click="openCreate"><el-icon><Plus /></el-icon> {{ t('otbPlan.common.add') }}</el-button>
          <el-button v-action="'export'" @click="exportData"><el-icon><Download /></el-icon> {{ t('otbPlan.common.export') }}</el-button>
        </div>
        <div class="table-toolbar-right">
          <span class="muted">{{ t('otbPlan.tax.tip') }}</span>
        </div>
      </div>

      <div class="table-flex">
        <el-table :data="filtered" v-loading="loading" border stripe size="small" height="100%">
          <el-table-column type="index" :label="t('otbPlan.common.seq')" width="60" align="center" />
          <el-table-column prop="country" :label="t('otbPlan.tax.colCountry')" min-width="140">
            <template #default="{ row }">
              <span>{{ nameOf('country', row.country) }}</span>
              <span class="code-tag">{{ row.country }}</span>
            </template>
          </el-table-column>
          <el-table-column prop="currency" :label="t('otbPlan.tax.colCur')" width="120" align="center" />
          <el-table-column prop="tax_rate" :label="t('otbPlan.tax.colRate')" width="160" align="right">
            <template #default="{ row }">
              <span class="rate">{{ Number(row.tax_rate ?? 0).toFixed(2) }}</span>
            </template>
          </el-table-column>
          <el-table-column prop="status" :label="t('otbPlan.common.status')" width="120" align="center">
            <template #default="{ row }">
              <el-tag size="small" :type="row.status === 1 ? 'success' : 'info'">
                {{ row.status === 1 ? t('otbPlan.common.enabled') : t('otbPlan.common.disabled') }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column :label="t('otbPlan.common.creator')" width="140">
            <template #default="{ row }">{{ row.creator || '—' }}</template>
          </el-table-column>
          <el-table-column prop="createtime" :label="t('otbPlan.common.createTime')" width="170">
            <template #default="{ row }">{{ timeOf(row.createtime) }}</template>
          </el-table-column>
          <el-table-column prop="modifier" :label="t('otbPlan.common.modifier')" width="140">
            <template #default="{ row }">{{ row.modifier || '—' }}</template>
          </el-table-column>
          <el-table-column prop="modifytime" :label="t('otbPlan.common.modifyTime')" min-width="180">
            <template #default="{ row }">{{ timeOf(row.modifytime) }}</template>
          </el-table-column>
          <el-table-column :label="t('otbPlan.common.operation')" width="120" fixed="right" align="center">
            <template #default="{ row }">
              <el-button link class="op-btn" @click="openEdit(row)"><el-icon><EditPen /></el-icon></el-button>
              <el-button link class="op-btn is-del" @click="del(row)"><el-icon><Delete /></el-icon></el-button>
            </template>
          </el-table-column>
        </el-table>
      </div>
    </div>

    <el-dialog v-model="dialogVisible" :title="editing ? t('otbPlan.tax.editTitle') : t('otbPlan.tax.addTitle')" width="480px" destroy-on-close>
      <el-form :model="form" label-width="100px">
        <el-form-item :label="t('otbPlan.tax.fldCountry')" required>
          <el-select v-model="form.country" filterable :disabled="editing" :placeholder="t('otbPlan.tax.phSelectCountry')" style="width: 100%">
            <el-option v-for="o in countryOpts" :key="o.value" :label="o.label" :value="o.value" />
          </el-select>
        </el-form-item>
        <el-form-item :label="t('otbPlan.tax.fldCur')">
          <el-select v-model="form.currency" filterable allow-create :placeholder="t('otbPlan.tax.phCur')" style="width: 100%">
            <el-option v-for="c in CURRENCIES" :key="c" :label="c" :value="c" />
          </el-select>
        </el-form-item>
        <el-form-item :label="t('otbPlan.tax.fldRate')" required>
          <el-input-number v-model="form.tax_rate" :precision="2" :step="0.5" :min="0" :max="100" style="width: 100%" />
        </el-form-item>
        <el-form-item :label="t('otbPlan.common.status')">
          <el-radio-group v-model="form.status">
            <el-radio :value="1">{{ t('otbPlan.common.enabled') }}</el-radio>
            <el-radio :value="0">{{ t('otbPlan.common.disabled') }}</el-radio>
          </el-radio-group>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">{{ t('otbPlan.common.cancel') }}</el-button>
        <el-button v-action="'save'" type="primary" :loading="saving" @click="save">{{ t('otbPlan.common.save') }}</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Download, EditPen, Delete, Search, RefreshRight } from '@element-plus/icons-vue'
import { otbPlanningApi, downloadBlob } from '../../../api/otbPlanning'

const { t } = useI18n()

const rows = ref<any[]>([])
const loading = ref(false)
const saving = ref(false)
const dialogVisible = ref(false)
const editing = ref(false)
const lookups = ref<Record<string, Record<string, string>>>({})

const filterCountry = ref('')
const filterStatus = ref<number | undefined>(undefined)

const CURRENCIES = ['AED', 'SAR', 'OMR', 'BHD', 'KWD', 'QAR', 'USD', 'EUR', 'CNY']

const form = ref<any>({ country: '', currency: 'AED', tax_rate: 5, status: 1 })

/** 时间戳统一显示为 YYYY-MM-DD HH:mm:ss */
function timeOf(v: any) {
  if (!v) return '—'
  const s = String(v).replace('T', ' ')
  return s.length >= 19 ? s.slice(0, 19) : s.slice(0, 16)
}

/** 编码 → 名称；字典缺失时原样返回编码 */
function nameOf(field: string, code: any): string {
  if (code === null || code === undefined || code === '') return '—'
  const hit = lookups.value[field]?.[String(code)]
  return hit || String(code)
}

/** 国家下拉：与主数据字典同源 */
const countryOpts = computed(() => {
  const map = lookups.value.country || {}
  return Object.entries(map)
    .map(([value, label]) => ({ value, label: `${label}` }))
    .sort((a, b) => a.label.localeCompare(b.label))
})

const filtered = computed(() => {
  const { country, status } = applied.value
  return rows.value.filter((r) => {
    if (country && String(r.country) !== country) return false
    if (status !== undefined && status !== null && Number(r.status) !== status) return false
    return true
  })
})

const applied = ref({ country: '', status: undefined as number | undefined })
function applyFilter() {
  applied.value = { country: filterCountry.value, status: filterStatus.value }
}
function reset() {
  filterCountry.value = ''
  filterStatus.value = undefined
  applied.value = { country: '', status: undefined }
}

async function loadLookups() {
  try {
    const res = await otbPlanningApi.shopLookups()
    lookups.value = res.lookups || {}
  } catch { lookups.value = {} }
}

async function loadData() {
  loading.value = true
  try {
    const res = await otbPlanningApi.taxList()
    rows.value = res.items || []
  } finally { loading.value = false }
}

function openCreate() {
  editing.value = false
  form.value = { country: '', currency: 'AED', tax_rate: 5, status: 1 }
  dialogVisible.value = true
}

function openEdit(row: any) {
  editing.value = true
  form.value = { ...row, tax_rate: Number(row.tax_rate ?? 0), status: Number(row.status ?? 1) }
  dialogVisible.value = true
}

async function save() {
  if (!form.value.country) { ElMessage.warning(t('otbPlan.tax.msgCountry')); return }
  if (form.value.tax_rate === null || form.value.tax_rate === undefined) { ElMessage.warning(t('otbPlan.tax.msgRate')); return }
  saving.value = true
  try {
    const data = {
      country: form.value.country,
      currency: form.value.currency || 'AED',
      tax_rate: form.value.tax_rate,
      status: form.value.status,
    }
    if (editing.value) await otbPlanningApi.taxUpdate(form.value.id, data)
    else await otbPlanningApi.taxCreate(data)
    ElMessage.success(t('otbPlan.common.saveOk'))
    dialogVisible.value = false
    await loadData()
  } catch (e: any) {
    // 后端对重复国家返回 400，提示原样透出
    ElMessage.error(e?.response?.data?.detail || e?.message || t('otbPlan.common.saveFail'))
  } finally { saving.value = false }
}

async function del(row: any) {
  await ElMessageBox.confirm(
    t('otbPlan.tax.delConfirm', { name: nameOf('country', row.country) }), t('otbPlan.common.tip'), { type: 'warning' },
  )
  await otbPlanningApi.taxDelete(row.id)
  ElMessage.success(t('otbPlan.common.deleted'))
  await loadData()
}

async function exportData() {
  const blob = await otbPlanningApi.taxExport()
  downloadBlob(blob, t('otbPlan.tax.exportFileName'))
}

onMounted(async () => {
  await loadLookups()
  await loadData()
})
</script>

<style scoped>
.muted { color: var(--el-text-color-secondary); font-size: 12px; }
/* 仅两个查询条件时按两列铺开，避免右侧大片空白 */
.search-grid-2 { grid-template-columns: repeat(2, minmax(0, 1fr)); max-width: 560px; }
@media (max-width: 900px) { .search-grid-2 { grid-template-columns: minmax(0, 1fr); max-width: none; } }
.code-tag {
  margin-left: 6px;
  padding: 0 5px;
  font-size: 11px;
  color: var(--el-text-color-secondary);
  background: var(--el-fill-color-light);
  border-radius: 3px;
}
.rate { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-weight: 600; }
</style>
