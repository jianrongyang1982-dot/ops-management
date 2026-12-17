<template>
  <div class="list-page query-page">
    <div class="target-split">
      <!-- 左：国家 → 区域 两级树，可折叠；收起时由边缘箭头弹出；与右侧查询框同高 -->
      <div v-show="treeVisible" class="tree-pane">
        <div class="tree-head">
          <span>{{ t('otbPlan.shopTarget.treeTitle') }}</span>
          <el-tooltip :content="t('otbPlan.shopTarget.collapseTree')" placement="top">
            <span class="tree-toggle" @click="treeVisible = false"><el-icon><ArrowLeft /></el-icon></span>
          </el-tooltip>
        </div>
        <div class="tree-search">
          <el-input v-model="treeFilter" :placeholder="t('otbPlan.shopTarget.treeFilterPh')" clearable size="small">
            <template #prefix><el-icon><Search /></el-icon></template>
          </el-input>
        </div>
        <div class="tree-body">
          <div class="tree-all" :class="{ active: !selectedKey }" @click="selectAll">
            <el-icon><Files /></el-icon><span>{{ t('otbPlan.common.all') }}</span><span class="tree-count">{{ items.length }}</span>
          </div>
          <el-tree
            ref="treeRef" :data="treeData" node-key="key"
            :props="{ label: 'label', children: 'children' }"
            :filter-node-method="filterNode" highlight-current :expand-on-click-node="false"
            :default-expanded-keys="expandedKeys" @node-click="onNodeClick"
          >
            <template #default="{ data }">
              <span class="tree-node">
                <span class="tree-node-label" :title="data.label">{{ data.label }}</span>
                <span class="tree-node-count">{{ data.count }}</span>
              </span>
            </template>
          </el-tree>
          <div v-if="!treeData.length" class="tree-empty">{{ t('otbPlan.shopTarget.treeEmpty') }}</div>
        </div>
      </div>
      <el-tooltip v-if="!treeVisible" :content="t('otbPlan.shopTarget.expandTree')" placement="right">
        <span class="tree-open-handle" @click="treeVisible = true"><el-icon><ArrowRight /></el-icon></span>
      </el-tooltip>

      <!-- 右：查询区 + 双口径页签 -->
      <div class="right-pane">
        <div class="search-card">
          <el-form :inline="true" @submit.prevent>
            <el-form-item :label="t('otbPlan.common.fiscalYear')">
              <el-select v-model="fiscalYear" style="width: 110px" @change="loadData">
                <el-option v-for="y in FISCAL_YEARS" :key="y" :label="y" :value="y" />
              </el-select>
            </el-form-item>
            <el-form-item :label="t('otbPlan.shopTarget.colShopId')">
              <el-input v-model="kwShopId" :placeholder="t('otbPlan.shopTarget.phExact')" clearable style="width: 140px" @keyup.enter="loadData" />
            </el-form-item>
            <el-form-item :label="t('otbPlan.shopTarget.colShopName')">
              <el-input v-model="kwShopName" :placeholder="t('otbPlan.shopTarget.phFuzzy')" clearable style="width: 160px" @keyup.enter="loadData" />
            </el-form-item>
            <el-form-item :label="t('otbPlan.shop.brand')">
              <el-select v-model="filterBrand" clearable filterable :placeholder="t('otbPlan.common.all')" style="width: 150px">
                <el-option v-for="o in brandOpts" :key="o.value" :label="o.label" :value="o.value" />
              </el-select>
            </el-form-item>
            <el-form-item v-if="selectedKey">
              <el-tag closable size="small" effect="plain" @close="selectAll">{{ selectedPath }}</el-tag>
            </el-form-item>
          </el-form>
          <div class="search-card-actions">
            <el-button v-action="'query'" type="primary" :loading="loading" @click="loadData"><el-icon><Search /></el-icon> {{ t('otbPlan.common.search') }}</el-button>
            <el-button @click="reset"><el-icon><RefreshRight /></el-icon> {{ t('otbPlan.common.reset') }}</el-button>
            <el-button v-action="'export'" @click="exportData"><el-icon><Download /></el-icon> {{ t('otbPlan.common.export') }}</el-button>
          </div>
        </div>

        <div class="table-card tabs-card">
          <div class="amount-legend">
            <span class="legend-tag legend-untaxed">{{ t('otbPlan.shopQuery.legendUntaxed') }}</span>
            <span class="legend-tag legend-taxed">{{ t('otbPlan.shopQuery.legendTaxed') }}</span>
            <span class="legend-note">{{ t('otbPlan.shopQuery.formula') }}</span>
          </div>
          <el-tabs v-model="activeTab" class="query-tabs">
            <!-- 页签 1：未税（原币） -->
            <el-tab-pane :label="t('otbPlan.shopQuery.tabUntaxed')" name="untaxed">
              <div class="table-flex">
                <el-table :data="untaxedRows" v-loading="loading" border stripe size="small" height="100%" show-summary :summary-method="untaxedSummary">
                  <el-table-column type="index" :label="t('otbPlan.common.seq')" width="60" align="center" fixed />
                  <el-table-column prop="shopid" :label="t('otbPlan.shopTarget.colShopCode')" width="110" fixed />
                  <el-table-column prop="shopname" :label="t('otbPlan.shopTarget.colShopNameCol')" width="160" show-overflow-tooltip>
                    <template #default="{ row }">{{ row.shopname || row.shoplname || '—' }}</template>
                  </el-table-column>
                  <el-table-column prop="country_name" :label="t('otbPlan.shopTarget.colCountry')" width="110" show-overflow-tooltip>
                    <template #default="{ row }">
                      <span>{{ row.country_name || t('otbPlan.shopTarget.uncategorized') }}</span>
                      <div v-if="row.country" class="code-tag">{{ row.country }}</div>
                    </template>
                  </el-table-column>
                  <el-table-column prop="region_name" :label="t('otbPlan.shopTarget.colRegion')" width="130" show-overflow-tooltip>
                    <template #default="{ row }">{{ row.region_name || t('otbPlan.shopTarget.uncategorized') }}</template>
                  </el-table-column>
                  <el-table-column prop="src_currency" :label="t('otbPlan.shopTarget.colCurrency')" width="80" align="center">
                    <template #default="{ row }">{{ row.src_currency || '—' }}</template>
                  </el-table-column>
                  <el-table-column
                    v-for="(m, i) in MONTHS" :key="m" :label="m" :prop="`m${i + 1}`"
                    width="128" align="right" label-class-name="col-untaxed"
                  >
                    <template #default="{ row }"><span class="untaxed-text">{{ fmt3(row[`m${i + 1}`]) }}</span></template>
                  </el-table-column>
                  <el-table-column :label="t('otbPlan.shopTarget.colAnnualUntaxed')" prop="annual" width="165" align="right" fixed="right" label-class-name="col-untaxed">
                    <template #default="{ row }"><b class="untaxed-text">{{ fmt3(row.annual) }}</b></template>
                  </el-table-column>
                </el-table>
              </div>
              <div class="totals">
                <span class="total-untaxed">{{ t('otbPlan.shopQuery.totalUntaxed') }}</span>
                <span v-for="(v, cur) in untaxedByCurrency" :key="cur" class="total-untaxed"><b>{{ cur }} {{ fmt3(v) }}</b></span>
                <span class="muted">　{{ t('otbPlan.shopTarget.totalShops', { n: filtered.length }) }}</span>
                <span class="totals-flow">{{ t('otbPlan.shopQuery.untaxedFlow') }}</span>
              </div>
            </el-tab-pane>

            <!-- 页签 2：含税（AED 万元） -->
            <el-tab-pane :label="t('otbPlan.shopQuery.tabTaxed')" name="taxed">
              <div class="table-flex">
                <el-table :data="taxedRows" v-loading="loading" border stripe size="small" height="100%" show-summary :summary-method="taxedSummary">
                  <el-table-column type="index" :label="t('otbPlan.common.seq')" width="60" align="center" fixed />
                  <el-table-column prop="shopid" :label="t('otbPlan.shopTarget.colShopCode')" width="110" fixed />
                  <el-table-column prop="shopname" :label="t('otbPlan.shopTarget.colShopNameCol')" width="160" show-overflow-tooltip>
                    <template #default="{ row }">{{ row.shopname || row.shoplname || '—' }}</template>
                  </el-table-column>
                  <el-table-column prop="country_name" :label="t('otbPlan.shopTarget.colCountry')" width="110" show-overflow-tooltip>
                    <template #default="{ row }">
                      <span>{{ row.country_name || t('otbPlan.shopTarget.uncategorized') }}</span>
                      <div v-if="row.country" class="code-tag">{{ row.country }}</div>
                    </template>
                  </el-table-column>
                  <el-table-column prop="region_name" :label="t('otbPlan.shopTarget.colRegion')" width="130" show-overflow-tooltip>
                    <template #default="{ row }">{{ row.region_name || t('otbPlan.shopTarget.uncategorized') }}</template>
                  </el-table-column>
                  <el-table-column prop="src_currency" :label="t('otbPlan.shopTarget.colCurrency')" width="80" align="center">
                    <template #default="{}">AED</template>
                  </el-table-column>
                  <el-table-column
                    v-for="(m, i) in MONTHS" :key="m" :label="m" :prop="`m${i + 1}`"
                    width="128" align="right" label-class-name="col-taxed"
                  >
                    <template #default="{ row }"><span class="taxed-text">{{ fmt3(row[`m${i + 1}`]) }}</span></template>
                  </el-table-column>
                  <el-table-column :label="t('otbPlan.shopQuery.colAnnualTaxed')" prop="annual" width="165" align="right" fixed="right" label-class-name="col-taxed">
                    <template #default="{ row }"><b class="taxed-text">{{ fmt3(row.annual) }}</b></template>
                  </el-table-column>
                </el-table>
              </div>
              <div class="totals">
                <span class="total-taxed">{{ t('otbPlan.shopQuery.totalTaxed') }}</span>
                <b class="total-taxed">{{ fmt3(totalTaxed) }}</b>
                <span class="muted">　{{ t('otbPlan.shopTarget.totalShops', { n: filtered.length }) }}</span>
                <span class="totals-flow">{{ t('otbPlan.shopQuery.taxedFlow') }}</span>
              </div>
            </el-tab-pane>
          </el-tabs>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, nextTick, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { Download, Search, RefreshRight, Files, ArrowLeft, ArrowRight } from '@element-plus/icons-vue'
