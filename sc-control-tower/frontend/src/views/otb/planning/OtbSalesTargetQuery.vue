<template>
  <div class="list-page query-page">
    <div class="search-card">
      <el-form :inline="true" @submit.prevent>
        <el-form-item :label="t('otbPlan.common.fiscalYear')">
          <el-select v-model="fiscalYear" style="width: 130px" @change="loadData">
            <el-option v-for="y in FISCAL_YEARS" :key="y" :label="y" :value="y" />
          </el-select>
        </el-form-item>
        <el-form-item :label="t('otbPlan.salesQuery.colCountry')">
          <el-select v-model="filterCountry" clearable filterable :placeholder="t('otbPlan.common.all')" style="width: 180px">
            <el-option v-for="o in countryOpts" :key="o.value" :label="o.label" :value="o.value" />
          </el-select>
        </el-form-item>
        <el-form-item :label="t('otbPlan.salesQuery.colBrand')">
          <el-select v-model="filterBrand" clearable filterable :placeholder="t('otbPlan.common.all')" style="width: 160px">
            <el-option v-for="o in brandOpts" :key="o.value" :label="o.label" :value="o.value" />
          </el-select>
        </el-form-item>
      </el-form>
      <div class="search-card-actions">
        <el-button :loading="loading" @click="loadData"><el-icon><Refresh /></el-icon> {{ t('otbPlan.common.refresh') }}</el-button>
        <el-button v-action="'export'" @click="exportData"><el-icon><Download /></el-icon> {{ t('otbPlan.common.export') }}</el-button>
      </div>
    </div>

    <!-- 口径说明与换算参数：两张卡片共用 -->
    <div class="param-card">
      <div class="param-row">
        <span class="legend-tag legend-untaxed">{{ t('otbPlan.salesQuery.legendUntaxed') }}</span>
        <span class="legend-tag legend-taxed">{{ t('otbPlan.salesQuery.legendTaxed') }}</span>
        <span class="muted formula">{{ t('otbPlan.salesQuery.formula') }}</span>
      </div>
      <div class="param-bar">
        <span class="param-title">{{ t('otbPlan.salesQuery.paramTitle') }}</span>
        <span v-for="r in visibleItems" :key="`${r.country}-${r.brand}`" class="param-chip">
          {{ t('otbPlan.salesQuery.chip', {
            country: r.country_name, code: r.country,
            brand: r.brand_name || t('otbPlan.salesQuery.uncategorized'),
            cur: r.src_currency, rate: Number(r.exrate).toFixed(4), tax: Number(r.tax_rate).toFixed(2),
          }) }}
        </span>
        <span v-if="!items.length" class="muted">{{ t('otbPlan.salesQuery.noData') }}</span>
      </div>
    </div>

    <!-- 卡片 1：未税（原币）+ 合计 -->
    <div class="table-card query-card card-untaxed">
      <div class="card-head">
        <div class="card-title"><span class="title-dot dot-untaxed"></span>{{ t('otbPlan.salesQuery.cardUntaxedTitle') }}</div>
        <span class="muted">{{ t('otbPlan.salesQuery.cardUntaxedSub') }}</span>
      </div>
      <div class="table-flex query-table">
        <el-table
          :data="untaxedRows" v-loading="loading" border stripe size="small"
          show-summary :summary-method="untaxedSummary"
        >
          <el-table-column prop="country" :label="t('otbPlan.salesQuery.colCountry')" width="130" fixed>
            <template #default="{ row }">
              <b>{{ row.countryName }}</b>
              <div class="code-tag">{{ row.country }}</div>
            </template>
          </el-table-column>
          <el-table-column prop="brand" :label="t('otbPlan.salesQuery.colBrand')" width="120" fixed>
            <template #default="{ row }"><span>{{ row.brandName || '—' }}</span></template>
          </el-table-column>
          <el-table-column prop="src_currency" :label="t('otbPlan.salesQuery.colCurrency')" width="90" align="center" />
          <el-table-column
            v-for="(m, i) in MONTHS" :key="m" :label="m" :prop="`m${i + 1}`"
            width="128" align="right" label-class-name="col-untaxed"
          >
            <template #default="{ row }"><span class="untaxed-val">{{ fmt3(row[`m${i + 1}`]) }}</span></template>
          </el-table-column>
          <el-table-column :label="t('otbPlan.salesQuery.colAnnual')" prop="annual" width="165" align="right" fixed="right" label-class-name="col-untaxed">
            <template #default="{ row }"><b class="untaxed-val">{{ fmt3(row.annual) }}</b></template>
          </el-table-column>
        </el-table>
      </div>
      <div class="totals">
        <span class="total-untaxed">{{ t('otbPlan.salesQuery.totalUntaxedAnnual') }}</span>
        <span v-for="(v, cur) in untaxedByCurrency" :key="cur" class="total-untaxed"><b>{{ cur }} {{ fmt3(v) }}</b></span>
        <span class="muted">　{{ t('otbPlan.salesQuery.totalRows', { n: visibleItems.length }) }}</span>
        <span class="totals-flow">{{ t('otbPlan.salesQuery.untaxedFlow') }}</span>
      </div>
    </div>

    <!-- 卡片 2：含税（AED 万元）+ 合计 -->
    <div class="table-card query-card card-taxed">
      <div class="card-head">
        <div class="card-title"><span class="title-dot dot-taxed"></span>{{ t('otbPlan.salesQuery.cardTaxedTitle') }}</div>
        <span class="muted">{{ t('otbPlan.salesQuery.cardTaxedSub') }}</span>
      </div>
      <div class="table-flex query-table">
        <el-table
          :data="taxedRows" v-loading="loading" border stripe size="small"
          show-summary :summary-method="taxedSummary"
        >
          <el-table-column prop="country" :label="t('otbPlan.salesQuery.colCountry')" width="130" fixed>
            <template #default="{ row }">
              <b>{{ row.countryName }}</b>
              <div class="code-tag">{{ row.country }}</div>
            </template>
          </el-table-column>
          <el-table-column prop="brand" :label="t('otbPlan.salesQuery.colBrand')" width="120" fixed>
            <template #default="{ row }"><span>{{ row.brandName || '—' }}</span></template>
          </el-table-column>
          <el-table-column prop="src_currency" :label="t('otbPlan.salesQuery.colCurrency')" width="90" align="center" />
          <el-table-column
            v-for="(m, i) in MONTHS" :key="m" :label="m" :prop="`m${i + 1}`"
            width="128" align="right" label-class-name="col-taxed"
          >
            <template #default="{ row }"><span class="taxed-val">{{ fmt3(row[`m${i + 1}`]) }}</span></template>
          </el-table-column>
          <el-table-column :label="t('otbPlan.salesQuery.colAnnual')" prop="annual" width="165" align="right" fixed="right" label-class-name="col-taxed">
            <template #default="{ row }"><b class="taxed-val">{{ fmt3(row.annual) }}</b></template>
          </el-table-column>
        </el-table>
      </div>
      <div class="totals">
        <span class="total-taxed">{{ t('otbPlan.salesQuery.totalTaxed') }}</span>
        <b class="total-taxed">{{ fmt3(totalTaxed) }}</b>
        <span class="muted">　{{ t('otbPlan.salesQuery.totalRows', { n: visibleItems.length }) }}</span>
        <span class="totals-flow">{{ t('otbPlan.salesQuery.taxedFlow') }}</span>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { Refresh, Download } from '@element-plus/icons-vue'
