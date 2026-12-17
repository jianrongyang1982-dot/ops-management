<template>
  <div class="list-page">
    <!-- 上半部：查询条件（4 列网格，label 在左、输入框在右） -->
    <div class="search-card">
      <el-form @submit.prevent>
        <div class="search-grid">
          <el-form-item :label="t('order.checkDate')">
            <el-date-picker
              v-model="dateRange" type="daterange" value-format="YYYY-MM-DD"
              :start-placeholder="t('order.dateFrom')" :end-placeholder="t('order.dateTo')"
              :clearable="false" :shortcuts="dateShortcuts"
            />
          </el-form-item>
          <el-form-item :label="t('order.gdid')">
            <el-input v-model="form.gdid" :placeholder="t('order.gdid')" clearable @keyup.enter="doQuery()" />
          </el-form-item>
          <el-form-item :label="t('order.barcode')">
            <el-input v-model="form.barcode" :placeholder="t('order.barcode')" clearable @keyup.enter="doQuery()" />
          </el-form-item>
          <el-form-item :label="t('order.chkSheetid')">
            <el-input v-model="form.chk_sheetid" :placeholder="t('order.chkSheetid')" clearable @keyup.enter="doQuery()" />
          </el-form-item>
          <el-form-item :label="t('order.shopid')">
            <!-- 与库存查询的 SHOPID 完全一致：可手输多个编码，点放大镜弹窗字典多选 -->
            <DictPicker
              v-model="form.shopid" kind="shop" :placeholder="t('report.dictInputPlaceholder')"
              @keyup.enter="doQuery()"
            />
          </el-form-item>
          <el-form-item :label="t('order.venderid')">
            <el-input v-model="form.venderid" :placeholder="t('order.venderid')" clearable @keyup.enter="doQuery()" />
          </el-form-item>
          <el-form-item :label="t('order.obSheetid')">
            <el-input v-model="form.ob_sheetid" :placeholder="t('order.obSheetid')" clearable @keyup.enter="doQuery()" />
          </el-form-item>
          <el-form-item :label="t('order.containerNo')">
            <el-input v-model="form.containerno" :placeholder="t('order.containerNo')" clearable @keyup.enter="doQuery()" />
          </el-form-item>
          <el-form-item v-show="showMore" :label="t('order.poSheetid')">
            <el-input v-model="form.po_sheetid" :placeholder="t('order.poSheetid')" clearable @keyup.enter="doQuery()" />
          </el-form-item>
          <el-form-item v-show="showMore" :label="t('order.noticeSheetid')">
            <el-input v-model="form.notice_sheetid" :placeholder="t('order.noticeSheetid')" clearable @keyup.enter="doQuery()" />
          </el-form-item>
          <el-form-item v-show="showMore" :label="t('order.whSheetid')">
            <el-input v-model="form.wh_sheetid" :placeholder="t('order.whSheetid')" clearable @keyup.enter="doQuery()" />
          </el-form-item>
          <el-form-item v-show="showMore" :label="t('order.voucherCode')">
            <el-input v-model="form.voucher_code" :placeholder="t('order.voucherCode')" clearable @keyup.enter="doQuery()" />
          </el-form-item>
        </div>
      </el-form>
      <div class="search-card-actions">
        <el-button link type="primary" size="small" @click="showMore = !showMore">
          {{ showMore ? t('order.lessConditions') : t('order.moreConditions') + (hiddenActiveCount ? ` (${hiddenActiveCount})` : '') }}
          <el-icon><ArrowUp v-if="showMore" /><ArrowDown v-else /></el-icon>
        </el-button>
        <el-button v-action="'export'" link size="small" :loading="exportingAll" @click="exportAll">
          <el-icon><Download /></el-icon> {{ t('order.exportAll') }}
        </el-button>
        <el-button @click="resetForm"><el-icon><RefreshRight /></el-icon> {{ t('order.reset') }}</el-button>
        <el-button v-action="'query'" type="primary" :loading="loading" @click="doQuery(true)">
          <el-icon><Search /></el-icon> {{ t('order.search') }}
        </el-button>
      </div>
    </div>

    <!-- 下半部：两个 TAB -->
    <div class="table-card">
      <div class="table-toolbar">
        <div class="table-toolbar-left">
          <span class="order-tip">
            <el-icon><Lock /></el-icon> {{ t('order.readOnly') }}
          </span>
          <span v-if="queried" class="order-stat">
            {{ activeTab === 'summary' ? t('order.statSummary', { n: summaryTotal }) : t('order.statDetail', { n: detailTotal }) }}
            <span v-if="cached" class="order-warn">{{ t('order.cached') }}</span>
          </span>
        </div>
        <div class="table-toolbar-right">
          <el-button v-action="'export'" link size="small" :loading="exporting" @click="exportCsv">
            <el-icon><Download /></el-icon> {{ t('order.exportCurrent') }}
          </el-button>
          <!-- 列设置：显隐 + 拖拽排序，按 TAB 独立配置 -->
          <el-popover placement="bottom-start" :width="250" trigger="click">
            <template #reference>
              <el-button link size="small"><el-icon><Setting /></el-icon> {{ t('order.colSetting') }}</el-button>
            </template>
            <div class="col-setting">
              <div class="col-setting-tip">{{ t('order.colSettingTip') }}</div>
              <draggable :list="currentColumns" item-key="key" handle=".col-drag-handle" @end="onColumnChange">
                <template #item="{ element }">
                  <div class="col-setting-item">
                    <el-icon class="col-drag-handle"><Rank /></el-icon>
                    <el-checkbox v-model="element.visible" @change="onColumnChange">{{ t(element.labelKey) }}</el-checkbox>
                  </div>
                </template>
              </draggable>
              <div class="col-setting-footer">
                <el-button link type="primary" size="small" @click="resetColumns">{{ t('order.resetDefault') }}</el-button>
              </div>
            </div>
          </el-popover>
          <el-button link size="small" @click="showLog">{{ t('order.sqlLog') }}</el-button>
          <el-tooltip content="Refresh" placement="top">
            <span class="table-toolbar-icon" @click="doQuery(true)"><el-icon><Refresh /></el-icon></span>
          </el-tooltip>
        </div>
      </div>

      <el-tabs v-model="activeTab" class="order-tabs">
        <!-- TAB1：单据汇总 -->
        <el-tab-pane :label="t('order.summaryTab')" name="summary">
          <div class="table-flex">
            <el-table :data="summaryRows" v-loading="loading" border stripe size="small" height="100%"
                      show-summary :summary-method="summarySummary" :element-loading-text="t('order.loadingText')">
              <el-table-column
                v-for="col in visibleSummaryColumns" :key="col.key"
                :type="col.type" :prop="col.prop" :label="t(col.labelKey)"
                :width="col.width" :min-width="col.minWidth" :fixed="col.fixed"
                :align="col.align" :show-overflow-tooltip="col.tooltip || false"
              >
                <template v-if="col.slot === 'date'" #default="{ row }">{{ d10(row[col.prop]) }}</template>
                <template v-else-if="col.slot === 'qty'" #default="{ row }">{{ qty(row[col.prop]) }}</template>
              </el-table-column>
            </el-table>
          </div>
          <div class="pager">
            <el-pagination
              v-model:current-page="sumPage" v-model:page-size="sumPageSize"
              :total="summaryTotal" :page-sizes="pageSizes"
              layout="total, sizes, prev, pager, next, jumper"
              @current-change="onPageChange" @size-change="onSizeChange"
            />
          </div>
        </el-tab-pane>

        <!-- TAB2：单据明细 -->
        <el-tab-pane :label="t('order.detailTab')" name="detail">
          <div class="table-flex">
            <el-table :data="detailRows" v-loading="loading" border stripe size="small" height="100%"
                      show-summary :summary-method="detailSummary" :element-loading-text="t('order.loadingText')">
              <el-table-column
                v-for="col in visibleDetailColumns" :key="col.key"
                :type="col.type" :prop="col.prop" :label="t(col.labelKey)"
                :width="col.width" :min-width="col.minWidth" :fixed="col.fixed"
                :align="col.align" :show-overflow-tooltip="col.tooltip || false"
              >
                <template v-if="col.slot === 'qty'" #default="{ row }">{{ qty(row[col.prop]) }}</template>
                <template v-else-if="col.slot === 'shipStatus'" #default="{ row }">
                  <el-tag :type="shipTagType(row[col.prop])" size="small" disable-transitions>
                    {{ shipText(row[col.prop]) }}
                  </el-tag>
                </template>
                <template v-else-if="col.slot === 'recvStatus'" #default="{ row }">
                  <el-tag :type="recvTagType(row[col.prop])" size="small" disable-transitions>
                    {{ recvText(row[col.prop]) }}
                  </el-tag>
                </template>
              </el-table-column>
            </el-table>
          </div>
          <div class="pager">
            <el-pagination
              v-model:current-page="detailPageNo" v-model:page-size="detailPageSize"
              :total="detailTotal" :page-sizes="pageSizes"
              layout="total, sizes, prev, pager, next, jumper"
              @current-change="onPageChange" @size-change="onSizeChange"
            />
          </div>
        </el-tab-pane>
      </el-tabs>
    </div>

    <!-- SQL 日志查看 -->
    <el-dialog v-model="logVisible" :title="t('order.logTitle')" width="85%">
      <div class="log-tip">
        {{ t('order.logTip') }} <code>backend/logs/order_sql.log</code>
      </div>
      <pre class="log-pre">{{ logContent || '--' }}</pre>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage } from 'element-plus'