import { otbPlanningApi, downloadBlob } from '../../../api/otbPlanning'
import { FISCAL_YEARS, MONTHS, fmt3 } from './shared'

const { t } = useI18n()

const fiscalYear = ref(FISCAL_YEARS[0])
const kwShopId = ref('')
const kwShopName = ref('')
const filterBrand = ref('')
const items = ref<any[]>([])
const loading = ref(false)
const activeTab = ref<'untaxed' | 'taxed'>('untaxed')

// ---- 左侧国家/区域树 ----
interface TreeNode { key: string; label: string; count: number; country?: string; region?: string; children?: TreeNode[] }
const treeVisible = ref(false)  // 国家 / 区域 左树默认隐藏，由边缘箭头开启
const treeFilter = ref('')
const treeRef = ref<any>(null)
const selectedKey = ref('')
const selectedCountry = ref('')
const selectedRegion = ref('')
const selectedPath = ref('')

/** 从当前财年行按 国家 → 区域 聚合出两级树（与右侧表格同一批数据） */
const treeData = computed<TreeNode[]>(() => {
  const countries = new Map<string, { label: string; count: number; regions: Map<string, { label: string; count: number }> }>()
  items.value.forEach((r) => {
    const c = String(r.country || '')
    const cl = String(r.country_name || t('otbPlan.shopTarget.uncategorized'))
    const rg = String(r.region_code || '')
    const rl = String(r.region_name || t('otbPlan.shopTarget.uncategorized'))
    if (!countries.has(c)) countries.set(c, { label: cl, count: 0, regions: new Map() })
    const node = countries.get(c)!
    node.count += 1
    if (!node.regions.has(rg)) node.regions.set(rg, { label: rl, count: 0 })
    node.regions.get(rg)!.count += 1
  })
  return [...countries].map(([c, v]) => ({
    key: `c:${c}`, label: v.label, count: v.count, country: c,
    children: [...v.regions].map(([rg, x]) => ({ key: `c:${c}|r:${rg}`, label: x.label, count: x.count, country: c, region: rg })),
  }))
})
const expandedKeys = computed(() => treeData.value.map((n) => n.key))
watch(treeFilter, (v) => treeRef.value?.filter(v))
watch(treeData, async (nodes) => {
  await nextTick()
  nodes.forEach((n) => {
    const node = treeRef.value?.getNode(n.key)
    if (node) node.expanded = true
  })
})
function filterNode(value: string, data: TreeNode): boolean {
  if (!value) return true
  return String(data.label || '').toLowerCase().includes(value.toLowerCase())
}
function onNodeClick(data: TreeNode) {
  selectedKey.value = data.key
  selectedCountry.value = String(data.country || '')
  selectedRegion.value = data.region === undefined ? '' : String(data.region)
  selectedPath.value = data.region === undefined ? data.label : `${treeData.value.find((n) => n.key === `c:${data.country}`)?.label || data.country} / ${data.label}`
}
function selectAll() {
  selectedKey.value = ''
  selectedCountry.value = ''
  selectedRegion.value = ''
  selectedPath.value = ''
  treeRef.value?.setCurrentKey(null)
}

