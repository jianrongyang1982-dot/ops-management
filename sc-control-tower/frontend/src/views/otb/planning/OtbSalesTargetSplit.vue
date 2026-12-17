<template>
  <div class="list-page split-page">
    <!-- 查询卡 -->
    <div class="search-card">
      <el-form :inline="true" @submit.prevent>
        <el-form-item :label="t('otbPlan.common.fiscalYear')">
          <el-select v-model="fiscalYear" style="width: 130px" @change="loadData">
            <el-option v-for="y in FISCAL_YEARS" :key="y" :label="y" :value="y" />
          </el-select>
        </el-form-item>
        <el-form-item :label="t('otbPlan.common.bu')">
          <el-select v-model="buCode" filterable style="width: 220px" @change="loadData">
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
        <el-tag
          v-if="status !== 'none'" size="small" class="status-pill"
          :type="status === 'confirmed' || status === 'published' ? 'success' : 'warning'"
        >
          {{ status === 'confirmed' ? t('otbPlan.salesSplit.confirmed') : status === 'published' ? t('otbPlan.common.published') : t('otbPlan.common.draft') }}
        </el-tag>
        <el-button :loading="loading" @click="loadData"><el-icon><Refresh /></el-icon> {{ t('otbPlan.common.refresh') }}</el-button>
        <el-button type="primary" :loading="acting" @click="init"><el-icon><MagicStick /></el-icon> {{ t('otbPlan.salesSplit.btnInit') }}</el-button>
        <el-button v-action="'export'" @click="exportData"><el-icon><Download /></el-icon> {{ t('otbPlan.common.export') }}</el-button>
      </div>
    </div>

    <!-- 季节分解表未就绪提示 -->
    <el-alert
      v-if="loaded && !seasonsReady" type="warning" :closable="false" show-icon
      class="sql-alert" :title="t('otbPlan.salesSplit.sqlHint')"
    />

    <!-- 顶部 KPI 胶囊卡：年度合计 + 逐季总值 + 逐季确认 -->
    <div class="otbkpis" v-if="rows.length" :class="{ wrap: seasons.length > 4 }" :style="kpiStyle">
      <div class="otbkpi main">
        <span class="k">{{ t('otbPlan.salesSplit.kpiAnnual') }}</span>
        <span class="v">{{ fmt3(annualTotal) }}</span>
        <span class="u">{{ t('otbPlan.salesSplit.unit') }}</span>
      </div>
      <div
        v-for="s in seasons" :key="`kpi-${s.season_code}`" class="otbkpi qkpi"
        :class="{ done: s.status === 'confirmed' }"
      >
        <span class="no">{{ s.season_code }}</span>
        <span class="k">{{ t('otbPlan.salesSplit.kpiQTotal') }}</span>
        <span class="v">{{ fmt3(seasonTotalsView(s.season_code)) }}</span>
        <span class="u">{{ t('otbPlan.salesSplit.unit') }}</span>
        <el-tag size="small" :type="s.status === 'confirmed' ? 'success' : 'info'" effect="plain">
          {{ s.status === 'confirmed' ? t('otbPlan.salesSplit.confirmed') : t('otbPlan.salesSplit.unconfirmed') }}
        </el-tag>
        <el-button v-action="'confirm'"
          v-if="s.status !== 'confirmed'" size="small" type="primary" plain
          :loading="actingQ === s.season_code" @click="confirmSeason(s)">{{ t('otbPlan.salesSplit.confirmBtn') }}</el-button>
        <el-button v-action="'cancel_confirm'"
          v-else size="small" plain
          :loading="actingQ === s.season_code" @click="unconfirmSeason(s)">{{ t('otbPlan.salesSplit.unconfirmBtn') }}</el-button>
      </div>
    </div>

    <div class="table-card split-card">
      <!-- Step 2 · 品类销售占比 · 说明条（对齐原型） -->
      <div class="pbar">
        <div class="pbar-ttl">{{ t('otbPlan.salesSplit.pbarTtl') }}</div>
        <div class="pbar-desc" v-html="t('otbPlan.salesSplit.pbarDesc')"></div>
      </div>
      <!-- 季节切换条 -->
      <div class="qbar">
        <button type="button" :class="{ act: chainSeason === '' }" @click="chainSeason = ''">{{ t('otbPlan.salesSplit.fullYear') }}</button>
        <button
          v-for="s in seasons" :key="`qb-${s.season_code}`" type="button"
          :class="{ act: chainSeason === s.season_code }" @click="chainSeason = s.season_code"
        >
          {{ s.season_code }}<template v-if="s.months && s.months.length"> · {{ monthRangeLabel(s) }}</template>
        </button>
        <span class="qbar-hint" v-if="chainSeason === ''">{{ t('otbPlan.salesSplit.qHint') }}</span>
      </div>

      <div class="table-flex">
        <el-table
          :data="visibleRows" v-loading="loading" border stripe size="small" height="100%"
          :summary-method="summaryMethod" show-summary
        >
          <el-table-column
            type="index" :label="t('otbPlan.common.seq')" width="58" align="center" fixed column-key="seq"
          />
          <el-table-column prop="category_name" :label="t('otbPlan.salesSplit.colCat')" width="180" fixed show-overflow-tooltip column-key="cat">
            <template #default="{ row }">
              <span class="cat-name">{{ useEn ? (row.category_name_en || row.category_name || '—') : (row.category_name || row.category_name_en || '—') }}</span>
              <span class="cat-code">{{ row.category_id }}<template v-if="row.brand_name"> · {{ row.brand_name }}</template></span>
            </template>
          </el-table-column>

          <!-- 品类销售占比组（按季节动态列） -->
          <el-table-column :label="t('otbPlan.salesSplit.grpShare')" align="center" header-class-name="hdr-grp">
            <el-table-column
              v-for="s in visibleSeasons" :key="`s-${s.season_code}`" :label="s.season_code"
              width="112" align="right" :column-key="`share|${s.season_code}`" class-name="c-share"
            >
              <template #header><span class="hdr-q">{{ s.season_code }}</span></template>
              <template #default="{ row }">
                <el-input-number
                  :model-value="Number(row.seasons?.[s.season_code]?.share || 0)"
                  :controls="false" :precision="2" :min="0" :max="100" size="small" style="width: 100%"
                  :disabled="chainSeason === '' || s.status === 'confirmed'"
                  @change="(v: number | undefined) => editShare(row, s.season_code, v)"
                />
              </template>
            </el-table-column>
          </el-table-column>

          <!-- 年度销售目标 -->
          <el-table-column :label="t('otbPlan.salesSplit.colAnnual')" width="146" align="right" column-key="annual" class-name="c-sum">
            <template #default="{ row }"><b>{{ fmt3(rowAnnual(row)) }}</b></template>
          </el-table-column>

          <!-- 每季分组：汇总值 + 该季实际月份列 -->
          <el-table-column
            v-for="s in visibleSeasons" :key="`qg-${s.season_code}`" :label="s.season_code" align="center" header-class-name="hdr-qgrp"
          >
            <el-table-column :label="t('otbPlan.salesSplit.colSummary')" width="120" align="right" :column-key="`qv|${s.season_code}`" class-name="c-sum">
              <template #default="{ row }">{{ fmt3(row.seasons?.[s.season_code]?.amount) }}</template>
            </el-table-column>
            <el-table-column
              v-for="(m, mi) in s.months" :key="`m-${s.season_code}-${mi}`" :label="monthName(m)"
              width="102" align="right" :column-key="`m|${s.season_code}|${mi}`" class-name="c-sum"
            >
              <template #default="{ row }">{{ fmt3((row.seasons?.[s.season_code]?.months || [])[mi]) }}</template>
            </el-table-column>
          </el-table-column>
        </el-table>
      </div>

      <div class="legend">
        <span><i class="chip chip-y"></i>{{ t('otbPlan.salesSplit.legendEditable') }}</span>
        <span><i class="chip chip-g"></i>{{ t('otbPlan.salesSplit.legendDerived') }}</span>
        <span class="muted">{{ t('otbPlan.salesSplit.perQuarter') }}</span>
        <span
          v-for="s in seasons" :key="`ls-${s.season_code}`" class="sum-item"
          :class="{ bad: Math.abs((shareSumView(s.season_code) || 0) - 100) > 0.1 }"
        >
          {{ s.season_code }} {{ (shareSumView(s.season_code) || 0).toFixed(2) }}%
        </span>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Refresh, Download, MagicStick } from '@element-plus/icons-vue'
