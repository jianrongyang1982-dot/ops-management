<template>
  <div class="list-page">
    <div class="notice-bar">
      <el-icon><InfoFilled /></el-icon>
      <span>{{ t('apimgr.tip') }}</span>
    </div>

    <div class="search-card">
      <el-form :inline="true" @submit.prevent>
        <el-form-item :label="t('apimgr.keyword')">
          <el-input v-model="q.keyword" :placeholder="t('apimgr.keywordPlaceholder')" clearable @keyup.enter="loadData" />
        </el-form-item>
        <el-form-item :label="t('apimgr.method')">
          <el-select v-model="q.method" :placeholder="t('common.pleaseSelect')" clearable style="width:120px">
            <el-option v-for="m in methods" :key="m" :label="m" :value="m" />
          </el-select>
        </el-form-item>
        <el-form-item :label="t('apimgr.module')">
          <el-select v-model="q.module" :placeholder="t('apimgr.allModules')" clearable style="width:150px">
            <el-option v-for="m in modules" :key="m" :label="m" :value="m" />
          </el-select>
        </el-form-item>
        <el-form-item :label="t('apimgr.status')">
          <el-select v-model="q.status" :placeholder="t('common.pleaseSelect')" clearable style="width:120px">
            <el-option :label="t('apimgr.enabled')" :value="1" />
            <el-option :label="t('apimgr.disabled')" :value="0" />
          </el-select>
        </el-form-item>
      </el-form>
      <div class="search-card-actions">
        <el-button @click="reset"><el-icon><RefreshRight /></el-icon> {{ t('common.reset') }}</el-button>
        <el-button type="primary" @click="loadData"><el-icon><Search /></el-icon> {{ t('common.search') }}</el-button>
      </div>
    </div>

    <div class="table-card">
      <div class="table-toolbar">
        <div class="table-toolbar-left">
          <el-button type="primary" :loading="syncing" @click="syncApis"><el-icon><Refresh /></el-icon> {{ t('apimgr.sync') }}</el-button>
        </div>
        <div class="table-toolbar-right">
          <el-tooltip :content="t('common.refresh')" placement="top">
            <span class="table-toolbar-icon" @click="loadData"><el-icon><Refresh /></el-icon></span>
          </el-tooltip>
        </div>
      </div>

      <div class="table-flex">
        <el-table :data="rows" v-loading="loading" border stripe size="small" height="100%">
          <el-table-column type="index" :label="t('syslog.seq')" width="60" align="center" />
          <el-table-column prop="api_name" :label="t('apimgr.name')" min-width="180" show-overflow-tooltip sortable>
            <template #default="{ row }">{{ row.api_name || '-' }}</template>
          </el-table-column>
          <el-table-column prop="method" :label="t('apimgr.method')" width="100" align="center">
            <template #default="{ row }">
              <el-tag :type="methodTag(row.method)" size="small">{{ row.method }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="path" :label="t('apimgr.path')" min-width="260" show-overflow-tooltip sortable />
          <el-table-column prop="module" :label="t('apimgr.module')" min-width="130" show-overflow-tooltip />
          <el-table-column prop="status" :label="t('apimgr.status')" width="100" align="center">
            <template #default="{ row }">
              <el-switch v-model="row.status" :active-value="1" :inactive-value="0" @change="toggleStatus(row)" />
            </template>
          </el-table-column>
          <el-table-column prop="description" :label="t('apimgr.description')" min-width="180" show-overflow-tooltip />
          <el-table-column :label="t('issue.op')" width="150" align="center" fixed="right">
            <template #default="{ row }">
              <el-tooltip :content="t('issue.edit')" placement="top">
                <el-button link class="op-btn" @click="openRemark(row)"><el-icon><EditPen /></el-icon></el-button>
              </el-tooltip>
              <el-tooltip :content="t('issue.delete')" placement="top">
                <el-button link class="op-btn is-del" @click="remove(row)"><el-icon><Delete /></el-icon></el-button>
              </el-tooltip>
            </template>
          </el-table-column>
        </el-table>
      </div>

      <div class="pager">
        <el-pagination v-model:current-page="page" v-model:page-size="pageSize" :total="total"
          :page-sizes="[20, 50, 100, 200]" layout="total, sizes, prev, pager, next, jumper"
          @size-change="loadData" @current-change="loadData" />
      </div>
    </div>

    <el-dialog v-model="remarkVisible" :title="t('apimgr.editRemark')" width="480px">
      <div style="margin-bottom:12px;color:#606266;font-size:13px">{{ current?.method }} {{ current?.path }}</div>
      <el-input v-model="remarkText" type="textarea" :rows="4" :placeholder="t('apimgr.remarkPlaceholder')" />
      <template #footer>
        <el-button @click="remarkVisible = false">{{ t('common.cancel') }}</el-button>
        <el-button type="primary" @click="saveRemark">{{ t('common.save') }}</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search, RefreshRight, Refresh, EditPen, Delete, InfoFilled } from '@element-plus/icons-vue'