import { otbPlanningApi, downloadBlob } from '../../../api/otbPlanning'
import { FISCAL_YEARS, MONTHS, fmt3 } from './shared'

const { t } = useI18n()

const fiscalYear = ref(FISCAL_YEARS[0])
const filterCountry = ref('')
const filterBrand = ref('')
const items = ref<any[]>([])
const loading = ref(false)

const countryOpts = computed(() => {
  const map = new Map<string, string>()
  items.value.forEach((r) => { if (!map.has(r.country)) map.set(r.country, `${r.country_name}（${r.country}）`) })
  return [...map].map(([value, label]) => ({ value, label }))
})
const brandOpts = computed(() => {
  const map = new Map<string, string>()
  items.value.forEach((r) => {
    const b = String(r.brand || '')
    if (b && !map.has(b)) map.set(b, String(r.brand_name || b))
  })
  return [...map].map(([value, label]) => ({ value, label }))
})

/** 国家/品牌筛选后的数据，两张卡片共用同一批数据 */
const visibleItems = computed(() => items.value
  .filter((r) => !filterCountry.value || r.country === filterCountry.value)
  .filter((r) => !filterBrand.value || String(r.brand || '') === filterBrand.value))

/** 按口径展开成一张平表：未税取原币、含税取 AED 万元 */
function makeRows(taxed: boolean): any[] {
  return visibleItems.value.map((r) => {
    const vals = taxed ? r.taxed : r.untaxed
    const row: any = {
      country: r.country,
      countryName: r.country_name,
      brand: r.brand,
      brandName: r.brand_name,
      src_currency: taxed ? 'AED' : r.src_currency,
      annual: taxed ? r.annual_taxed : r.annual_untaxed,
    }
    for (let i = 1; i <= 12; i++) row[`m${i}`] = vals[i - 1] ?? 0
    return row
  })
}
const untaxedRows = computed(() => makeRows(false))
const taxedRows = computed(() => makeRows(true))

