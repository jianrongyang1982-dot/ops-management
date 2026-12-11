<template>
  <div class="list-page aq-page">
    <!-- 查询区 -->
    <div class="search-card">
      <el-form :inline="true" @submit.prevent="onQuery">
        <el-form-item :label="L.businessNumber">
          <el-input
            v-model="form.businessNumber"
            :placeholder="L.businessNumberPh"
            clearable
            style="width: 320px"
            @keyup.enter="onQuery"
          />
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
      <div class="aq-hint">{{ L.tip }}</div>
    </div>

    <!-- 结果区 -->
    <div class="result-card" v-loading="loading">
      <el-empty v-if="!searched" :description="L.placeholder" />
      <el-empty v-else-if="!view" :description="L.empty" />

      <div v-else class="result">
        <!-- 概要 -->
        <div class="summary">
          <div class="route-line">
            <span class="port main">{{ locLabel(view.summary.origin) }}</span>
            <template v-for="(t, i) in view.summary.transits" :key="'t' + i">
              <span class="route-arrow">→</span>
              <span class="port transit">{{ locLabel(t) }}</span>
            </template>
            <span class="route-arrow">→</span>
            <span class="port main">{{ locLabel(view.summary.destination) }}</span>
          </div>
          <div class="facts">
            <div class="fact"><span class="k">{{ L.businessNumber }}</span><span class="v mono">{{ view.summary.businessNumber || '—' }}</span></div>
            <div class="fact"><span class="k">{{ L.carrier }}</span><span class="v">{{ carrierText }}</span></div>
            <div class="fact"><span class="k">{{ L.cargo }}</span><span class="v">{{ cargoText }}</span></div>
            <div class="fact"><span class="k">{{ L.status }}</span><span class="v">{{ statusText }}</span></div>
            <div class="fact"><span class="k">{{ L.direct }}</span><span class="v">{{ view.summary.direct ? L.directYes : L.directNo }}</span></div>
            <div class="fact"><span class="k">{{ L.updateTime }}</span><span class="v">{{ view.summary.updateTime || '—' }}</span></div>
          </div>
          <div class="summary-actions">
            <el-link v-if="view.summary.url" type="primary" :href="view.summary.url" target="_blank" :underline="false">
              <el-icon><Link /></el-icon> {{ L.detail }}
            </el-link>
          </div>
        </div>

        <!-- 异常预警 -->
        <template v-if="view.warnings && view.warnings.length">
          <el-alert
            v-for="(w, wi) in view.warnings"
            :key="'w' + wi"
            type="warning"
            :closable="false"
            show-icon
            class="aq-warn"
          >
            <template #title>
              {{ locale === 'zhCN' ? (w.descCn || w.descEn || w.code) : (w.descEn || w.descCn || w.code) }}
              <span class="aq-warn-time">{{ w.time }} · {{ w.locName || w.locCode }}</span>
            </template>
          </el-alert>
        </template>

        <!-- 航段 -->
        <template v-if="view.flights && view.flights.length">
          <div class="section-title">{{ L.flights }}</div>
          <div class="legs">
            <div v-for="(f, i) in view.flights" :key="'f' + i" class="leg">
              <span class="leg-idx"><el-icon><Promotion /></el-icon></span>
              <span class="leg-flight">{{ f.flight || '—' }}</span>
              <span class="leg-port">
                {{ f.depCode || '—' }}<em v-if="f.depName"> {{ f.depName }}</em>
                <span class="leg-tm">
                  <template v-if="f.dep.time">{{ f.dep.time }} <el-tag size="small" effect="plain" :type="f.dep.esti ? 'warning' : 'success'">{{ f.dep.esti ? L.plan : L.actual }}</el-tag></template>
                </span>
              </span>
              <span class="route-arrow">→</span>
              <span class="leg-port">
                {{ f.arrCode || '—' }}<em v-if="f.arrName"> {{ f.arrName }}</em>
                <span class="leg-tm">
                  <template v-if="f.arr.time">{{ f.arr.time }} <el-tag size="small" effect="plain" :type="f.arr.esti ? 'warning' : 'success'">{{ f.arr.esti ? L.plan : L.actual }}</el-tag></template>
                </span>
              </span>
            </div>
          </div>
        </template>

        <!-- 轨迹 -->
        <div class="section-title">{{ L.timeline }}</div>
        <el-timeline v-if="view.timeline && view.timeline.length" class="aq-timeline">
          <el-timeline-item
            v-for="(e, ei) in view.timeline"
            :key="'e' + ei"
            :timestamp="e.time"
            :type="e.esti ? 'info' : 'success'"
            placement="top"
          >
            <span class="ev-label">{{ e.labelCn || e.code }}</span>
            <el-tag size="small" effect="plain" :type="e.esti ? 'warning' : 'success'" class="ev-tag">{{ e.esti ? L.plan : L.actual }}</el-tag>
            <span v-if="e.flight" class="ev-flight">{{ e.flight }}</span>
            <span v-if="e.locCode || e.locName" class="ev-place">{{ e.locCode }}<template v-if="e.locName"> {{ e.locName }}</template></span>
            <span v-if="e.desc && e.desc !== e.labelCn" class="ev-desc">· {{ e.desc }}</span>
          </el-timeline-item>
        </el-timeline>
        <el-empty v-else :description="L.noEvents" :image-size="60" />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage } from 'element-plus'