import { otbPlanningApi, downloadBlob } from '../../../api/otbPlanning'
import { FISCAL_YEARS, MONTHS, fmt3 } from './shared'

/** 季节定义（来自品牌季节设定；无配置时后端回退默认 Q1–Q4）。 */
type Season = {
  season_code: string
  season_year?: string
  start_date?: string | null
  end_date?: string | null
  months: number[]
  seq: number
  status?: string
}

const { t, locale } = useI18n()
const fiscalYear = ref(FISCAL_YEARS[0])
const buCode = ref('')
const filterBrand = ref('')
const buList = ref<any[]>([])
// 非中文界面（英文/阿语）品类优先显示英文名，中文界面显示中文名
const useEn = computed(() => locale.value !== 'zhCN')
const rows = ref<any[]>([])
const seasons = ref<Season[]>([])
const seasonsReady = ref(false)
const loaded = ref(false)
const status = ref('none')
const loading = ref(false)
const acting = ref(false)
const chainSeason = ref('') // ''=全年，否则为季节编码
const actingQ = ref('')
const shareSumMap = ref<Record<string, number>>({})
const seasonTotalsMap = ref<Record<string, number>>({})
const allConfirmed = ref(false)

/** 品牌筛选：按品类行的品牌名（brand_name，来自品牌-品类关系）过滤 */
const matchBrand = (r: any) => !filterBrand.value || String(r.brand_name || '') === filterBrand.value
const brandOpts = computed(() => {
  const set = new Set<string>()
  rows.value.forEach((r) => { const b = String(r.brand_name || ''); if (b) set.add(b) })
  return [...set].map((b) => ({ value: b, label: b }))
})
const visibleRows = computed(() => rows.value.filter(matchBrand))
/** 当前展示的季节：全年=全部；单季=仅该季 */
const visibleSeasons = computed<Season[]>(() => (
  chainSeason.value === '' ? seasons.value : seasons.value.filter((s) => s.season_code === chainSeason.value)
))
/** 单行年度合计 = 各季金额之和（任意 N 季通用，避免后端 annual_target 只算前 4 季的口径偏差） */
function rowAnnual(r: any): number {
  return seasons.value.reduce((a, s) => a + Number(r.seasons?.[s.season_code]?.amount || 0), 0)
}
const annualTotal = computed(() => visibleRows.value.reduce((s, r) => s + rowAnnual(r), 0))
/** 品牌筛选后按可见行重算某季销售总值（KPI 胶囊用） */
function seasonTotalsView(code: string): number {
  return visibleRows.value.reduce((s, r) => s + Number(r.seasons?.[code]?.amount || 0), 0)
}
/** 品牌筛选后按可见行重算某季占比合计（图例/合计行展示；季度确认仍走整个 BU 的 shareSumMap） */
function shareSumView(code: string): number {
  return visibleRows.value.reduce((s, r) => s + Number(r.seasons?.[code]?.share || 0), 0)
}
/** KPI 网格列：≤4 季一行均分，>4 季交由 .wrap 自动换行 */
const kpiStyle = computed(() => {
  const n = Math.max(seasons.value.length, 1)
  if (n > 4) return {}
  return { gridTemplateColumns: `minmax(210px, auto) repeat(${n}, minmax(0, 1fr))` }
})
function monthName(m: number): string {
  return MONTHS[m - 1] || `M${m}`
}
function monthRangeLabel(s: Season): string {
  const ms = s.months || []
  if (!ms.length) return ''
  return `${monthName(ms[0])}–${monthName(ms[ms.length - 1])}`
}

