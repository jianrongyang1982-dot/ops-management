<template>
  <div class="list-page">
    <div class="notice-bar">
      <el-icon><InfoFilled /></el-icon>
      <span>{{ L.tip }}</span>
    </div>

    <div class="search-card">
      <el-form :inline="true" @submit.prevent="onSearch">
        <el-form-item :label="L.operator">
          <el-input v-model="q.operator" :placeholder="L.operatorPh" clearable @keyup.enter="onSearch" />
        </el-form-item>
        <el-form-item v-if="isOcean" :label="L.bl">
          <el-input v-model="q.bl" :placeholder="L.bl" clearable @keyup.enter="onSearch" />
        </el-form-item>
        <el-form-item v-if="isOcean" :label="L.containerNo">
          <el-input v-model="q.container_no" :placeholder="L.containerNo" clearable @keyup.enter="onSearch" />
        </el-form-item>
        <el-form-item v-if="!isOcean" :label="L.businessNumber">
          <el-input v-model="q.business_number" :placeholder="L.businessNumber" clearable @keyup.enter="onSearch" />
        </el-form-item>
        <el-form-item :label="L.queryTime">
          <!-- 日期查询统一使用文本框形态（daterange 输入框，手动输入/选择） -->
          <el-date-picker
            v-model="dateRange" type="daterange" unlink-panels
            :range-separator="L.to" :start-placeholder="L.from" :end-placeholder="L.to"
            value-format="YYYY-MM-DD" format="YYYY-MM-DD"
            style="width: 260px"
          />
        </el-form-item>
      </el-form>
      <div class="search-card-actions">
        <el-button :loading="exporting" @click="onExport"><el-icon><Download /></el-icon> {{ L.export }}</el-button>
        <el-button @click="onReset"><el-icon><RefreshRight /></el-icon> {{ L.reset }}</el-button>
        <el-button type="primary" :loading="loading" @click="onSearch"><el-icon><Search /></el-icon> {{ L.query }}</el-button>
      </div>
    </div>

    <div class="table-card">
      <div class="table-toolbar">
        <div class="table-toolbar-left">
          <el-radio-group v-model="q.result" size="small" @change="onSearch">
            <el-radio-button :value="''">{{ L.all }}</el-radio-button>
            <el-radio-button :value="'1'">{{ L.found }}</el-radio-button>
            <el-radio-button :value="'0'">{{ L.notFound }}</el-radio-button>
          </el-radio-group>
        </div>
        <div class="table-toolbar-right">
          <el-tooltip :content="L.refresh" placement="top">
            <span class="table-toolbar-icon" @click="loadData"><el-icon><Refresh /></el-icon></span>
          </el-tooltip>
        </div>
      </div>

      <div class="table-flex">
        <el-table :data="rows" v-loading="loading" border stripe size="small" height="100%">
          <el-table-column type="expand">
            <template #default="{ row }">
              <div class="log-detail">
                <div class="ld-item">
                  <span class="ld-k">{{ L.requestJson }}</span>
                  <pre class="ld-v">{{ pretty(row.request_json) }}</pre>
                </div>
                <div class="ld-item">
                  <span class="ld-k">{{ L.resultJson }}</span>
                  <pre class="ld-v">{{ pretty(row.result_json) }}</pre>
                </div>
                <div class="ld-item">
                  <span class="ld-k">{{ L.message }}</span>
                  <span class="ld-v plain">{{ row.message || '—' }}</span>
                </div>
                <div class="ld-item">
                  <span class="ld-k">User-Agent</span>
                  <span class="ld-v plain">{{ row.user_agent || '—' }}</span>
                </div>
              </div>
            </template>
          </el-table-column>
          <el-table-column type="index" :label="L.sn" :index="indexMethod" width="66" align="center" />
          <el-table-column :label="L.queryTime" prop="created_time" width="165" />
          <el-table-column :label="L.queryUser" min-width="150">
            <template #default="{ row }">
              <div>{{ row.operator_name || row.operator || '—' }}</div>
              <div class="sub mono">{{ row.operator }}</div>
            </template>
          </el-table-column>

          <!-- 海运：查询条件 -->
          <el-table-column v-if="isOcean" :label="L.queryCond" min-width="220">
            <template #default="{ row }">
              <span v-if="row.bl">BL: {{ row.bl }}</span>
              <span v-if="row.container_no"> · {{ L.containerNo }}: {{ row.container_no }}</span>
              <span v-if="row.pol"> · {{ L.pol }}: {{ row.pol }}</span>
              <span v-if="row.ship_co"> · {{ L.shipCo }}: {{ row.ship_co }}</span>
              <span v-if="!row.bl && !row.container_no && !row.pol && !row.ship_co">—</span>
            </template>
          </el-table-column>

          <!-- 空运：运单号 -->
          <el-table-column v-else :label="L.businessNumber" min-width="180">
            <template #default="{ row }">
              <span class="mono">{{ row.business_number || '—' }}</span>
            </template>
          </el-table-column>

          <el-table-column :label="L.queryMethod" width="110">
            <template #default="{ row }">
              <el-tag size="small" :type="row.success ? 'success' : 'info'">{{ row.success ? L.found : L.notFound }}</el-tag>
              <div class="sub">{{ modeText(row.mode) }}</div>
            </template>
          </el-table-column>

          <!-- 海运结果摘要 -->
          <el-table-column v-if="isOcean" :label="L.resultSummary" min-width="240">
            <template #default="{ row }">
              <template v-if="row.result_json && row.result_json.pol">
                {{ row.result_json.pol.name || row.result_json.pol.code }} → {{ row.result_json.pod ? (row.result_json.pod.name || row.result_json.pod.code) : '—' }}
                <span v-if="row.result_json.voyage" class="sub"> · {{ row.result_json.voyage }}</span>
                <span v-if="row.result_json.containers && row.result_json.containers.length" class="sub"> · {{ row.result_json.containers.join(', ') }}</span>
              </template>
              <span v-else class="sub">—</span>
            </template>
          </el-table-column>

          <!-- 空运结果摘要 -->
          <el-table-column v-else :label="L.resultSummary" min-width="260">
            <template #default="{ row }">
              <template v-if="row.result_json && row.result_json.businessNumber">
                {{ row.result_json.origin || '—' }} → {{ row.result_json.destination || '—' }}
                <span v-if="row.result_json.carrier && row.result_json.carrier.name" class="sub"> · {{ row.result_json.carrier.name }}</span>
                <span v-if="row.result_json.eventCount != null" class="sub"> · {{ row.result_json.eventCount }} {{ L.events }}</span>
              </template>
              <span v-else class="sub">—</span>
            </template>
          </el-table-column>

          <el-table-column label="IP" prop="ip" width="130" />
        </el-table>
      </div>

      <div class="pager">
        <el-pagination
          v-model:current-page="page" v-model:page-size="pageSize"
          :total="total" :page-sizes="[20, 50, 100, 200]"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="onSizeChange" @current-change="loadData"
        />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage } from 'element-plus'
