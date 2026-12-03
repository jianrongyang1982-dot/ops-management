<template>
  <div class="list-page">
    <div class="notice-bar">
      <el-icon><InfoFilled /></el-icon>
      <span>{{ t('ann.tip') }}</span>
    </div>

    <div class="search-card">
      <el-form :inline="true" @submit.prevent>
        <el-form-item :label="t('ann.title')">
          <el-input v-model="q.keyword" :placeholder="t('ann.titlePlaceholder')" clearable @keyup.enter="loadData" />
        </el-form-item>
        <el-form-item :label="t('ann.status')">
          <el-select v-model="q.status" :placeholder="t('common.pleaseSelect')" clearable style="width:130px">
            <el-option :label="t('ann.draft')" :value="0" />
            <el-option :label="t('ann.published')" :value="1" />
          </el-select>
        </el-form-item>
        <el-form-item :label="t('ann.type')">
          <el-select v-model="q.announ_type" :placeholder="t('common.pleaseSelect')" clearable style="width:130px">
            <el-option :label="t('ann.typeNotice')" value="notice" />
            <el-option :label="t('ann.typeNews')" value="news" />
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
          <el-button type="primary" @click="openCreate"><el-icon><Plus /></el-icon> {{ t('ann.create') }}</el-button>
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
          <el-table-column prop="title" :label="t('ann.title')" min-width="220" show-overflow-tooltip sortable>
            <template #default="{ row }">
              <span v-if="row.is_top" class="top-tag">{{ t('ann.top') }}</span>
              {{ row.title }}
            </template>
          </el-table-column>
          <el-table-column prop="announ_type" :label="t('ann.type')" width="110" align="center">
            <template #default="{ row }">
              <el-tag size="small" :type="row.announ_type === 'news' ? 'warning' : 'info'">
                {{ row.announ_type === 'news' ? t('ann.typeNews') : t('ann.typeNotice') }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="status" :label="t('ann.status')" width="100" align="center">
            <template #default="{ row }">
              <el-tag :type="row.status ? 'success' : 'info'" size="small">
                {{ row.status ? t('ann.published') : t('ann.draft') }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="publisher_name" :label="t('ann.publisher')" min-width="120">
            <template #default="{ row }">{{ row.publisher_name || row.publisher || '-' }}</template>
          </el-table-column>
          <el-table-column prop="publish_time" :label="t('ann.publishTime')" min-width="170" sortable>
            <template #default="{ row }">{{ row.publish_time || '-' }}</template>
          </el-table-column>
          <el-table-column prop="updated_time" :label="t('ann.updateTime')" min-width="170" sortable />
          <el-table-column :label="t('issue.op')" width="220" align="center" fixed="right">
            <template #default="{ row }">
              <el-tooltip :content="t('issue.view')" placement="top">
                <el-button link class="op-btn" @click="openDetail(row)"><el-icon><View /></el-icon></el-button>
              </el-tooltip>
              <el-tooltip :content="t('issue.edit')" placement="top">
                <el-button link class="op-btn" @click="openEdit(row)"><el-icon><EditPen /></el-icon></el-button>
              </el-tooltip>
              <el-tooltip :content="row.status ? t('ann.revoke') : t('ann.publish')" placement="top">
                <el-button link class="op-btn" :style="{ color: row.status ? '#e6a23c' : '#67c23a' }" @click="toggleStatus(row)">
                  <el-icon><component :is="row.status ? RefreshLeft : Promotion" /></el-icon>
                </el-button>
              </el-tooltip>
              <el-tooltip :content="t('ann.top')" placement="top">
                <el-button link class="op-btn" :style="{ color: row.is_top ? '#409eff' : '#c0c4cc' }" @click="toggleTop(row)">
                  <el-icon><Star /></el-icon>
                </el-button>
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
          :page-sizes="[20, 50, 100]" layout="total, sizes, prev, pager, next, jumper"
          @size-change="loadData" @current-change="loadData" />
      </div>
    </div>

    <el-dialog v-model="formVisible" :title="editId ? t('ann.edit') : t('ann.create')" width="720px">
      <el-form :model="form" label-width="90px">
        <el-form-item :label="t('ann.title')" required>
          <el-input v-model="form.title" :placeholder="t('ann.titlePlaceholder')" maxlength="200" />
        </el-form-item>
        <el-form-item :label="t('ann.type')">
          <el-radio-group v-model="form.announ_type">
            <el-radio value="notice">{{ t('ann.typeNotice') }}</el-radio>
            <el-radio value="news">{{ t('ann.typeNews') }}</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item :label="t('ann.content')" required>
          <el-input v-model="form.content" type="textarea" :rows="10" :placeholder="t('ann.contentPlaceholder')" />
        </el-form-item>
        <el-form-item :label="t('ann.top')">
          <el-switch v-model="form.is_topBool" />
        </el-form-item>
        <el-form-item :label="t('ann.status')">
          <el-radio-group v-model="form.status">
            <el-radio :value="0">{{ t('ann.draft') }}</el-radio>
            <el-radio :value="1">{{ t('ann.published') }}</el-radio>
          </el-radio-group>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="formVisible = false">{{ t('common.cancel') }}</el-button>
        <el-button type="primary" :loading="saving" @click="submit">{{ t('common.save') }}</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="detailVisible" :title="t('ann.detailTitle')" width="720px">
      <template v-if="current">
        <h3 style="margin:0 0 8px">{{ current.title }}</h3>
        <div style="color:#909399;font-size:12px;margin-bottom:16px">
          {{ current.publisher_name || current.publisher }} · {{ current.publish_time || current.created_time }}
        </div>
        <div class="ann-content">{{ current.content }}</div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Search, RefreshRight, Refresh, Plus, View, EditPen, Delete, Star, RefreshLeft, Promotion, InfoFilled,
} from '@element-plus/icons-vue'
import api from '../../api'

const { t } = useI18n()

interface AnnRow {
  id: number; title: string; content: string; announ_type: string; status: number;
  is_top: number; publisher: string; publisher_name: string; publish_time: string;
  created_time: string; updated_time: string;
}

const q = reactive({ keyword: '', status: null as number | null, announ_type: '' })
const page = ref(1)
const pageSize = ref(50)
const total = ref(0)
const rows = ref<AnnRow[]>([])
const loading = ref(false)

const formVisible = ref(false)
const detailVisible = ref(false)
const editId = ref<number | null>(null)
const saving = ref(false)
const current = ref<AnnRow | null>(null)
const form = reactive({ title: '', content: '', announ_type: 'notice', status: 0, is_topBool: false })

async function loadData() {
  loading.value = true
  try {
    const res: any = await api.get('/announcement/list', {
      params: {
        keyword: q.keyword || undefined,
        status: q.status,
        announ_type: q.announ_type || undefined,
        page: page.value,
        page_size: pageSize.value,
      },
    })
    rows.value = res.items || []
    total.value = res.total || 0
  } catch { rows.value = []; total.value = 0 }
  finally { loading.value = false }
}

function reset() {
  q.keyword = ''; q.status = null; q.announ_type = ''
  page.value = 1
  loadData()
}

function openCreate() {
  editId.value = null
  form.title = ''; form.content = ''; form.announ_type = 'notice'
  form.status = 0; form.is_topBool = false
  formVisible.value = true
}

function openEdit(row: AnnRow) {
  editId.value = row.id
  form.title = row.title; form.content = row.content; form.announ_type = row.announ_type
  form.status = row.status; form.is_topBool = !!row.is_top
  formVisible.value = true
}

function openDetail(row: AnnRow) { current.value = row; detailVisible.value = true }

async function submit() {
  if (!form.title.trim()) { ElMessage.warning(t('ann.titleRequired')); return }
  if (!form.content.trim()) { ElMessage.warning(t('ann.contentRequired')); return }
  saving.value = true
  try {
    const payload = {
      title: form.title, content: form.content, announ_type: form.announ_type,
      status: form.status, is_top: form.is_topBool ? 1 : 0,
    }
    if (editId.value) await api.put(`/announcement/${editId.value}`, payload)
    else await api.post('/announcement/create', payload)
    ElMessage.success(t('common.saved'))
    formVisible.value = false
    loadData()
  } finally { saving.value = false }
}

async function toggleStatus(row: AnnRow) {
  await api.post(`/announcement/${row.id}/status`, { status: row.status ? 0 : 1 }, { params: { status: row.status ? 0 : 1 } })
  // POST 用 JSON body，后端 status 由 query 接收，这里统一下：直接带 query
  loadData()
}

async function toggleTop(row: AnnRow) {
  await api.post(`/announcement/${row.id}/top`, {}, { params: { is_top: row.is_top ? 0 : 1 } })
  loadData()
}

async function remove(row: AnnRow) {
  try {
    await ElMessageBox.confirm(t('ann.deleteConfirm', { name: row.title }), t('common.tip'), { type: 'warning' })
    await api.delete(`/announcement/${row.id}`)
    ElMessage.success(t('common.deleted'))
    loadData()
  } catch { /* 取消 */ }
}

onMounted(() => { loadData() })
</script>

<style scoped>
.top-tag { color: #f56c6c; font-size: 11px; margin-right: 4px; }
.ann-content { white-space: pre-wrap; line-height: 1.8; font-size: 14px; color: #303133; }
</style>
