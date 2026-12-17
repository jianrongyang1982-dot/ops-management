<template>
  <div class="list-page">
    <div class="search-card">
      <el-form @submit.prevent>
        <div class="search-grid search-grid-2">
          <el-form-item :label="t('otbPlan.common.fiscalYear')">
            <el-select v-model="filterYear" clearable :placeholder="t('otbPlan.common.all')" @change="applyFilter">
              <el-option v-for="y in FISCAL_YEARS" :key="y" :label="y" :value="y" />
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
          <span class="muted">{{ t('otbPlan.param.tip') }}</span>
        </div>
      </div>

      <div class="table-flex">
        <el-table :data="filtered" v-loading="loading" border stripe size="small" height="100%">
          <el-table-column type="index" :label="t('otbPlan.common.seq')" width="60" align="center" />
          <el-table-column prop="fiscal_year" :label="t('otbPlan.common.fiscalYear')" width="130" align="center" />
          <el-table-column prop="bu_code" :label="t('otbPlan.common.bu')" min-width="160">
            <template #default="{ row }">
              <span v-if="row.bu_code">{{ row.bu_code }} {{ buName(row.bu_code) }}</span>
              <el-tag v-else size="small" type="info">{{ t('otbPlan.common.global') }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="sellthrough_rate" :label="t('otbPlan.param.colSell')" width="140" align="right">
            <template #default="{ row }">
              <span class="rate">{{ Number(row.sellthrough_rate ?? 0).toFixed(2) }}</span>
            </template>
          </el-table-column>
          <el-table-column prop="discount_rate" :label="t('otbPlan.param.colDisc')" width="140" align="right">
            <template #default="{ row }">
              <span class="rate">{{ Number(row.discount_rate ?? 0).toFixed(2) }}</span>
            </template>
          </el-table-column>
          <el-table-column prop="remark" :label="t('otbPlan.common.remark')" min-width="150">
            <template #default="{ row }">{{ row.remark || '—' }}</template>
          </el-table-column>
          <el-table-column prop="status" :label="t('otbPlan.common.status')" width="100" align="center">
            <template #default="{ row }">
              <el-tag size="small" :type="Number(row.status) === 1 ? 'success' : 'info'">
                {{ Number(row.status) === 1 ? t('otbPlan.common.enabled') : t('otbPlan.common.disabled') }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column :label="t('otbPlan.common.creator')" width="120">
            <template #default="{ row }">{{ row.creator || '—' }}</template>
          </el-table-column>
          <el-table-column prop="createtime" :label="t('otbPlan.common.createTime')" width="160">
            <template #default="{ row }">{{ timeOf(row.createtime) }}</template>
          </el-table-column>
          <el-table-column :label="t('otbPlan.common.operation')" width="110" fixed="right" align="center">
            <template #default="{ row }">
              <el-button link class="op-btn" @click="openEdit(row)"><el-icon><EditPen /></el-icon></el-button>
              <el-button link class="op-btn is-del" @click="del(row)"><el-icon><Delete /></el-icon></el-button>
            </template>
          </el-table-column>
        </el-table>
      </div>
    </div>

    <el-dialog v-model="dialogVisible" :title="editing ? t('otbPlan.param.editTitle') : t('otbPlan.param.addTitle')" width="480px" destroy-on-close>
      <el-form :model="form" label-width="100px">
        <el-form-item :label="t('otbPlan.param.fldYear')" required>
          <el-select v-model="form.fiscal_year" :disabled="editing" :placeholder="t('otbPlan.param.phYear')" style="width: 100%">
            <el-option v-for="y in FISCAL_YEARS" :key="y" :label="y" :value="y" />
          </el-select>
        </el-form-item>
        <el-form-item :label="t('otbPlan.param.fldBu')">
          <el-select v-model="form.bu_code" :disabled="editing" clearable filterable :placeholder="t('otbPlan.param.phBu')" style="width: 100%">
            <el-option v-for="b in buList" :key="b.bu_code" :label="`${b.bu_code} ${b.bu_name || ''}`" :value="b.bu_code" />
          </el-select>
        </el-form-item>
        <el-form-item :label="t('otbPlan.param.fldSell')" required>
          <el-input-number v-model="form.sellthrough_rate" :precision="2" :step="1" :min="0" :max="100" style="width: 100%" />
        </el-form-item>
        <el-form-item :label="t('otbPlan.param.fldDisc')" required>
          <el-input-number v-model="form.discount_rate" :precision="2" :step="1" :min="0" :max="100" style="width: 100%" />
        </el-form-item>
        <el-form-item :label="t('otbPlan.param.fldRemark')">
          <el-input v-model="form.remark" type="textarea" :rows="2" maxlength="255" :placeholder="t('otbPlan.param.phRemark')" />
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
import { FISCAL_YEARS } from './shared'

const { t } = useI18n()

const rows = ref<any[]>([])
const buList = ref<any[]>([])
const loading = ref(false)
const saving = ref(false)
const dialogVisible = ref(false)
const editing = ref(false)

const filterYear = ref('')
const filterStatus = ref<number | undefined>(undefined)
const applied = ref({ year: '', status: undefined as number | undefined })

const form = ref<any>({ fiscal_year: FISCAL_YEARS[0], bu_code: '', sellthrough_rate: 75, discount_rate: 95, remark: '', status: 1 })

function timeOf(v: any) {
  if (!v) return '—'
  const s = String(v).replace('T', ' ')
  return s.length >= 19 ? s.slice(0, 19) : s.slice(0, 16)
}

function buName(code: string) {
  const hit = buList.value.find((b) => b.bu_code === code)
  return hit?.bu_name || ''
}

const filtered = computed(() => {
  const { year, status } = applied.value
  return rows.value.filter((r) => {
    if (year && String(r.fiscal_year) !== year) return false
    if (status !== undefined && status !== null && Number(r.status) !== status) return false
    return true
  })
})

function applyFilter() {
  applied.value = { year: filterYear.value, status: filterStatus.value }
}
function reset() {
  filterYear.value = ''
  filterStatus.value = undefined
  applied.value = { year: '', status: undefined }
}

async function loadBu() {
  try {
    const res = await otbPlanningApi.buOptions()
    buList.value = res.items || []
  } catch { buList.value = [] }
}

async function loadData() {
  loading.value = true
  try {
    const res = await otbPlanningApi.paramList()
    rows.value = res.items || []
  } finally { loading.value = false }
}

function openCreate() {
  editing.value = false
  form.value = { fiscal_year: FISCAL_YEARS[0], bu_code: '', sellthrough_rate: 75, discount_rate: 95, remark: '', status: 1 }
  dialogVisible.value = true
}

function openEdit(row: any) {
  editing.value = true
  form.value = {
    ...row,
    sellthrough_rate: Number(row.sellthrough_rate ?? 75),
    discount_rate: Number(row.discount_rate ?? 95),
    status: Number(row.status ?? 1),
  }
  dialogVisible.value = true
}

async function save() {
  if (!form.value.fiscal_year) { ElMessage.warning(t('otbPlan.param.msgYear')); return }
  if (form.value.sellthrough_rate === null || form.value.sellthrough_rate === undefined) { ElMessage.warning(t('otbPlan.param.msgSell')); return }
  if (form.value.discount_rate === null || form.value.discount_rate === undefined) { ElMessage.warning(t('otbPlan.param.msgDisc')); return }
  saving.value = true
  try {
    const data = {
      fiscal_year: form.value.fiscal_year,
      bu_code: form.value.bu_code || '',
      sellthrough_rate: form.value.sellthrough_rate,
      discount_rate: form.value.discount_rate,
      remark: form.value.remark || '',
      status: form.value.status,
    }
    if (editing.value) await otbPlanningApi.paramUpdate(form.value.id, data)
    else await otbPlanningApi.paramCreate(data)
    ElMessage.success(t('otbPlan.common.saveOk'))
    dialogVisible.value = false
    await loadData()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || e?.message || t('otbPlan.common.saveFail'))
  } finally { saving.value = false }
}

async function del(row: any) {
  await ElMessageBox.confirm(t('otbPlan.param.delConfirm', { year: row.fiscal_year, bu: row.bu_code || t('otbPlan.common.global') }), t('otbPlan.common.tip'), { type: 'warning' })
  await otbPlanningApi.paramDelete(row.id)
  ElMessage.success(t('otbPlan.common.deleted'))
  await loadData()
}

async function exportData() {
  const blob = await otbPlanningApi.paramExport()
  downloadBlob(blob, t('otbPlan.param.exportFileName'))
}

onMounted(async () => {
  await loadBu()
  await loadData()
})
</script>

<style scoped>
.muted { color: var(--el-text-color-secondary); font-size: 12px; }
.search-grid-2 { grid-template-columns: repeat(2, minmax(0, 1fr)); max-width: 560px; }
@media (max-width: 900px) { .search-grid-2 { grid-template-columns: minmax(0, 1fr); max-width: none; } }
.rate { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-weight: 600; }
</style>
