<template>
  <div class="list-page cq-page">
    <!-- 查询区 -->
    <div class="search-card">
      <el-form :inline="true" @submit.prevent="onQuery">
        <el-form-item :label="L.bl">
          <el-input v-model="form.bl" :placeholder="L.blPh" clearable @keyup.enter="onQuery" />
        </el-form-item>
        <el-form-item :label="L.containerNo">
          <el-input v-model="form.containerNo" :placeholder="L.containerNoPh" clearable @keyup.enter="onQuery" />
        </el-form-item>
        <el-form-item :label="L.pol">
          <el-select v-model="form.pol" clearable filterable :placeholder="L.pleaseSelect">
            <el-option v-for="p in polOptions" :key="p.value" :label="p.label" :value="p.value" />
          </el-select>
        </el-form-item>
        <el-form-item :label="L.shipCo">
          <el-select v-model="form.shipCo" clearable filterable :placeholder="L.pleaseSelect">
            <el-option v-for="s in shipOptions" :key="s.value" :label="s.label" :value="s.value" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :loading="loading" @click="onQuery">
            <el-icon><Search /></el-icon> {{ L.query }}
          </el-button>
          <el-button @click="onReset">
            <el-icon><RefreshLeft /></el-icon> {{ L.reset }}
          </el-button>
        </el-form-item>
      </el-form>
      <div class="cq-hint">{{ L.tip }}</div>
    </div>

    <!-- 结果区 -->
    <div class="result-card" v-loading="loading">
      <el-empty v-if="!searched" :description="L.placeholder" />
      <el-empty v-else-if="!view" :description="L.empty" />

      <div v-else class="result">
        <!-- 概要：航线 + 关键信息 -->
        <div class="summary">
          <div class="route-line">
            <span class="port main">{{ portLabel(view.summary.pol) }}</span>
            <template v-for="(t, i) in view.summary.transitPorts" :key="'t' + i">
              <span class="route-arrow">→</span>
              <span class="port transit">{{ t.name }}<em v-if="t.code"> ({{ t.code }})</em></span>
            </template>
            <span class="route-arrow">→</span>
            <span class="port main">{{ portLabel(view.summary.pod) }}</span>
          </div>
          <div class="facts">
            <div class="fact"><span class="k">{{ L.billNo }}</span><span class="v mono">{{ view.summary.billNo || '—' }}</span></div>
            <div class="fact"><span class="k">{{ L.containerNo }}</span><span class="v mono">{{ view.summary.containerNo || containerNos || '—' }}</span></div>
            <div class="fact"><span class="k">{{ L.carrier }}</span><span class="v">{{ carrierText }}</span></div>
            <div class="fact"><span class="k">{{ L.vesselVoyage }}</span><span class="v">{{ vesselText }}</span></div>
            <div class="fact"><span class="k">{{ L.status }}</span><span class="v">{{ view.summary.statusDescription || view.summary.statusCategory || '—' }}</span></div>
            <div class="fact"><span class="k">{{ L.updateTime }}</span><span class="v">{{ view.summary.updateTime || '—' }}</span></div>
          </div>
          <div class="summary-actions">
            <el-tag v-if="mode" size="small" effect="plain">{{ mode === 'billNo' ? L.byBill : L.byContainer }}</el-tag>
            <el-link v-if="view.summary.url" type="primary" :href="view.summary.url" target="_blank" :underline="false">
              <el-icon><Link /></el-icon> {{ L.detail }}
            </el-link>
          </div>
        </div>

        <!-- 各节点状态（按集装箱） -->
        <div class="section-title">{{ L.nodes }}</div>
        <div v-for="(c, idx) in view.containers" :key="c.containerNo || idx" class="container-block">
          <div class="cb-head">
            <span class="cb-no"><el-icon><Box /></el-icon> {{ c.containerNo || ('#' + (idx + 1)) }}</span>
            <el-tag v-if="c.containerType" size="small" type="info" effect="plain">{{ c.containerType }}</el-tag>
            <span class="cb-cur">{{ L.current }}：{{ currentText(c) }}</span>
          </div>

          <div class="node-table">
            <div class="node-row" v-for="(r, ri) in nodeRows(c)" :key="ri" :class="{ 'is-port': r.isPort }">
              <span class="node-name">{{ r.label }}</span>
              <span class="node-time" :class="{ mono: !!r.time }">{{ r.time || r.value || '—' }}</span>
              <span class="node-badge">
                <el-tag v-if="r.badge" :type="r.badge.type" size="small" effect="plain">{{ r.badge.text }}</el-tag>
              </span>
            </div>
          </div>

          <el-collapse v-if="c.events && c.events.length" class="event-collapse">
            <el-collapse-item :title="L.events + ' (' + c.events.length + ')'" :name="'ev' + idx">
              <el-timeline>
                <el-timeline-item
                  v-for="(e, ei) in c.events"
                  :key="ei"
                  :timestamp="e.time"
                  :type="e.esti ? 'info' : 'success'"
                  placement="top"
                >
                  <span class="ev-desc">{{ locale === 'zhCN' ? (e.descCn || e.descEn || e.code) : (e.descEn || e.descCn || e.code) }}</span>
                  <el-tag size="small" effect="plain" :type="e.esti ? 'warning' : 'success'" class="ev-tag">{{ e.esti ? L.plan : L.actual }}</el-tag>
                  <span v-if="e.place" class="ev-place">{{ e.place }}</span>
                </el-timeline-item>
              </el-timeline>
            </el-collapse-item>
          </el-collapse>
        </div>

        <!-- 航线分段 -->
        <template v-if="view.routes && view.routes.length">
          <div class="section-title">{{ L.legs }}</div>
          <div class="legs">
            <div v-for="(rt, i) in view.routes" :key="i" class="leg">
              <span class="leg-idx">{{ rt.route || (i + 1) }}</span>
              <span class="leg-port">{{ rt.polName || rt.polCode || '—' }}</span>
              <span class="route-arrow">→</span>
              <span class="leg-port">{{ rt.podName || rt.podCode || '—' }}</span>
              <span class="leg-vessel">{{ [rt.vessel, rt.voyage].filter(Boolean).join(' ') || '—' }}</span>
              <span class="leg-times">
                <span v-if="rt.polAtd">{{ L.departed }} {{ rt.polAtd }}</span>
                <span v-else-if="rt.polEtd">{{ L.etd }} {{ rt.polEtd }}</span>
                <span v-if="rt.podAta"> · {{ L.arrived }} {{ rt.podAta }}</span>
                <span v-else-if="rt.podEta"> · {{ L.etaShort }} {{ rt.podEta }}</span>
              </span>
            </div>
          </div>
        </template>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage } from 'element-plus'
