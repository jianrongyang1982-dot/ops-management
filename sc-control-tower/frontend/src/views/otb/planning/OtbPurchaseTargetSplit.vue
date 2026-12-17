<template>
  <div class="list-page purchase-page">
    <!-- 查询卡：业务财年/BU/品牌 + 操作按钮（生成采购目标 / 查询 / 导出当前表）+ 收起查询 -->
    <div class="search-card" v-show="!topHidden">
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
        <el-button v-action="'/otb/otb_purchase_target_split:init'" type="primary" :loading="acting" @click="init"><el-icon><MagicStick /></el-icon> {{ t('otbPlan.purchaseSplit.btnInit') }}</el-button>
        <el-button v-action="'/otb/otb_purchase_target_split:query'" :loading="loading" @click="loadAll"><el-icon><Refresh /></el-icon> {{ t('otbPlan.common.search') }}</el-button>
        <el-button v-action="'/otb/otb_purchase_target_split:export'" @click="exportData"><el-icon><Download /></el-icon> {{ t('otbPlan.purchaseSplit.btnExport') }}</el-button>
        <el-button text circle class="collapse-btn"
          :title="searchCollapsed ? t('otbPlan.purchaseSplit.expandQuery') : t('otbPlan.purchaseSplit.collapseQuery')"
          @click="searchCollapsed = !searchCollapsed">
          <el-icon><ArrowDown v-if="searchCollapsed" /><ArrowUp v-else /></el-icon>
        </el-button>
      </div>
    </div>

    <!-- 季节分解表未就绪提示 -->
    <el-alert
      v-if="loaded && !seasonReady" type="warning" :closable="false" show-icon
      class="sql-alert" :title="t('otbPlan.salesSplit.sqlHint')"
    />

    <!-- 顶部 KPI 胶囊卡（对齐原型 .card.hl 蓝色面板 + .kpi.chip） -->
    <div class="kpi-panel" v-if="hasData" v-show="!topHidden">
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
      <!-- 季节确认状态（可折叠） -->
      <div class="qstatus-head">
        <el-button text circle class="collapse-btn qs-collapse"
          :title="qstatusCollapsed ? t('otbPlan.purchaseSplit.expandStatus') : t('otbPlan.purchaseSplit.collapseStatus')"
          @click="qstatusCollapsed = !qstatusCollapsed">
          <el-icon><ArrowDown v-if="qstatusCollapsed" /><ArrowUp v-else /></el-icon>
        </el-button>
        <span class="qstatus-ttl">{{ t('otbPlan.purchaseSplit.qstatusTtl') }}</span>
        <el-button class="top-toggle" size="small" text type="primary" @click="topHidden = !topHidden">
          <el-icon><ArrowDown v-if="topHidden" /><ArrowUp v-else /></el-icon>
          {{ topHidden ? t('otbPlan.purchaseSplit.showTop') : t('otbPlan.purchaseSplit.hideTop') }}
        </el-button>
      </div>
      <div class="qstatus-body" v-show="!qstatusCollapsed">
        <!-- 销售分解季节确认状态 -->
        <div class="qstatus-bar">
          <span class="muted">{{ t('otbPlan.purchaseSplit.salesQBarLabel') }}</span>
          <el-tag v-for="s in seasons" :key="`qs-${s.season_code}`" size="small"
            :type="salesSeasonConfirmed(s.season_code) ? 'success' : 'info'" effect="plain" class="qs-tag">
            {{ s.season_code }} {{ salesSeasonConfirmed(s.season_code) ? t('otbPlan.purchaseSplit.qConfirm') : t('otbPlan.purchaseSplit.qUnconfirm') }}
          </el-tag>
          <span class="muted">{{ t('otbPlan.purchaseSplit.salesQBarHint') }}</span>
        </div>

        <!-- 采购分解季节确认：每季「新品(表A)」「老品(表B)」各带确认按钮；同季两者均确认后方可「分配」 -->
        <div class="qstatus-bar pq-bar">
          <span class="muted">{{ t('otbPlan.purchaseSplit.purchaseQBarLabel') }}</span>
          <div v-for="s in seasons" :key="`pq-${s.season_code}`" class="pq-item pq-item-parts">
            <div class="pq-part">
              <el-tag size="small" :type="seasonPartConfirmed(s.season_code, 'new') ? 'success' : 'info'" effect="plain">
                {{ t('otbPlan.purchaseSplit.partNew') }}·{{ s.season_code }}
                {{ seasonPartConfirmed(s.season_code, 'new') ? t('otbPlan.purchaseSplit.qConfirm') : t('otbPlan.purchaseSplit.qUnconfirm') }}
              </el-tag>
              <el-button v-action="'confirm'"
                v-if="!seasonPartConfirmed(s.season_code, 'new')" size="small" type="primary" plain
                :loading="actingKey === s.season_code + '-new'" :disabled="!salesSeasonConfirmed(s.season_code)"
                :title="!salesSeasonConfirmed(s.season_code) ? t('otbPlan.purchaseSplit.pPleaseSalesFirst') : ''"
                @click="confirmPart(s.season_code, 'new')">{{ t('otbPlan.purchaseSplit.pConfirm') }}</el-button>
              <el-button v-action="'cancel_confirm'" v-else size="small" plain :loading="actingKey === s.season_code + '-new'" @click="unconfirmPart(s.season_code, 'new')">{{ t('otbPlan.purchaseSplit.pUnconfirm') }}</el-button>
            </div>
            <div class="pq-part">
              <el-tag size="small" :type="seasonPartConfirmed(s.season_code, 'old') ? 'success' : 'info'" effect="plain">
                {{ t('otbPlan.purchaseSplit.partOld') }}·{{ s.season_code }}
                {{ seasonPartConfirmed(s.season_code, 'old') ? t('otbPlan.purchaseSplit.qConfirm') : t('otbPlan.purchaseSplit.qUnconfirm') }}
              </el-tag>
              <el-button v-action="'confirm'"
                v-if="!seasonPartConfirmed(s.season_code, 'old')" size="small" type="primary" plain
                :loading="actingKey === s.season_code + '-old'" :disabled="!salesSeasonConfirmed(s.season_code)"
                :title="!salesSeasonConfirmed(s.season_code) ? t('otbPlan.purchaseSplit.pPleaseSalesFirst') : ''"
                @click="confirmPart(s.season_code, 'old')">{{ t('otbPlan.purchaseSplit.pConfirm') }}</el-button>
              <el-button v-action="'cancel_confirm'" v-else size="small" plain :loading="actingKey === s.season_code + '-old'" @click="unconfirmPart(s.season_code, 'old')">{{ t('otbPlan.purchaseSplit.pUnconfirm') }}</el-button>
            </div>
          </div>
          <span class="muted">{{ t('otbPlan.purchaseSplit.partHint') }}</span>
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

      <!-- 季节切换条 -->
      <div class="qbar">
        <button type="button" :class="{ act: chainSeason === '' }" @click="chainSeason = ''">{{ t('otbPlan.purchaseSplit.fullYear') }}</button>
        <button v-for="s in seasons" :key="`qb-${s.season_code}`" type="button" :class="{ act: chainSeason === s.season_code }" @click="chainSeason = s.season_code">
          {{ s.season_code }}<template v-if="s.months && s.months.length"> · {{ monthRangeLabel(s) }}</template>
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
          <el-table-column type="index" :label="t('otbPlan.purchaseSplit.colSeq')" width="58" align="center" fixed column-key="seq" />
          <el-table-column prop="category_name" :label="t('otbPlan.purchaseSplit.colCat')" width="168" fixed column-key="cat" show-overflow-tooltip>
            <template #default="{ row }">
              <span class="cat-name">{{ useEn ? (row.category_name_en || row.category_name || '—') : (row.category_name || row.category_name_en || '—') }}</span>
              <span class="cat-code">{{ row.category_id }}<template v-if="row.brand_name"> · {{ row.brand_name }}</template></span>
            </template>
          </el-table-column>

          <!-- 年度目标（仅全年视图显示） -->
          <el-table-column v-if="chainSeason === ''" :label="annualLabel" width="150" align="right" column-key="annual" class-name="c-sum">
            <template #default="{ row }"><b>{{ fmt(rowAnnual(row)) }}</b></template>
          </el-table-column>

          <!-- 确认后的年度采购目标（仅全年视图；按季累加：已确认季节的采购总值之和） -->
          <el-table-column v-if="chainSeason === ''" :label="confirmAnnualLabel" width="170" align="right" column-key="annual-confirmed" class-name="c-sum c-confirm">
            <template #default="{ row }">
              <span v-if="confirmFeatureEnabled" class="confirmed-val">{{ fmt(rowConfirmedAnnual(row, tab)) }}</span>
              <span v-else class="muted">—</span>
            </template>
          </el-table-column>

          <!-- A/B 年度差异值（仅全年视图显示） -->
          <el-table-column v-if="tab !== 'c' && chainSeason === ''" :label="t('otbPlan.purchaseSplit.colAnnualDiff')" width="104" align="right" column-key="total_diff" class-name="c-sum">
            <template #default="{ row }">
              <span :class="{ neg: Number(row.total_diff || 0) < 0 }">{{ fmt(row.total_diff) }}</span>
            </template>
          </el-table-column>

          <!-- 季节分组（动态） -->
          <el-table-column
            v-for="s in visibleSeasons" :key="`g-${s.season_code}`" :label="s.season_code" align="center" header-class-name="hdr-qgrp"
          >
            <!-- 比例%（A 可编辑 / B 只读 / C 无） -->
            <el-table-column
              v-if="tab !== 'c'" :label="t('otbPlan.purchaseSplit.colRatio')" width="96" align="right"
              :column-key="`ratio|${s.season_code}`" :class-name="tab === 'b' ? 'c-sum' : 'c-yin'"
            >
              <template #default="{ row }">
                <el-input-number
                  v-if="tab === 'a'"
                  :model-value="Number(row.seasons?.[s.season_code]?.ratio || 0)"
                  :controls="false" :precision="2" :min="0" :max="100" size="small" style="width: 100%"
                  :disabled="!canEditRatio(s.season_code)"
                  @change="(v: number | undefined) => editRatio(row, s.season_code, v)"
                />
                <span v-else>{{ Number(row.seasons?.[s.season_code]?.ratio || 0).toFixed(2) }}</span>
              </template>
            </el-table-column>

            <!-- 采购总值（派生只读） -->
            <el-table-column
              :label="tab === 'c' ? t('otbPlan.purchaseSplit.colTotalC') : t('otbPlan.purchaseSplit.colQTotal')" width="120" align="right"
              :column-key="`qtotal|${s.season_code}`" class-name="c-sum"
            >
              <template #default="{ row }"><b>{{ fmt(row.seasons?.[s.season_code]?.total) }}</b></template>
            </el-table-column>

            <!-- 汇总值（只读 = 各月之和） -->
            <el-table-column
              :label="t('otbPlan.purchaseSplit.colSummary')" width="104" align="right"
              :column-key="`msum|${s.season_code}`" class-name="c-sum"
            >
              <template #default="{ row }">{{ fmt(monthSum(row, s.season_code)) }}</template>
            </el-table-column>

            <!-- 该季实际月份列（只读） -->
            <el-table-column
              v-for="(m, mi) in s.months" :key="`m-${s.season_code}-${mi}`" :label="monthName(m)"
              width="96" align="right" :column-key="`m|${s.season_code}|${mi}`" class-name="c-sum"
            >
              <template #default="{ row }">{{ fmt((row.seasons?.[s.season_code]?.months || [])[mi]) }}</template>
            </el-table-column>

            <!-- 季节差异值 -->
            <el-table-column
              :label="t('otbPlan.purchaseSplit.colDiff')" width="96" align="right"
              :column-key="`qdiff|${s.season_code}`" class-name="c-sum"
            >
              <template #default="{ row }">
                <span :class="{ neg: Number(row.seasons?.[s.season_code]?.diff || 0) < 0 }">{{ fmt(row.seasons?.[s.season_code]?.diff) }}</span>
              </template>
            </el-table-column>
          </el-table-column>

          <!-- 分配（仅表 C，需选中单个季节） -->
          <el-table-column v-if="tab === 'c'" :label="t('otbPlan.purchaseSplit.allocate')" width="90" fixed="right" align="center">
            <template #default="{ row }">
              <el-button v-action="'allocate'"
                v-if="chainSeason !== ''" link type="primary" :disabled="!canAllocate(chainSeason)"
                :title="!canAllocate(chainSeason) ? t('otbPlan.purchaseSplit.partHint') : ''"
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
import { FISCAL_YEARS, MONTHS, fmt, fmt3 } from './shared'

