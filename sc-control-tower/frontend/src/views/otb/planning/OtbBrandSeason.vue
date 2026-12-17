<template>
  <div class="list-page">
    <div class="search-card">
      <el-form :inline="true" @submit.prevent>
        <el-form-item :label="t('otbPlan.common.fiscalYear')">
          <el-select v-model="qFiscalYear" clearable :placeholder="t('otbPlan.common.all')" style="width: 130px" @change="loadData">
            <el-option v-for="y in FISCAL_YEARS" :key="y" :label="y" :value="y" />
          </el-select>
        </el-form-item>
        <el-form-item :label="t('otbPlan.brandSeason.colBrand')">
          <el-select v-model="qBrandCode" clearable filterable :placeholder="t('otbPlan.common.all')" style="width: 220px" @change="loadData">
            <el-option v-for="b in brandList" :key="b.brand_code" :label="`${b.brand_code} ${b.brand_name}`" :value="b.brand_code" />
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
          <el-button v-action="'create'" type="primary" @click="openCreate"><el-icon><Plus /></el-icon> {{ t('otbPlan.brandSeason.addTitle') }}</el-button>
        </div>
        <div class="table-toolbar-right">
          <span class="muted">{{ t('otbPlan.brandSeason.tip') }}</span>
        </div>
      </div>

      <div class="table-flex">
        <el-table :data="rows" v-loading="loading" border stripe size="small" height="100%">
          <el-table-column type="index" :label="t('otbPlan.common.seq')" width="56" align="center" />
          <el-table-column prop="brand_code" :label="t('otbPlan.brandSeason.colBrandCode')" width="120" />
          <el-table-column prop="brand_name" :label="t('otbPlan.brandSeason.colBrandName')" width="160" show-overflow-tooltip />
          <el-table-column prop="fiscal_year" :label="t('otbPlan.brandSeason.colYear')" width="110" />
          <el-table-column prop="season_code" :label="t('otbPlan.brandSeason.colSeason')" width="110" align="center" />
          <el-table-column prop="season_year" :label="t('otbPlan.brandSeason.colSeasonYear')" width="130" />
          <el-table-column prop="start_date" :label="t('otbPlan.brandSeason.colStart')" width="130">
            <template #default="{ row }">{{ dateOf(row.start_date) }}</template>
          </el-table-column>
          <el-table-column prop="end_date" :label="t('otbPlan.brandSeason.colEnd')" width="130">
            <template #default="{ row }">{{ dateOf(row.end_date) }}</template>
          </el-table-column>
          <el-table-column prop="sort_no" :label="t('otbPlan.brandSeason.colSort')" width="80" align="center" />
          <el-table-column prop="creator" :label="t('otbPlan.common.creator')" width="120">
            <template #default="{ row }">{{ row.creator || '—' }}</template>
          </el-table-column>
          <el-table-column prop="createtime" :label="t('otbPlan.common.createTime')" min-width="170">
            <template #default="{ row }">{{ timeOf(row.createtime) }}</template>
          </el-table-column>
          <el-table-column :label="t('otbPlan.common.operation')" width="110" fixed="right">
            <template #default="{ row }">
              <el-button link class="op-btn" @click="openEdit(row)"><el-icon><EditPen /></el-icon></el-button>
              <el-button link class="op-btn is-del" @click="del(row)"><el-icon><Delete /></el-icon></el-button>
            </template>
          </el-table-column>
        </el-table>
      </div>
    </div>

    <el-dialog v-model="dialogVisible" :title="editing ? t('otbPlan.brandSeason.editTitle') : t('otbPlan.brandSeason.addTitle')" width="520px" destroy-on-close append-to-body>
      <el-form :model="form" label-width="100px">
        <el-form-item :label="t('otbPlan.brandSeason.fldBrand')" required>
          <el-select v-model="form.brand_code" filterable style="width: 100%" @change="onBrandPick">
            <el-option v-for="b in brandList" :key="b.brand_code" :label="`${b.brand_code} ${b.brand_name}`" :value="b.brand_code" />
          </el-select>
        </el-form-item>
        <el-form-item :label="t('otbPlan.brandSeason.fldYear')" required>
          <el-select v-model="form.fiscal_year" filterable allow-create style="width: 100%" @change="syncSeasonYear">
            <el-option v-for="y in FISCAL_YEARS" :key="y" :label="y" :value="y" />
          </el-select>
        </el-form-item>
        <el-form-item :label="t('otbPlan.brandSeason.fldSeason')" required>
          <el-input v-model="form.season_code" :placeholder="t('otbPlan.brandSeason.phSeason')" @input="syncSeasonYear" />
        </el-form-item>
        <el-form-item :label="t('otbPlan.brandSeason.fldSeasonYear')">
          <el-input v-model="form.season_year" :placeholder="t('otbPlan.brandSeason.phSeasonYear')" />
        </el-form-item>
        <el-form-item :label="t('otbPlan.brandSeason.fldStart')">
          <el-date-picker v-model="form.start_date" type="date" value-format="YYYY-MM-DD" style="width: 100%" />
        </el-form-item>
        <el-form-item :label="t('otbPlan.brandSeason.fldEnd')">
          <el-date-picker v-model="form.end_date" type="date" value-format="YYYY-MM-DD" style="width: 100%" />
        </el-form-item>
        <el-form-item :label="t('otbPlan.brandSeason.fldSort')">
          <el-input-number v-model="form.sort_no" :min="0" :controls="false" style="width: 100%" />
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
import { ref, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Refresh, EditPen, Delete } from '@element-plus/icons-vue'
import { otbPlanningApi } from '../../../api/otbPlanning'
import { FISCAL_YEARS } from './shared'

