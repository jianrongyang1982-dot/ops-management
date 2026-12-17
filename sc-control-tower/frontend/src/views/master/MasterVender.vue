<template>
  <div class="list-page">
    <div class="search-card">
      <el-form @submit.prevent>
        <div class="search-grid">
          <el-form-item :label="t('master.venderCode')">
            <el-input v-model="codeKw" :placeholder="t('master.venderCodeHint')" clearable @keyup.enter="loadData" />
          </el-form-item>
          <el-form-item :label="t('master.venderName')">
            <el-input v-model="nameKw" :placeholder="t('master.venderNameHint')" clearable @keyup.enter="loadData" />
          </el-form-item>
        </div>
      </el-form>
      <div class="search-card-actions">
        <el-button v-action="'/master/vender:export'" :loading="exporting" @click="exportCsv"><el-icon><Download /></el-icon> {{ t('common.export') }}</el-button>
        <el-button @click="reset"><el-icon><RefreshRight /></el-icon> {{ t('master.reset') }}</el-button>
        <el-button v-action="'/master/vender:query'" type="primary" @click="loadData"><el-icon><Search /></el-icon> {{ t('master.search') }}</el-button>
      </div>
    </div>

    <div class="master-place-split">
      <div class="table-card">
        <div class="table-toolbar">
          <div class="table-toolbar-left">
            <span class="master-readonly-tip"><el-icon><Lock /></el-icon> {{ t('master.readOnly') }}</span>
          </div>
          <div class="table-toolbar-right">
            <el-tooltip :content="t('common.refresh')" placement="top">
              <span class="table-toolbar-icon" @click="loadData"><el-icon><Refresh /></el-icon></span>
            </el-tooltip>
          </div>
        </div>
        <div class="table-flex">
          <el-table :data="rows" v-loading="loading" border stripe size="small" height="100%"
                    highlight-current-row @row-click="openDetail">
            <el-table-column type="index" :label="t('master.index')" width="55" align="center" />
            <el-table-column
              v-for="c in columns" :key="c.field" :prop="c.field" :label="colLabel(c)"
              :min-width="140" show-overflow-tooltip sortable
            />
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

      <div class="master-place-detail">
        <div class="master-pane-head">{{ t('master.venderDetail') }}</div>
        <div class="master-place-detail-body" v-if="detailRow">
          <div v-for="c in columns" :key="c.field" class="master-detail-item">
            <div class="master-detail-label">{{ colLabel(c) }}</div>
            <div class="master-detail-value">{{ detailRow[c.field] ?? '—' }}</div>
          </div>
        </div>
        <el-empty v-else :description="t('master.selectHint')" />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage } from 'element-plus'
import { Search, Refresh, RefreshRight, Lock, Download } from '@element-plus/icons-vue'
import { queryMaster, ConditionBuilder } from '../../api/masterQuery'
import { downloadCsv, collectAllPages, stamp } from '../../utils/export'

const { t, te } = useI18n()

function colLabel(c: Column): string {
  const key = 'master.fields.' + String(c.field || '').toLowerCase()
  return te(key) ? t(key) : (c.label || c.field)
}

interface Column { field: string; label: string; type: string; key: string }

const columns = ref<Column[]>([])
const rows = ref<any[]>([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(50)
const codeKw = ref('')
const nameKw = ref('')
const loading = ref(false)
const exporting = ref(false)
const detailRow = ref<any>(null)

/** 组装查询条件：供应商编码、供应商名称 两个独立模糊查询框 */
function buildCondition() {
  const cond = new ConditionBuilder()
  cond.add('code_kw', 'eq', codeKw.value.trim())
  cond.add('name_kw', 'eq', nameKw.value.trim())
  return cond.build()
}

async function loadData() {
  loading.value = true
  try {
    const res = await queryMaster('vender', page.value, pageSize.value, buildCondition())
    rows.value = res.pageData
    total.value = res.total
    if (!columns.value.length && res.columns.length) columns.value = res.columns
  } catch { rows.value = []; total.value = 0 }
  finally { loading.value = false }
}

async function exportCsv() {
  exporting.value = true
  try {
    const all = await collectAllPages<any>(async (p, ps) => {
      const r = await queryMaster('vender', p, ps, buildCondition())
      return { items: r.pageData, total: r.total }
    }, 500)
    const header = columns.value.map((c) => colLabel(c))
    const data = all.map((row) => columns.value.map((c) => row[c.field] ?? ''))
    downloadCsv(`vender_${stamp()}.csv`, header, data)
  } catch (e: any) {
    ElMessage.error((t('common.exportFailed') || '') + (e?.message || ''))
  } finally {
    exporting.value = false
  }
}

function openDetail(row: any) { detailRow.value = row }
function reset() { codeKw.value = ''; nameKw.value = ''; page.value = 1; detailRow.value = null; loadData() }

onMounted(() => { loadData() })
</script>

<style scoped>
.master-place-split { display: flex; gap: 12px; flex: 1; min-height: 0; }
.master-place-split .table-card { flex: 1; min-width: 0; }
.master-place-detail {
  width: 320px; flex-shrink: 0; display: flex; flex-direction: column;
  background: var(--fa-surface, #fff); border-radius: var(--fa-radius-xs, 6px);
  border: 1px solid var(--fa-border, #e6e8ec); overflow: hidden;
}
.master-pane-head {
  height: 40px; display: flex; align-items: center; padding: 0 12px;
  font-weight: 600; font-size: 13px; border-bottom: 1px solid var(--fa-border, #e6e8ec); flex-shrink: 0;
}
.master-place-detail-body { flex: 1; min-height: 0; overflow-y: auto; padding: 12px; }
.master-readonly-tip { display: inline-flex; align-items: center; gap: 4px; font-size: 12px; color: var(--fa-text-3, #6b7280); }
.master-detail-item { border-bottom: 1px solid var(--fa-border-subtle, #eef0f3); padding: 8px 0; }
.master-detail-item:last-child { border-bottom: none; }
.master-detail-label { font-size: 12px; color: var(--fa-text-3, #6b7280); margin-bottom: 4px; }
.master-detail-value { font-size: 13px; color: var(--fa-text-1, #111827); word-break: break-all; }

.search-grid { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 8px 16px; }
.search-grid :deep(.el-form-item) { display: flex; flex-direction: row; align-items: center; margin-bottom: 0; }
.search-grid :deep(.el-form-item__label) {
  width: 90px !important; flex: 0 0 90px; text-align: right; padding: 0 8px 0 0;
  line-height: 32px; font-size: 12px; color: var(--fa-text-3, #6b7280);
}
.search-grid :deep(.el-form-item__content) { flex: 1; min-width: 0; }
.search-grid :deep(.el-input), .search-grid :deep(.el-select) { width: 100%; }
@media (max-width: 1400px) { .search-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
</style>