/** 季节定义（来自品牌季节设定；无配置时后端回退默认 Q1–Q4）。 */
type Season = {
  season_code: string
  season_year?: string
  months: number[]
  seq: number
  status?: string
  new_status?: string
  old_status?: string
}

const appStore = useAppStore()
const { t, locale } = useI18n()
const useEn = computed(() => locale.value !== 'zhCN')
const fiscalYear = ref(FISCAL_YEARS[0])
const buCode = ref('')
const filterBrand = ref('')
const buList = ref<any[]>([])
const tab = ref<'a' | 'b' | 'c'>('a')
const chainSeason = ref('') // ''=全年，否则为季节编码
const seasons = ref<Season[]>([])
const seasonReady = ref(false)
const loaded = ref(false)
const salesSeasonStatus = ref<Record<string, string>>({})
const salesSeasonTotals = ref<Record<string, number>>({})
const tableData = ref<Record<'a' | 'b' | 'c', any[]>>({ a: [], b: [], c: [] })
const status = ref('none')
const actingKey = ref('')
const searchCollapsed = ref(false)
const kpiCollapsed = ref(false)
const descCollapsed = ref(false)
const qstatusCollapsed = ref(false)
const topHidden = ref(false)

const loading = ref(false)
const acting = ref(false)

/** 品牌筛选 */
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
const hasData = computed(() => rows.value.length > 0
  || tableData.value.a.length > 0 || tableData.value.b.length > 0 || tableData.value.c.length > 0)
