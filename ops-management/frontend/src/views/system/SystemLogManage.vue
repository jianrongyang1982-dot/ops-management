<template>
  <div class="list-page">
    <div class="notice-bar">
      <el-icon><InfoFilled /></el-icon>
      <span>{{ t('reqlog.tip') }}</span>
    </div>

    <el-tabs v-model="activeTab" class="log-tabs" @tab-change="onTabChange">
      <el-tab-pane :label="t('reqlog.tabRequest')" name="request">
        <div class="search-card">
          <el-form :inline="true" @submit.prevent>
            <el-form-item :label="t('reqlog.path')">
              <el-input v-model="q.path" :placeholder="t('reqlog.pathPlaceholder')" clearable @keyup.enter="loadRequest" />
            </el-form-item>
            <el-form-item :label="t('reqlog.ip')">
              <el-input v-model="q.ip" placeholder="IP" clearable @keyup.enter="loadRequest" />
            </el-form-item>
            <el-form-item :label="t('reqlog.method')">
              <el-select v-model="q.method" :placeholder="t('common.pleaseSelect')" clearable style="width:120px">
                <el-option v-for="m in methods" :key="m" :label="m" :value="m" />
              </el-select>
            </el-form-item>
            <el-form-item :label="t('reqlog.statusCode')">
              <el-input v-model="q.statusText" :placeholder="t('reqlog.statusPlaceholder')" clearable @keyup.enter="loadRequest" />
            </el-form-item>
            <el-form-item :label="t('reqlog.timeRange')">
              <el-date-picker v-model="dateRange" type="daterange" :range-separator="t('syslog.to')"
                :start-placeholder="t('syslog.from')" :end-placeholder="t('syslog.end')" value-format="YYYY-MM-DD" />
            </el-form-item>
          </el-form>
          <div class="search-card-actions">
            <el-button @click="resetRequest"><el-icon><RefreshRight /></el-icon> {{ t('common.reset') }}</el-button>
            <el-button type="primary" @click="loadRequest"><el-icon><Search /></el-icon> {{ t('common.search') }}</el-button>
          </div>
        </div>

        <div class="table-card">
          <div class="table-toolbar">
            <div class="table-toolbar-left">
              <el-button @click="exportCsv"><el-icon><Download /></el-icon> {{ t('reqlog.export') }}</el-button>
              <el-popconfirm :title="t('reqlog.clearConfirm')" @confirm="clearLogs">
                <template #reference>
                  <el-button type="danger" plain><el-icon><Delete /></el-icon> {{ t('reqlog.clear') }}</el-button>
                </template>
              </el-popconfirm>
            </div>
            <div class="table-toolbar-right">
              <el-tooltip :content="t('common.refresh')" placement="top">
                <span class="table-toolbar-icon" @click="loadRequest"><el-icon><Refresh /></el-icon></span>
              </el-tooltip>
            </div>
          </div>

          <div class="table-flex">
            <el-table :data="rows" v-loading="loading" border stripe size="small" height="100%" @row-dblclick="openDetail">
              <el-table-column type="index" :label="t('syslog.seq')" width="60" align="center" />
              <el-table-column prop="path" :label="t('reqlog.path')" min-width="240" show-overflow-tooltip sortable />
              <el-table-column prop="method" :label="t('reqlog.method')" width="100" align="center">
                <template #default="{ row }">
                  <el-tag :type="methodTag(row.method)" size="small">{{ row.method }}</el-tag>
                </template>
              </el-table-column>
              <el-table-column prop="status_code" :label="t('reqlog.statusCode')" width="100" align="center">
                <template #default="{ row }">
                  <span :style="{ color: row.status_code < 400 ? '#67c23a' : '#f56c6c', fontWeight: 600 }">{{ row.status_code }}</span>
                </template>
              </el-table-column>
              <el-table-column prop="ip" :label="t('reqlog.ip')" min-width="130" />
              <el-table-column prop="duration_ms" :label="t('reqlog.duration')" width="110" align="right" sortable>
                <template #default="{ row }">{{ row.duration_ms }} ms</template>
              </el-table-column>
              <el-table-column prop="description" :label="t('reqlog.description')" min-width="150" show-overflow-tooltip />
              <el-table-column prop="created_time" :label="t('reqlog.time')" min-width="170" sortable />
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
            <el-pagination v-model:current-page="page" v-model:page-size="pageSize" :total="total"
              :page-sizes="[20, 50, 100, 200]" layout="total, sizes, prev, pager, next, jumper"
              @size-change="loadRequest" @current-change="loadRequest" />
          </div>
        </div>
      </el-tab-pane>

      <el-tab-pane :label="t('reqlog.tabLogin')" name="login">
        <div class="search-card">
          <el-form :inline="true" @submit.prevent>
            <el-form-item :label="t('syslog.usercode')">
              <el-input v-model="lq.usercode" :placeholder="t('syslog.usercode')" clearable @keyup.enter="loadLogin" />
            </el-form-item>
            <el-form-item :label="t('syslog.username')">
              <el-input v-model="lq.username" :placeholder="t('syslog.username')" clearable @keyup.enter="loadLogin" />
            </el-form-item>
            <el-form-item :label="t('syslog.logTime')">
              <el-date-picker v-model="loginDateRange" type="daterange" :range-separator="t('syslog.to')"
                :start-placeholder="t('syslog.from')" :end-placeholder="t('syslog.end')" value-format="YYYY-MM-DD" />
            </el-form-item>
          </el-form>
          <div class="search-card-actions">
            <el-button @click="resetLogin"><el-icon><RefreshRight /></el-icon> {{ t('common.reset') }}</el-button>
            <el-button type="primary" @click="loadLogin"><el-icon><Search /></el-icon> {{ t('common.search') }}</el-button>
          </div>
        </div>
        <div class="table-card">
          <div class="table-flex">
            <el-table :data="loginRows" v-loading="loginLoading" border stripe size="small" height="100%">
              <el-table-column type="index" :label="t('syslog.seq')" width="60" align="center" />
              <el-table-column prop="usercode" :label="t('syslog.usercode')" min-width="120" sortable />
              <el-table-column prop="username" :label="t('syslog.username')" min-width="160" show-overflow-tooltip sortable />
              <el-table-column prop="terminal" :label="t('syslog.terminal')" min-width="110" />
              <el-table-column prop="device" :label="t('syslog.device')" min-width="160" show-overflow-tooltip />
              <el-table-column prop="success" :label="t('syslog.result')" width="90" align="center">
                <template #default="{ row }">
                  <el-tag :type="row.success ? 'success' : 'danger'" size="small">{{ row.success ? t('syslog.success') : t('syslog.failed') }}</el-tag>
                </template>
              </el-table-column>
              <el-table-column prop="created_time" :label="t('syslog.logTime')" min-width="170" sortable />
            </el-table>
          </div>
          <div class="pager">
            <el-pagination v-model:current-page="loginPage" v-model:page-size="loginPageSize" :total="loginTotal"
              :page-sizes="[20, 50, 100]" layout="total, sizes, prev, pager, next, jumper"
              @size-change="loadLogin" @current-change="loadLogin" />
          </div>
        </div>
      </el-tab-pane>
    </el-tabs>

    <el-dialog v-model="detailVisible" :title="t('reqlog.detailTitle')" width="720px">
      <el-descriptions :column="2" border size="small" v-if="current">
        <el-descriptions-item :label="t('reqlog.path')" :span="2">{{ current.path }}</el-descriptions-item>
        <el-descriptions-item :label="t('reqlog.method')">{{ current.method }}</el-descriptions-item>
        <el-descriptions-item :label="t('reqlog.statusCode')">{{ current.status_code }}</el-descriptions-item>
        <el-descriptions-item :label="t('reqlog.ip')">{{ current.ip }}</el-descriptions-item>
        <el-descriptions-item :label="t('reqlog.duration')">{{ current.duration_ms }} ms</el-descriptions-item>
        <el-descriptions-item :label="t('reqlog.operator')">{{ current.operator_name || current.operator || '-' }}</el-descriptions-item>
        <el-descriptions-item :label="t('reqlog.description')">{{ current.description }}</el-descriptions-item>
        <el-descriptions-item :label="t('reqlog.time')" :span="2">{{ current.created_time }}</el-descriptions-item>
        <el-descriptions-item v-if="current.query_string" :label="t('reqlog.query')" :span="2">
          <pre class="param-json">{{ current.query_string }}</pre>
        </el-descriptions-item>
        <el-descriptions-item v-if="current.error_msg" :label="t('reqlog.errorMsg')" :span="2">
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
import { ElMessage } from 'element-plus'
import { Search, RefreshRight, Refresh, Download, Delete, InfoFilled, View } from '@element-plus/icons-vue'
import api from '../../api'