import Draggable from 'vuedraggable'
import { Search, Refresh, RefreshRight, Lock, Setting, Rank, Download, ArrowDown, ArrowUp } from '@element-plus/icons-vue'
import api from '../../api'
import DictPicker from '../../components/DictPicker.vue'

const { t } = useI18n()

const activeTab = ref('summary')
const loading = ref(false)
const queried = ref(false)
const cached = ref(false)
const pageSizes = [20, 50, 100, 200]

// 服务端分页数据
const summaryRows = ref<any[]>([])
const detailRows = ref<any[]>([])
const summaryTotal = ref(0)
const detailTotal = ref(0)
const summaryTotals = ref<Record<string, number>>({})
const detailTotals = ref<Record<string, number>>({})

const sumPage = ref(1)
const sumPageSize = ref(50)
const detailPageNo = ref(1)
const detailPageSize = ref(50)

// 查询条件
const form = ref({
  // shopid 与库存查询一致：字典多选，值为编码数组；传给后端时序列化为逗号分隔字符串
  gdid: '', barcode: '', chk_sheetid: '', shopid: [] as string[], venderid: '',
  ob_sheetid: '', containerno: '', po_sheetid: '', notice_sheetid: '',
  wh_sheetid: '', voucher_code: '',
})
// 默认最近 7 天
const dateRange = ref<string[]>([dAgo(6), dAgo(0)])