function sumBy(fn: (r: any) => number) {
  return visibleRows.value.reduce((s, r) => s + Number(fn(r) || 0), 0)
}

async function loadData() {
  loaded.value = true
  if (!buCode.value) { rows.value = []; seasons.value = []; return }
  loading.value = true
  try {
    const res = await otbPlanningApi.salesSplitSeasonLines(fiscalYear.value, buCode.value)
    seasonsReady.value = !!res.ready
    seasons.value = res.seasons || []
    rows.value = res.items || []
    shareSumMap.value = res.shareSum || {}
    seasonTotalsMap.value = res.seasonTotals || {}
    allConfirmed.value = !!res.allConfirmed
    status.value = allConfirmed.value ? 'confirmed' : (rows.value.length ? 'draft' : 'none')
    // 切换 BU/财年后若当前单季已不存在，回到全年视图
    if (chainSeason.value && !seasons.value.some((s) => s.season_code === chainSeason.value)) chainSeason.value = ''
  } finally { loading.value = false }
}

async function init() {
  if (!buCode.value) { ElMessage.warning(t('otbPlan.salesSplit.msgBu')); return }
  acting.value = true
  try {
    const res = await otbPlanningApi.salesSplitSeasonInit(fiscalYear.value, buCode.value)
    ElMessage.success(t('otbPlan.salesSplit.initOk', { n: res.lines }))
    const prot = (res && res.protected) || []
    if (prot.length) ElMessage.info(t('otbPlan.salesSplit.initProtected', { seasons: prot.join(', ') }))
    chainSeason.value = ''
    await loadData()
  } finally { acting.value = false }
}