import { Search, RefreshLeft, Box, Link } from '@element-plus/icons-vue'
import api from '../../api'

const { locale } = useI18n()

const ZH = {
  bl: '提单号', blPh: '输入提单号，如 CULVNGB2653860',
  containerNo: '集装箱号', containerNoPh: '输入集装箱号',
  pol: '起运港', shipCo: '船公司', pleaseSelect: '请选择',
  query: '查询', reset: '重置',
  tip: '按「提单号」或「集装箱号」查询；按集装箱号查询时建议同时选择起运港与船公司以提高命中率。实时获取飞驼轨迹，仅查询不保存数据。',
  placeholder: '输入提单号或集装箱号后点击「查询」',
  empty: '未查询到轨迹数据，请核对单号 / 箱号',
  needOne: '请输入提单号或集装箱号',
  nodes: '各节点状态', legs: '航线分段', events: '完整轨迹',
  billNo: '提单号', carrier: '船公司', vesselVoyage: '船名 / 航次', status: '当前状态',
  updateTime: '更新时间', detail: '查看详情', current: '当前',
  byBill: '按提单号查询', byContainer: '按集装箱号查询',
  polLabel: '起运港', podLabel: '目的港', emptyPickup: '提空箱', loaded: '装船',
  departure: '离港', transit: '中转港', eta: '预计到达', ata: '实际到达',
  pickup: '提柜', return: '还柜', voyage: '船次',
  plan: '计划', actual: '实际', notYet: '未发生', notArrived: '未到港',
  departed: '离港', arrived: '到港', etd: '预计离港', etaShort: '预计到港',
  // —— 查询日志 ——
  logs: '查询日志', logsTitle: '集装箱查询日志',
  operator: '查询人', operatorPh: '输入查询人账号',
  queryTime: '查询时间', queryUser: '查询人', queryCond: '查询条件', queryMethod: '结果 / 方式',
  found: '查到', notFound: '未查到', resultSummary: '结果摘要',
  logLoadFail: '查询日志加载失败',
}