/** 表单参数序列化：数组字段（shopid）按逗号拼接，空值不下发（查询/导出共用） */
function appendFormParams(params: Record<string, any>) {
  for (const [k, v] of Object.entries(form.value)) {
    const s = Array.isArray(v) ? v.join(',') : String(v ?? '').trim()
    if (s) params[k] = s
  }
}

// 日期快捷选择（与默认口径一致：结束日含今天）
const dateShortcuts = computed(() => [
  { text: t('order.today'), value: () => [dAgo(0), dAgo(0)] },
  { text: t('order.yesterday'), value: () => [dAgo(1), dAgo(1)] },
  { text: t('order.week'), value: () => [dAgo(6), dAgo(0)] },
  { text: t('order.month'), value: () => [dAgo(29), dAgo(0)] },
  { text: t('order.threeMonths'), value: () => [dAgo(89), dAgo(0)] },
])

// 查询条件折叠：默认只显示前 8 项（2 行），第 3 行折叠
const showMore = ref(false)
const HIDDEN_FIELD_KEYS = ['po_sheetid', 'notice_sheetid', 'wh_sheetid', 'voucher_code']
const hiddenActiveCount = computed(() =>
  HIDDEN_FIELD_KEYS.filter(k => String((form.value as any)[k] || '').trim()).length
)
const exporting = ref(false)
const exportingAll = ref(false)

