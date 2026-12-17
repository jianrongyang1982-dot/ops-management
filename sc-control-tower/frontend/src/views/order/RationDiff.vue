<template>
  <div class="list-page">
    <!-- 查询条件 -->
    <div class="search-card">
      <el-form @submit.prevent>
        <div class="search-grid">
          <el-form-item :label="t('rationDiff.sheetid')">
            <el-input
              v-model="q.sheetid" clearable :placeholder="t('rationDiff.sheetidPh')"
              @keyup.enter="onSearch"
            />
          </el-form-item>
          <el-form-item :label="t('rationDiff.refsheetid')">
            <el-input
              v-model="q.refsheetid" clearable :placeholder="t('rationDiff.refsheetidPh')"
              @keyup.enter="onSearch"
            />
          </el-form-item>
          <el-form-item :label="t('rationDiff.inshopid')">
            <el-input
              v-model="q.inshopid" clearable :placeholder="t('rationDiff.inshopidPh')"
              @keyup.enter="onSearch"
            />
          </el-form-item>
          <el-form-item :label="t('rationDiff.onlyUnprocessed')">
            <el-switch v-model="q.onlyUnprocessed" />
          </el-form-item>
        </div>
      </el-form>
      <div class="search-card-actions">
        <span class="rd-tip">{{ t('rationDiff.tip') }}</span>
        <el-button @click="onReset"><el-icon><RefreshRight /></el-icon> {{ t('rationDiff.reset') }}</el-button>
        <el-button v-action="'query'" type="primary" :loading="loading" @click="onSearch">
          <el-icon><Search /></el-icon> {{ t('rationDiff.search') }}
        </el-button>
      </div>
    </div>

    <!-- 结果表格 -->
    <div class="table-card">
      <div class="table-toolbar">
        <div class="table-toolbar-left">
          <span class="rd-stat">{{ t('rationDiff.statTotal', { n: total }) }}</span>
          <span v-if="selection.length" class="rd-stat">
            {{ t('rationDiff.statSelected', { n: selection.length }) }}
          </span>
          <el-tag v-else type="info" size="small">{{ t('rationDiff.noSelection') }}</el-tag>
        </div>
        <div class="table-toolbar-right">
          <el-button
            type="success" plain size="small" :disabled="!selection.length" :loading="marking"
            @click="doMark(true)"
          >
            <el-icon><Select /></el-icon> {{ t('rationDiff.markSelected') }}
          </el-button>
          <el-button
            size="small" :disabled="!selection.length" :loading="marking"
            @click="doMark(false)"
          >
            <el-icon><CloseBold /></el-icon> {{ t('rationDiff.unmarkSelected') }}
          </el-button>
          <el-button size="small" :loading="loading" @click="onSearch">
            <el-icon><Refresh /></el-icon> {{ t('rationDiff.refresh') }}
          </el-button>
        </div>
      </div>

      <div class="table-flex">
        <el-table
          ref="tableRef"
          :data="rows" v-loading="loading" border stripe size="small" height="100%"
          row-key="sheetid" :empty-text="t('rationDiff.empty')"
          @selection-change="onSelectionChange"
        >
          <el-table-column type="selection" width="46" reserve-selection />
          <el-table-column type="index" :label="t('rationDiff.index')" width="58" align="center" />
          <el-table-column prop="sheetid" :label="t('rationDiff.sheetid')" min-width="170" show-overflow-tooltip />
          <el-table-column prop="refsheetid" :label="t('rationDiff.refsheetid')" min-width="160" show-overflow-tooltip />
          <el-table-column prop="inshopid" :label="t('rationDiff.inshopid')" width="100" align="center" />
          <el-table-column prop="total_outqty" :label="t('rationDiff.totalOutqty')" width="120" align="right">
            <template #default="{ row }">{{ fmtNum(row.total_outqty) }}</template>
          </el-table-column>
          <el-table-column prop="total_inqty" :label="t('rationDiff.totalInqty')" width="120" align="right">
            <template #default="{ row }">
              <span class="rd-inqty">{{ fmtNum(row.total_inqty) }}</span>
            </template>
          </el-table-column>
          <el-table-column prop="editdate" :label="t('rationDiff.editdate')" width="160" />
          <el-table-column prop="checkdate" :label="t('rationDiff.checkdate')" width="160" />
          <el-table-column :label="t('rationDiff.markStatus')" width="170" align="center">
            <template #default="{ row }">
              <el-tag v-if="row.processed" type="success" size="small">{{ row.locname }}</el-tag>
              <el-tag v-else type="warning" size="small">{{ t('rationDiff.unprocessed') }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column :label="t('rationDiff.action')" width="110" align="center" fixed="right">
            <template #default="{ row }">
              <el-button
                v-if="row.processed" link type="primary" size="small" :loading="marking"
                @click="toggleOne(row, false)"
              >{{ t('rationDiff.unmark') }}</el-button>
              <el-button
                v-else link type="success" size="small" :loading="marking"
                @click="toggleOne(row, true)"
              >{{ t('rationDiff.mark') }}</el-button>
            </template>
          </el-table-column>
        </el-table>
      </div>

      <div class="table-pager">
        <el-pagination
          v-model:current-page="page"
          v-model:page-size="pageSize"
          :page-sizes="[20, 50, 100, 200]"
          :total="total"
          layout="total, sizes, prev, pager, next, jumper"
          background
          @current-change="loadData"
          @size-change="onSizeChange"
        />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search, Refresh, RefreshRight, Select, CloseBold } from '@element-plus/icons-vue'
