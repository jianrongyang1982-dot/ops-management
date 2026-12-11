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
        <el-form-item :label="L.bl">
          <el-input v-model="q.bl" :placeholder="L.bl" clearable @keyup.enter="onSearch" />
        </el-form-item>
        <el-form-item :label="L.containerNo">
          <el-input v-model="q.container_no" :placeholder="L.containerNo" clearable @keyup.enter="onSearch" />
        </el-form-item>
        <el-form-item :label="L.queryTime">
          <el-date-picker
            v-model="dateRange" type="daterange" :range-separator="L.to"
            :start-placeholder="L.from" :end-placeholder="L.to"
            value-format="YYYY-MM-DD"
          />
        </el-form-item>
      </el-form>
      <div class="search-card-actions">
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
          <el-table-column :label="L.queryTime" prop="created_time" width="165" />
          <el-table-column :label="L.queryUser" min-width="150">
            <template #default="{ row }">
              <div>{{ row.operator_name || row.operator || '—' }}</div>
              <div class="sub mono">{{ row.operator }}</div>
            </template>
          </el-table-column>
          <el-table-column :label="L.queryCond" min-width="220">
            <template #default="{ row }">
              <span v-if="row.bl">BL: {{ row.bl }}</span>
              <span v-if="row.container_no"> · {{ L.containerNo }}: {{ row.container_no }}</span>
              <span v-if="row.pol"> · {{ L.pol }}: {{ row.pol }}</span>
              <span v-if="row.ship_co"> · {{ L.shipCo }}: {{ row.ship_co }}</span>
              <span v-if="!row.bl && !row.container_no && !row.pol && !row.ship_co">—</span>
            </template>
          </el-table-column>
          <el-table-column :label="L.queryMethod" width="110">
            <template #default="{ row }">
              <el-tag size="small" :type="row.success ? 'success' : 'info'">{{ row.success ? L.found : L.notFound }}</el-tag>
              <div class="sub">{{ row.mode === 'billNo' ? L.byBill : (row.mode === 'containerNo' ? L.byContainer : '—') }}</div>
            </template>
          </el-table-column>
          <el-table-column :label="L.resultSummary" min-width="240">
            <template #default="{ row }">
              <template v-if="row.result_json && row.result_json.pol">
                {{ row.result_json.pol.name || row.result_json.pol.code }} → {{ row.result_json.pod ? (row.result_json.pod.name || row.result_json.pod.code) : '—' }}
                <span v-if="row.result_json.voyage" class="sub"> · {{ row.result_json.voyage }}</span>
                <span v-if="row.result_json.containers && row.result_json.containers.length" class="sub"> · {{ row.result_json.containers.join(', ') }}</span>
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
import { Search, RefreshRight, Refresh, InfoFilled } from '@element-plus/icons-vue'
import api from '../../api'

const { locale } = useI18n()

const ZH = {
  tip: '记录「集装箱查询」页每次检索行为（谁、何时、用什么条件、是否查到），仅用于审计追踪，不包含任何业务数据修改。可点击行首箭头查看完整请求/结果 JSON。',
  operator: '查询人', operatorPh: '输入查询人账号',
  bl: '提单号', containerNo: '集装箱号', pol: '起运港', shipCo: '船公司',
  queryTime: '查询时间', queryUser: '查询人', queryCond: '查询条件', queryMethod: '结果 / 方式',
  found: '查到', notFound: '未查到', all: '全部', resultSummary: '结果摘要',
  requestJson: '请求参数(JSON)', resultJson: '结果摘要(JSON)', message: '结果信息',
  query: '查询', reset: '重置', refresh: '刷新',
  to: '至', from: '开始', end: '结束',
  byBill: '按提单号', byContainer: '按集装箱号',
  loadFail: '查询日志加载失败',
}

const EN: typeof ZH = {
  tip: 'Records every search on the Container Query page (who, when, with what conditions, and whether found) for audit only; no business data is modified. Expand a row to view the full request/result JSON.',
  operator: 'Operator', operatorPh: 'Enter operator account',
  bl: 'B/L No.', containerNo: 'Container No.', pol: 'POL', shipCo: 'Carrier',
  queryTime: 'Time', queryUser: 'Operator', queryCond: 'Conditions', queryMethod: 'Result / Method',
  found: 'Found', notFound: 'Not Found', all: 'All', resultSummary: 'Result Summary',
  requestJson: 'Request (JSON)', resultJson: 'Result (JSON)', message: 'Message',
  query: 'Search', reset: 'Reset', refresh: 'Refresh',
  to: 'to', from: 'From', end: 'To',
  byBill: 'By B/L', byContainer: 'By Container',
  loadFail: 'Failed to load query logs',
}

const L = computed(() => (locale.value === 'zhCN' ? ZH : EN))

interface Query { operator: string; bl: string; container_no: string; result: string }
const q = reactive<Query>({ operator: '', bl: '', container_no: '', result: '' })
const dateRange = ref<string[]>([])
const page = ref(1)
const pageSize = ref(20)
const total = ref(0)
const rows = ref<any[]>([])
const loading = ref(false)

function params() {
  const p: any = { page: page.value, page_size: pageSize.value }
  if (q.operator) p.operator = q.operator
  if (q.bl) p.bl = q.bl
  if (q.container_no) p.container_no = q.container_no
  if (q.result) p.success = q.result
  if (dateRange.value?.[0]) p.date_from = dateRange.value[0]
  if (dateRange.value?.[1]) p.date_to = dateRange.value[1]
  return p
}

async function loadData() {
  loading.value = true
  try {
    const res: any = await api.get('/containers/query-logs', { params: params() })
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
  q.operator = ''; q.bl = ''; q.container_no = ''; q.result = ''
  dateRange.value = []
  page.value = 1
  loadData()
}
function onSizeChange() { page.value = 1; loadData() }

function pretty(v: any) {
  if (v === null || v === undefined || v === '') return '—'
  try { return JSON.stringify(v, null, 2) } catch { return String(v) }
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