import { Search, RefreshRight, Refresh, Download, InfoFilled } from '@element-plus/icons-vue'
import api from '../../api'
import { downloadCsv, collectAllPages, stamp } from '../../utils/export'

const props = defineProps<{ type: 'ocean' | 'air' }>()
const { locale } = useI18n()
const isOcean = computed(() => props.type === 'ocean')

const ZH = {
  tipOcean: '记录「集装箱查询(海运)」页每次检索行为（谁、何时、用什么条件、是否查到），仅用于审计追踪，不含任何业务数据修改。可展开行查看完整请求/结果 JSON。',
  tipAir: '记录「空运单查询」页每次检索行为（谁、何时、查了哪个运单号、是否查到），仅用于审计追踪，不含任何业务数据修改。可展开行查看完整请求/结果 JSON。',
  operator: '查询人', operatorPh: '输入查询人账号',
  bl: '提单号', containerNo: '集装箱号', pol: '起运港', shipCo: '船公司',
  businessNumber: '运单号',
  sn: '序号',
  queryTime: '查询时间', queryUser: '查询人', queryCond: '查询条件', queryMethod: '结果 / 方式',
  found: '查到', notFound: '未查到', all: '全部', resultSummary: '结果摘要',
  requestJson: '请求参数(JSON)', resultJson: '结果摘要(JSON)', message: '结果信息',
  query: '查询', reset: '重置', refresh: '刷新',
  to: '至', from: '开始', end: '结束', events: '个节点',
  byBill: '按提单号', byContainer: '按集装箱号', byAir: '按运单号',
  loadFail: '查询日志加载失败',
  export: '导出', exporting: '正在导出…', exportFailed: '导出失败',
}