/** 品牌下拉选项：从当前财年行按 brand / brand_name 聚合去重 */
const brandOpts = computed(() => {
  const map = new Map<string, string>()
  items.value.forEach((r) => {
    const b = String(r.brand || '')
    if (b && !map.has(b)) map.set(b, String(r.brand_name || b))
  })
  return [...map].map(([value, label]) => ({ value, label }))
})

const filtered = computed(() => {
  const id = kwShopId.value.trim().toLowerCase()      // 门店编码：精确匹配
  const name = kwShopName.value.trim().toLowerCase()  // 门店名称：模糊匹配
  return items.value.filter((r) => {
    if (selectedKey.value) {
      if (String(r.country || '') !== selectedCountry.value) return false
      if (selectedRegion.value && String(r.region_code || '') !== selectedRegion.value) return false
    }
    if (filterBrand.value && String(r.brand || '') !== filterBrand.value) return false
    if (id && String(r.shopid || '').toLowerCase() !== id) return false
    if (name
      && !String(r.shopname || '').toLowerCase().includes(name)
      && !String(r.shoplname || '').toLowerCase().includes(name)) return false
    return true
  })
})

/** 重置查询条件（保留财年），并清除左树选中 */
function reset() {
  kwShopId.value = ''
  kwShopName.value = ''
  filterBrand.value = ''
  selectAll()
}