import { rationDiffApi } from '../../api/rationDiff'

const { t } = useI18n()

interface Q {
  sheetid: string
  refsheetid: string
  inshopid: string
  onlyUnprocessed: boolean
}
const q = reactive<Q>({
  sheetid: '',
  refsheetid: '',
  inshopid: '',
  onlyUnprocessed: true,
})

const rows = ref<any[]>([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(50)
const loading = ref(false)
const marking = ref(false)
const selection = ref<any[]>([])
const tableRef = ref<any>(null)

const selectedIds = computed(() => selection.value.map((r) => String(r.sheetid)))

function fmtNum(n: any) {
  const v = Number(n || 0)
  if (!isFinite(v)) return '0'
  return v.toLocaleString('en-US', { maximumFractionDigits: 3 })
}

function onSelectionChange(list: any[]) {
  selection.value = list || []
}

async function loadData() {
  loading.value = true
  try {
    const res: any = await rationDiffApi.query({
      sheetid: q.sheetid.trim(),
      refsheetid: q.refsheetid.trim(),
      inshopid: q.inshopid.trim(),
      only_unprocessed: q.onlyUnprocessed,
      page: page.value,
      page_size: pageSize.value,
    })
    if (res.error) {
      ElMessage.error(res.error)
      rows.value = []
      total.value = 0
      return
    }
    rows.value = res.rows || []
    total.value = res.total || 0
  } catch (e: any) {
    ElMessage.error((t('rationDiff.queryFailed') || '') + (e?.message || ''))
  } finally {
    loading.value = false
  }
}

function onSearch() {
  page.value = 1
  selection.value = []
  loadData()
}

function onSizeChange() {
  page.value = 1
  loadData()
}

function onReset() {
  q.sheetid = ''
  q.refsheetid = ''
  q.inshopid = ''
  q.onlyUnprocessed = true
  page.value = 1
  selection.value = []
  rows.value = []
  total.value = 0
  loadData()
}

async function doMark(processed: boolean) {
  const ids = selectedIds.value
  if (!ids.length) {
    ElMessage.warning(t('rationDiff.noSelection'))
    return
  }
  const action = processed ? t('rationDiff.mark') : t('rationDiff.unmark')
  try {
    await ElMessageBox.confirm(
      t('rationDiff.confirmBatch', { action, n: ids.length }),
      t('rationDiff.confirmTitle'),
      { type: 'warning', confirmButtonText: t('rationDiff.ok'), cancelButtonText: t('rationDiff.cancel') },
    )
  } catch {
    return
  }
  await applyMark(ids, processed)
}

async function toggleOne(row: any, processed: boolean) {
  await applyMark([String(row.sheetid)], processed)
}

async function applyMark(ids: string[], processed: boolean) {
  marking.value = true
  try {
    const res: any = await rationDiffApi.mark(ids, processed)
    if (res.error) {
      ElMessage.error(res.error)
      return
    }
    ElMessage.success(t('rationDiff.markDone', { n: res.updated || 0 }))
    selection.value = []
    tableRef.value?.clearSelection?.()
    await loadData()
  } catch (e: any) {
    ElMessage.error((t('rationDiff.markFailed') || '') + (e?.message || ''))
  } finally {
    marking.value = false
  }
}

onMounted(() => {
  loadData()
})
</script>

<style scoped>
.rd-tip {
  color: var(--fa-text-3, #909399);
  font-size: 12px;
  margin-right: auto;
  align-self: center;
}
.rd-stat {
  font-size: 13px;
  color: var(--fa-text-2, #606266);
  margin-right: 12px;
}
.rd-inqty {
  color: #f56c6c;
  font-weight: 600;
}
.table-pager {
  display: flex;
  justify-content: flex-end;
  padding: 8px 4px 0;
}
</style>
