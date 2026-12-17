<template>
  <div class="list-page">
    <div class="notice-bar">
      <el-icon><InfoFilled /></el-icon>
      <span>{{ t('notice.listTip') }}</span>
    </div>

    <div class="search-card">
      <el-form :inline="true" @submit.prevent>
        <el-form-item :label="t('notice.title')">
          <el-input v-model="q.title" :placeholder="t('notice.titlePlaceholder')" clearable @keyup.enter="loadData" />
        </el-form-item>
        <el-form-item :label="t('notice.readStatus')">
          <el-select v-model="q.is_read" :placeholder="t('notice.allStatus')" clearable style="width:130px">
            <el-option :label="t('notice.unread')" :value="0" />
            <el-option :label="t('notice.read')" :value="1" />
          </el-select>
        </el-form-item>
      </el-form>
      <div class="search-card-actions">
        <el-button @click="reset"><el-icon><RefreshRight /></el-icon> {{ t('common.reset') }}</el-button>
        <el-button v-action="'query'" type="primary" @click="loadData"><el-icon><Search /></el-icon> {{ t('common.search') }}</el-button>
      </div>
    </div>

    <div class="table-card">
      <div class="table-toolbar">
        <div class="table-toolbar-left">
          <el-button type="primary" plain :loading="markingAll" @click="markAll">
            <el-icon><CircleCheck /></el-icon> {{ t('notice.markAllRead') }}
          </el-button>
        </div>
        <div class="table-toolbar-right">
          <el-tooltip :content="t('common.refresh')" placement="top">
            <span class="table-toolbar-icon" @click="loadData"><el-icon><Refresh /></el-icon></span>
          </el-tooltip>
        </div>
      </div>

      <div class="table-flex">
        <el-table :data="rows" v-loading="loading" border stripe size="small" height="100%"
          :row-class-name="rowClass">
          <el-table-column type="index" :label="t('syslog.seq')" width="55" align="center" />
          <el-table-column prop="title" :label="t('notice.title')" min-width="200" show-overflow-tooltip sortable>
            <template #default="{ row }">
              <span v-if="!row.is_read" class="unread-dot"></span>
              {{ row.title }}
            </template>
          </el-table-column>
          <el-table-column prop="summary" :label="t('notice.summary')" min-width="260" show-overflow-tooltip />
          <el-table-column prop="publisher_name" :label="t('notice.publisher')" width="110">
            <template #default="{ row }">{{ row.publisher_name || '-' }}</template>
          </el-table-column>
          <el-table-column prop="published_time" :label="t('notice.publishTime')" min-width="165" sortable />
          <el-table-column prop="status" :label="t('notice.status')" width="90" align="center">
            <template #default="{ row }">
              <el-tag :type="row.is_read ? 'info' : 'success'" size="small">{{ row.status }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="read_time" :label="t('notice.readTime')" min-width="165">
            <template #default="{ row }">{{ row.read_time || '-' }}</template>
          </el-table-column>
          <el-table-column :label="t('issue.op')" width="90" align="center" fixed="right">
            <template #default="{ row }">
              <el-tooltip :content="t('notice.detail')" placement="top">
                <el-button link class="op-btn" @click="openDetail(row)"><el-icon><View /></el-icon></el-button>
              </el-tooltip>
            </template>
          </el-table-column>
        </el-table>
      </div>

      <div class="pager">
        <el-pagination v-model:current-page="page" v-model:page-size="pageSize" :total="total"
          :page-sizes="[10, 20, 50, 100]" layout="total, sizes, prev, pager, next, jumper"
          @size-change="loadData" @current-change="loadData" />
      </div>
    </div>

    <el-dialog v-model="detailVisible" :title="t('notice.detail')" width="760px">
      <template v-if="current">
        <h2 style="margin:0 0 10px">{{ current.title }}</h2>
        <div class="detail-meta">
          {{ t('notice.publisher') }}: {{ current.publisher_name }} &nbsp;·&nbsp;
          {{ t('notice.publishTime') }}: {{ current.published_time }}
        </div>
        <div class="detail-content" v-html="current.content"></div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage } from 'element-plus'
import { Search, RefreshRight, Refresh, View, InfoFilled, CircleCheck } from '@element-plus/icons-vue'
import api from '../../api'

const { t } = useI18n()

interface Row {
  id: number; title: string; summary: string; publisher_name: string;
  published_time: string; is_read: number; read_time: string; status: string;
}

const q = reactive({ title: '', is_read: null as number | null })
const page = ref(1)
const pageSize = ref(10)
const total = ref(0)
const rows = ref<Row[]>([])
const loading = ref(false)
const markingAll = ref(false)
const detailVisible = ref(false)
const current = ref<any>(null)

function rowClass({ row }: { row: Row }) {
  return row.is_read ? '' : 'row-unread'
}

async function loadData() {
  loading.value = true
  try {
    const res: any = await api.get('/notice/my/list', {
      params: { title: q.title || undefined, is_read: q.is_read, page: page.value, page_size: pageSize.value },
    })
    rows.value = res.items || []
    total.value = res.total || 0
  } catch { rows.value = []; total.value = 0 }
  finally { loading.value = false }
}

function reset() { q.title = ''; q.is_read = null; page.value = 1; loadData() }

async function openDetail(row: Row) {
  try {
    const res: any = await api.get(`/notice/my/${row.id}`)
    current.value = res
    detailVisible.value = true
    if (!row.is_read) {
      await api.post(`/notice/my/${row.id}/read`)
      row.is_read = 1
      row.status = t('notice.read')
      row.read_time = new Date().toLocaleString('sv-SE').replace('T', ' ').slice(0, 19)
    }
  } catch { /* 拦截器已提示 */ }
}

async function markAll() {
  markingAll.value = true
  try {
    const res: any = await api.post('/notice/my/read-all')
    ElMessage.success(t('notice.markAllResult', { n: res.count || 0 }))
    loadData()
    window.dispatchEvent(new CustomEvent('notice-read-changed'))
  } finally { markingAll.value = false }
}

onMounted(() => { loadData() })
</script>

<style scoped>
.unread-dot { display: inline-block; width: 6px; height: 6px; border-radius: 50%; background: #f56c6c; margin-right: 6px; vertical-align: middle; }
:deep(.row-unread) { font-weight: 500; }
.detail-meta { font-size: 12px; color: #909399; margin-bottom: 16px; }
.detail-content { border: 1px solid #ebeef5; border-radius: 4px; padding: 16px; min-height: 160px; line-height: 1.8; }
</style>
