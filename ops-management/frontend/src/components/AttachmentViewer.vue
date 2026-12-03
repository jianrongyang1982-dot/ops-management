<template>
  <span class="attach-viewer">
    <el-link type="primary" @click="open">
      <el-icon><Paperclip /></el-icon> {{ fileName }}
    </el-link>
    <el-tooltip :content="t('issue.download')" placement="top">
      <el-button link class="attach-download" @click="download">
        <el-icon><Download /></el-icon>
      </el-button>
    </el-tooltip>

    <el-dialog v-model="visible" :title="fileName" width="900px" top="4vh"
      class="attach-dialog" destroy-on-close>
      <div v-loading="loading" class="preview-body">
        <!-- 图片 -->
        <div v-if="kind === 'image'" class="preview-image-wrap">
          <el-image v-if="blobUrl" :src="blobUrl" :zoom-rate="1.2"
            :preview-src-list="[blobUrl]" fit="contain" class="preview-image" />
        </div>

        <!-- PDF -->
        <iframe v-else-if="kind === 'pdf' && blobUrl" :src="blobUrl" class="preview-iframe" />

        <!-- 文本（TXT / DOCX） -->
        <pre v-else-if="kind === 'text'" class="preview-text">{{ textContent }}</pre>

        <!-- 表格（XLSX / XLS） -->
        <div v-else-if="kind === 'sheet'" class="preview-sheets">
          <el-tabs v-model="activeSheet">
            <el-tab-pane v-for="(sheet, idx) in sheets" :key="idx" :label="sheet.name" :name="String(idx)">
              <el-table :data="sheet.rowsWithKey" border stripe size="small" max-height="55vh">
                <el-table-column v-for="col in sheet.maxCols" :key="col - 1" :prop="String(col - 1)" :label="colLabel(col - 1)" min-width="100" />
              </el-table>
            </el-tab-pane>
          </el-tabs>
        </div>

        <!-- 不支持预览 -->
        <div v-else class="preview-unsupported">
          <el-icon :size="48"><Document /></el-icon>
          <p>{{ unsupportedReason }}</p>
          <el-button type="primary" @click="download"><el-icon><Download /></el-icon> {{ t('issue.download') }}</el-button>
        </div>
      </div>
    </el-dialog>
  </span>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage } from 'element-plus'
import { Paperclip, Download, Document } from '@element-plus/icons-vue'
import api from '../api'
import { useUserStore } from '../stores/user'

const props = defineProps<{ attachId: number; fileName: string }>()
const { t } = useI18n()
const userStore = useUserStore()

const visible = ref(false)
const loading = ref(false)
const kind = ref('')
const blobUrl = ref('')
const textContent = ref('')
const sheets = ref<any[]>([])
const activeSheet = ref('0')
const unsupportedReason = ref('')

const ext = computed(() => (props.fileName || '').split('.').pop()?.toLowerCase() || '')

function colLabel(index: number) {
  let n = index, s = ''
  do { s = String.fromCharCode(65 + (n % 26)) + s; n = Math.floor(n / 26) - 1 } while (n >= 0)
  return s
}

async function open() {
  visible.value = true
  loading.value = true
  kind.value = ''
  blobUrl.value = ''
  textContent.value = ''
  sheets.value = []
  const e = ext.value
  try {
    if (['png', 'jpg', 'jpeg', 'gif'].includes(e)) {
      kind.value = 'image'
      await loadInline('image')
    } else if (e === 'pdf') {
      kind.value = 'pdf'
      await loadInline('pdf')
    } else {
      const meta: any = await api.get(`/issue/attachment/${props.attachId}/preview`)
      kind.value = meta.kind
      if (meta.kind === 'text') {
        textContent.value = meta.text || ''
      } else if (meta.kind === 'sheet') {
        sheets.value = (meta.sheets || []).map((s: any) => {
          const cols = Math.max(1, ...s.rows.map((r: any[]) => r.length))
          return {
            name: s.name,
            maxCols: cols,
            rowsWithKey: s.rows.map((r: any[], i: number) => {
              const obj: Record<string, string> = { _idx: String(i) }
              r.forEach((v, ci) => { obj[String(ci)] = v })
              return obj
            }),
          }
        })
        activeSheet.value = '0'
      } else if (meta.kind === 'binary') {
        // 理论上图片/pdf 走上面分支，这里兜底
        const inlineKind = ['png', 'jpg', 'jpeg', 'gif'].includes(meta.ext) ? 'image' as const : 'pdf' as const
        kind.value = inlineKind
        await loadInline(inlineKind)
      } else {
        unsupportedReason.value = meta.reason || t('issue.previewUnsupported')
      }
    }
  } catch {
    kind.value = 'unsupported'
    unsupportedReason.value = t('issue.previewFailed')
  } finally {
    loading.value = false
  }
}

async function loadInline(expected: 'image' | 'pdf') {
  const res = await fetch(`/api/issue/attachment/${props.attachId}/inline`, {
    headers: { Authorization: `Bearer ${userStore.token}` },
  })
  if (!res.ok) throw new Error('load failed')
  const blob = await res.blob()
  blobUrl.value = URL.createObjectURL(blob)
  void expected
}

async function download() {
  try {
    const res = await fetch(`/api/issue/attachment/${props.attachId}/download`, {
      headers: { Authorization: `Bearer ${userStore.token}` },
    })
    if (!res.ok) throw new Error('download failed')
    const blob = await res.blob()
    const a = document.createElement('a')
    a.href = URL.createObjectURL(blob)
    a.download = props.fileName || 'attachment'
    a.click()
    URL.revokeObjectURL(a.href)
  } catch {
    ElMessage.error(t('issue.downloadFailed'))
  }
}
</script>

<style scoped>
.attach-viewer { display: inline-flex; align-items: center; gap: 2px; }
.attach-download { padding: 2px 4px; color: #909399; }
.attach-download:hover { color: var(--el-color-primary); }
.preview-body { min-height: 240px; }
.preview-image-wrap { text-align: center; background: #f5f7fa; border-radius: 4px; padding: 12px; }
.preview-image { max-width: 100%; max-height: 62vh; }
.preview-iframe { width: 100%; height: 68vh; border: 1px solid #ebeef5; border-radius: 4px; }
.preview-text { background: #f5f7fa; border-radius: 4px; padding: 16px; font-family: var(--font-mono); font-size: 12px; line-height: 1.7; white-space: pre-wrap; word-break: break-all; max-height: 62vh; overflow: auto; margin: 0; }
.preview-sheets :deep(.el-tabs__content) { padding-top: 8px; }
.preview-unsupported { display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 14px; padding: 48px 0; color: #909399; }
.preview-unsupported p { margin: 0; font-size: 14px; }
</style>