/** 当前展示的季节：全年=全部；单季=仅该季 */
const visibleSeasons = computed<Season[]>(() => (
  chainSeason.value === '' ? seasons.value : seasons.value.filter((s) => s.season_code === chainSeason.value)
))

function monthName(m: number): string { return MONTHS[m - 1] || `M${m}` }
function monthRangeLabel(s: Season): string {
  const ms = s.months || []
  if (!ms.length) return ''
  return `${monthName(ms[0])}–${monthName(ms[ms.length - 1])}`
}
function monthSum(row: any, code: string): number {
  return (row.seasons?.[code]?.months || []).reduce((a: number, v: any) => a + Number(v || 0), 0)
}
/** 单行年度合计 = 各季采购总值之和（任意 N 季通用） */
function rowAnnual(row: any): number {
  return seasons.value.reduce((a, s) => a + Number(row.seasons?.[s.season_code]?.total || 0), 0)
}

function salesSeasonConfirmed(code: string): boolean {
  return (salesSeasonStatus.value[code] || 'draft') === 'confirmed'
}
function seasonPartConfirmed(code: string, part: 'new' | 'old'): boolean {
  const s = seasons.value.find((x) => x.season_code === code)
  if (!s) return false
  return ((part === 'new' ? s.new_status : s.old_status) || 'draft') === 'confirmed'
}
function seasonBothConfirmed(code: string): boolean {
  return seasonPartConfirmed(code, 'new') && seasonPartConfirmed(code, 'old')
}