async function editShare(row: any, seasonCode: string, value: number | undefined) {
  if (value === undefined || value === null) return
  try {
    await otbPlanningApi.salesSplitSeasonCell(fiscalYear.value, buCode.value, row.id, seasonCode, value)
    await loadData()
  } catch { /* 拦截器已提示 */ }
}

/** 按季确认：校验该季（整个 BU）占比合计 100% 后确认，采购分解该季随即可编辑。 */
async function confirmSeason(s: Season) {
  if (!rows.value.length) { ElMessage.warning(t('otbPlan.salesSplit.msgNeedInit')); return }
  const v = Number(shareSumMap.value[s.season_code] || 0)
  if (Math.abs(v - 100) > 0.1) {
    ElMessage.warning(t('otbPlan.salesSplit.seasonShareWarn', { s: s.season_code, v: v.toFixed(2) }))
    return
  }
  actingQ.value = s.season_code
  try {
    await otbPlanningApi.salesSplitSeasonConfirm(fiscalYear.value, buCode.value, s.season_code)
    ElMessage.success(t('otbPlan.salesSplit.confirmSeasonOk', { s: s.season_code }))
    await loadData()
  } catch { /* 拦截器已提示 */ } finally { actingQ.value = '' }
}

/** 取消某季确认：置回草稿并放开该季占比编辑。 */
async function unconfirmSeason(s: Season) {
  try {
    await ElMessageBox.confirm(
      t('otbPlan.salesSplit.unconfirmSeasonMsg', { s: s.season_code }),
      t('otbPlan.common.tip'), { type: 'warning' },
    )
  } catch { return }
  actingQ.value = s.season_code
  try {
    await otbPlanningApi.salesSplitSeasonUnconfirm(fiscalYear.value, buCode.value, s.season_code)
    ElMessage.success(t('otbPlan.salesSplit.unconfirmSeasonOk', { s: s.season_code }))
    await loadData()
  } catch { /* 拦截器已提示 */ } finally { actingQ.value = '' }
}

async function exportData() {
  const blob = await otbPlanningApi.salesSplitExport(fiscalYear.value, buCode.value)
  downloadBlob(blob, t('otbPlan.salesSplit.exportFileName', { bu: buCode.value || 'ALL' }))
}

/** 合计行：按叶子列 columnKey 计算（share|code / qv|code / m|code|mi） */
function summaryMethod(param: any) {
  const cols: any[] = param.columns || []
  return cols.map((col: any) => {
    const key: string = col.columnKey || ''
    if (key === 'cat') return t('otbPlan.salesSplit.catTotal')
    if (key === 'annual') return fmt3(sumBy((r) => rowAnnual(r)))
    if (key.startsWith('share|')) {
      const code = key.split('|')[1]
      return `${code} ${(shareSumView(code) || 0).toFixed(2)}%`
    }
    if (key.startsWith('qv|')) {
      const code = key.split('|')[1]
      return fmt3(sumBy((r) => (r.seasons?.[code]?.amount || 0)))
    }
    if (key.startsWith('m|')) {
      const [, code, mis] = key.split('|')
      const mi = Number(mis)
      return fmt3(sumBy((r) => ((r.seasons?.[code]?.months || [])[mi] || 0)))
    }
    return ''
  })
}

onMounted(async () => {
  const b = await otbPlanningApi.buOptions()
  buList.value = b.items || []
  if (buList.value.length) { buCode.value = buList.value[0].bu_code; await loadData() }
})
</script>

