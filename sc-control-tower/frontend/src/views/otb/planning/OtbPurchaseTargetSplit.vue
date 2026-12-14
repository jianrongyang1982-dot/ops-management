<template>
  <div class="list-page purchase-page">
    <!-- 查询卡：业务财年/BU/品牌 + 操作按钮（生成采购目标 / 查询 / 导出当前表）+ 收起查询 -->
    <div class="search-card">
      <el-form v-show="!searchCollapsed" :inline="true" @submit.prevent>
        <el-form-item :label="t('otbPlan.common.fiscalYear')">
          <el-select v-model="fiscalYear" style="width: 130px" @change="loadAll">
            <el-option v-for="y in FISCAL_YEARS" :key="y" :label="y" :value="y" />
          </el-select>
        </el-form-item>
        <el-form-item :label="t('otbPlan.common.bu')">
          <el-select v-model="buCode" filterable style="width: 220px" @change="loadAll">
            <el-option v-for="b in buList" :key="b.bu_code" :label="`${b.bu_code} ${b.bu_name || ''}`" :value="b.bu_code" />
          </el-select>
        </el-form-item>
        <el-form-item :label="t('otbPlan.shop.brand')">
          <el-select v-model="filterBrand" clearable filterable :placeholder="t('otbPlan.common.all')" style="width: 160px">
            <el-option v-for="o in brandOpts" :key="o.value" :label="o.label" :value="o.value" />
          </el-select>
        </el-form-item>
      </el-form>
      <div class="search-card-actions">
        <el-tag v-if="status !== 'none'" size="small" class="status-pill"
          :type="status === 'confirmed' || status === 'published' ? 'success' : 'warning'">
          {{ status === 'confirmed' ? t('otbPlan.salesSplit.confirmed') : status === 'published' ? t('otbPlan.common.published') : t('otbPlan.common.draft') }}
        </el-tag>
        <el-button type="primary" :loading="acting" @click="init"><el-icon><MagicStick /></el-icon> {{ t('otbPlan.purchaseSplit.btnInit') }}</el-button>
        <el-button :loading="loading" @click="loadAll"><el-icon><Refresh /></el-icon> {{ t('otbPlan.common.search') }}</el-button>
        <el-button @click="exportData"><el-icon><Download /></el-icon> {{ t('otbPlan.purchaseSplit.btnExport') }}</el-button>
        <el-button size="small" text type="primary" @click="foldAll"><el-icon><ArrowUp /></el-icon> {{ t('otbPlan.purchaseSplit.foldAll') }}</el-button>
        <el-button size="small" text type="primary" @click="unfoldAll"><el-icon><ArrowDown /></el-icon> {{ t('otbPlan.purchaseSplit.unfoldAll') }}</el-button>
        <el-button text circle class="collapse-btn"
          :title="searchCollapsed ? t('otbPlan.purchaseSplit.expandQuery') : t('otbPlan.purchaseSplit.collapseQuery')"
          @click="searchCollapsed = !searchCollapsed">
          <el-icon><ArrowDown v-if="searchCollapsed" /><ArrowUp v-else /></el-icon>
        </el-button>
      </div>
    </div>

    <!-- 顶部 KPI 胶囊卡（对齐原型 .card.hl 蓝色面板 + .kpi.chip） -->
    <div class="kpi-panel" v-if="hasData">
      <div class="kpi-panel-head">
        <div class="kpi-panel-ttl">{{ t('otbPlan.purchaseSplit.kpiTtl') }}</div>
        <el-button text circle class="collapse-btn kpi-collapse"
          :title="kpiCollapsed ? t('otbPlan.purchaseSplit.expandKpi') : t('otbPlan.purchaseSplit.collapseKpi')"
          @click="kpiCollapsed = !kpiCollapsed">
          <el-icon><ArrowDown v-if="kpiCollapsed" /><ArrowUp v-else /></el-icon>
        </el-button>
      </div>
      <div class="kpis chipstrip" v-show="!kpiCollapsed">
        <div class="kpi chip main"><span class="k">{{ t('otbPlan.purchaseSplit.kpi1') }}</span><span class="v">{{ fmt3(salesAnnual) }}</span></div>
        <div class="kpi chip">
          <span class="k">{{ t('otbPlan.purchaseSplit.kpi2') }}</span><span class="v">{{ fmt3(newBuyAnnual) }}</span>
          <span class="v-confirm" :class="{ on: confirmFeatureEnabled }">{{ t('otbPlan.purchaseSplit.kpiConfirmed') }}：<b>{{ confirmFeatureEnabled ? fmt3(newConfirmedAnnual) : '—' }}</b></span>
        </div>
        <div class="kpi chip">
          <span class="k">{{ t('otbPlan.purchaseSplit.kpi3') }}</span><span class="v">{{ fmt3(oldBuyAnnual) }}</span>
          <span class="v-confirm" :class="{ on: confirmFeatureEnabled }">{{ t('otbPlan.purchaseSplit.kpiConfirmed') }}：<b>{{ confirmFeatureEnabled ? fmt3(oldConfirmedAnnual) : '—' }}</b></span>
        </div>
        <div class="kpi chip">
          <span class="k">{{ t('otbPlan.purchaseSplit.kpi4') }}</span><span class="v">{{ fmt3(grandTotal) }}</span>
          <span class="v-confirm" :class="{ on: confirmFeatureEnabled }">{{ t('otbPlan.purchaseSplit.kpiConfirmed') }}：<b>{{ confirmFeatureEnabled ? fmt3(totalConfirmedAnnual) : '—' }}</b></span>
        </div>
      </div>
    </div>

    <div class="table-card purchase-card">
      <!-- 季度确认状态（可折叠） -->
      <div class="qstatus-head">
        <span class="qstatus-ttl">{{ t('otbPlan.purchaseSplit.qstatusTtl') }}</span>
        <el-button text circle class="collapse-btn qs-collapse"
          :title="qstatusCollapsed ? t('otbPlan.purchaseSplit.expandStatus') : t('otbPlan.purchaseSplit.collapseStatus')"
          @click="qstatusCollapsed = !qstatusCollapsed">
          <el-icon><ArrowDown v-if="qstatusCollapsed" /><ArrowUp v-else /></el-icon>
        </el-button>
      </div>
      <div class="qstatus-body" v-show="!qstatusCollapsed">
      <!-- 销售分解季度确认状态 -->
      <div class="qstatus-bar">
        <template v-if="quarterConfirm">
          <span class="muted">{{ t('otbPlan.purchaseSplit.salesQBarLabel') }}</span>
          <el-tag v-for="q in QUARTER_KEYS" :key="`qs-${q}`" size="small"
            :type="qStatus[q - 1] === 'confirmed' ? 'success' : 'info'" effect="plain" class="qs-tag">
            Q{{ q }} {{ qStatus[q - 1] === 'confirmed' ? t('otbPlan.purchaseSplit.qConfirm') : t('otbPlan.purchaseSplit.qUnconfirm') }}
          </el-tag>
          <span class="muted">{{ t('otbPlan.purchaseSplit.salesQBarHint') }}</span>
        </template>
        <span v-else class="muted">{{ t('otbPlan.purchaseSplit.gateDisabled') }}</span>
      </div>

      <!-- 采购分解季度确认：新老品分开确认时，每季「新品(表A)」「老品(表B)」各带确认按钮；
           同一季度新品与老品均确认后方可「分配」进入品类规划。 -->
      <div class="qstatus-bar pq-bar">
        <span class="muted">{{ t('otbPlan.purchaseSplit.purchaseQBarLabel') }}</span>
        <template v-if="purchasePartConfirm">
          <div v-for="q in QUARTER_KEYS" :key="`pq-${q}`" class="pq-item pq-item-parts">
            <!-- 新品（表 A） -->
            <div class="pq-part">
              <el-tag size="small" :type="pNewStatus[q - 1] === 'confirmed' ? 'success' : 'info'" effect="plain">
                {{ t('otbPlan.purchaseSplit.partNew') }}·Q{{ q }}
                {{ pNewStatus[q - 1] === 'confirmed' ? t('otbPlan.purchaseSplit.qConfirm') : t('otbPlan.purchaseSplit.qUnconfirm') }}
              </el-tag>
              <el-button
                v-if="pNewStatus[q - 1] !== 'confirmed'" size="small" type="primary" plain
                :loading="actingQ === q && actingPart === 'new'" :disabled="qStatus[q - 1] !== 'confirmed'"
                :title="qStatus[q - 1] !== 'confirmed' ? t('otbPlan.purchaseSplit.pPleaseSalesFirst') : ''"
                @click="confirmPart(q, 'new')">{{ t('otbPlan.purchaseSplit.pConfirm') }}</el-button>
              <el-button v-else size="small" plain :loading="actingQ === q && actingPart === 'new'" @click="unconfirmPart(q, 'new')">{{ t('otbPlan.purchaseSplit.pUnconfirm') }}</el-button>
            </div>
            <!-- 老品（表 B） -->
            <div class="pq-part">
              <el-tag size="small" :type="pOldStatus[q - 1] === 'confirmed' ? 'success' : 'info'" effect="plain">
                {{ t('otbPlan.purchaseSplit.partOld') }}·Q{{ q }}
                {{ pOldStatus[q - 1] === 'confirmed' ? t('otbPlan.purchaseSplit.qConfirm') : t('otbPlan.purchaseSplit.qUnconfirm') }}
              </el-tag>
              <el-button
                v-if="pOldStatus[q - 1] !== 'confirmed'" size="small" type="primary" plain
                :loading="actingQ === q && actingPart === 'old'" :disabled="qStatus[q - 1] !== 'confirmed'"
                :title="qStatus[q - 1] !== 'confirmed' ? t('otbPlan.purchaseSplit.pPleaseSalesFirst') : ''"
                @click="confirmPart(q, 'old')">{{ t('otbPlan.purchaseSplit.pConfirm') }}</el-button>
              <el-button v-else size="small" plain :loading="actingQ === q && actingPart === 'old'" @click="unconfirmPart(q, 'old')">{{ t('otbPlan.purchaseSplit.pUnconfirm') }}</el-button>
            </div>
          </div>
          <span class="muted">{{ t('otbPlan.purchaseSplit.partHint') }}</span>
        </template>
        <template v-else>
          <div v-for="q in QUARTER_KEYS" :key="`pq-${q}`" class="pq-item">
            <el-tag size="small" :type="pQStatus[q - 1] === 'confirmed' ? 'success' : 'info'" effect="plain">
              Q{{ q }} {{ pQStatus[q - 1] === 'confirmed' ? t('otbPlan.purchaseSplit.qConfirm') : t('otbPlan.purchaseSplit.qUnconfirm') }}
            </el-tag>
            <template v-if="purchaseQuarterConfirm">
              <el-button
                v-if="pQStatus[q - 1] !== 'confirmed'" size="small" type="primary" plain
                :loading="actingQ === q" :disabled="qStatus[q - 1] !== 'confirmed'"
                :title="qStatus[q - 1] !== 'confirmed' ? t('otbPlan.purchaseSplit.pPleaseSalesFirst') : ''"
                @click="confirmPurchaseQuarter(q)">{{ t('otbPlan.purchaseSplit.pConfirm') }}</el-button>
              <el-button v-else size="small" plain :loading="actingQ === q" @click="unconfirmPurchaseQuarter(q)">{{ t('otbPlan.purchaseSplit.pUnconfirm') }}</el-button>
            </template>
          </div>
          <span v-if="!purchaseQuarterConfirm" class="muted">{{ t('otbPlan.purchaseSplit.pNotEnabled') }}</span>
          <span v-else class="muted">{{ t('otbPlan.purchaseSplit.pHint') }}</span>
        </template>
      </div>
      </div><!-- /qstatus-body -->

      <!-- Step 3–5 说明条 -->
      <div class="pbar step-bar">
        <div class="pbar-head">
          <div class="pbar-ttl">{{ t('otbPlan.purchaseSplit.pbarTtl') }}</div>
          <el-button text circle class="collapse-btn pbar-collapse"
            :title="descCollapsed ? t('otbPlan.purchaseSplit.expandDesc') : t('otbPlan.purchaseSplit.collapseDesc')"
            @click="descCollapsed = !descCollapsed">
            <el-icon><ArrowDown v-if="descCollapsed" /><ArrowUp v-else /></el-icon>
          </el-button>
        </div>
        <div class="pbar-desc" v-show="!descCollapsed" v-html="t('otbPlan.purchaseSplit.pbarDesc')"></div>
      </div>

      <!-- 季度切换条 -->
      <div class="qbar">
        <button type="button" :class="{ act: quarter === 0 }" @click="quarter = 0">{{ t('otbPlan.purchaseSplit.fullYear') }}</button>
        <button v-for="q in QUARTER_KEYS" :key="`qb-${q}`" type="button" :class="{ act: quarter === q }" @click="quarter = q">
          Q{{ q }} · {{ QLABEL[q] }}
        </button>
      </div>

      <el-tabs v-model="tab" class="otb-tabs">
        <el-tab-pane :label="t('otbPlan.purchaseSplit.tabA')" name="a" />
        <el-tab-pane :label="t('otbPlan.purchaseSplit.tabB')" name="b" />
        <el-tab-pane :label="t('otbPlan.purchaseSplit.tabC')" name="c" />
      </el-tabs>

      <!-- 当前表说明 + 标签 -->
      <div class="pbar tab-pbar">
        <div>
          <div class="pbar-ttl">{{ tabTitle }}</div>
          <div class="pbar-desc">{{ tabDesc }}</div>
        </div>
        <span class="tag" :class="tab === 'c' ? 't-ok' : 't-new'">{{ tabTag }}</span>
      </div>

      <div class="table-flex">
        <el-table
          :data="rows" v-loading="loading" border stripe size="small" height="100%"
          :summary-method="summaryMethod" show-summary
        >
          <!-- 序号（A/B/C 三表通用，置于品类列前） -->
          <el-table-column type="index" :label="t('otbPlan.purchaseSplit.colSeq')" width="58" align="center" fixed column-key="seq" />
          <el-table-column prop="category_name" :label="t('otbPlan.purchaseSplit.colCat')" width="168" fixed column-key="cat" show-overflow-tooltip>
            <template #default="{ row }">
              <span class="cat-name">{{ useEn ? (row.category_name_en || row.category_name || '—') : (row.category_name || row.category_name_en || '—') }}</span>
              <span class="cat-code">{{ row.category_id }}<template v-if="row.brand_name"> · {{ row.brand_name }}</template></span>
            </template>
          </el-table-column>

          <!-- 年度目标（仅全年视图显示） -->
          <el-table-column v-if="quarter === 0" :label="annualLabel" width="150" align="right" column-key="annual" class-name="c-sum">
            <template #default="{ row }"><b>{{ fmt(row.annual_target) }}</b></template>
          </el-table-column>

          <!-- 确认后的年度采购目标（仅全年视图；按季累加：已确认季度的采购总值之和） -->
          <el-table-column v-if="quarter === 0" :label="confirmAnnualLabel" width="170" align="right" column-key="annual-confirmed" class-name="c-sum c-confirm">
            <template #default="{ row }">
              <span v-if="confirmFeatureEnabled" class="confirmed-val">{{ fmt(rowConfirmedAnnual(row, tab)) }}</span>
              <span v-else class="muted">—</span>
            </template>
          </el-table-column>

          <!-- A/B 年度差异值（仅全年视图显示） -->
          <el-table-column v-if="tab !== 'c' && quarter === 0" :label="t('otbPlan.purchaseSplit.colAnnualDiff')" width="104" align="right" column-key="total_diff" class-name="c-sum">
            <template #default="{ row }">
              <span :class="{ neg: Number(row.total_diff || 0) < 0 }">{{ fmt(row.total_diff) }}</span>
            </template>
          </el-table-column>

          <!-- 季度分组 -->
          <el-table-column
            v-for="q in visibleQuarters" :key="`g-${q}`" :label="`Q${q}`" align="center" header-class-name="hdr-qgrp"
          >
            <!-- 比例%（A 可编辑 / B 只读 / C 无） -->
            <el-table-column
              v-if="tab !== 'c'" :label="t('otbPlan.purchaseSplit.colRatio')" width="96" align="right"
              :column-key="`ratio-${q}`" :class-name="tab === 'b' ? 'c-sum' : 'c-yin'"
            >
              <template #default="{ row }">
                <el-input-number
                  v-if="tab === 'a'"
                  :model-value="Number(row[`ratio_q${q}`] || 0)"
                  :controls="false" :precision="2" :min="0" :max="100" size="small" style="width: 100%"
                  :disabled="!isQEditable(q)"
                  @change="(v: number | undefined) => editCell(row, `ratio_q${q}`, v)"
                />
                <span v-else>{{ Number(row[`ratio_q${q}`] || 0).toFixed(2) }}</span>
              </template>
            </el-table-column>

            <!-- 采购总值（派生只读 = 季度销售 × 比例 ÷ 售罄率0.75 ÷ 折扣率0.95） -->
            <el-table-column
              :label="tab === 'c' ? t('otbPlan.purchaseSplit.colTotalC') : t('otbPlan.purchaseSplit.colQTotal')" width="120" align="right"
              :column-key="`qtotal-${q}`" class-name="c-sum"
            >
              <template #default="{ row }"><b>{{ fmt(row[`q${q}_total`]) }}</b></template>
            </el-table-column>

            <!-- 汇总值（只读 = JAN + FEB + MAR） -->
            <el-table-column
              :label="t('otbPlan.purchaseSplit.colSummary')" width="104" align="right"
              :column-key="`msum-${q}`" class-name="c-sum"
            >
              <template #default="{ row }">{{ fmt(monthSum(row, q)) }}</template>
            </el-table-column>

            <!-- 三个月 -->
            <el-table-column
              v-for="(mlabel, mi) in QUARTER_MONTHS[q]" :key="`m-${q}-${mi}`" :label="mlabel"
              width="96" align="right" :column-key="`m-${q}-${mi}`" :class-name="tab === 'c' ? 'c-sum' : 'c-yin'"
            >
              <template #default="{ row }">
                <el-input-number
                  v-if="tab !== 'c'"
                  :model-value="Number(row[`q${q}m${mi + 1}`] || 0)"
                  :controls="false" :precision="1" size="small" style="width: 100%"
                  :disabled="!isQEditable(q)"
                  @change="(v: number | undefined) => editCell(row, `q${q}m${mi + 1}`, v)"
                />
                <span v-else>{{ fmt(row[`q${q}m${mi + 1}`]) }}</span>
              </template>
            </el-table-column>

            <!-- 季度差异值（A/B/C 均显示；C = 采购总值 − 月度汇总，随 A/B 同步） -->
            <el-table-column
              :label="t('otbPlan.purchaseSplit.colDiff')" width="96" align="right"
              :column-key="`qdiff-${q}`" class-name="c-sum"
            >
              <template #default="{ row }">
                <span :class="{ neg: Number(row[`q${q}_diff`] || 0) < 0 }">{{ fmt(row[`q${q}_diff`]) }}</span>
              </template>
            </el-table-column>
          </el-table-column>

          <!-- 分配（仅表 C） -->
          <el-table-column v-if="tab === 'c'" :label="t('otbPlan.purchaseSplit.allocate')" width="90" fixed="right" align="center">
            <template #default="{ row }">
              <el-button
                v-if="quarter > 0" link type="primary" :disabled="!canAllocate(quarter)"
                :title="!canAllocate(quarter) && purchasePartConfirm ? t('otbPlan.purchaseSplit.partHint') : ''"
                @click="allocate(row)"
              >{{ t('otbPlan.purchaseSplit.allocate') }}</el-button>
              <span v-else class="muted">—</span>
            </template>
          </el-table-column>
        </el-table>
      </div>

      <div class="legend">
        <span><i class="lg-chip lg-y"></i>{{ t('otbPlan.purchaseSplit.legendEditable') }}</span>
        <span><i class="lg-chip lg-g"></i>{{ t('otbPlan.purchaseSplit.legendDerived') }}</span>
        <span class="muted">{{ t('otbPlan.purchaseSplit.legendTotal', { label: tabLabel }) }}<b>{{ fmt(tabTotal) }}</b>　{{ t('otbPlan.purchaseSplit.legendShops', { n: rows.length }) }}</span>
        <span class="muted">　{{ t('otbPlan.purchaseSplit.legendAllocateHint') }}</span>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Refresh, Download, MagicStick, ArrowUp, ArrowDown } from '@element-plus/icons-vue'