const sumField = (list: any[], key: string) => list.reduce((s, r) => s + Number(r[key] || 0), 0)
const newBuyAnnual = computed(() => tableData.value.a.filter(matchBrand).reduce((s, r) => s + rowAnnual(r), 0))
const oldBuyAnnual = computed(() => tableData.value.b.filter(matchBrand).reduce((s, r) => s + rowAnnual(r), 0))
const tabTotal = computed(() => rows.value.reduce((s, r) => s + rowAnnual(r), 0))
const grandTotal = computed(() => {
  const c = tableData.value.c.filter(matchBrand).reduce((s, r) => s + rowAnnual(r), 0)
  return c || newBuyAnnual.value + oldBuyAnnual.value
})
/** 统一含税销售目标：各季销售额合计（BU 级；品牌筛选时仍为 BU 合计） */
const salesAnnual = computed(() => seasons.value.reduce((a, s) => a + Number(salesSeasonTotals.value[s.season_code] || 0), 0))

const tabLabel = computed(() => ({
  a: t('otbPlan.purchaseSplit.labelA'), b: t('otbPlan.purchaseSplit.labelB'), c: t('otbPlan.purchaseSplit.labelC'),
}[tab.value]))
const tabTitle = computed(() => ({
  a: t('otbPlan.purchaseSplit.titleA'), b: t('otbPlan.purchaseSplit.titleB'), c: t('otbPlan.purchaseSplit.titleC'),
}[tab.value]))
const tabDesc = computed(() => ({
  a: t('otbPlan.purchaseSplit.descA'), b: t('otbPlan.purchaseSplit.descB'), c: t('otbPlan.purchaseSplit.descC'),
}[tab.value]))
const tabTag = computed(() => ({
  a: t('otbPlan.purchaseSplit.tagA'), b: t('otbPlan.purchaseSplit.tagB'), c: t('otbPlan.purchaseSplit.tagC'),
}[tab.value]))
const annualLabel = computed(() => ({
  a: t('otbPlan.purchaseSplit.annualNew'), b: t('otbPlan.purchaseSplit.annualOld'), c: t('otbPlan.purchaseSplit.annualTotal'),
}[tab.value]))
const confirmAnnualLabel = computed(() => ({
  a: t('otbPlan.purchaseSplit.colConfirmNewAnnual'),
  b: t('otbPlan.purchaseSplit.colConfirmOldAnnual'),
  c: t('otbPlan.purchaseSplit.colConfirmTotalAnnual'),
}[tab.value]))
const confirmFeatureEnabled = computed(() => seasonReady.value)