<style scoped>
.split-page { display: flex; flex-direction: column; height: 100%; }
.split-card { display: flex; flex-direction: column; flex: 1; min-height: 0; }
.muted { color: var(--el-text-color-secondary); font-size: 12px; }
/* 查询卡内状态标签靠左，其余按钮靠右 */
.status-pill { margin-right: auto; }
.sql-alert { margin: 0 0 12px; }
/* 顶部 KPI 胶囊卡（年度合计 + 逐季，≤4 季一行均分，>4 季自动换行） */
.otbkpis {
  display: grid;
  grid-template-columns: minmax(210px, auto) repeat(4, minmax(0, 1fr));
  gap: 12px; margin: 0 0 12px; align-items: stretch;
}
.otbkpis.wrap { grid-template-columns: repeat(auto-fill, minmax(190px, 1fr)); }
@media (max-width: 1080px) {
  .otbkpis { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
.otbkpi {
  display: flex; align-items: center; flex-wrap: wrap; gap: 8px;
  width: 100%; min-width: 0;
  background: #fff; border: 1px solid var(--el-border-color); border-radius: 14px;
  padding: 8px 14px; box-shadow: 0 1px 2px rgba(18, 52, 90, .06);
  transition: box-shadow .15s, border-color .15s;
}
.otbkpi:hover { border-color: #b9d2ee; box-shadow: 0 3px 10px rgba(18, 52, 90, .12); }
.otbkpi.main { background: #eaf2fb; border-color: #b9d2ee; }
.otbkpi.main .v { color: #12345a; }
.otbkpi .no {
  display: inline-flex; align-items: center; justify-content: center;
  min-width: 20px; height: 20px; padding: 0 6px; border-radius: 10px;
  background: #f1f4f8; color: #6b7c93; font-size: 11px; font-weight: 700; flex: 0 0 auto;
}
.otbkpi .k { font-size: 12.5px; color: #5a6b80; }
.otbkpi .v { font-size: 18px; font-weight: 700; color: #12345a; font-variant-numeric: tabular-nums; letter-spacing: .2px; }
.otbkpi .u { font-size: 11px; color: #8a97a8; }
.otbkpi.qkpi.done { border-color: #a6d5b3; background: #f3faf5; }
.otbkpi.qkpi.done .v { color: #0f6e56; }
/* Step2 说明条 */
.pbar { padding: 10px 12px 8px; }
.pbar-ttl { font-size: 14px; font-weight: 600; color: var(--el-color-primary); }
.pbar-desc { font-size: 12px; color: var(--el-text-color-secondary); line-height: 1.6; margin-top: 4px; }
.pbar-desc :deep(b) { color: var(--el-text-color-regular); }
/* 季节切换条（对齐原型 .switch.light） */
.qbar { display: flex; gap: 8px; flex-wrap: wrap; padding: 0 12px 8px; }
.qbar button {
  color: var(--el-text-color-regular); border: 1px solid var(--el-border-color);
  border-radius: 6px; background: #fff; padding: 6px 14px; font-size: 12.5px; cursor: pointer;
}
.qbar button.act { background: #12345a; color: #fff; border-color: #12345a; font-weight: 600; }
.qbar-hint { align-self: center; margin-left: auto; font-size: 12px; color: var(--el-text-color-secondary); }
.table-flex { flex: 1; min-height: 0; }
/* 表头配色（原型深蓝） */
.split-page :deep(.el-table th.el-table__cell) {
  background: #2c5a8c !important; color: #fff !important; font-size: 11px; font-weight: 600;
}
.split-page :deep(.el-table th.el-table__cell .cell) { color: #fff; }
.hdr-q { color: #fff; }
/* 占比列黄底 */
.split-page :deep(td.c-share) { background: #fff6b0; }
.split-page :deep(td.c-share .el-input__wrapper) { background: #fff6b0; box-shadow: none; }
.split-page :deep(td.c-share .el-input__inner) { text-align: right; font-family: Consolas, monospace; }
/* 派生汇总列灰底 */
.split-page :deep(td.c-sum) { background: #f1f4f8; }
.split-page :deep(td.c-sum .cell) { font-variant-numeric: tabular-nums; }
/* 合计行 */
.split-page :deep(.el-table__footer-wrapper td.el-table__cell) {
  background: #eaf2fb !important; color: #12345a; font-weight: 700;
}
.split-page :deep(.el-table__footer-wrapper td.el-table__cell .cell) { color: #12345a; }
/* 品类名/编码 */
.cat-name { margin-right: 6px; }
.cat-code { color: var(--el-text-color-secondary); font-size: 11px; }
/* 图例 */
.legend { display: flex; gap: 16px; flex-wrap: wrap; align-items: center; padding: 8px 12px; border-top: 1px solid var(--el-border-color-lighter); font-size: 12px; color: var(--el-text-color-regular); }
.chip { display: inline-block; width: 12px; height: 12px; border-radius: 3px; margin-right: 5px; vertical-align: -2px; }
.chip-y { background: #fff6b0; border: 1px solid #e6cf4a; }
.chip-g { background: #f1f4f8; border: 1px solid #d7dee8; }
.sum-item { margin-left: 8px; }
.sum-item.bad { color: var(--el-color-danger); font-weight: 600; }
</style>