import { otbPlanningApi, downloadBlob } from '../../../api/otbPlanning'
import { useAppStore } from '../../../stores/app'
import { FISCAL_YEARS, QUARTER_KEYS, QUARTER_MONTHS, fmt, fmt3 } from './shared'

const appStore = useAppStore()
const { t, locale } = useI18n()
// 非中文界面（英文/阿语）品类优先显示英文名，中文界面显示中文名
const useEn = computed(() => locale.value !== 'zhCN')
const fiscalYear = ref(FISCAL_YEARS[0])
const buCode = ref('')
const filterBrand = ref('')
const buList = ref<any[]>([])
const tab = ref<'a' | 'b' | 'c'>('a')
const quarter = ref(0)
const tableData = ref<Record<'a' | 'b' | 'c', any[]>>({ a: [], b: [], c: [] })
const salesRows = ref<any[]>([])
const salesQTotal = ref(0)
const status = ref('none')
const qStatus = ref<string[]>(['draft', 'draft', 'draft', 'draft'])       // 销售分解逐季确认状态（采购编辑门禁）
const quarterConfirm = ref(false)
const pQStatus = ref<string[]>(['draft', 'draft', 'draft', 'draft'])      // 采购分解逐季确认状态（聚合）
const pNewStatus = ref<string[]>(['draft', 'draft', 'draft', 'draft'])    // 采购分解逐季·新品确认状态
const pOldStatus = ref<string[]>(['draft', 'draft', 'draft', 'draft'])    // 采购分解逐季·老品确认状态
const purchaseQuarterConfirm = ref(false)
const purchasePartConfirm = ref(false)                                    // 新老品分开确认是否启用
const actingQ = ref(0)
const actingPart = ref<'' | 'new' | 'old'>('')   // 新老品分开确认时，标记正在提交的分项
const searchCollapsed = ref(false)               // 查询条件区是否向上折叠
const kpiCollapsed = ref(false)                   // 顶部「OTB 采购目标总览」是否折叠
const descCollapsed = ref(false)                  // 「Step 3–5」说明段是否折叠
const qstatusCollapsed = ref(false)               // 季度确认状态区是否折叠