/** 按口径展开成平表：未税取原币月份、含税取 AED 万元月份 */
function makeRows(taxed: boolean): any[] {
  return filtered.value.map((r) => {
    const vals: number[] = taxed ? (r.taxed || []) : (r.untaxed || [])
    const row: any = {
      shopid: r.shopid, shopname: r.shopname, shoplname: r.shoplname,
      country: r.country, country_name: r.country_name,
      region_name: r.region_name, src_currency: r.src_currency,
      annual: taxed ? r.annual_taxed : r.annual_untaxed,
    }
    for (let i = 1; i <= 12; i++) row[`m${i}`] = Number(vals[i - 1] ?? 0)
    return row
  })
}
const untaxedRows = computed(() => makeRows(false))
const taxedRows = computed(() => makeRows(true))

/** 汇总行：合计标签放在「门店编号」列，各月/年度求和 */
function makeSummary(label: string) {
  return ({ columns, data }: { columns: any[]; data: any[] }) => columns.map((col) => {
    const prop = String(col.property || '')
    if (prop === 'shopid') return label
    if (/^m(\d{1,2})$/.test(prop)) return fmt3(data.reduce((s, r) => s + Number(r[prop] || 0), 0))
    if (prop === 'annual') return fmt3(data.reduce((s, r) => s + Number(r.annual || 0), 0))
    return ''
  })
}
const untaxedSummary = computed(() => makeSummary(t('otbPlan.shopQuery.sumUntaxed')))
const taxedSummary = computed(() => makeSummary(t('otbPlan.shopQuery.sumTaxed')))

/** 未税跨币种不能直接相加，按币种分组给出年度合计 */
const untaxedByCurrency = computed(() => {
  const map: Record<string, number> = {}
  filtered.value.forEach((r) => {
    const cur = String(r.src_currency || '—')
    map[cur] = (map[cur] || 0) + Number(r.annual_untaxed || 0)
  })
  return map
})
/** 含税统一为 AED 万元，可直接相加 */
const totalTaxed = computed(() => filtered.value.reduce((s, r) => s + Number(r.annual_taxed || 0), 0))

async function loadData() {
  loading.value = true
  try {
    const res = await otbPlanningApi.shopTargetQueryList(fiscalYear.value)
    items.value = res.items || []
  } finally { loading.value = false }
}

async function exportData() {
  const blob = await otbPlanningApi.shopTargetQueryExport(fiscalYear.value)
  downloadBlob(blob, t('otbPlan.shopQuery.exportFileName', { y: fiscalYear.value }))
}

onMounted(loadData)
</script>

<style scoped>
.query-page { overflow: hidden; }
.muted { color: var(--el-text-color-secondary); font-size: 12px; }
.totals { padding: 8px 12px; font-size: 13px; display: flex; align-items: center; gap: 4px; flex-wrap: wrap; }
.totals-flow { margin-left: auto; color: var(--el-text-color-secondary); font-size: 12px; }