function dAgo(n: number): string {
  const d = new Date()
  d.setDate(d.getDate() - n)
  const p = (x: number) => String(x).padStart(2, '0')
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`
}

/** 日期只取前 10 位 */
function d10(v: any): string {
  return v ? String(v).slice(0, 10) : '--'
}

/** 数量格式化 */
function qty(v: any): string {
  const n = Number(v || 0)
  return n.toLocaleString('en-US', { maximumFractionDigits: 2 })
}

function statusText(s: string) {
  if (!s) return '--'
  const key = `order.${s}`
  const val = t(key)
  return val === key ? s : val
}
function shipText(s: string) { return statusText(s) }
function recvText(s: string) { return statusText(s) }
function shipTagType(s: string) {
  return s === 'full_shipped' ? 'success' : s === 'part_shipped' ? 'warning' : 'info'
}
function recvTagType(s: string) {
  return s === 'fully_received' ? 'success' : s === 'part_received' ? 'warning' : 'info'
}

// ===== 列配置：显隐 + 拖拽排序 + localStorage 持久化（两个 TAB 独立） =====
const SUMMARY_QTY_FIELDS = ['sku_count', 'request_qty', 'approve_qty', 'order_qty', 'ship_qty', 'receive_qty']
const DETAIL_QTY_FIELDS = ['request_qty', 'approve_qty', 'order_qty', 'ship_qty', 'receive_qty']

const DEFAULT_SUMMARY_COLUMNS = [
  { key: 'index', labelKey: 'order.index', type: 'index', width: 55, align: 'center', visible: true },
  { key: 'sheetid', prop: 'sheetid', labelKey: 'order.chkSheetid', minWidth: 150, fixed: true, visible: true },
  { key: 'vendername', prop: 'vendername', labelKey: 'order.vendername', minWidth: 200, tooltip: true, visible: true },
  { key: 'checkdate', prop: 'checkdate', labelKey: 'order.checkDate', width: 105, align: 'center', slot: 'date', visible: true },
  { key: 'deliverydate', prop: 'deliverydate', labelKey: 'order.deliveryDate', width: 105, align: 'center', slot: 'date', visible: true },
  { key: 'editor', prop: 'editor', labelKey: 'order.editor', width: 100, visible: true },
  { key: 'sku_count', prop: 'sku_count', labelKey: 'order.skuCount', width: 80, align: 'right', slot: 'qty', visible: true },
  { key: 'request_qty', prop: 'request_qty', labelKey: 'order.requestQty', width: 110, align: 'right', slot: 'qty', visible: true },
  { key: 'approve_qty', prop: 'approve_qty', labelKey: 'order.approveQty', width: 110, align: 'right', slot: 'qty', visible: true },
  { key: 'order_qty', prop: 'order_qty', labelKey: 'order.orderQty', width: 110, align: 'right', slot: 'qty', visible: true },
  { key: 'ship_qty', prop: 'ship_qty', labelKey: 'order.shipQty', width: 110, align: 'right', slot: 'qty', visible: true },
  { key: 'receive_qty', prop: 'receive_qty', labelKey: 'order.receiveQty', width: 110, align: 'right', slot: 'qty', visible: true },
  { key: 'containerno', prop: 'containerno', labelKey: 'order.containerNo', minWidth: 120, tooltip: true, visible: true },
  { key: 'OB_sheet_id', prop: 'OB_sheet_id', labelKey: 'order.obSheetid', minWidth: 140, tooltip: true, visible: true },
  { key: 'PO_Sheet_code', prop: 'PO_Sheet_code', labelKey: 'order.poSheetid', minWidth: 140, tooltip: true, visible: true },
  { key: 'purchase_notice_sheet', prop: 'purchase_notice_sheet', labelKey: 'order.noticeSheetid', minWidth: 150, tooltip: true, visible: true },
  { key: 'remark', prop: 'remark', labelKey: 'order.remark', minWidth: 160, tooltip: true, visible: true },
]

const DEFAULT_DETAIL_COLUMNS = [
  { key: 'index', labelKey: 'order.index', type: 'index', width: 55, align: 'center', visible: true },
  { key: 'sheetid', prop: 'sheetid', labelKey: 'order.chkSheetid', minWidth: 150, fixed: true, visible: true },
  { key: 'gdid', prop: 'gdid', labelKey: 'order.gdid', width: 100, visible: true },
  { key: 'barcode', prop: 'barcode', labelKey: 'order.barcode', minWidth: 130, tooltip: true, visible: true },
  { key: 'gdname', prop: 'gdname', labelKey: 'order.gdname', minWidth: 220, tooltip: true, visible: true },
  { key: 'brandname', prop: 'brandname', labelKey: 'order.brandname', width: 110, visible: true },
  { key: 'shopname', prop: 'shopname', labelKey: 'order.shopname', minWidth: 140, tooltip: true, visible: true },
  { key: 'request_qty', prop: 'request_qty', labelKey: 'order.requestQty', width: 105, align: 'right', slot: 'qty', visible: true },
  { key: 'approve_qty', prop: 'approve_qty', labelKey: 'order.approveQty', width: 105, align: 'right', slot: 'qty', visible: true },
  { key: 'order_qty', prop: 'order_qty', labelKey: 'order.orderQty', width: 105, align: 'right', slot: 'qty', visible: true },
  { key: 'ship_qty', prop: 'ship_qty', labelKey: 'order.shipQty', width: 105, align: 'right', slot: 'qty', visible: true },
  { key: 'receive_qty', prop: 'receive_qty', labelKey: 'order.receiveQty', width: 105, align: 'right', slot: 'qty', visible: true },
  { key: 'ship_status', prop: 'ship_status', labelKey: 'order.shipStatus', width: 105, align: 'center', slot: 'shipStatus', visible: true },
  { key: 'received_status', prop: 'received_status', labelKey: 'order.receivedStatus', width: 105, align: 'center', slot: 'recvStatus', visible: true },
  { key: 'containerno', prop: 'containerno', labelKey: 'order.containerNo', minWidth: 120, tooltip: true, visible: true },
  { key: 'OB_sheet_id', prop: 'OB_sheet_id', labelKey: 'order.obSheetid', minWidth: 140, tooltip: true, visible: true },
  { key: 'PO_Sheet_code', prop: 'PO_Sheet_code', labelKey: 'order.poSheetid', minWidth: 140, tooltip: true, visible: true },
  { key: 'purchase_notice_sheet', prop: 'purchase_notice_sheet', labelKey: 'order.noticeSheetid', minWidth: 150, tooltip: true, visible: true },
  { key: 'WH_sheet_id', prop: 'WH_sheet_id', labelKey: 'order.whSheetid', minWidth: 150, tooltip: true, visible: true },
  { key: 'voucher_code', prop: 'voucher_code', labelKey: 'order.voucherCode', minWidth: 130, tooltip: true, visible: true },
  { key: 'sub_brand', prop: 'sub_brand', labelKey: 'order.subBrand', minWidth: 120, tooltip: true, visible: true },
  { key: 'remark', prop: 'remark', labelKey: 'order.remark', minWidth: 160, tooltip: true, visible: true },
]

const SUMMARY_COLUMNS_KEY = 'order_summary_columns'
const DETAIL_COLUMNS_KEY = 'order_detail_columns'

function loadColumns(defaults: any[], key: string): any[] {
  try {
    const saved = JSON.parse(localStorage.getItem(key) || 'null')
    if (Array.isArray(saved) && saved.length) {
      const map = Object.fromEntries(saved.map((c: any) => [c.key, c]))
      const ordered = saved.map((c: any) => defaults.find(d => d.key === c.key)).filter(Boolean)
      const missing = defaults.filter(d => !map[d.key])
      const merged = [...ordered, ...missing]
      merged.forEach(c => { c.visible = map[c.key] ? !!map[c.key].visible : c.visible })
      return merged.map(c => ({ ...c }))
    }
  } catch { /* ignore corrupted config */ }
  return defaults.map(c => ({ ...c }))
}

const summaryColumns = ref<any[]>(loadColumns(DEFAULT_SUMMARY_COLUMNS, SUMMARY_COLUMNS_KEY))
const detailColumns = ref<any[]>(loadColumns(DEFAULT_DETAIL_COLUMNS, DETAIL_COLUMNS_KEY))

const visibleSummaryColumns = computed(() => summaryColumns.value.filter(c => c.visible))
const visibleDetailColumns = computed(() => detailColumns.value.filter(c => c.visible))
const currentColumns = computed<any[]>(() =>
  activeTab.value === 'summary' ? summaryColumns.value : detailColumns.value
)

function onColumnChange() {
  const key = activeTab.value === 'summary' ? SUMMARY_COLUMNS_KEY : DETAIL_COLUMNS_KEY
  const cols = activeTab.value === 'summary' ? summaryColumns.value : detailColumns.value
  localStorage.setItem(key, JSON.stringify(cols.map(c => ({ key: c.key, visible: c.visible }))))
}

function resetColumns() {
  if (activeTab.value === 'summary') {
    summaryColumns.value = DEFAULT_SUMMARY_COLUMNS.map(c => ({ ...c }))
    localStorage.removeItem(SUMMARY_COLUMNS_KEY)
  } else {
    detailColumns.value = DEFAULT_DETAIL_COLUMNS.map(c => ({ ...c }))
    localStorage.removeItem(DETAIL_COLUMNS_KEY)
  }
}

/** 合计行：数字由后端在全量结果上算好，这里只负责格式化 */
function makeSummary(getTotals: () => Record<string, number>, qtyFields: string[]) {
  return ({ columns }: any) => {
    return (columns || []).map((col: any, i: number) => {
      const prop = col.property
      if (prop && qtyFields.includes(prop)) return qty(getTotals()[prop])
      if (i === 0) return t('order.total')
      return ''
    })
  }
}
const summarySummary = makeSummary(() => summaryTotals.value, SUMMARY_QTY_FIELDS)
const detailSummary = makeSummary(() => detailTotals.value, DETAIL_QTY_FIELDS)

// ===== 服务端分页加载 =====
let reqSeq = 0

async function loadData(force = false) {
  if (!dateRange.value || !dateRange.value[0] || !dateRange.value[1]) return
  const seq = ++reqSeq
  const tab = activeTab.value
  loading.value = true
  try {
    const params: any = {
      date_from: dateRange.value[0],
      date_to: dateRange.value[1],
      tab,
      page: tab === 'summary' ? sumPage.value : detailPageNo.value,
      page_size: tab === 'summary' ? sumPageSize.value : detailPageSize.value,
    }
    appendFormParams(params)
    if (force) params._nocache = Date.now()

    const res: any = await api.get('/order/purchase-order/query', { params })
    if (seq !== reqSeq) return
    if (res && res.error) {
      ElMessage({ type: 'error', message: res.error, duration: 6000, showClose: true })
    }
    if (tab === 'summary') {
      summaryRows.value = res.rows || []
      summaryTotal.value = res.total || 0
      summaryTotals.value = res.totals || {}
    } else {
      detailRows.value = res.rows || []
      detailTotal.value = res.total || 0
      detailTotals.value = res.totals || {}
    }
    cached.value = !!res.cached
    queried.value = true
  } catch (e: any) {
    if (seq !== reqSeq) return
    if (tab === 'summary') { summaryRows.value = []; summaryTotal.value = 0 }
    else { detailRows.value = []; detailTotal.value = 0 }
    queried.value = true
    const msg = e?.response?.data?.error || e?.response?.data?.detail || e?.message || ''
    ElMessage({ type: 'error', message: t('order.queryFailed') + msg, duration: 6000, showClose: true })
  } finally {
    if (seq === reqSeq) loading.value = false
  }
}

/** 重新查询：一次取回两个 TAB 的首页数据，切 TAB 不再触发查询 */
async function doQuery(force = false) {
  if (!dateRange.value || !dateRange.value[0] || !dateRange.value[1]) return
  const seq = ++reqSeq
  loading.value = true
  try {
    const params: any = {
      date_from: dateRange.value[0],
      date_to: dateRange.value[1],
      page_size: activeTab.value === 'summary' ? sumPageSize.value : detailPageSize.value,
    }
    appendFormParams(params)
    if (force) params._nocache = Date.now()

    const res: any = await api.get('/order/purchase-order/query-both', { params })
    if (seq !== reqSeq) return
    if (res && res.error) {
      ElMessage({ type: 'error', message: res.error, duration: 6000, showClose: true })
    }
    summaryRows.value = res.summary?.rows || []
    summaryTotal.value = res.summary?.total || 0
    summaryTotals.value = res.summary?.totals || {}
    detailRows.value = res.detail?.rows || []
    detailTotal.value = res.detail?.total || 0
    detailTotals.value = res.detail?.totals || {}
    sumPage.value = 1
    detailPageNo.value = 1
    cached.value = !!res.cached
    queried.value = true
  } catch (e: any) {
    if (seq !== reqSeq) return
    summaryRows.value = []
    detailRows.value = []
    summaryTotal.value = 0
    detailTotal.value = 0
    queried.value = true
    const msg = e?.response?.data?.error || e?.response?.data?.detail || e?.message || ''
    ElMessage({ type: 'error', message: t('order.queryFailed') + msg, duration: 6000, showClose: true })
  } finally {
    if (seq === reqSeq) loading.value = false
  }
}

function onPageChange() { loadData() }

function onSizeChange() {
  if (activeTab.value === 'summary') sumPage.value = 1
  else detailPageNo.value = 1
  loadData()
}

function resetForm() {
  form.value = {
    gdid: '', barcode: '', chk_sheetid: '', shopid: [], venderid: '',
    ob_sheetid: '', containerno: '', po_sheetid: '', notice_sheetid: '',
    wh_sheetid: '', voucher_code: '',
  }
  dateRange.value = [dAgo(6), dAgo(0)]
  doQuery()
}

// 导出：按当前查询条件下载全量 CSV（后端导出，不受前端分页影响）
function exportCsv() {
  if (!dateRange.value || !dateRange.value[0] || !dateRange.value[1]) return
  const params: any = {
    date_from: dateRange.value[0],
    date_to: dateRange.value[1],
    tab: activeTab.value,
  }
  appendFormParams(params)
  const qs = new URLSearchParams(Object.entries(params).map(([k, v]) => [k, String(v)])).toString()
  const token = localStorage.getItem('token') || ''
  exporting.value = true
  ElMessage({ type: 'info', message: t('order.exporting'), duration: 3000 })
  fetch(`/api/order/purchase-order/export?${qs}`, { headers: { Authorization: `Bearer ${token}` } })
    .then((r) => { if (!r.ok) throw new Error(`HTTP ${r.status}`); return r.blob() })
    .then((blob) => {
      const a = document.createElement('a')
      a.href = URL.createObjectURL(blob)
      a.download = `PurchaseOrder_${activeTab.value === 'detail' ? 'detail' : 'summary'}_${params.date_from}_${params.date_to}.csv`
      a.click()
      URL.revokeObjectURL(a.href)
    })
    .catch((e: any) => ElMessage({ type: 'error', message: t('order.exportFailed') + (e?.message || e), duration: 5000 }))
    .finally(() => { exporting.value = false })
}

// 导出全部：双 sheet Excel（单据汇总 + 单据明细），不受前端分页影响
function exportAll() {
  if (!dateRange.value || !dateRange.value[0] || !dateRange.value[1]) return
  const params: any = {
    date_from: dateRange.value[0],
    date_to: dateRange.value[1],
  }
  appendFormParams(params)
  const qs = new URLSearchParams(Object.entries(params).map(([k, v]) => [k, String(v)])).toString()
  const token = localStorage.getItem('token') || ''
  exportingAll.value = true
  ElMessage({ type: 'info', message: t('order.exportingAll'), duration: 3000 })
  fetch(`/api/order/purchase-order/export-all?${qs}`, { headers: { Authorization: `Bearer ${token}` } })
    .then((r) => { if (!r.ok) throw new Error(`HTTP ${r.status}`); return r.blob() })
    .then((blob) => {
      const a = document.createElement('a')
      a.href = URL.createObjectURL(blob)
      a.download = `PurchaseOrder_all_${params.date_from}_${params.date_to}.xlsx`
      a.click()
      URL.revokeObjectURL(a.href)
    })
    .catch((e: any) => ElMessage({ type: 'error', message: t('order.exportFailed') + (e?.message || e), duration: 5000 }))
    .finally(() => { exportingAll.value = false })
}

// SQL 日志
const logVisible = ref(false)
const logContent = ref('')

async function showLog() {
  try {
    const res: any = await api.get('/order/purchase-order/sql-log', { params: { lines: 200 } })
    logContent.value = res.content || ''
  } catch {
    logContent.value = ''
  }
  logVisible.value = true
}

</script>

<style scoped>
/* 查询区：4 列等宽网格，label 在左、输入框在右 */
.search-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 8px 16px;
}
.search-grid :deep(.el-form-item) {
  display: flex;
  flex-direction: row;
  align-items: center;
  margin-bottom: 0;
}
.search-grid :deep(.el-form-item__label) {
  width: 78px !important;
  flex: 0 0 78px;
  text-align: right;
  padding: 0 8px 0 0;
  line-height: 32px;
  font-size: 12px;
  color: var(--fa-text-3, #6b7280);
}
.search-grid :deep(.el-form-item__content) {
  flex: 1;
  min-width: 0;
  line-height: normal;
}
.search-grid :deep(.el-input),
.search-grid :deep(.el-date-editor) {
  width: 100%;
}
.search-card-actions {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
  margin-top: 12px;
}
@media (max-width: 1200px) { .search-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
@media (max-width: 700px) { .search-grid { grid-template-columns: 1fr; } }

.order-tip {
  display: inline-flex; align-items: center; gap: 4px;
  font-size: 12px; color: var(--fa-text-3, #6b7280);
}
.order-stat { font-size: 12px; color: var(--fa-text-2, #4b5563); }
.order-warn { color: var(--el-color-warning); }
.order-tabs { flex: 1; min-height: 0; display: flex; flex-direction: column; }
.order-tabs :deep(.el-tabs__content) { flex: 1; min-height: 0; }
.order-tabs :deep(.el-tab-pane) { height: 100%; display: flex; flex-direction: column; }

/* 合计行 */
:deep(.el-table__footer-wrapper .el-table__footer td) {
  background: var(--el-fill-color-light) !important;
  font-weight: 500;
  color: var(--el-text-color-primary);
}
.col-setting-tip { font-size: 12px; color: var(--fa-text-3, #6b7280); margin-bottom: 8px; }
.col-setting-item {
  display: flex; align-items: center; gap: 8px;
  padding: 4px 2px; border-radius: 4px;
}
.col-setting-item:hover { background: var(--el-fill-color-light); }
.col-drag-handle { cursor: grab; color: var(--fa-text-3, #9ca3af); }
.col-setting-footer {
  margin-top: 8px; padding-top: 8px;
  border-top: 1px solid var(--fa-border, #e6e8ec);
}
.log-tip { font-size: 12px; color: var(--fa-text-3, #6b7280); margin-bottom: 8px; }
.log-pre {
  max-height: 60vh; overflow: auto; margin: 0; padding: 10px;
  background: #f7f8fa; border: 1px solid var(--fa-border, #e6e8ec); border-radius: 4px;
  font-family: var(--font-mono, Consolas, Monaco, monospace);
  font-size: 11.5px; line-height: 1.6; white-space: pre-wrap; word-break: break-all;
}
</style>