/** 「确认年度…采购目标」= 已确认季节的采购总值之和（按季累加，未确认季节计 0）。 */
function rowConfirmedAnnual(row: any, which: 'a' | 'b' | 'c'): number {
  let sum = 0
  for (const s of seasons.value) {
    const code = s.season_code
    const ok = which === 'a' ? seasonPartConfirmed(code, 'new')
      : which === 'b' ? seasonPartConfirmed(code, 'old')
        : seasonBothConfirmed(code)
    if (ok) sum += Number(row.seasons?.[code]?.total || 0)
  }
  return sum
}
const newConfirmedAnnual = computed(() => tableData.value.a.filter(matchBrand).reduce((s, r) => s + rowConfirmedAnnual(r, 'a'), 0))
const oldConfirmedAnnual = computed(() => tableData.value.b.filter(matchBrand).reduce((s, r) => s + rowConfirmedAnnual(r, 'b'), 0))
const totalConfirmedAnnual = computed(() => {
  const c = tableData.value.c.filter(matchBrand).reduce((s, r) => s + rowConfirmedAnnual(r, 'c'), 0)
  return c || newConfirmedAnnual.value + oldConfirmedAnnual.value
})

/** 表 A 某季比例是否可编辑：非全年、销售该季已确认、且新品尚未确认锁定。 */
function canEditRatio(code: string): boolean {
  if (chainSeason.value === '') return false
  if (!salesSeasonConfirmed(code)) return false
  return !seasonPartConfirmed(code, 'new')
}
/** 某季节是否可「分配」进入品类规划：销售已确认 + 采购新/老品均确认。 */
function canAllocate(code: string): boolean {
  if (chainSeason.value === '') return false
  return salesSeasonConfirmed(code) && seasonBothConfirmed(code)
}

