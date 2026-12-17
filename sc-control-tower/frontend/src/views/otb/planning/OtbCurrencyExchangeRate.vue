<template>
  <div class="list-page">
    <div class="table-card">
      <div class="table-toolbar">
        <div class="table-toolbar-left">
          <el-button v-action="'create'" type="primary" @click="openCreate"><el-icon><Plus /></el-icon> {{ t('otbPlan.common.add') }}</el-button>
          <el-button v-action="'sync'"
            type="success" :loading="syncing" :disabled="!canSync" @click="sync"
            :title="canSync ? '' : t('otbPlan.currency.syncTip')"
          ><el-icon><Refresh /></el-icon> {{ t('otbPlan.currency.sync') }}</el-button>
          <el-button v-action="'export'" @click="exportData"><el-icon><Download /></el-icon> {{ t('otbPlan.common.export') }}</el-button>
        </div>
        <div class="table-toolbar-right">
          <span class="muted">{{ t('otbPlan.currency.rateTip') }}</span>
        </div>
      </div>

      <div class="table-flex">
        <el-table :data="rows" v-loading="loading" border stripe size="small" height="100%">
          <el-table-column type="index" :label="t('otbPlan.common.seq')" width="60" align="center" />
          <el-table-column prop="srccurrency" :label="t('otbPlan.currency.colSrc')" width="120" />
          <el-table-column prop="tarcurrency" :label="t('otbPlan.currency.colTar')" width="120" />
          <el-table-column prop="exrate" :label="t('otbPlan.currency.colRate')" width="160" align="right">
            <template #default="{ row }">{{ Number(row.exrate).toFixed(6) }}</template>
          </el-table-column>
          <el-table-column prop="creator" :label="t('otbPlan.common.creator')" width="140">
            <template #default="{ row }">{{ row.creator || '—' }}</template>
          </el-table-column>
          <el-table-column prop="createtime" :label="t('otbPlan.common.createTime')" width="170">
            <template #default="{ row }">{{ dateTimeOf(row.createtime) }}</template>
          </el-table-column>
          <el-table-column prop="modifier" :label="t('otbPlan.common.modifier')" width="140">
            <template #default="{ row }">{{ row.modifier || '—' }}</template>
          </el-table-column>
          <el-table-column prop="modifytime" :label="t('otbPlan.common.modifyTime')" min-width="180">
            <template #default="{ row }">{{ dateTimeOf(row.modifytime) }}</template>
          </el-table-column>
          <el-table-column :label="t('otbPlan.common.operation')" width="120" fixed="right">
            <template #default="{ row }">
              <el-button link class="op-btn" @click="openEdit(row)"><el-icon><EditPen /></el-icon></el-button>
              <el-button link class="op-btn is-del" @click="del(row)"><el-icon><Delete /></el-icon></el-button>
            </template>
          </el-table-column>
        </el-table>
      </div>
    </div>

    <el-dialog v-model="dialogVisible" :title="editing ? t('otbPlan.currency.editTitle') : t('otbPlan.currency.addTitle')" width="460px" destroy-on-close>
      <el-form :model="form" label-width="100px">
        <el-form-item :label="t('otbPlan.currency.colSrc')" required>
          <el-input v-model="form.srccurrency" :disabled="editing" :placeholder="t('otbPlan.currency.phSrc')" />
        </el-form-item>
        <el-form-item :label="t('otbPlan.currency.colTar')" required>
          <el-input v-model="form.tarcurrency" :disabled="editing" placeholder="AED" />
        </el-form-item>
        <el-form-item :label="t('otbPlan.currency.colRate')" required>
          <el-input-number v-model="form.exrate" :precision="6" :step="0.0001" :min="0" style="width: 100%" />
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
import { Plus, Download, Refresh, EditPen, Delete } from '@element-plus/icons-vue'
import { otbPlanningApi, downloadBlob } from '../../../api/otbPlanning'

const { t } = useI18n()

const rows = ref<any[]>([])
const loading = ref(false)
const syncing = ref(false)
const saving = ref(false)
const dialogVisible = ref(false)
const editing = ref(false)
const form = ref<any>({ srccurrency: '', tarcurrency: 'AED', exrate: 1 })

/** 仅当明细一条数据都没有时，才允许从源表同步 */
const canSync = computed(() => !loading.value && rows.value.length === 0)

/** 时间戳统一显示为 YYYY-MM-DD HH:mm:ss */
function dateTimeOf(v: any) {
  if (!v) return '—'
  const s = String(v).replace('T', ' ')
  return s.length >= 19 ? s.slice(0, 19) : s.slice(0, 16)
}

async function loadData() {
  loading.value = true
  try {
    const res = await otbPlanningApi.currencyList()
    rows.value = res.items || []
  } finally { loading.value = false }
}

async function sync() {
  syncing.value = true
  try {
    const res = await otbPlanningApi.currencySync()
    ElMessage.success(t('otbPlan.currency.syncOk', { n: res.synced }))
    await loadData()
  } finally { syncing.value = false }
}

function openCreate() {
  editing.value = false
  form.value = { srccurrency: '', tarcurrency: 'AED', exrate: 1 }
  dialogVisible.value = true
}

function openEdit(row: any) {
  editing.value = true
  form.value = { ...row }
  dialogVisible.value = true
}

async function save() {
  if (!form.value.srccurrency || !form.value.tarcurrency) { ElMessage.warning(t('otbPlan.currency.msgReq')); return }
  saving.value = true
  try {
    const data = { srccurrency: form.value.srccurrency, tarcurrency: form.value.tarcurrency, exrate: form.value.exrate }
    if (editing.value) await otbPlanningApi.currencyUpdate(form.value.id, data)
    else await otbPlanningApi.currencyCreate(data)
    ElMessage.success(t('otbPlan.common.saveOk'))
    dialogVisible.value = false
    await loadData()
  } finally { saving.value = false }
}

async function del(row: any) {
  await ElMessageBox.confirm(t('otbPlan.currency.delConfirm', { src: row.srccurrency, tar: row.tarcurrency }), t('otbPlan.common.tip'), { type: 'warning' })
  await otbPlanningApi.currencyDelete(row.id)
  ElMessage.success(t('otbPlan.common.deleted'))
  await loadData()
}

async function exportData() {
  const blob = await otbPlanningApi.currencyExport()
  downloadBlob(blob, t('otbPlan.currency.exportFileName'))
}

onMounted(loadData)
</script>

<style scoped>
.muted { color: var(--el-text-color-secondary); font-size: 12px; }
</style>