import { Search, RefreshLeft, Link, Promotion } from '@element-plus/icons-vue'
import api from '../../api'

const { locale } = useI18n()

const ZH = {
  businessNumber: '运单号',
  businessNumberPh: '输入航司运单号，如 11273690094',
  query: '查询',
  reset: '重置',
  tip: '输入航司运单号（AWB，通常为 11 位数字）查询空运轨迹。实时获取飞驼空运数据，仅查询不保存。',
  placeholder: '输入运单号后点击「查询」',
  empty: '未查询到空运数据，请核对运单号',
  needOne: '请输入运单号',
  carrier: '承运航司',
  cargo: '货物（件 / 重量 / 体积）',
  status: '状态',
  direct: '运输',
  directYes: '直达',
  directNo: '中转',
  updateTime: '更新时间',
  detail: '查看详情',
  flights: '航段',
  timeline: '运输轨迹',
  noEvents: '暂无轨迹节点',
  plan: '预计',
  actual: '实际',
  statusComplete: '已完成',
  statusProcess: '进行中',
}

const EN: typeof ZH = {
  businessNumber: 'AWB No.',
  businessNumberPh: 'Enter airline AWB, e.g. 11273690094',
  query: 'Search',
  reset: 'Reset',
  tip: 'Enter airline AWB (normally 11 digits) to track air cargo. Live data from Freightower, no data is stored.',
  placeholder: 'Enter AWB and click Search',
  empty: 'No air shipment data found. Please check the AWB.',
  needOne: 'Please enter AWB No.',
  carrier: 'Carrier',
  cargo: 'Cargo (Pcs / Weight / Volume)',
  status: 'Status',
  direct: 'Routing',
  directYes: 'Direct',
  directNo: 'Transship',
  updateTime: 'Updated',
  detail: 'Details',
  flights: 'Flight Legs',
  timeline: 'Shipment Trace',
  noEvents: 'No trace events',
  plan: 'Planned',
  actual: 'Actual',
  statusComplete: 'Completed',
  statusProcess: 'In Progress',
}

const L = computed(() => (locale.value === 'zhCN' ? ZH : EN))

const form = reactive({ businessNumber: '' })
const loading = ref(false)
const searched = ref(false)
const view = ref<any>(null)

const carrierText = computed(() => {
  const c = view.value?.summary?.carrier || {}
  if (!c.name && !c.code) return '—'
  const nm = c.name || c.nameEn || ''
  return c.code ? `${nm} (${c.code})` : nm
})

const cargoText = computed(() => {
  const c = view.value?.summary?.cargo || {}
  const pieces = c.pieces != null ? `${c.pieces} 件` : '—'
  const weight = c.weight != null ? `${c.weight} kg` : '—'
  const volume = c.volume != null ? `${c.volume} m³` : '—'
  return `${pieces} / ${weight} / ${volume}`
})

const statusText = computed(() => {
  const s = view.value?.summary?.status || ''
  if (s === 'COMPLETE') return L.value.statusComplete
  if (s === 'PROCESS') return L.value.statusProcess
  return s || '—'
})

function locLabel(l: any) {
  if (!l) return '—'
  const code = l.code || ''
  const name = l.name || l.city || ''
  if (code && name) return `${code} ${name}`
  return code || name || '—'
}

async function onQuery() {
  const bn = (form.businessNumber || '').trim()
  if (!bn) {
    ElMessage.warning(L.value.needOne)
    return
  }
  loading.value = true
  searched.value = true
  try {
    const res: any = await api.get('/containers/air-track', { params: { business_number: bn } })
    if (res && res.success) {
      view.value = res.data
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
  form.businessNumber = ''
  view.value = null
  searched.value = false
}
</script>

<style scoped>
.aq-page { min-height: 0; }
.aq-hint {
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

.section-title {
  font-size: 14px; font-weight: 600;
  color: var(--el-text-color-primary, #303133);
  margin: 18px 0 10px;
  padding-left: 8px;
  border-left: 3px solid var(--el-color-primary, #409eff);
}

.aq-warn { margin-bottom: 10px; }
.aq-warn-time { font-size: 12px; color: var(--el-text-color-secondary, #909399); margin-left: 8px; }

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
.leg-flight { font-weight: 600; color: var(--el-text-color-primary, #303133); font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }
.leg-port { color: var(--el-text-color-primary, #303133); font-weight: 500; }
.leg-port em { font-style: normal; font-size: 12px; color: var(--el-text-color-secondary, #909399); font-weight: 400; }
.leg-tm { font-size: 12px; color: var(--el-text-color-secondary, #909399); margin-left: 4px; font-weight: 400; }

.aq-timeline { padding-left: 4px; }
.ev-label { font-size: 13px; color: var(--el-text-color-primary, #303133); font-weight: 500; }
.ev-tag { margin-left: 8px; }
.ev-flight { margin-left: 8px; font-size: 12px; color: var(--el-color-primary, #409eff); font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }
.ev-place { margin-left: 8px; font-size: 12px; color: var(--el-text-color-secondary, #909399); }
.ev-desc { margin-left: 8px; font-size: 12px; color: var(--el-text-color-secondary, #909399); }
</style>