const { t } = useI18n()

interface ReqQuery { path: string; ip: string; method: string; statusText: string }
interface ReqRow {
  id: number; path: string; method: string; status_code: number; ip: string;
  duration_ms: number; description: string; operator: string; operator_name: string;
  query_string: string; user_agent: string; error_msg: string; created_time: string;
}

const activeTab = ref('request')
const q = ref<ReqQuery>({ path: '', ip: '', method: '', statusText: '' })
const dateRange = ref<string[]>([])
const methods = ref<string[]>(['GET', 'POST', 'PUT', 'DELETE', 'PATCH'])
const page = ref(1)
const pageSize = ref(50)
const total = ref(0)
const rows = ref<ReqRow[]>([])
const loading = ref(false)
const detailVisible = ref(false)
const current = ref<ReqRow | null>(null)

const lq = ref<{ usercode: string; username: string }>({ usercode: '', username: '' })
const loginDateRange = ref<string[]>([])
const loginPage = ref(1)
const loginPageSize = ref(50)
const loginTotal = ref(0)
const loginRows = ref<any[]>([])
const loginLoading = ref(false)

function methodTag(m: string) {
  if (m === 'GET') return 'success'
  if (m === 'POST') return 'primary'
  if (m === 'PUT') return 'warning'
  if (m === 'DELETE') return 'danger'
  return 'info'
}