function foldAll() {                              // 全折叠：收起上方说明/状态，露出下方表格
  searchCollapsed.value = true
  kpiCollapsed.value = true
  qstatusCollapsed.value = true
  descCollapsed.value = true
}
function unfoldAll() {                            // 全展开
  searchCollapsed.value = false
  kpiCollapsed.value = false
  qstatusCollapsed.value = false
  descCollapsed.value = false
}
const loading = ref(false)
const acting = ref(false)

const QLABEL: Record<number, string> = { 1: 'JAN–MAR', 2: 'APR–JUN', 3: 'JUL–SEP', 4: 'OCT–DEC' }
const visibleQuarters = computed<number[]>(() => (quarter.value === 0 ? [1, 2, 3, 4] : [quarter.value]))
/** 品牌筛选：按品类行的品牌名（brand_name，来自品牌-品类关系）过滤 */
const matchBrand = (r: any) => !filterBrand.value || String(r.brand_name || '') === filterBrand.value
const brandOpts = computed(() => {
  const set = new Set<string>()
  ;[...tableData.value.a, ...tableData.value.b, ...tableData.value.c].forEach((r) => {
    const b = String(r.brand_name || '')
    if (b) set.add(b)
  })
  return [...set].map((b) => ({ value: b, label: b }))
})
const rows = computed<any[]>(() => (tableData.value[tab.value] || []).filter(matchBrand))
const hasData = computed(() => rows.value.length > 0 || tableData.value.a.length > 0 || tableData.value.b.length > 0 || tableData.value.c.length > 0)