const EN: typeof ZH = {
  bl: 'B/L No.', blPh: 'Enter B/L No., e.g. CULVNGB2653860',
  containerNo: 'Container No.', containerNoPh: 'Enter container no.',
  pol: 'POL', shipCo: 'Carrier', pleaseSelect: 'Please select',
  query: 'Search', reset: 'Reset',
  tip: 'Search by B/L or Container No. When searching by container, also pick POL and Carrier for better hit rate. Live tracking from Freightower, no data is stored.',
  placeholder: 'Enter B/L or container no. and click Search',
  empty: 'No tracking data found. Please check the B/L / container no.',
  needOne: 'Please enter B/L No. or Container No.',
  nodes: 'Node Status', legs: 'Routing Legs', events: 'Full Trace',
  billNo: 'B/L No.', carrier: 'Carrier', vesselVoyage: 'Vessel / Voyage', status: 'Status',
  updateTime: 'Updated', detail: 'Details', current: 'Current',
  byBill: 'By B/L', byContainer: 'By Container',
  polLabel: 'POL', podLabel: 'POD', emptyPickup: 'Empty Pickup', loaded: 'Loaded',
  departure: 'Departure', transit: 'Transshipment', eta: 'ETA', ata: 'ATA',
  pickup: 'Pick-up', return: 'Return', voyage: 'Voyage',
  plan: 'Planned', actual: 'Actual', notYet: 'N/A', notArrived: 'Not arrived',
  departed: 'ATD', arrived: 'ATA', etd: 'ETD', etaShort: 'ETA',
  // —— query logs ——
  logs: 'Query Logs', logsTitle: 'Container Query Logs',
  operator: 'Operator', operatorPh: 'Enter operator account',
  queryTime: 'Time', queryUser: 'Operator', queryCond: 'Conditions', queryMethod: 'Result / Method',
  found: 'Found', notFound: 'Not Found', resultSummary: 'Result Summary',
  logLoadFail: 'Failed to load query logs',
}

const L = computed(() => (locale.value === 'zhCN' ? ZH : EN))

const form = reactive({ bl: '', containerNo: '', pol: '', shipCo: '' })
const polOptions = ref<any[]>([])
const shipOptions = ref<any[]>([])
const loading = ref(false)
const searched = ref(false)
const view = ref<any>(null)
const mode = ref('')

const containerNos = computed(() =>
  (view.value?.containers || []).map((c: any) => c.containerNo).filter(Boolean).join(' / ')
)
const carrierText = computed(() => {
  const c = view.value?.summary?.carrier || {}
  return c.name ? (c.code ? `${c.name} (${c.code})` : c.name) : (c.code || '—')
})
const vesselText = computed(() => {
  const s = view.value?.summary || {}
  return [s.vessel, s.voyage].filter(Boolean).join(' / ') || '—'
})

function portLabel(p: any) {
  if (!p) return '—'
  if (p.name && p.code) return `${p.name} (${p.code})`
  return p.name || p.code || '—'
}
function currentText(c: any) {
  const s = c.currentStatus || {}
  return locale.value === 'zhCN' ? (s.descCn || s.descEn || s.code || '—') : (s.descEn || s.descCn || s.code || '—')
}