const EN: typeof ZH = {
  tipOcean: 'Records every search on the Container Query (ocean) page (who, when, conditions, whether found) for audit only; no business data is modified. Expand a row to view the full request/result JSON.',
  tipAir: 'Records every search on the Air Freight Query page (who, when, which AWB, whether found) for audit only; no business data is modified. Expand a row to view the full request/result JSON.',
  operator: 'Operator', operatorPh: 'Enter operator account',
  bl: 'B/L No.', containerNo: 'Container No.', pol: 'POL', shipCo: 'Carrier',
  businessNumber: 'AWB No.',
  sn: 'No.',
  queryTime: 'Time', queryUser: 'Operator', queryCond: 'Conditions', queryMethod: 'Result / Method',
  found: 'Found', notFound: 'Not Found', all: 'All', resultSummary: 'Result Summary',
  requestJson: 'Request (JSON)', resultJson: 'Result (JSON)', message: 'Message',
  query: 'Search', reset: 'Reset', refresh: 'Refresh',
  to: 'to', from: 'From', end: 'To', events: 'events',
  byBill: 'By B/L', byContainer: 'By Container', byAir: 'By AWB',
  loadFail: 'Failed to load query logs',
  export: 'Export', exporting: 'Exporting…', exportFailed: 'Export failed',
}

const base = computed(() => (locale.value === 'zhCN' ? ZH : EN))
const L = computed(() => ({ ...base.value, tip: isOcean.value ? base.value.tipOcean : base.value.tipAir }))

interface Query { operator: string; bl: string; container_no: string; business_number: string; result: string }
const q = reactive<Query>({ operator: '', bl: '', container_no: '', business_number: '', result: '' })
const dateRange = ref<string[]>([])
const page = ref(1)
const pageSize = ref(20)
const total = ref(0)
const rows = ref<any[]>([])
const loading = ref(false)
const exporting = ref(false)

const endpoint = computed(() => (isOcean.value ? '/containers/query-logs' : '/containers/air-query-logs'))

/** 查询条件（不含分页），查询与导出共用 */
function baseParams() {
  const p: any = {}
  if (q.operator) p.operator = q.operator
  if (q.result) p.success = q.result
  if (isOcean.value) {
    if (q.bl) p.bl = q.bl
    if (q.container_no) p.container_no = q.container_no
  } else {
    if (q.business_number) p.business_number = q.business_number
  }
  if (dateRange.value?.[0]) p.date_from = dateRange.value[0]
  if (dateRange.value?.[1]) p.date_to = dateRange.value[1]
  return p
}

function params() {
  return { ...baseParams(), page: page.value, page_size: pageSize.value }
}

function indexMethod(i: number) {
  return (page.value - 1) * pageSize.value + i + 1
}

function modeText(mode: string) {
  if (mode === 'billNo') return L.value.byBill
  if (mode === 'containerNo') return L.value.byContainer
  if (mode === 'air') return L.value.byAir
  return '—'
}

async function loadData() {
  loading.value = true
  try {
    const res: any = await api.get(endpoint.value, { params: params() })
    rows.value = res?.items || []
    total.value = res?.total || 0
  } catch (e: any) {
    rows.value = []
    total.value = 0
    ElMessage.error(e?.response?.data?.detail || e?.message || L.value.loadFail)
  } finally {
    loading.value = false
  }
}

function onSearch() { page.value = 1; loadData() }
function onReset() {
  q.operator = ''; q.bl = ''; q.container_no = ''; q.business_number = ''; q.result = ''
  dateRange.value = []
  page.value = 1
  loadData()
}
function onSizeChange() { page.value = 1; loadData() }