const { t } = useI18n()
const rows = ref<any[]>([])
const brandList = ref<any[]>([])
const loading = ref(false)
const saving = ref(false)
const dialogVisible = ref(false)
const editing = ref(false)
const qFiscalYear = ref('')
const qBrandCode = ref('')
const form = ref<any>(emptyForm())

function emptyForm() {
  return { brand_code: '', brand_name: '', fiscal_year: FISCAL_YEARS[0], season_code: '', season_year: '', start_date: null, end_date: null, sort_no: 0 }
}

function dateOf(v: any) {
  if (!v) return '—'
  return String(v).slice(0, 10)
}
function timeOf(v: any) {
  if (!v) return '—'
  const s = String(v).replace('T', ' ')
  return s.length >= 19 ? s.slice(0, 19) : s.slice(0, 16)
}

async function loadBrands() {
  const r = await otbPlanningApi.brandSeasonBrands()
  brandList.value = r.items || []
}

async function loadData() {
  loading.value = true
  try {
    const r = await otbPlanningApi.brandSeasonList(qFiscalYear.value, qBrandCode.value)
    rows.value = r.items || []
  } finally { loading.value = false }
}

function onBrandPick(code: string) {
  const b = brandList.value.find((x: any) => x.brand_code === code)
  form.value.brand_name = b ? b.brand_name : ''
}

/** 年季 = 年数字 + 季节标注，如 FY2027 + Q1 → 2027Q1（可手工覆盖） */
function syncSeasonYear() {
  const yr = String(form.value.fiscal_year || '').replace(/[^0-9]/g, '')
  const sc = String(form.value.season_code || '').trim()
  form.value.season_year = yr && sc ? `${yr}${sc}` : ''
}

function openCreate() {
  editing.value = false
  form.value = emptyForm()
  dialogVisible.value = true
}
function openEdit(row: any) {
  editing.value = true
  form.value = { ...row, start_date: row.start_date ? String(row.start_date).slice(0, 10) : null, end_date: row.end_date ? String(row.end_date).slice(0, 10) : null }
  dialogVisible.value = true
}

async function save() {
  if (!form.value.brand_code) { ElMessage.warning(t('otbPlan.brandSeason.msgBrand')); return }
  if (!form.value.season_code) { ElMessage.warning(t('otbPlan.brandSeason.msgSeason')); return }
  saving.value = true
  try {
    const data = {
      brand_code: form.value.brand_code,
      brand_name: form.value.brand_name,
      fiscal_year: form.value.fiscal_year,
      season_code: String(form.value.season_code).trim(),
      season_year: form.value.season_year || '',
      start_date: form.value.start_date || null,
      end_date: form.value.end_date || null,
      sort_no: form.value.sort_no || 0,
    }
    if (editing.value) await otbPlanningApi.brandSeasonUpdate(form.value.id, data)
    else await otbPlanningApi.brandSeasonCreate(data)
    ElMessage.success(t('otbPlan.common.saveOk'))
    dialogVisible.value = false
    await loadData()
  } finally { saving.value = false }
}

async function del(row: any) {
  await ElMessageBox.confirm(
    t('otbPlan.brandSeason.delConfirm', { b: row.brand_name || row.brand_code, s: row.season_year || row.season_code }),
    t('otbPlan.common.tip'), { type: 'warning' },
  )
  await otbPlanningApi.brandSeasonDelete(row.id)
  ElMessage.success(t('otbPlan.common.deleted'))
  await loadData()
}

onMounted(async () => {
  await loadBrands()
  await loadData()
})
</script>

<style scoped>
.muted { color: var(--el-text-color-secondary); font-size: 12px; }
</style>