/** 汇总行：每列合计 + 年度合计，两个口径各一张 */
function makeSummary(label: string) {
  return ({ columns, data }: { columns: any[]; data: any[] }) => columns.map((col) => {
    const prop = String(col.property || '')
    if (prop === 'country') return label
    if (/^m(\d{1,2})$/.test(prop)) return fmt3(data.reduce((s, r) => s + Number(r[prop] || 0), 0))
    if (prop === 'annual') return fmt3(data.reduce((s, r) => s + Number(r.annual || 0), 0))
    return ''
  })
}
const untaxedSummary = computed(() => makeSummary(t('otbPlan.salesQuery.sumUntaxed')))
const taxedSummary = computed(() => makeSummary(t('otbPlan.salesQuery.sumTaxed')))

/** 未税跨币种不可直接相加，卡片底部按币种给出年度合计 */
const untaxedByCurrency = computed(() => {
  const map: Record<string, number> = {}
  visibleItems.value.forEach((r) => {
    const cur = String(r.src_currency || '—')
    map[cur] = (map[cur] || 0) + Number(r.annual_untaxed || 0)
  })
  return map
})
const totalTaxed = computed(() => visibleItems.value.reduce((s, r) => s + Number(r.annual_taxed || 0), 0))

async function loadData() {
  loading.value = true
  try {
    const res = await otbPlanningApi.salesQueryList(fiscalYear.value)
    items.value = res.items || []
  } finally { loading.value = false }
}

async function exportData() {
  const blob = await otbPlanningApi.salesQueryExport(fiscalYear.value, filterBrand.value)
  downloadBlob(blob, t('otbPlan.salesQuery.exportFileName', { y: fiscalYear.value }))
}

onMounted(loadData)
</script>

<style scoped>
.query-page { overflow-y: auto; }
.muted { color: var(--el-text-color-secondary); font-size: 12px; }

/* 说明与换算参数小卡片 */
.param-card { background: var(--fa-surface); box-shadow: var(--fa-shadow-card); padding: 10px 16px; flex: 0 0 auto; }
.param-row { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.param-row .formula { margin-left: auto; }
.param-bar { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; padding-top: 8px; font-size: 12px; }
.param-title { font-weight: 600; color: var(--el-text-color-regular); }
.param-chip { padding: 2px 8px; background: var(--el-fill-color-light); border-radius: 4px; color: var(--el-text-color-secondary); }
.legend-tag { display: inline-flex; align-items: center; gap: 5px; font-size: 12px; padding: 3px 9px; border-radius: 4px; line-height: 1.4; }
.legend-tag::before { content: ''; width: 8px; height: 8px; border-radius: 2px; flex: 0 0 8px; }
.legend-untaxed { color: #0f766e; background: #f0fdfa; border: 1px solid #99f6e4; }
.legend-untaxed::before { background: #14b8a6; }
.legend-taxed { color: #b45309; background: #fffbeb; border: 1px solid #fde68a; }
.legend-taxed::before { background: #f59e0b; }

/* 两张口径卡片：高度随内容，不撑满视口 */
.table-card.query-card { flex: 0 0 auto; }
.card-untaxed { border-top: 3px solid #14b8a6; }
.card-taxed { border-top: 3px solid #f59e0b; }
.card-head { display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; padding-bottom: 10px; }
.card-title { display: inline-flex; align-items: center; gap: 8px; font-size: 14px; font-weight: 600; color: var(--el-text-color-primary); }
.title-dot { width: 8px; height: 8px; border-radius: 2px; }
.dot-untaxed { background: #14b8a6; }
.dot-taxed { background: #f59e0b; }
.table-flex.query-table { flex: 0 0 auto; min-height: 0; overflow: visible; }

.totals { padding: 8px 0 0; font-size: 13px; display: flex; align-items: center; gap: 4px; flex-wrap: wrap; }
.totals-flow { margin-left: auto; color: var(--el-text-color-secondary); font-size: 12px; }
.code-tag { font-size: 11px; color: var(--el-text-color-secondary); }
.untaxed-val { color: #0f766e; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; }
.taxed-val { color: #b45309; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; }
.total-untaxed { color: #0f766e; }
.total-taxed { color: #b45309; }

:deep(.el-table__header th.col-untaxed) { background: #f0fdfa !important; color: #0f766e; font-weight: 600; }
:deep(.el-table__header th.col-taxed) { background: #fffbeb !important; color: #b45309; font-weight: 600; }
:deep(.el-table__footer td) { background: #f8fafc !important; }
.card-untaxed :deep(.el-table__footer .cell) { color: #0f766e; font-weight: 600; }
.card-taxed :deep(.el-table__footer .cell) { color: #b45309; font-weight: 600; }
</style>