function pretty(v: any) {
  if (v === null || v === undefined || v === '') return '—'
  try { return JSON.stringify(v, null, 2) } catch { return String(v) }
}

/** 结果摘要（导出用）：与表格列展示口径一致 */
function summaryText(row: any): string {
  const rj = row.result_json
  if (!rj) return ''
  if (isOcean.value) {
    if (!rj.pol) return ''
    const from = rj.pol.name || rj.pol.code || ''
    const to = rj.pod ? (rj.pod.name || rj.pod.code || '') : '—'
    const parts = [`${from} → ${to}`]
    if (rj.voyage) parts.push(rj.voyage)
    if (Array.isArray(rj.containers) && rj.containers.length) parts.push(rj.containers.join(', '))
    return parts.join(' · ')
  }
  if (!rj.businessNumber) return ''
  const parts = [`${rj.origin || '—'} → ${rj.destination || '—'}`]
  if (rj.carrier && rj.carrier.name) parts.push(rj.carrier.name)
  if (rj.eventCount != null) parts.push(`${rj.eventCount} ${L.value.events}`)
  return parts.join(' · ')
}

async function onExport() {
  exporting.value = true
  ElMessage({ type: 'info', message: L.value.exporting, duration: 2500 })
  try {
    const all = await collectAllPages<any>(async (p, ps) => {
      const res: any = await api.get(endpoint.value, { params: { ...baseParams(), page: p, page_size: ps } })
      return { items: res?.items || [], total: res?.total || 0 }
    }, 200)
    let header: string[]
    let data: any[][]
    if (isOcean.value) {
      header = [L.value.queryTime, L.value.queryUser, L.value.operator, L.value.bl, L.value.containerNo,
        L.value.pol, L.value.shipCo, L.value.queryMethod, L.value.resultSummary, 'IP', L.value.message]
      data = all.map((row) => [
        row.created_time, row.operator_name || row.operator || '', row.operator || '',
        row.bl || '', row.container_no || '', row.pol || '', row.ship_co || '',
        (row.success ? L.value.found : L.value.notFound) + ' / ' + modeText(row.mode),
        summaryText(row), row.ip || '', row.message || '',
      ])
    } else {
      header = [L.value.queryTime, L.value.queryUser, L.value.operator, L.value.businessNumber,
        L.value.queryMethod, L.value.resultSummary, 'IP', L.value.message]
      data = all.map((row) => [
        row.created_time, row.operator_name || row.operator || '', row.operator || '',
        row.business_number || '',
        (row.success ? L.value.found : L.value.notFound) + ' / ' + modeText(row.mode),
        summaryText(row), row.ip || '', row.message || '',
      ])
    }
    downloadCsv(`${isOcean.value ? 'ocean_query_log' : 'air_query_log'}_${stamp()}.csv`, header, data)
  } catch (e: any) {
    ElMessage.error((L.value.exportFailed || '') + (e?.message || ''))
  } finally {
    exporting.value = false
  }
}

onMounted(loadData)
</script>

<style scoped>
.notice-bar {
  display: flex; align-items: center; gap: 8px;
  padding: 8px 14px; border-radius: 6px;
  background: var(--el-color-primary-light-9, #ecf5ff);
  color: var(--el-color-primary, #409eff);
  font-size: 13px; line-height: 1.6;
}
.sub { font-size: 12px; color: var(--el-text-color-secondary, #909399); line-height: 1.4; }
.sub.mono { font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }

.log-detail { padding: 6px 24px 10px; }
.ld-item { display: flex; gap: 10px; margin-bottom: 8px; }
.ld-k {
  flex: 0 0 130px; font-size: 12px; color: var(--el-text-color-secondary, #909399);
  padding-top: 2px;
}
.ld-v {
  flex: 1; margin: 0; font-size: 12px; line-height: 1.5;
  color: var(--el-text-color-primary, #303133);
  background: var(--el-fill-color-light, #f5f7fa);
  border-radius: 4px; padding: 8px 10px;
  white-space: pre-wrap; word-break: break-all;
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
}
.ld-v.plain { background: transparent; padding: 2px 0; font-family: inherit; }
</style>