const sumField = (list: any[], key: string) => list.reduce((s, r) => s + Number(r[key] || 0), 0)
const newBuyAnnual = computed(() => sumField(tableData.value.a.filter(matchBrand), 'annual_target'))
const oldBuyAnnual = computed(() => sumField(tableData.value.b.filter(matchBrand), 'annual_target'))
/** 当前表合计（随 tab 切换，仅用于底部「合计」图例） */
const tabTotal = computed(() => sumField(rows.value, 'annual_target'))
/** ④ 总采购目标：新品+老品（= 表C 年度目标汇总），与当前查看的表无关 */
const grandTotal = computed(() => {
  const c = sumField(tableData.value.c.filter(matchBrand), 'annual_target')
  return c || newBuyAnnual.value + oldBuyAnnual.value
})
/** 季度月度汇总值（只读）= JAN + FEB + MAR */
function monthSum(row: any, q: number) {
  return Number(row[`q${q}m1`] || 0) + Number(row[`q${q}m2`] || 0) + Number(row[`q${q}m3`] || 0)
}
/** 统一含税销售目标：按所选品牌汇总销售分解各品类 Q1–Q4 销售总值；无品牌过滤时为整 BU 合计 */
const salesAnnual = computed(() => {
  const list = salesRows.value.filter(matchBrand)
  if (list.length) {
    return list.reduce((s, r) => s + Number(r.q1 || 0) + Number(r.q2 || 0) + Number(r.q3 || 0) + Number(r.q4 || 0), 0)
  }
  return salesQTotal.value
})