async function loadAll() {
  loaded.value = true
  if (!buCode.value) { tableData.value = { a: [], b: [], c: [] }; seasons.value = []; return }
  loading.value = true
  try {
    const res = await otbPlanningApi.purchaseSeasonAll(fiscalYear.value, buCode.value)
    seasonReady.value = !!res.ready
    seasons.value = res.seasons || []
    tableData.value = { a: res.tables?.a || [], b: res.tables?.b || [], c: res.tables?.c || [] }
    salesSeasonStatus.value = res.salesSeasonStatus || {}
    salesSeasonTotals.value = res.salesSeasonTotals || {}
    status.value = res.status || 'none'
    if (chainSeason.value && !seasons.value.some((s) => s.season_code === chainSeason.value)) chainSeason.value = ''
  } finally { loading.value = false }
}

async function init() {
  if (!buCode.value) { ElMessage.warning(t('otbPlan.purchaseSplit.msgBu')); return }
  acting.value = true
  try {
    const res = await otbPlanningApi.purchaseSeasonInit(fiscalYear.value, buCode.value)
    ElMessage.success(t('otbPlan.purchaseSplit.initSeasonOk'))
    const prot = (res && res.protected) || []
    if (prot.length) ElMessage.info(t('otbPlan.purchaseSplit.initProtected', { seasons: prot.join(', ') }))
    chainSeason.value = ''
    await loadAll()
  } finally { acting.value = false }
}

async function editRatio(row: any, code: string, value: number | undefined) {
  if (value === undefined || value === null) return
  try {
    await otbPlanningApi.purchaseSeasonCell(fiscalYear.value, buCode.value, row.id, code, value)
    await loadAll()
  } catch { /* 拦截器已提示 */ }
}

/** 新老品分开确认：part='new' 确认新品（表A）/ 'old' 确认老品（表B）。 */
async function confirmPart(code: string, part: 'new' | 'old') {
  if (!salesSeasonConfirmed(code)) {
    ElMessage.warning(t('otbPlan.purchaseSplit.pleaseSalesQ', { q: code }))
    return
  }
  actingKey.value = `${code}-${part}`
  try {
    await otbPlanningApi.purchaseSeasonConfirmPart(fiscalYear.value, buCode.value, code, part)
    const label = part === 'new' ? t('otbPlan.purchaseSplit.partNew') : t('otbPlan.purchaseSplit.partOld')
    ElMessage.success(t('otbPlan.purchaseSplit.confirmPartSeasonOk', { part: label, s: code }))
    await loadAll()
  } catch { /* 拦截器已提示 */ } finally { actingKey.value = '' }
}

async function unconfirmPart(code: string, part: 'new' | 'old') {
  const label = part === 'new' ? t('otbPlan.purchaseSplit.partNew') : t('otbPlan.purchaseSplit.partOld')
  try {
    await ElMessageBox.confirm(t('otbPlan.purchaseSplit.unconfirmPartSeasonMsg', { part: label, s: code }), t('otbPlan.common.tip'), { type: 'warning' })
  } catch { return }
  actingKey.value = `${code}-${part}`
  try {
    await otbPlanningApi.purchaseSeasonUnconfirmPart(fiscalYear.value, buCode.value, code, part)
    ElMessage.success(t('otbPlan.purchaseSplit.unconfirmPartSeasonOk', { part: label, s: code }))
    await loadAll()
  } catch { /* 拦截器已提示 */ } finally { actingKey.value = '' }
}

async function allocate(row: any) {
  try {
    const res = await otbPlanningApi.purchaseSeasonAllocate(fiscalYear.value, buCode.value, row.category_id, chainSeason.value)
    ElMessage.success(t('otbPlan.purchaseSplit.allocateSeasonOk', { cat: row.category_id, s: res.seasonCode }))
    appStore.setActivePath('/otb/otb_category_plan')
  } catch { /* 拦截器已提示 */ }
}

async function exportData() {
  const blob = await otbPlanningApi.purchaseExport(fiscalYear.value, buCode.value, tab.value.toUpperCase())
  downloadBlob(blob, t('otbPlan.purchaseSplit.exportFileName', { tab: tab.value.toUpperCase() }))
}