import api from '../../api'

const { t } = useI18n()

interface ApiRow {
  id: number; api_key: string; api_name: string; method: string; path: string;
  module: string; description: string; status: number; remark: string;
}

const q = reactive({ keyword: '', method: '', module: '', status: null as number | null })
const methods = ['GET', 'POST', 'PUT', 'DELETE', 'PATCH']
const modules = ref<string[]>([])
const page = ref(1)
const pageSize = ref(50)
const total = ref(0)
const rows = ref<ApiRow[]>([])
const loading = ref(false)
const syncing = ref(false)
const remarkVisible = ref(false)
const current = ref<ApiRow | null>(null)
const remarkText = ref('')

function methodTag(m: string) {
  if (m === 'GET') return 'success'
  if (m === 'POST') return 'primary'
  if (m === 'PUT') return 'warning'
  if (m === 'DELETE') return 'danger'
  return 'info'
}

async function loadData() {
  loading.value = true
  try {
    const res: any = await api.get('/api-manage/list', {
      params: {
        keyword: q.keyword || undefined,
        method: q.method || undefined,
        module: q.module || undefined,
        status: q.status,
        page: page.value,
        page_size: pageSize.value,
      },
    })
    rows.value = res.items || []
    total.value = res.total || 0
  } catch { rows.value = []; total.value = 0 }
  finally { loading.value = false }
}

async function loadModules() {
  try {
    const res: any = await api.get('/api-manage/modules')
    modules.value = res.items || []
  } catch { modules.value = [] }
}

function reset() {
  q.keyword = ''; q.method = ''; q.module = ''; q.status = null
  page.value = 1
  loadData()
}

async function syncApis() {
  syncing.value = true
  try {
    const res: any = await api.post('/api-manage/sync')
    ElMessage.success(t('apimgr.syncResult', { added: res.added || 0, updated: res.updated || 0 }))
    await loadModules()
    loadData()
  } finally { syncing.value = false }
}

async function toggleStatus(row: ApiRow) {
  try {
    await api.post(`/api-manage/${row.id}/status`, {}, { params: { status: row.status } })
  } catch { loadData() }
}

function openRemark(row: ApiRow) {
  current.value = row
  remarkText.value = row.remark || ''
  remarkVisible.value = true
}

async function saveRemark() {
  if (!current.value) return
  await api.put(`/api-manage/${current.value.id}`, { remark: remarkText.value })
  ElMessage.success(t('common.saved'))
  remarkVisible.value = false
  loadData()
}

async function remove(row: ApiRow) {
  try {
    await ElMessageBox.confirm(t('apimgr.deleteConfirm', { path: row.path }), t('common.tip'), { type: 'warning' })
    await api.delete(`/api-manage/${row.id}`)
    ElMessage.success(t('common.deleted'))
    loadData()
  } catch { /* 取消 */ }
}

onMounted(() => { loadModules(); loadData() })
</script>

<style scoped>
</style>