const tabLabel = computed(() => ({
  a: t('otbPlan.purchaseSplit.labelA'), b: t('otbPlan.purchaseSplit.labelB'), c: t('otbPlan.purchaseSplit.labelC'),
}[tab.value]))
const tabTitle = computed(() => ({
  a: t('otbPlan.purchaseSplit.titleA'),
  b: t('otbPlan.purchaseSplit.titleB'),
  c: t('otbPlan.purchaseSplit.titleC'),
}[tab.value]))
const tabDesc = computed(() => ({
  a: t('otbPlan.purchaseSplit.descA'),
  b: t('otbPlan.purchaseSplit.descB'),
  c: t('otbPlan.purchaseSplit.descC'),
}[tab.value]))
const tabTag = computed(() => ({
  a: t('otbPlan.purchaseSplit.tagA'), b: t('otbPlan.purchaseSplit.tagB'), c: t('otbPlan.purchaseSplit.tagC'),
}[tab.value]))
const annualLabel = computed(() => ({
  a: t('otbPlan.purchaseSplit.annualNew'), b: t('otbPlan.purchaseSplit.annualOld'), c: t('otbPlan.purchaseSplit.annualTotal'),
}[tab.value]))

/** 「确认年度…采购目标」列名（随 tab：表A新品/表B老品/表C总采购） */
const confirmAnnualLabel = computed(() => ({
  a: t('otbPlan.purchaseSplit.colConfirmNewAnnual'),
  b: t('otbPlan.purchaseSplit.colConfirmOldAnnual'),
  c: t('otbPlan.purchaseSplit.colConfirmTotalAnnual'),
}[tab.value]))

/** 采购确认功能是否启用（新老品分开确认 或 逐季聚合确认） */
const confirmFeatureEnabled = computed(() => purchasePartConfirm.value || purchaseQuarterConfirm.value)

/** 某季度某分项（新品/老品）是否已确认：新老品分开确认看分项状态，否则回退整季聚合状态。 */
function quarterPartConfirmed(q: number, part: 'new' | 'old'): boolean {
  if (purchasePartConfirm.value) {
    const arr = part === 'new' ? pNewStatus.value : pOldStatus.value
    return arr[q - 1] === 'confirmed'
  }
  if (purchaseQuarterConfirm.value) return pQStatus.value[q - 1] === 'confirmed'
  return false
}
/** 某季度「总采购」是否已确认（新老品分开确认时须新品与老品均确认）。 */
function quarterTotalConfirmed(q: number): boolean {
  if (purchasePartConfirm.value) return pNewStatus.value[q - 1] === 'confirmed' && pOldStatus.value[q - 1] === 'confirmed'
  if (purchaseQuarterConfirm.value) return pQStatus.value[q - 1] === 'confirmed'
  return false
}
/** 「确认年度…采购目标」= 已确认季度的采购总值之和（按季累加，未确认季度计 0）。
 *  which：a=新品、b=老品、c=总采购（A+B）。 */
function rowConfirmedAnnual(row: any, which: 'a' | 'b' | 'c'): number {
  let sum = 0
  for (let q = 1; q <= 4; q++) {
    const ok = which === 'a' ? quarterPartConfirmed(q, 'new')
      : which === 'b' ? quarterPartConfirmed(q, 'old')
        : quarterTotalConfirmed(q)
    if (ok) sum += Number(row[`q${q}_total`] || 0)
  }
  return sum
}
/** KPI「确认后」值：新品/老品/总采购分别按已确认季度累加 */
const newConfirmedAnnual = computed(() => tableData.value.a.filter(matchBrand).reduce((s, r) => s + rowConfirmedAnnual(r, 'a'), 0))
const oldConfirmedAnnual = computed(() => tableData.value.b.filter(matchBrand).reduce((s, r) => s + rowConfirmedAnnual(r, 'b'), 0))
const totalConfirmedAnnual = computed(() => {
  const c = tableData.value.c.filter(matchBrand).reduce((s, r) => s + rowConfirmedAnnual(r, 'c'), 0)
  // 表 C 未生成时，聚合确认模式下新品+老品确认之和即总确认（两分项状态一致）
  return c || newConfirmedAnnual.value + oldConfirmedAnnual.value
})

/** 对应季度是否可编辑：季度确认功能未启用时一律可编辑；启用后须该季已确认。 */
function isQConfirmed(q: number) {
  return !quarterConfirm.value || qStatus.value[q - 1] === 'confirmed'
}

