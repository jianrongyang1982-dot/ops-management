<template>
  <div class="list-page">
    <div class="notice-bar">
      <el-icon><InfoFilled /></el-icon>
      <span>{{ t('oplog.tip') }}</span>
    </div>

    <div class="search-card">
      <el-form :inline="true" @submit.prevent>
        <el-form-item :label="t('oplog.operator')">
          <el-input v-model="q.operator" :placeholder="t('oplog.operatorPlaceholder')" clearable @keyup.enter="loadData" />
        </el-form-item>
        <el-form-item :label="t('oplog.module')">
          <el-select v-model="q.module" :placeholder="t('oplog.allModules')" clearable>
            <el-option v-for="m in modules" :key="m" :label="m" :value="m" />
          </el-select>
        </el-form-item>
        <el-form-item :label="t('oplog.action')">
          <el-select v-model="q.action" :placeholder="t('oplog.allActions')" clearable>
            <el-option :label="t('oplog.create')" value="POST" />
            <el-option :label="t('oplog.update')" value="PUT" />
            <el-option :label="t('oplog.delete')" value="DELETE" />
          </el-select>
        </el-form-item>
        <el-form-item :label="t('oplog.status')">
          <el-select v-model="q.success" :placeholder="t('oplog.status')" clearable>
            <el-option :label="t('oplog.success')" :value="1" />
            <el-option :label="t('oplog.failed')" :value="0" />
          </el-select>
        </el-form-item>
        <el-form-item :label="t('oplog.timeRange')">
          <el-date-picker
            v-model="dateRange" type="daterange" :range-separator="t('syslog.to')"
            :start-placeholder="t('syslog.from')" :end-placeholder="t('syslog.end')"
            value-format="YYYY-MM-DD"
          />
        </el-form-item>
      </el-form>
      <div class="search-card-actions">
        <el-button @click="reset"><el-icon><RefreshRight /></el-icon> {{ t('oplog.reset') }}</el-button>
        <el-button type="primary" @click="loadData"><el-icon><Search /></el-icon> {{ t('oplog.search') }}</el-button>
      </div>
    </div>

    <div class="table-card">
      <div class="table-toolbar">
        <div class="table-toolbar-left">
          <el-button @click="exportCsv"><el-icon><Download /></el-icon> {{ t('oplog.export') }}</el-button>
        </div>
        <div class="table-toolbar-right">
          <el-tooltip :content="t('common.refresh')" placement="top">
            <span class="table-toolbar-icon" @click="loadData"><el-icon><Refresh /></el-icon></span>
          </el-tooltip>
        </div>
      </div>

      <div class="table-flex">
        <el-table :data="rows" v-loading="loading" border stripe size="small" height="100%" @row-dblclick="openDetail">
          <el-table-column prop="id" label="ID" width="70" align="center" />
          <el-table-column prop="operator" :label="t('oplog.operator')" min-width="120" sortable>
            <template #default="{ row }">
              <div>{{ row.operator_name || '-' }}</div>
              <div style="font-size:11px;color:#909399">{{ row.operator }}</div>
            </template>
          </el-table-column>
          <el-table-column prop="module" :label="t('oplog.module')" min-width="110" sortable />
          <el-table-column prop="action" :label="t('oplog.action')" width="90" align="center">
            <template #default="{ row }">
              <el-tag :type="actionTag(row.action)" size="small">{{ actionLabel(row.action) }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="url" :label="t('oplog.url')" min-width="240" show-overflow-tooltip />
          <el-table-column prop="ip" :label="t('oplog.ip')" min-width="130" />
          <el-table-column prop="status_code" :label="t('oplog.responseCode')" width="100" align="center" />
          <el-table-column prop="success" :label="t('oplog.status')" width="90" align="center">
            <template #default="{ row }">
              <el-tag :type="row.success ? 'success' : 'danger'" size="small">
                {{ row.success ? t('oplog.success') : t('oplog.failed') }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="duration_ms" :label="t('oplog.duration')" width="110" align="right" />
          <el-table-column prop="created_time" :label="t('oplog.time')" min-width="170" sortable />
          <el-table-column :label="t('issue.op')" width="80" align="center" fixed="right">
            <template #default="{ row }">
              <el-tooltip :content="t('issue.view')" placement="top">
                <el-button link class="op-btn" @click="openDetail(row)"><el-icon><View /></el-icon></el-button>
              </el-tooltip>
            </template>
          </el-table-column>
        </el-table>
      </div>

      <div class="pager">
        <el-pagination
          v-model:current-page="page" v-model:page-size="pageSize"
          :total="total" :page-sizes="[20, 50, 100, 200]"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="loadData" @current-change="loadData"
        />
      </div>
    </div>

    <el-dialog v-model="detailVisible" :title="t('oplog.detailTitle')" width="760px">
      <el-descriptions :column="2" border size="small" v-if="current">
        <el-descriptions-item :label="t('oplog.operator')">{{ current.operator }} {{ current.operator_name }}</el-descriptions-item>
        <el-descriptions-item :label="t('oplog.module')">{{ current.module }}</el-descriptions-item>
        <el-descriptions-item :label="t('oplog.action')">{{ actionLabel(current.action) }}</el-descriptions-item>
        <el-descriptions-item :label="t('oplog.method')">{{ current.method }}</el-descriptions-item>
        <el-descriptions-item :label="t('oplog.url')" :span="2">{{ current.url }}</el-descriptions-item>
        <el-descriptions-item :label="t('oplog.ip')">{{ current.ip }}</el-descriptions-item>
        <el-descriptions-item :label="t('oplog.duration')">{{ current.duration_ms }}</el-descriptions-item>
        <el-descriptions-item :label="t('oplog.responseCode')">{{ current.status_code }}</el-descriptions-item>
        <el-descriptions-item :label="t('oplog.status')">{{ current.success ? t('oplog.success') : t('oplog.failed') }}</el-descriptions-item>
        <el-descriptions-item :label="t('oplog.time')" :span="2">{{ current.created_time }}</el-descriptions-item>
        <el-descriptions-item :label="t('oplog.requestParams')" :span="2">
          <pre class="param-json">{{ formatParams(current.params) }}</pre>
        </el-descriptions-item>
        <el-descriptions-item v-if="current.error_msg" :label="t('oplog.errorMsg')" :span="2">
          <span style="color:#f56c6c">{{ current.error_msg }}</span>
        </el-descriptions-item>
        <el-descriptions-item :label="t('oplog.userAgent')" :span="2">
          <span style="font-size:11px;color:#606266">{{ current.user_agent || '-' }}</span>
        </el-descriptions-item>
      </el-descriptions>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { Search, RefreshRight, Refresh, Download, InfoFilled, View } from '@element-plus/icons-vue'
import api from '../../api'

const { t } = useI18n()

interface Query { operator: string; module: string; action: string; success: number | null }
interface LogRow {
  id: number; operator: string; operator_name: string; module: string; action: string;
  method: string; url: string; params: string; ip: string; status_code: number;
  success: boolean; error_msg: string; duration_ms: number; created_time: string; user_agent: string;
}

const q = ref<Query>({ operator: '', module: '', action: '', success: null })
const dateRange = ref<string[]>([])
const modules = ref<string[]>([])
const page = ref(1)
const pageSize = ref(50)
const total = ref(0)
const rows = ref<LogRow[]>([])
const loading = ref(false)
const detailVisible = ref(false)
const current = ref<LogRow | null>(null)

function buildParams() {
  return {
    operator: q.value.operator || undefined,
    module: q.value.module || undefined,
    action: q.value.action || undefined,
    success: q.value.success,
    date_from: dateRange.value?.[0] || '',
    date_to: dateRange.value?.[1] || '',
    page: page.value,
    page_size: pageSize.value,
  }
}

async function loadData() {
  loading.value = true
  try {
    const res: any = await api.get('/operation-log/list', { params: buildParams() })
    rows.value = res.items || []
    total.value = res.total || 0
  } catch { rows.value = []; total.value = 0 }
  finally { loading.value = false }
}

async function loadModules() {
  try {
    const res: any = await api.get('/operation-log/modules')
    modules.value = res.items || []
  } catch { modules.value = [] }
}

function reset() {
  q.value = { operator: '', module: '', action: '', success: null }
  dateRange.value = []
  page.value = 1
  loadData()
}

function actionLabel(action: string) {
  if (action === 'POST') return t('oplog.create')
  if (action === 'PUT') return t('oplog.update')
  if (action === 'DELETE') return t('oplog.delete')
  return t('oplog.other')
}
function actionTag(action: string) {
  if (action === 'POST') return 'success'
  if (action === 'PUT') return 'warning'
  if (action === 'DELETE') return 'danger'
  return 'info'
}
function formatParams(params: string) {
  if (!params) return '-'
  try { return JSON.stringify(JSON.parse(params), null, 2) } catch { return params }
}
function openDetail(row: LogRow) { current.value = row; detailVisible.value = true }

function exportCsv() {
  const url = '/api/operation-log/export?' + new URLSearchParams(
    Object.entries(buildParams()).filter(([, v]) => v !== undefined && v !== null && v !== '')
      .map(([k, v]) => [k, String(v)])
  ).toString()
  const token = localStorage.getItem('token') || ''
  fetch(url, { headers: { Authorization: `Bearer ${token}` } })
    .then((r) => r.blob())
    .then((blob) => {
      const a = document.createElement('a')
      a.href = URL.createObjectURL(blob)
      a.download = 'operation_log.csv'
      a.click()
      URL.revokeObjectURL(a.href)
    })
}

onMounted(() => { loadModules(); loadData() })
</script>

<style scoped>
.param-json {
  background: #f5f7fa; color: #303133; padding: 10px; border-radius: 4px;
  font-family: var(--font-mono); font-size: 11px; line-height: 1.5;
  max-height: 240px; overflow: auto; white-space: pre-wrap; word-break: break-all; margin: 0;
}
</style>