function nodeRows(c: any): any[] {
  const s = view.value?.summary || {}
  const t = (n: any) => (n && n.time ? n.time : '')
  const badge = (n: any) => {
    if (!n || !n.time) return { text: L.value.notYet, type: 'info' }
    return n.esti ? { text: L.value.plan, type: 'warning' } : { text: L.value.actual, type: 'success' }
  }
  const transitText = (s.transitPorts || []).map((x: any) => x.name).filter(Boolean).join(' / ') || '—'
  return [
    { label: L.value.polLabel, value: portLabel(s.pol), isPort: true },
    { label: L.value.emptyPickup, time: t(c.nodes?.emptyPickup), badge: badge(c.nodes?.emptyPickup) },
    { label: L.value.loaded, time: t(c.nodes?.loaded), badge: badge(c.nodes?.loaded) },
    { label: L.value.departure, time: t(c.nodes?.departure), badge: badge(c.nodes?.departure) },
    { label: L.value.transit, value: transitText, isPort: true },
    { label: L.value.eta, time: t(c.nodes?.eta), badge: badge(c.nodes?.eta) },
    {
      label: L.value.ata,
      time: t(c.nodes?.ata),
      badge: c.nodes?.ata && c.nodes.ata.time ? { text: L.value.actual, type: 'success' } : { text: L.value.notArrived, type: 'info' },
    },
    { label: L.value.pickup, time: t(c.nodes?.pickup), badge: badge(c.nodes?.pickup) },
    { label: L.value.return, time: t(c.nodes?.return), badge: badge(c.nodes?.return) },
    { label: L.value.podLabel, value: portLabel(s.pod), isPort: true },
    { label: L.value.voyage, value: [s.vessel, s.voyage].filter(Boolean).join(' ') || '—', isPort: true },
  ]
}

async function loadDicts() {
  try {
    const [pols, ships] = await Promise.all([
      api.get('/dict/ports/pol'),
      api.get('/dict/ship-companies'),
    ])
    polOptions.value = pols || []
    shipOptions.value = ships || []
  } catch (e) {
    /* 拦截器已提示 */
  }
}

async function onQuery() {
  const bl = (form.bl || '').trim()
  const no = (form.containerNo || '').trim()
  if (!bl && !no) {
    ElMessage.warning(L.value.needOne)
    return
  }
  loading.value = true
  searched.value = true
  try {
    const q = new URLSearchParams()
    if (bl) q.set('bl', bl)
    if (no) q.set('container_no', no)
    if (form.pol) q.set('pol', form.pol)
    if (form.shipCo) q.set('ship_co', form.shipCo)
    const res: any = await api.get(`/containers/track?${q.toString()}`)
    if (res && res.success) {
      view.value = res.data
      mode.value = res.mode || ''
    } else {
      view.value = null
      ElMessage.warning(res?.message || L.value.empty)
    }
  } catch (e) {
    view.value = null
  } finally {
    loading.value = false
  }
}

function onReset() {
  form.bl = ''
  form.containerNo = ''
  form.pol = ''
  form.shipCo = ''
  view.value = null
  mode.value = ''
  searched.value = false
}

onMounted(loadDicts)
</script>

<style scoped>
.cq-page { min-height: 0; }
.cq-hint {
  font-size: 12px;
  color: var(--el-text-color-secondary);
  padding: 0 2px 12px;
  line-height: 1.6;
}

