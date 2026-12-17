<template>
  <div class="list-page">
    <div class="table-card">
      <div class="table-toolbar">
        <div class="table-toolbar-left">
          <el-button v-action="'create'" type="primary" @click="openCreate"><el-icon><Plus /></el-icon> {{ t('otbPlan.fiscal.addFiscal') }}</el-button>
          <el-button :loading="loading" @click="loadData"><el-icon><Refresh /></el-icon> {{ t('otbPlan.common.refresh') }}</el-button>
        </div>
        <div class="table-toolbar-right">
          <span class="muted">{{ t('otbPlan.fiscal.tip') }}</span>
        </div>
      </div>

      <div class="table-flex">
        <el-table :data="rows" v-loading="loading" border stripe size="small" height="100%">
          <el-table-column type="index" :label="t('otbPlan.common.seq')" width="60" align="center" />
          <el-table-column prop="fiscal_year" :label="t('otbPlan.common.fiscalYear')" width="140" />
          <el-table-column prop="bu_code" :label="t('otbPlan.common.bu')" width="180" />
          <el-table-column prop="status" :label="t('otbPlan.common.status')" width="120" align="center">
            <template #default="{ row }">
              <el-tag size="small" :type="statusType(row.status)">{{ statusText(row.status) }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="creator" :label="t('otbPlan.common.creator')" width="140">
            <template #default="{ row }">{{ row.creator || '—' }}</template>
          </el-table-column>
          <el-table-column prop="createtime" :label="t('otbPlan.common.createTime')" min-width="180">
            <template #default="{ row }">{{ timeOf(row.createtime) }}</template>
          </el-table-column>
          <el-table-column :label="t('otbPlan.common.operation')" width="160" fixed="right">
            <template #default="{ row }">
              <el-button link class="op-btn" @click="openEdit(row)"><el-icon><EditPen /></el-icon></el-button>
              <el-button link class="op-btn" @click="toggle(row)">{{ row.status === 'enabled' ? t('otbPlan.common.disabled') : t('otbPlan.common.enabled') }}</el-button>
            </template>
          </el-table-column>
        </el-table>
      </div>
    </div>

    <el-dialog v-model="dialogVisible" :title="editing ? t('otbPlan.fiscal.editTitle') : t('otbPlan.fiscal.addTitle')" width="460px" destroy-on-close>
      <el-form :model="form" label-width="100px">
        <el-form-item :label="t('otbPlan.common.fiscalYear')" required>
          <el-select v-model="form.fiscal_year" :disabled="editing" filterable allow-create style="width: 100%">
            <el-option v-for="y in FISCAL_YEARS" :key="y" :label="y" :value="y" />
          </el-select>
        </el-form-item>
        <el-form-item :label="t('otbPlan.common.bu')" required>
          <el-select v-model="form.bu_code" :disabled="editing" filterable style="width: 100%">
            <el-option v-for="b in buList" :key="b.bu_code" :label="`${b.bu_code} ${b.bu_name || ''}`" :value="b.bu_code" />
          </el-select>
        </el-form-item>
        <el-form-item :label="t('otbPlan.common.status')">
          <el-select v-model="form.status" style="width: 100%">
            <el-option :label="t('otbPlan.common.draft')" value="draft" />
            <el-option :label="t('otbPlan.common.enabledS')" value="enabled" />
            <el-option :label="t('otbPlan.common.closed')" value="closed" />
          </el-select>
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
import { ElMessage } from 'element-plus'
import { Plus, Refresh, EditPen } from '@element-plus/icons-vue'
import { otbPlanningApi } from '../../../api/otbPlanning'
import { FISCAL_YEARS } from './shared'

const { t } = useI18n()
const rows = ref<any[]>([])
const buList = ref<any[]>([])
const loading = ref(false)
const saving = ref(false)
const dialogVisible = ref(false)
const editing = ref(false)
const form = ref<any>({ fiscal_year: FISCAL_YEARS[0], bu_code: '', status: 'draft' })

function statusText(s: string) {
  return s === 'enabled' ? t('otbPlan.common.enabledS')
    : s === 'closed' ? t('otbPlan.common.closed')
    : s === 'published' ? t('otbPlan.common.published')
    : t('otbPlan.common.draft')
}
function statusType(s: string) {
  return s === 'enabled' || s === 'published' ? 'success' : s === 'closed' ? 'info' : 'warning'
}

/** 时间戳统一显示为 YYYY-MM-DD HH:mm:ss */
function timeOf(v: any) {
  if (!v) return '—'
  const s = String(v).replace('T', ' ')
  return s.length >= 19 ? s.slice(0, 19) : s.slice(0, 16)
}

async function loadData() {
  loading.value = true
  try {
    const [f, b] = await Promise.all([otbPlanningApi.fiscalList(), otbPlanningApi.buOptions()])
    rows.value = f.items || []
    buList.value = b.items || []
  } finally { loading.value = false }
}

function openCreate() {
  editing.value = false
  form.value = { fiscal_year: FISCAL_YEARS[0], bu_code: '', status: 'draft' }
  dialogVisible.value = true
}

function openEdit(row: any) {
  editing.value = true
  form.value = { ...row }
  dialogVisible.value = true
}

async function save() {
  if (!form.value.fiscal_year || !form.value.bu_code) { ElMessage.warning(t('otbPlan.fiscal.msgSelect')); return }
  saving.value = true
  try {
    const data = { fiscal_year: form.value.fiscal_year, bu_code: form.value.bu_code, status: form.value.status }
    if (editing.value) await otbPlanningApi.fiscalUpdate(form.value.id, data)
    else await otbPlanningApi.fiscalCreate(data)
    ElMessage.success(t('otbPlan.common.saveOk'))
    dialogVisible.value = false
    await loadData()
  } finally { saving.value = false }
}

async function toggle(row: any) {
  await otbPlanningApi.fiscalUpdate(row.id, { status: row.status === 'enabled' ? 'closed' : 'enabled' })
  ElMessage.success(t('otbPlan.fiscal.msgStatus'))
  await loadData()
}

onMounted(loadData)
</script>

<style scoped>
.muted { color: var(--el-text-color-secondary); font-size: 12px; }
</style>
