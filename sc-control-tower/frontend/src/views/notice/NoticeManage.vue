<template>
  <div class="list-page">
    <div class="notice-bar">
      <el-icon><InfoFilled /></el-icon>
      <span>{{ t('notice.manageTip') }}</span>
    </div>

    <div class="search-card">
      <el-form :inline="true" @submit.prevent>
        <el-form-item :label="t('notice.title')">
          <el-input v-model="q.title" :placeholder="t('notice.titlePlaceholder')" clearable @keyup.enter="loadData" />
        </el-form-item>
        <el-form-item :label="t('notice.status')">
          <el-select v-model="q.status" :placeholder="t('common.pleaseSelect')" clearable style="width:130px">
            <el-option :label="t('notice.stPublished')" :value="1" />
            <el-option :label="t('notice.stPending')" :value="2" />
            <el-option :label="t('notice.stDraft')" :value="0" />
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
          <el-button type="primary" @click="goPublish()"><el-icon><Plus /></el-icon> {{ t('notice.publish') }}</el-button>
        </div>
        <div class="table-toolbar-right">
          <el-tooltip :content="t('common.refresh')" placement="top">
            <span class="table-toolbar-icon" @click="loadData"><el-icon><Refresh /></el-icon></span>
          </el-tooltip>
        </div>
      </div>

      <div class="table-flex">
        <el-table :data="rows" v-loading="loading" border stripe size="small" height="100%">
          <el-table-column type="index" :label="t('syslog.seq')" width="55" align="center" />
          <el-table-column prop="title" :label="t('notice.title')" min-width="200" show-overflow-tooltip sortable />
          <el-table-column prop="summary" :label="t('notice.summary')" min-width="240" show-overflow-tooltip />
          <el-table-column prop="publisher_name" :label="t('notice.publisher')" width="110">
            <template #default="{ row }">{{ row.publisher_name || row.publisher || '-' }}</template>
          </el-table-column>
          <el-table-column prop="created_time" :label="t('notice.createdTime')" min-width="165" sortable />
          <el-table-column prop="publish_mode" :label="t('notice.publishMode')" width="110" align="center">
            <template #default="{ row }">{{ row.publish_mode === 2 ? t('notice.scheduled') : t('notice.immediate') }}</template>
          </el-table-column>
          <el-table-column prop="scheduled_time" :label="t('notice.scheduledTime')" min-width="165">
            <template #default="{ row }">{{ row.scheduled_time || '-' }}</template>
          </el-table-column>
          <el-table-column prop="scope_text" :label="t('notice.receiverScope')" min-width="140" show-overflow-tooltip />
          <el-table-column prop="status" :label="t('notice.status')" width="100" align="center">
            <template #default="{ row }">
              <el-tag :type="statusTag(row.status)" size="small">{{ statusLabel(row.status) }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column :label="t('issue.op')" width="150" align="center" fixed="right">
            <template #default="{ row }">
              <el-tooltip :content="t('notice.detail')" placement="top">
                <el-button link class="op-btn" @click="openDetail(row)"><el-icon><View /></el-icon></el-button>
              </el-tooltip>
              <el-tooltip :content="t('issue.edit')" placement="top">
                <el-button link class="op-btn" @click="openEdit(row)"><el-icon><EditPen /></el-icon></el-button>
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
          :page-sizes="[10, 20, 50, 100]" layout="total, sizes, prev, pager, next, jumper"
          @size-change="loadData" @current-change="loadData" />
      </div>
    </div>

    <!-- 详情：上半通知信息 + 下半接收人阅读明细 -->
    <el-dialog v-model="detailVisible" :title="t('notice.detail')" width="900px" top="4vh">
      <template v-if="current">
        <el-descriptions :column="2" border size="small">
          <el-descriptions-item :label="t('notice.title')" :span="2">{{ current.title }}</el-descriptions-item>
          <el-descriptions-item :label="t('notice.publisher')">{{ current.publisher_name || current.publisher }}</el-descriptions-item>
          <el-descriptions-item :label="t('notice.publishMode')">{{ current.publish_mode === 2 ? t('notice.scheduled') : t('notice.immediate') }}</el-descriptions-item>
          <el-descriptions-item :label="t('notice.createdTime')">{{ current.created_time }}</el-descriptions-item>
          <el-descriptions-item :label="t('notice.scheduledTime')">{{ current.scheduled_time || '-' }}</el-descriptions-item>
          <el-descriptions-item :label="t('notice.receiverScope')" :span="2">{{ current.scope_text }}</el-descriptions-item>
        </el-descriptions>
        <div class="detail-section-title">{{ t('notice.content') }}</div>
        <div class="detail-content" v-html="current.content"></div>
        <div class="detail-section-title">
          {{ t('notice.receipts') }}
          <span class="receipt-stat">{{ t('notice.readStat', { read: stats.read, total: stats.total }) }}</span>
        </div>
        <el-table :data="receipts" border stripe size="small" max-height="260">
          <el-table-column type="index" :label="t('syslog.seq')" width="55" align="center" />
          <el-table-column prop="usercode" :label="t('notice.receiver')" min-width="120" />
          <el-table-column prop="username" :label="t('notice.receiverName')" min-width="140" />
          <el-table-column prop="is_read" :label="t('notice.readStatus')" width="100" align="center">
            <template #default="{ row }">
              <el-tag :type="row.is_read ? 'success' : 'info'" size="small">
                {{ row.is_read ? t('notice.read') : t('notice.unread') }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="read_time" :label="t('notice.readTime')" min-width="165">
            <template #default="{ row }">{{ row.read_time || '-' }}</template>
          </el-table-column>
        </el-table>
      </template>
    </el-dialog>

    <!-- 编辑：复用发布页表单简化版 -->
    <el-dialog v-model="editVisible" :title="t('notice.edit')" width="720px" top="4vh">
      <el-form :model="editForm" label-width="100px">
        <el-form-item :label="t('notice.title')" required>
          <el-input v-model="editForm.title" maxlength="200" />
        </el-form-item>
        <el-form-item :label="t('notice.content')" required>
          <RichTextEditor v-model="editForm.content" :max-length="20000" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="editVisible = false">{{ t('common.cancel') }}</el-button>
        <el-button v-action="'save'" type="primary" :loading="saving" @click="saveEdit">{{ t('common.save') }}</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search, RefreshRight, Refresh, Plus, View, EditPen, Delete, InfoFilled } from '@element-plus/icons-vue'
import RichTextEditor from '../../components/RichTextEditor.vue'
import api from '../../api'
import { navigate } from '../../utils/navigate'

const { t } = useI18n()

/** 跳转到「发布公告」页面（地址栏固定为 #/page，故走内部导航） */
function goPublish() { navigate('/notice/publish') }

interface Row {
  id: number; title: string; summary: string; content: string; publisher: string;
  publisher_name: string; created_time: string; publish_mode: number;
  scheduled_time: string; scope_text: string; status: number;
}
interface Receipt { usercode: string; username: string; is_read: number; read_time: string }

const q = reactive({ title: '', status: null as number | null })
const page = ref(1)
const pageSize = ref(10)
const total = ref(0)
const rows = ref<Row[]>([])
const loading = ref(false)

const detailVisible = ref(false)
const current = ref<Row | null>(null)
const receipts = ref<Receipt[]>([])
const stats = reactive({ read: 0, total: 0 })

const editVisible = ref(false)
const saving = ref(false)
const editForm = reactive({ id: 0, title: '', content: '' })

function statusLabel(s: number) {
  if (s === 1) return t('notice.stPublished')
  if (s === 2) return t('notice.stPending')
  return t('notice.stDraft')
}
function statusTag(s: number) { return s === 1 ? 'success' : (s === 2 ? 'warning' : 'info') }

async function loadData() {
  loading.value = true
  try {
    const res: any = await api.get('/notice/manage/list', {
      params: { title: q.title || undefined, status: q.status, page: page.value, page_size: pageSize.value },
    })
    rows.value = res.items || []
    total.value = res.total || 0
  } catch { rows.value = []; total.value = 0 }
  finally { loading.value = false }
}

function reset() { q.title = ''; q.status = null; page.value = 1; loadData() }

async function openDetail(row: Row) {
  const res: any = await api.get(`/notice/manage/${row.id}`)
  current.value = { ...row, ...res }
  const rr: any = await api.get(`/notice/manage/${row.id}/receipts`)
  receipts.value = rr.items || []
  stats.read = rr.stats?.read || 0
  stats.total = rr.stats?.total || 0
  detailVisible.value = true
}

async function openEdit(row: Row) {
  try {
    const detail: any = await api.get(`/notice/manage/${row.id}`)
    current.value = { ...row, ...detail }
    editForm.id = row.id
    editForm.title = detail.title || row.title
    editForm.content = detail.content || ''
    detailVisible.value = false
    editVisible.value = true
  } catch { /* 拦截器已提示 */ }
}

async function saveEdit() {
  if (!editForm.title.trim()) { ElMessage.warning(t('notice.titleRequired')); return }
  saving.value = true
  try {
    await api.put(`/notice/${editForm.id}`, {
      title: editForm.title, content: editForm.content,
      publish_mode: current.value?.publish_mode || 1,
      scheduled_time: current.value?.scheduled_time || null,
      scopes: (current.value as any)?.scopes || [],
    })
    ElMessage.success(t('common.saved'))
    editVisible.value = false
    loadData()
  } finally { saving.value = false }
}

async function remove(row: Row) {
  try {
    await ElMessageBox.confirm(t('notice.deleteConfirm', { name: row.title }), t('common.tip'), { type: 'warning' })
    await api.delete(`/notice/${row.id}`)
    ElMessage.success(t('common.deleted'))
    loadData()
  } catch { /* 取消 */ }
}

onMounted(() => { loadData() })
</script>

<style scoped>
.detail-section-title { font-size: 14px; font-weight: 600; color: #303133; margin: 18px 0 10px; }
.detail-content { border: 1px solid #ebeef5; border-radius: 4px; padding: 12px; min-height: 80px; line-height: 1.8; }
.receipt-stat { font-size: 12px; font-weight: 400; color: #909399; margin-left: 10px; }
</style>