/** 某季度是否可「分配」进入品类规划：需销售季度已确认；
 *  新老品分开确认启用时，同季「新品」与「老品」均须已确认。 */
function canAllocate(q: number) {
  if (!isQConfirmed(q)) return false
  if (purchasePartConfirm.value) {
    return pNewStatus.value[q - 1] === 'confirmed' && pOldStatus.value[q - 1] === 'confirmed'
  }
  if (purchaseQuarterConfirm.value) return pQStatus.value[q - 1] === 'confirmed'
  return true
}

/** 当前表某季度的单元格是否可编辑：非全年视图、销售已确认、且对应分项尚未确认锁定。
 *  新品分开确认后，表A（新品）以 pNewStatus 锁定、表B（老品）以 pOldStatus 锁定。 */
function isQEditable(q: number) {
  if (quarter.value === 0) return false
  if (!isQConfirmed(q)) return false
  if (purchasePartConfirm.value) {
    if (tab.value === 'a') return pNewStatus.value[q - 1] !== 'confirmed'
    if (tab.value === 'b') return pOldStatus.value[q - 1] !== 'confirmed'
    return false
  }
  if (purchaseQuarterConfirm.value && pQStatus.value[q - 1] === 'confirmed') return false
  return true
}

async function loadAll() {
  if (!buCode.value) { tableData.value = { a: [], b: [], c: [] }; return }
  loading.value = true
  try {
    const [a, b, c, s] = await Promise.all([
      otbPlanningApi.purchaseTable('a', fiscalYear.value, buCode.value),
      otbPlanningApi.purchaseTable('b', fiscalYear.value, buCode.value),
      otbPlanningApi.purchaseTable('c', fiscalYear.value, buCode.value),
      otbPlanningApi.salesSplitLines(fiscalYear.value, buCode.value).catch(() => ({ quarterTotals: [0, 0, 0, 0], qStatus: [] as string[] })),
    ])
    tableData.value = { a: a.items || [], b: b.items || [], c: c.items || [] }
    status.value = a.status || 'none'
    quarterConfirm.value = !!a.quarterConfirm
    const qs = (a.qStatus && a.qStatus.length ? a.qStatus : (s as any).qStatus) || []
    qStatus.value = qs.length === 4 ? qs : ['draft', 'draft', 'draft', 'draft']
    purchaseQuarterConfirm.value = !!a.purchaseQuarterConfirm
    const pqs = (a.purchaseQStatus && a.purchaseQStatus.length === 4) ? a.purchaseQStatus : ['draft', 'draft', 'draft', 'draft']
    pQStatus.value = pqs
    purchasePartConfirm.value = !!a.purchasePartConfirm
    pNewStatus.value = (a.purchaseNewStatus && a.purchaseNewStatus.length === 4) ? a.purchaseNewStatus : ['draft', 'draft', 'draft', 'draft']
    pOldStatus.value = (a.purchaseOldStatus && a.purchaseOldStatus.length === 4) ? a.purchaseOldStatus : ['draft', 'draft', 'draft', 'draft']
    salesRows.value = (s as any).items || []
    salesQTotal.value = ((s as any).quarterTotals || []).reduce((x: number, y: any) => x + Number(y || 0), 0)
  } finally { loading.value = false }
}

async function init() {
  if (!buCode.value) { ElMessage.warning(t('otbPlan.purchaseSplit.msgBu')); return }
  acting.value = true
  try {
    await otbPlanningApi.purchaseInit(fiscalYear.value, buCode.value)
    ElMessage.success(t('otbPlan.purchaseSplit.initOk'))
    await loadAll()
  } finally { acting.value = false }
}

async function editCell(row: any, field: string, value: number | undefined) {
  if (value === undefined || value === null) return
  try {
    await otbPlanningApi.cell({ id: row.id, field: `purchase.${field}`, value })
    await loadAll()
  } catch { /* 拦截器已提示 */ }
}

/** 按季确认采购分解（4 季各自独立，参照销售分解逐季确认）。 */
async function confirmPurchaseQuarter(q: number) {
  if (!rows.value.length) { ElMessage.warning(t('otbPlan.purchaseSplit.msgNeedInit')); return }
  if (qStatus.value[q - 1] !== 'confirmed') { ElMessage.warning(t('otbPlan.purchaseSplit.pleaseSalesQ', { q })); return }
  actingQ.value = q
  try {
    await otbPlanningApi.purchaseConfirmQuarter(fiscalYear.value, buCode.value, q)
    ElMessage.success(t('otbPlan.purchaseSplit.pConfirmOk', { q }))
    await loadAll()
  } catch { /* 拦截器已提示 */ } finally { actingQ.value = 0 }
}

/** 取消某季采购确认：该季度将不可再进入品类分解。 */
async function unconfirmPurchaseQuarter(q: number) {
  try {
    await ElMessageBox.confirm(t('otbPlan.purchaseSplit.pUnconfirmMsg', { q }), t('otbPlan.common.tip'), { type: 'warning' })
  } catch { return }
  actingQ.value = q
  try {
    await otbPlanningApi.purchaseUnconfirmQuarter(fiscalYear.value, buCode.value, q)
    ElMessage.success(t('otbPlan.purchaseSplit.pUnconfirmOk', { q }))
    await loadAll()
  } catch { /* 拦截器已提示 */ } finally { actingQ.value = 0 }
}

/** 新老品分开确认：part='new' 确认新品（表A）/ 'old' 确认老品（表B）。 */
async function confirmPart(q: number, part: 'new' | 'old') {
  if (!rows.value.length) { ElMessage.warning(t('otbPlan.purchaseSplit.msgNeedInit')); return }
  if (qStatus.value[q - 1] !== 'confirmed') { ElMessage.warning(t('otbPlan.purchaseSplit.pleaseSalesQ', { q })); return }
  actingQ.value = q
  actingPart.value = part
  try {
    await otbPlanningApi.purchaseConfirmPartQuarter(fiscalYear.value, buCode.value, q, part)
    const label = part === 'new' ? t('otbPlan.purchaseSplit.partNew') : t('otbPlan.purchaseSplit.partOld')
    ElMessage.success(t('otbPlan.purchaseSplit.confirmPartOk', { part: label, q }))
    await loadAll()
  } catch { /* 拦截器已提示 */ } finally { actingQ.value = 0; actingPart.value = '' }
}