function buildParams() {
  const st = q.value.statusText.trim()
  return {
    path: q.value.path || undefined,
    ip: q.value.ip || undefined,
    method: q.value.method || undefined,
    status_code: st && /^\d+$/.test(st) ? Number(st) : undefined,
    date_from: dateRange.value?.[0] || '',
    date_to: dateRange.value?.[1] || '',
    page: page.value,
    page_size: pageSize.value,
  }
}

async function loadRequest() {
  loading.value = true
  try {
    const res: any = await api.get('/request-log/list', { params: buildParams() })
    rows.value = res.items || []
    total.value = res.total || 0
  } catch { rows.value = []; total.value = 0 }
  finally { loading.value = false }
}

function resetRequest() {
  q.value = { path: '', ip: '', method: '', statusText: '' }
  dateRange.value = []
  page.value = 1
  loadRequest()
}

async function loadLogin() {
  loginLoading.value = true
  try {
    const res: any = await api.get('/system/login-logs', {
      params: {
        usercode: lq.value.usercode || undefined,
        username: lq.value.username || undefined,
        date_from: loginDateRange.value?.[0] || '',
        date_to: loginDateRange.value?.[1] || '',
        page: loginPage.value,
        page_size: loginPageSize.value,
      },
    })
    loginRows.value = res.items || []
    loginTotal.value = res.total || 0
  } catch { loginRows.value = []; loginTotal.value = 0 }
  finally { loginLoading.value = false }
}

function resetLogin() {
  lq.value = { usercode: '', username: '' }
  loginDateRange.value = []
  loginPage.value = 1
  loadLogin()
}

function onTabChange(name: string) {
  if (name === 'login' && loginRows.value.length === 0) loadLogin()
}

function openDetail(row: ReqRow) { current.value = row; detailVisible.value = true }

function exportCsv() {
  const params = Object.entries(buildParams()).filter(([, v]) => v !== undefined && v !== null && v !== '')
    .map(([k, v]) => [k, String(v)])
  const url = '/api/request-log/export?' + new URLSearchParams(params).toString()
  const token = localStorage.getItem('token') || ''
  fetch(url, { headers: { Authorization: `Bearer ${token}` } })
    .then((r) => r.blob())
    .then((blob) => {
      const a = document.createElement('a')
      a.href = URL.createObjectURL(blob)
      a.download = 'request_log.csv'
      a.click()
      URL.revokeObjectURL(a.href)
    })
}

async function clearLogs() {
  try {
    const res: any = await api.delete('/request-log/clear')
    ElMessage.success(t('reqlog.cleared', { n: res.deleted || 0 }))
    loadRequest()
  } catch { /* 拦截器已提示 */ }
}

onMounted(() => { loadRequest() })
</script>

<style scoped>
.param-json {
  background: #f5f7fa; color: #303133; padding: 10px; border-radius: 4px;
  font-family: var(--font-mono); font-size: 11px; line-height: 1.5;
  max-height: 200px; overflow: auto; white-space: pre-wrap; word-break: break-all; margin: 0;
}
.log-tabs :deep(.el-tabs__header) { margin-bottom: 12px; }
</style>