.legend-tag {
  display: inline-flex; align-items: center; gap: 5px;
  font-size: 12px; padding: 3px 9px; border-radius: 4px; line-height: 1.4;
}
.legend-tag::before { content: ''; width: 8px; height: 8px; border-radius: 2px; flex: 0 0 8px; }
.legend-untaxed { color: #0f766e; background: #f0fdfa; border: 1px solid #99f6e4; }
.legend-untaxed::before { background: #14b8a6; }
.legend-taxed { color: #b45309; background: #fffbeb; border: 1px solid #fde68a; }
.legend-taxed::before { background: #f59e0b; }
.amount-legend { padding: 8px 14px 2px; font-size: 12px; display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.legend-note { color: var(--el-text-color-secondary); margin-left: auto; }

/* 左右分栏：左树可折叠且与右侧查询框同高，右侧 查询区 + 页签卡片 纵向排列 */
.target-split { flex: 1; min-height: 0; display: flex; gap: 10px; position: relative; }
.right-pane { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 12px; min-height: 0; }
.tree-pane {
  width: 240px; flex: 0 0 240px; display: flex; flex-direction: column;
  background: var(--fa-surface, #fff); border: 1px solid var(--fa-border, #e6e8ec);
  border-radius: 6px; box-shadow: var(--fa-shadow-card); overflow: hidden;
}
.tree-head {
  height: 38px; flex: 0 0 38px; display: flex; align-items: center; justify-content: space-between;
  padding: 0 10px; font-weight: 600; font-size: 13px;
  border-bottom: 1px solid var(--fa-border, #e6e8ec);
}
.tree-toggle { cursor: pointer; display: inline-flex; align-items: center; justify-content: center; width: 24px; height: 24px; border-radius: 4px; color: var(--el-text-color-secondary); }
.tree-toggle:hover { color: var(--el-color-primary); background: var(--el-fill-color-light); }
.tree-open-handle {
  position: absolute; left: 0; top: 50%; transform: translateY(-50%); z-index: 5;
  width: 18px; height: 44px; display: inline-flex; align-items: center; justify-content: center;
  border: 1px solid var(--fa-border, #e6e8ec); border-left: none; border-radius: 0 4px 4px 0;
  background: var(--fa-surface, #fff); color: var(--el-text-color-secondary); cursor: pointer;
  box-shadow: var(--fa-shadow-card);
}
.tree-open-handle:hover { color: var(--el-color-primary); }
.tree-search { padding: 8px; }
.tree-body { flex: 1; min-height: 0; overflow: auto; padding: 0 4px 8px; }
.tree-all {
  display: flex; align-items: center; gap: 6px; padding: 6px 10px; border-radius: 4px;
  font-size: 13px; cursor: pointer; margin-bottom: 2px;
}
.tree-all:hover, .tree-all.active { background: var(--el-fill-color-light); color: var(--el-color-primary); }
.tree-count, .tree-node-count { margin-left: auto; font-size: 11px; color: var(--el-text-color-secondary); }
.tree-node { display: flex; align-items: center; gap: 6px; width: 100%; padding-right: 6px; font-size: 13px; }
.tree-node-label { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.tree-empty { text-align: center; color: var(--el-text-color-secondary); font-size: 12px; padding: 16px 0; }
.code-tag { font-size: 11px; color: var(--el-text-color-secondary); }

/* 页签卡片占满剩余高度，内部表格独立滚动 */
.tabs-card { flex: 1; min-height: 0; display: flex; flex-direction: column; }
.query-tabs { flex: 1; min-height: 0; display: flex; flex-direction: column; }
:deep(.query-tabs .el-tabs__header) { margin: 0; }
:deep(.query-tabs .el-tabs__content) { flex: 1; min-height: 0; overflow: hidden; }
:deep(.query-tabs .el-tab-pane) { height: 100%; display: flex; flex-direction: column; }
.table-flex { flex: 1; min-height: 0; overflow: hidden; }

:deep(.el-table__header th.col-untaxed) { background: #f0fdfa !important; color: #0f766e; font-weight: 600; }
:deep(.el-table__header th.col-taxed) { background: #fffbeb !important; color: #b45309; font-weight: 600; }
.untaxed-text { color: #0f766e; }
.taxed-text { color: #b45309; }
.total-untaxed { color: #0f766e; }
.total-taxed { color: #b45309; }
:deep(.el-table__footer td) { background: #f8fafc !important; }
:deep(.el-table__footer .cell) { font-weight: 600; }
</style>