/** 取消某季新/老品确认：该季度将不可再进入品类规划。 */
async function unconfirmPart(q: number, part: 'new' | 'old') {
  const label = part === 'new' ? t('otbPlan.purchaseSplit.partNew') : t('otbPlan.purchaseSplit.partOld')
  try {
    await ElMessageBox.confirm(t('otbPlan.purchaseSplit.unconfirmPartMsg', { part: label, q }), t('otbPlan.common.tip'), { type: 'warning' })
  } catch { return }
  actingQ.value = q
  actingPart.value = part
  try {
    await otbPlanningApi.purchaseUnconfirmPartQuarter(fiscalYear.value, buCode.value, q, part)
    ElMessage.success(t('otbPlan.purchaseSplit.unconfirmPartOk', { part: label, q }))
    await loadAll()
  } catch { /* 拦截器已提示 */ } finally { actingQ.value = 0; actingPart.value = '' }
}

async function allocate(row: any) {
  try {
    const res = await otbPlanningApi.purchaseAllocate(fiscalYear.value, buCode.value, row.category_id, quarter.value)
    ElMessage.success(t('otbPlan.purchaseSplit.allocateOk', { cat: row.category_id, q: res.q }))
    appStore.setActivePath('/otb/otb_category_plan')
  } catch { /* 拦截器已提示 */ }
}

async function exportData() {
  const blob = await otbPlanningApi.purchaseExport(fiscalYear.value, buCode.value, tab.value.toUpperCase())
  downloadBlob(blob, t('otbPlan.purchaseSplit.exportFileName', { tab: tab.value.toUpperCase() }))
}

/** 合计行：按叶子列 columnKey 汇总 */
function summaryMethod(param: any) {
  const cols: any[] = param.columns || []
  return cols.map((col: any) => {
    const key: string = col.columnKey || ''
    if (key === 'cat') return t('otbPlan.purchaseSplit.subtotal')
    if (key === 'annual') return fmt(sumField(rows.value, 'annual_target'))
    if (key === 'annual-confirmed') {
      // 按季累加：已确认季度的采购总值之和；确认功能未启用时显示「—」
      if (!confirmFeatureEnabled.value) return '—'
      return fmt(rows.value.reduce((s, r) => s + rowConfirmedAnnual(r, tab.value), 0))
    }
    if (key === 'total_diff') return fmt(sumField(rows.value, 'total_diff'))
    if (key.startsWith('ratio-')) {
      // 新品/老品比例为各品类自身占比，不求和成有意义的合计值，统一显示「—」
      return '—'
    }
    if (key.startsWith('qtotal-')) {
      const q = Number(key.split('-')[1])
      return fmt(rows.value.reduce((s, r) => s + Number(r[`q${q}_total`] || 0), 0))
    }
    if (key.startsWith('msum-')) {
      const q = Number(key.split('-')[1])
      return fmt(rows.value.reduce((s, r) => s + monthSum(r, q), 0))
    }
    if (key.startsWith('m-')) {
      const [, qs, mis] = key.split('-')
      const q = Number(qs), mi = Number(mis)
      return fmt(rows.value.reduce((s, r) => s + Number(r[`q${q}m${mi + 1}`] || 0), 0))
    }
    if (key.startsWith('qdiff-')) {
      const q = Number(key.split('-')[1])
      return fmt(rows.value.reduce((s, r) => s + Number(r[`q${q}_diff`] || 0), 0))
    }
    return ''
  })
}

onMounted(async () => {
  const b = await otbPlanningApi.buOptions()
  buList.value = b.items || []
  if (buList.value.length) { buCode.value = buList.value[0].bu_code; await loadAll() }
})
</script>

<style scoped>
.purchase-page { display: flex; flex-direction: column; height: 100%; }
.purchase-card { display: flex; flex-direction: column; flex: 1; min-height: 0; }
.muted { color: var(--el-text-color-secondary); font-size: 12px; }
/* 查询卡：状态标签靠左，折叠按钮贴右 */
.search-card-actions .status-pill { margin-right: auto; }
.search-card-actions .collapse-btn { color: var(--el-text-color-secondary); }