/** 合计行：按叶子列 columnKey 汇总（ratio|code / qtotal|code / msum|code / m|code|mi / qdiff|code） */
function summaryMethod(param: any) {
  const cols: any[] = param.columns || []
  return cols.map((col: any) => {
    const key: string = col.columnKey || ''
    if (key === 'cat') return t('otbPlan.purchaseSplit.subtotal')
    if (key === 'annual') return fmt(rows.value.reduce((s, r) => s + rowAnnual(r), 0))
    if (key === 'annual-confirmed') {
      if (!confirmFeatureEnabled.value) return '—'
      return fmt(rows.value.reduce((s, r) => s + rowConfirmedAnnual(r, tab.value), 0))
    }
    if (key === 'total_diff') return fmt(sumField(rows.value, 'total_diff'))
    if (key.startsWith('ratio|')) return '—'
    if (key.startsWith('qtotal|')) {
      const code = key.split('|')[1]
      return fmt(rows.value.reduce((s, r) => s + Number(r.seasons?.[code]?.total || 0), 0))
    }
    if (key.startsWith('msum|')) {
      const code = key.split('|')[1]
      return fmt(rows.value.reduce((s, r) => s + monthSum(r, code), 0))
    }
    if (key.startsWith('m|')) {
      const [, code, mis] = key.split('|')
      const mi = Number(mis)
      return fmt(rows.value.reduce((s, r) => s + Number((r.seasons?.[code]?.months || [])[mi] || 0), 0))
    }
    if (key.startsWith('qdiff|')) {
      const code = key.split('|')[1]
      return fmt(rows.value.reduce((s, r) => s + Number(r.seasons?.[code]?.diff || 0), 0))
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
/* 整页固定高度、禁止外层滚动：上方区块全部置顶，仅表格区域内部滚动 */
.purchase-page { display: flex; flex-direction: column; height: 100%; overflow: hidden; }
/* 表格之上的所有区块不参与压缩，全部固定 */
.purchase-page > .search-card,
.purchase-page > .sql-alert,
.purchase-page > .kpi-panel { flex-shrink: 0; }
.purchase-card { display: flex; flex-direction: column; flex: 1; min-height: 0; }
.purchase-card > .qstatus-head,
.purchase-card > .qstatus-body,
.purchase-card > .pbar,
.purchase-card > .qbar,
.purchase-card > .otb-tabs,
.purchase-card > .legend { flex-shrink: 0; }
.muted { color: var(--el-text-color-secondary); font-size: 12px; }
.sql-alert { margin: 0 0 12px; }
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
.kpi.chip .v-confirm { font-size: 12px; color: #9aa7b5; font-variant-numeric: tabular-nums; }
.kpi.chip .v-confirm.on { color: #0f6e56; }
.kpi.chip .v-confirm b { font-weight: 700; }
.purchase-page :deep(td.c-confirm .confirmed-val) { color: #0f6e56; font-weight: 700; }

/* 季节确认状态条 */
.qstatus-bar { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; padding: 6px 14px; }
.qs-tag { margin-right: 2px; }
.pq-bar { border-top: 1px dashed var(--el-border-color-lighter); }
.pq-item { display: inline-flex; align-items: center; gap: 4px; margin-right: 12px; }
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
.qstatus-head { display: flex; align-items: center; justify-content: flex-start; gap: 6px; padding: 8px 14px 2px; }
.qstatus-ttl { font-size: 13px; font-weight: 600; color: #12345a; }
.qstatus-head .qs-collapse { color: #12345a; }
.qstatus-head .top-toggle { margin-left: auto; }
.pbar-desc { font-size: 12px; color: #7a8797; line-height: 1.55; margin-top: 2px; }
.pbar-desc :deep(b) { color: #4a5766; }

/* 按钮 / 标签统一到原型深蓝·青体系 */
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

/* 标签 */
.tag { display: inline-block; padding: 1px 8px; border-radius: 4px; font-size: 11px; font-weight: 600; white-space: nowrap; height: fit-content; }
.tag.t-new { background: #e7f4ef; color: #0f6e56; }
.tag.t-ok { background: #e7f4ef; color: #0f6e56; }

/* 季节切换条 */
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