.result-card {
  flex: 1;
  min-height: 0;
  overflow: auto;
  background: var(--el-bg-color, #fff);
  border-radius: 8px;
  padding: 16px 20px 20px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.06);
}
html.dark .result-card { background: #141414; }

.summary {
  position: relative;
  border: 1px solid var(--el-border-color-lighter, #ebeef5);
  border-radius: 8px;
  padding: 14px 16px;
  margin-bottom: 18px;
  background: var(--el-fill-color-lighter, #fafbfc);
}
html.dark .summary { background: #1a1a1a; border-color: #2b2b2b; }
.route-line {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
  font-size: 18px;
  font-weight: 600;
  color: var(--el-text-color-primary, #303133);
  margin-bottom: 12px;
}
.route-line .port.main { color: var(--el-color-primary, #409eff); }
.route-line .port.transit { color: var(--el-text-color-regular, #606266); font-size: 15px; font-weight: 500; }
.route-line .port em { font-style: normal; font-size: 12px; color: var(--el-text-color-secondary, #909399); }
.route-arrow { color: var(--el-text-color-secondary, #909399); font-weight: 400; }

.facts {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 8px 24px;
}
@media (max-width: 1100px) { .facts { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
.fact { display: flex; align-items: baseline; gap: 8px; font-size: 13px; }
.fact .k { color: var(--el-text-color-secondary, #909399); flex: 0 0 auto; }
.fact .v { color: var(--el-text-color-primary, #303133); font-weight: 500; word-break: break-all; }
.mono { font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }
.summary-actions {
  position: absolute; top: 12px; right: 14px;
  display: flex; align-items: center; gap: 12px;
}
.summary-actions .el-link { font-size: 13px; }

.section-title {
  font-size: 14px; font-weight: 600;
  color: var(--el-text-color-primary, #303133);
  margin: 6px 0 10px;
  padding-left: 8px;
  border-left: 3px solid var(--el-color-primary, #409eff);
}

.container-block {
  border: 1px solid var(--el-border-color-lighter, #ebeef5);
  border-radius: 8px;
  margin-bottom: 16px;
  overflow: hidden;
}
html.dark .container-block { border-color: #2b2b2b; }
.cb-head {
  display: flex; align-items: center; gap: 10px; flex-wrap: wrap;
  padding: 10px 14px;
  background: var(--el-fill-color-light, #f5f7fa);
  border-bottom: 1px solid var(--el-border-color-lighter, #ebeef5);
}
html.dark .cb-head { background: #1d1d1d; border-color: #2b2b2b; }
.cb-no { display: inline-flex; align-items: center; gap: 6px; font-weight: 600; font-size: 14px; color: var(--el-text-color-primary, #303133); }
.cb-cur { font-size: 13px; color: var(--el-text-color-regular, #606266); }

.node-table { padding: 4px 14px 8px; }
.node-row {
  display: grid;
  grid-template-columns: 130px 1fr 70px;
  align-items: center;
  padding: 8px 4px;
  border-bottom: 1px dashed var(--el-border-color-lighter, #ebeef5);
  font-size: 13px;
}
.node-row:last-child { border-bottom: none; }
.node-row.is-port .node-name { color: var(--el-text-color-secondary, #909399); }
.node-name { color: var(--el-text-color-regular, #606266); }
.node-time { color: var(--el-text-color-primary, #303133); font-weight: 500; }
.node-row.is-port .node-time { font-weight: 400; color: var(--el-text-color-regular, #606266); }
.node-badge { text-align: right; }

.event-collapse { padding: 0 14px 8px; }
.ev-desc { font-size: 13px; color: var(--el-text-color-primary, #303133); }
.ev-tag { margin-left: 8px; }
.ev-place { margin-left: 8px; font-size: 12px; color: var(--el-text-color-secondary, #909399); }

.legs { display: flex; flex-direction: column; gap: 8px; }
.leg {
  display: flex; align-items: center; gap: 10px; flex-wrap: wrap;
  padding: 8px 12px; font-size: 13px;
  border: 1px solid var(--el-border-color-lighter, #ebeef5);
  border-radius: 6px;
}
.leg-idx {
  width: 22px; height: 22px; border-radius: 50%;
  display: inline-flex; align-items: center; justify-content: center;
  background: var(--el-color-primary, #409eff); color: #fff; font-size: 12px; flex: 0 0 auto;
}
.leg-port { font-weight: 600; color: var(--el-text-color-primary, #303133); }
.leg-vessel { color: var(--el-text-color-regular, #606266); }
.leg-times { color: var(--el-text-color-secondary, #909399); margin-left: auto; }

/* —— 查询日志弹窗 —— */
.log-filter { margin-bottom: 4px; }
.log-pager {
  display: flex;
  justify-content: flex-end;
  padding-top: 12px;
}
.sub {
  font-size: 12px;
  color: var(--el-text-color-secondary, #909399);
  line-height: 1.4;
}
.sub.mono { font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }
</style>
