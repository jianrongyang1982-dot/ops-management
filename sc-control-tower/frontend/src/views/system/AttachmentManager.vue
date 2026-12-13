<template>
  <div class="list-page">
    <div class="search-card">
      <el-form :inline="true" @submit.prevent>
        <el-form-item :label="t('attachment.kw')">
          <el-input
            v-model="keyword" :placeholder="t('attachment.kwPh')" clearable
            style="width: 240px" @keyup.enter="loadData"
          >
            <template #prefix><el-icon><Search /></el-icon></template>
          </el-input>
        </el-form-item>
        <el-form-item>
          <el-checkbox v-model="asPublic">{{ t('attachment.publicOpt') }}</el-checkbox>
        </el-form-item>
      </el-form>
      <div class="search-card-actions">
        <el-upload
          action="#" :show-file-list="false" :http-request="doUpload" :disabled="uploading"
          class="upload-inline"
        >
          <el-button type="primary" :loading="uploading">
            <el-icon><UploadFilled /></el-icon> {{ t('attachment.upload') }}
          </el-button>
        </el-upload>
        <el-button :loading="loading" @click="loadData"><el-icon><Refresh /></el-icon> {{ t('common.refresh') }}</el-button>
      </div>
    </div>

    <div class="table-card">
      <div class="table-toolbar">
        <div class="table-toolbar-left">
          <span class="muted">{{ t('attachment.tip') }}</span>
        </div>
        <div class="table-toolbar-right">
          <span class="muted">{{ t('attachment.total', { n: items.length }) }}</span>
        </div>
      </div>

      <div class="table-flex">
        <el-table :data="items" v-loading="loading" border stripe size="small" height="100%">
          <el-table-column type="index" :label="t('attachment.seq')" width="60" align="center" />
          <el-table-column :label="t('attachment.colName')" min-width="260" show-overflow-tooltip>
            <template #default="{ row }">
              <span class="file-name" @click="download(row)">{{ row.filename }}</span>
            </template>
          </el-table-column>
          <el-table-column :label="t('attachment.colSize')" width="110" align="right">
            <template #default="{ row }">{{ fmtSize(row.size) }}</template>
          </el-table-column>
          <el-table-column prop="content_type" :label="t('attachment.colType')" min-width="150" show-overflow-tooltip />
          <el-table-column :label="t('attachment.colScope')" width="110" align="center">
            <template #default="{ row }">
              <el-tag size="small" :type="row.public ? 'warning' : 'info'" effect="plain">
                {{ row.public ? t('attachment.publicTag') : t('attachment.privateTag') }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column :label="t('attachment.colTime')" width="180" align="center">
            <template #default="{ row }">{{ fmtTime(row.last_modified) }}</template>
          </el-table-column>
          <el-table-column :label="t('attachment.action')" width="210" align="center" fixed="right">
            <template #default="{ row }">
              <el-button link type="primary" @click="download(row)"><el-icon><Download /></el-icon> {{ t('attachment.download') }}</el-button>
              <el-button link type="primary" @click="copyLink(row)"><el-icon><Link /></el-icon> {{ t('attachment.copyLink') }}</el-button>
              <el-button link type="danger" @click="remove(row)"><el-icon><Delete /></el-icon> {{ t('attachment.delete') }}</el-button>
            </template>
          </el-table-column>
          <template #empty>
            <div class="table-empty">{{ t('attachment.empty') }}</div>
          </template>
        </el-table>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search, Refresh, UploadFilled, Download, Link, Delete } from '@element-plus/icons-vue'
import { attachmentApi } from '../../api/attachment'

const { t } = useI18n()

const keyword = ref('')
const items = ref<any[]>([])
const loading = ref(false)
const uploading = ref(false)
const asPublic = ref(false)

function fmtSize(n: number) {
  const b = Number(n || 0)
  if (b < 1024) return `${b} B`
  if (b < 1024 * 1024) return `${(b / 1024).toFixed(1)} KB`
  if (b < 1024 * 1024 * 1024) return `${(b / 1024 / 1024).toFixed(1)} MB`
  return `${(b / 1024 / 1024 / 1024).toFixed(2)} GB`
}
function fmtTime(s: string) {
  if (!s) return '—'
  const d = new Date(s)
  if (isNaN(d.getTime())) return s
  const p = (x: number) => String(x).padStart(2, '0')
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`
}

async function loadData() {
  loading.value = true
  try {
    const res: any = await attachmentApi.list(keyword.value.trim())
    items.value = res.items || []
  } finally {
    loading.value = false
  }
}

async function doUpload(options: any) {
  const file: File = options.file
  uploading.value = true
  try {
    const res: any = await attachmentApi.upload(file, asPublic.value)
    ElMessage.success(t('attachment.uploaded', { name: res.filename || file.name }))
    await loadData()
  } catch (e: any) {
    ElMessage.error((t('attachment.uploadFailed') || '') + (e?.message || ''))
  } finally {
    uploading.value = false
  }
}

async function getUrl(row: any): Promise<string> {
  const res: any = await attachmentApi.url(row.object_key, row.public)
  return res.url
}

async function download(row: any) {
  try {
    const url = await getUrl(row)
    window.open(url, '_blank')
  } catch (e: any) {
    ElMessage.error((t('attachment.downloadFailed') || '') + (e?.message || ''))
  }
}

async function copyLink(row: any) {
  try {
    const url = await getUrl(row)
    if (navigator.clipboard && window.isSecureContext) {
      await navigator.clipboard.writeText(url)
    } else {
      const ta = document.createElement('textarea')
      ta.value = url
      ta.style.position = 'fixed'
      ta.style.left = '-9999px'
      document.body.appendChild(ta)
      ta.select()
      document.execCommand('copy')
      document.body.removeChild(ta)
    }
    ElMessage.success(t('attachment.copied'))
  } catch (e: any) {
    ElMessage.error((t('attachment.copyFailed') || '') + (e?.message || ''))
  }
}

async function remove(row: any) {
  try {
    await ElMessageBox.confirm(
      t('attachment.delConfirm', { name: row.filename }),
      t('common.tip'),
      { type: 'warning' },
    )
  } catch {
    return
  }
  try {
    await attachmentApi.remove(row.object_key, row.public)
    ElMessage.success(t('attachment.deleted'))
    await loadData()
  } catch (e: any) {
    ElMessage.error((t('attachment.deleteFailed') || '') + (e?.message || ''))
  }
}

onMounted(loadData)
</script>

<style scoped>
.muted { color: var(--el-text-color-secondary); font-size: 12px; }
.upload-inline { display: inline-block; }
.file-name { color: var(--el-color-primary); cursor: pointer; }
.file-name:hover { text-decoration: underline; }
.table-empty { color: var(--el-text-color-secondary); font-size: 13px; padding: 24px 0; }
</style>