/* 顶部 KPI 胶囊卡（对齐原型 .card.hl 蓝色面板 + .kpis 四列等宽网格） */
.kpi-panel { background: #eaf2fb; border: 1px solid #b9d2ee; border-radius: 10px; padding: 12px 16px; margin: 0 0 12px; }
.kpi-panel-head { display: flex; align-items: center; justify-content: space-between; margin-bottom: 10px; }
.kpi-panel-ttl { font-size: 13px; font-weight: 600; color: #12345a; margin: 0; }
.kpi-panel-head .kpi-collapse { color: #12345a; }
.kpis.chipstrip { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; margin: 0; }
@media (max-width: 1080px) { .kpis.chipstrip { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
.kpi.chip {
  display: flex; flex-direction: column; align-items: flex-start; gap: 6px;
  background: #fff; border: 1px solid #dbe5f0; border-radius: 8px; padding: 10px 16px;
  box-shadow: 0 1px 2px rgba(18, 52, 90, .05); min-width: 0;
}
.kpi.chip .k { font-size: 12px; color: #4a5766; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 100%; }
.kpi.chip .v { font-size: 20px; font-weight: 700; color: #12345a; font-variant-numeric: tabular-nums; line-height: 1.1; }
.kpi.chip.main { background: #12345a; border-color: #12345a; }
.kpi.chip.main .k, .kpi.chip.main .v { color: #fff; }
/* 卡片「确认后」值：未全确认时灰显「—」，四季全确认后高亮 */
.kpi.chip .v-confirm { font-size: 12px; color: #9aa7b5; font-variant-numeric: tabular-nums; }
.kpi.chip .v-confirm.on { color: #0f6e56; }
.kpi.chip .v-confirm b { font-weight: 700; }
/* 表格「确认年度…采购目标」列 */
.purchase-page :deep(td.c-confirm .confirmed-val) { color: #0f6e56; font-weight: 700; }

/* 季度确认状态条 */
.qstatus-bar { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; padding: 6px 14px; }
.qs-tag { margin-right: 2px; }
/* 采购分解逐季确认条 */
.pq-bar { border-top: 1px dashed var(--el-border-color-lighter); }
.pq-item { display: inline-flex; align-items: center; gap: 4px; margin-right: 12px; }
/* 新老品分开确认：每季两行（新品/老品）纵向堆叠 */
.pq-item-parts { display: inline-flex; flex-direction: column; align-items: flex-start; gap: 3px; margin-right: 14px; }
.pq-part { display: inline-flex; align-items: center; gap: 4px; }
.pq-part :deep(.el-tag) { min-width: 96px; justify-content: center; }

/* Step 说明条 */
.pbar { display: flex; justify-content: space-between; align-items: flex-start; gap: 10px; flex-wrap: wrap; padding: 8px 14px; }
.tab-pbar { border-top: 1px dashed var(--el-border-color-lighter); }
.pbar-ttl { font-size: 13.5px; font-weight: 600; color: #12345a; }
.step-bar { flex-direction: column; align-items: stretch; }
.pbar-head { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
.pbar-head .pbar-collapse { color: #12345a; }
.qstatus-head { display: flex; align-items: center; justify-content: space-between; gap: 8px; padding: 8px 14px 2px; }
.qstatus-ttl { font-size: 13px; font-weight: 600; color: #12345a; }
.qstatus-head .qs-collapse { color: #12345a; }
.pbar-desc { font-size: 12px; color: #7a8797; line-height: 1.55; margin-top: 2px; }
.pbar-desc :deep(b) { color: #4a5766; }

/* 按钮 / 标签统一到原型深蓝·青体系（覆盖 Element Plus 默认蓝绿） */
.purchase-page :deep(.el-button--primary) {
  --el-button-bg-color: #12345a; --el-button-border-color: #12345a;
  --el-button-hover-bg-color: #1c4b7d; --el-button-hover-border-color: #1c4b7d;
  --el-button-active-bg-color: #0e2a4a; --el-button-active-border-color: #0e2a4a;
}
.purchase-page :deep(.el-button--success) {
  --el-button-bg-color: #0f6e56; --el-button-border-color: #0f6e56;
  --el-button-hover-bg-color: #138a6b; --el-button-hover-border-color: #138a6b;
  --el-button-active-bg-color: #0b5442; --el-button-active-border-color: #0b5442;
}
.purchase-page :deep(.el-tag--success) { --el-tag-bg-color: #e7f4ef; --el-tag-border-color: #b6ddce; --el-tag-text-color: #0f6e56; }
.purchase-page :deep(.el-tag--warning) { --el-tag-bg-color: #fbf3e2; --el-tag-border-color: #e8d3a8; --el-tag-text-color: #a05a0b; }
.purchase-page :deep(.el-tag--info) { --el-tag-bg-color: #eef2f8; --el-tag-border-color: #d3ddea; --el-tag-text-color: #4a5766; }

/* 标签（对齐原型 .tag） */
.tag { display: inline-block; padding: 1px 8px; border-radius: 4px; font-size: 11px; font-weight: 600; white-space: nowrap; height: fit-content; }
.tag.t-new { background: #e7f4ef; color: #0f6e56; }
.tag.t-ok { background: #e7f4ef; color: #0f6e56; }

/* 季度切换条（对齐原型 .switch.light） */
.qbar { display: flex; gap: 8px; flex-wrap: wrap; padding: 0 14px 6px; }
.qbar button {
  color: var(--el-text-color-regular); border: 1px solid var(--el-border-color);
  border-radius: 6px; background: #fff; padding: 6px 14px; font-size: 12.5px; cursor: pointer;
}
.qbar button.act { background: #12345a; color: #fff; border-color: #12345a; font-weight: 600; }

.otb-tabs { padding: 0 14px; }
.otb-tabs :deep(.el-tabs__header) { margin-bottom: 4px; }
.otb-tabs :deep(.el-tabs__item) { height: 36px; line-height: 36px; font-size: 13px; }
.table-flex { flex: 1; min-height: 0; }

/* 表头配色（原型深蓝：分组头更深） */
.purchase-page :deep(.el-table th.el-table__cell) {
  background: #2c5a8c !important; color: #fff !important; font-size: 11px; font-weight: 600;
}
.purchase-page :deep(.el-table thead tr:first-child th.el-table__cell) { background: #173f6b !important; }
.purchase-page :deep(.el-table th.el-table__cell .cell) { color: #fff; }
/* 黄底可编辑 */
.purchase-page :deep(td.c-yin) { background: #fff6b0; }
.purchase-page :deep(td.c-yin .el-input__wrapper) { background: #fff6b0; box-shadow: none; }
.purchase-page :deep(td.c-yin .el-input__inner) { text-align: right; font-family: Consolas, monospace; }
/* 灰底派生只读 */
.purchase-page :deep(td.c-sum) { background: #f1f4f8; }
.purchase-page :deep(td.c-sum .cell) { font-variant-numeric: tabular-nums; }
/* 合计行 */
.purchase-page :deep(.el-table__footer-wrapper td.el-table__cell) {
  background: #eaf2fb !important; color: #12345a; font-weight: 700;
}
.purchase-page :deep(.el-table__footer-wrapper td.el-table__cell .cell) { color: #12345a; }

.cat-name { margin-right: 6px; }
.cat-code { color: var(--el-text-color-secondary); font-size: 11px; }
.neg { color: #a32d2d; }

/* 图例 */
.legend { display: flex; gap: 16px; flex-wrap: wrap; align-items: center; padding: 8px 12px; border-top: 1px solid var(--el-border-color-lighter); font-size: 12px; color: var(--el-text-color-regular); }
.lg-chip { display: inline-block; width: 12px; height: 12px; border-radius: 3px; margin-right: 5px; vertical-align: -2px; }
.lg-y { background: #fff6b0; border: 1px solid #e6cf4a; }
.lg-g { background: #f1f4f8; border: 1px solid #d7dee8; }
</style>
