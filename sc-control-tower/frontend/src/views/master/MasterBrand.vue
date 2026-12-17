<template>
  <div class="list-page">
    <div class="search-card">
      <el-form :inline="true" @submit.prevent>
        <el-form-item :label="t('master.brandCode')">
          <el-input v-model="codeKw" :placeholder="t('master.brandCode')" clearable @keyup.enter="loadData" />
        </el-form-item>
        <el-form-item :label="t('master.brandName')">
          <el-input v-model="nameKw" :placeholder="t('master.brandName')" clearable @keyup.enter="loadData" />
        </el-form-item>
      </el-form>
      <div class="search-card-actions">
        <el-button v-action="'export'" :loading="exporting" @click="exportCsv"><el-icon><Download /></el-icon> {{ t('common.export') }}</el-button>
        <el-button @click="reset"><el-icon><RefreshRight /></el-icon> {{ t('master.reset') }}</el-button>
        <el-button v-action="'query'" type="primary" @click="loadData"><el-icon><Search /></el-icon> {{ t('master.search') }}</el-button>
      </div>
    </div>

    <div class="master-brand-split">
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
              :min-width="120" show-overflow-tooltip sortable
            >
              <template #default="{ row }">{{ displayValue(c.field, row[c.field]) }}</template>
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

      <div class="master-brand-detail">
        <div class="master-pane-head">{{ t('master.brandDetail') }}</div>
        <div class="master-brand-detail-body" v-if="detailRow">
          <div v-for="c in columns" :key="c.field" class="master-detail-item">
            <div class="master-detail-label">{{ colLabel(c) }}</div>
            <div class="master-detail-value">{{ displayValue(c.field, detailRow[c.field]) }}</div>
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
import api from '../../api'
import { queryMaster, ConditionBuilder } from '../../api/masterQuery'
import { downloadCsv, collectAllPages, stamp } from '../../utils/export'

const { t, te } = useI18n()

/** 列名国际化：后端字段名 -> master.fields 词条，缺失时回退后端 label */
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

// 编码 -> 名称 字典（品牌状态）
const lookups = ref<Record<string, Record<string, string>>>({})

/** 把编码值按字典转换为显示名称 */
function displayValue(field: string, val: any): string {
  if (val === null || val === undefined || val === '') return '—'
  const map = lookups.value[field]
  if (map) {
    const hit = map[String(val)]
    if (hit) return hit
  }
  return String(val)
}

async function loadLookups() {
  try {
    const res: any = await api.get('/master-data/brand/lookups')
    lookups.value = res.lookups || {}
  } catch { lookups.value = {} }
}

async function loadColumns() {
  try {
    const res: any = await api.get('/master-data/brand/columns')
    columns.value = res.columns || []
  } catch { columns.value = [] }
}

/** 组装查询条件（查询与导出共用） */
function buildCondition() {
  const cond = new ConditionBuilder()
  cond.add('code_kw', 'eq', codeKw.value.trim())
  cond.add('name_kw', 'eq', nameKw.value.trim())
  return cond.build()
}

async function loadData() {
  loading.value = true
  try {
    const res = await queryMaster('brand', page.value, pageSize.value, buildCondition())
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
      const r = await queryMaster('brand', p, ps, buildCondition())
      return { items: r.pageData, total: r.total }
    }, 500)
    const header = columns.value.map((c) => colLabel(c))
    const data = all.map((row) => columns.value.map((c) => displayValue(c.field, row[c.field])))
    downloadCsv(`brand_${stamp()}.csv`, header, data)
  } catch (e: any) {
    ElMessage.error((t('common.exportFailed') || '') + (e?.message || ''))
  } finally {
    exporting.value = false
  }
}

function openDetail(row: any) { detailRow.value = row }
function reset() { codeKw.value = ''; nameKw.value = ''; page.value = 1; detailRow.value = null; loadData() }

onMounted(() => { loadColumns(); loadLookups(); loadData() })
</script>

<style scoped>
.master-brand-split { display: flex; gap: 12px; flex: 1; min-height: 0; }
.master-brand-split .table-card { flex: 1; min-width: 0; }
.master-brand-detail {
  width: 320px; flex-shrink: 0; display: flex; flex-direction: column;
  background: var(--fa-surface, #fff); border-radius: var(--fa-radius-xs, 6px);
  border: 1px solid var(--fa-border, #e6e8ec); overflow: hidden;
}
.master-pane-head {
  height: 40px; display: flex; align-items: center; padding: 0 12px;
  font-weight: 600; font-size: 13px; border-bottom: 1px solid var(--fa-border, #e6e8ec); flex-shrink: 0;
}
.master-brand-detail-body { flex: 1; min-height: 0; overflow-y: auto; padding: 12px; }
.master-readonly-tip { display: inline-flex; align-items: center; gap: 4px; font-size: 12px; color: var(--fa-text-3, #6b7280); }
.master-detail-item { border-bottom: 1px solid var(--fa-border-subtle, #eef0f3); padding: 8px 0; }
.master-detail-item:last-child { border-bottom: none; }
.master-detail-label { font-size: 12px; color: var(--fa-text-3, #6b7280); margin-bottom: 4px; }
.master-detail-value { font-size: 13px; color: var(--fa-text-1, #111827); word-break: break-all; }
</style>
