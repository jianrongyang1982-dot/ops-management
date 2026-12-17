<template>
  <div class="list-page">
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
            <el-icon><Files /></el-icon><span>{{ t('otbPlan.common.all') }}</span><span class="tree-count">{{ rows.length }}</span>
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

      <!-- 右：查询区 + 门店销售目标明细 -->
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
            <el-form-item :label="t('otbPlan.common.status')">
              <el-select v-model="filterStatus" clearable :placeholder="t('otbPlan.common.all')" style="width: 120px">
                <el-option :label="t('otbPlan.shopTarget.unconfirmed')" value="draft" />
                <el-option :label="t('otbPlan.shopTarget.confirmed')" value="confirmed" />
              </el-select>
            </el-form-item>
          </el-form>
          <div class="search-card-actions">
            <el-button v-action="'query'" type="primary" :loading="loading" @click="loadData"><el-icon><Search /></el-icon> {{ t('otbPlan.common.search') }}</el-button>
            <el-button @click="reset"><el-icon><RefreshRight /></el-icon> {{ t('otbPlan.common.reset') }}</el-button>
            <el-button @click="loadData"><el-icon><Refresh /></el-icon> {{ t('otbPlan.common.refresh') }}</el-button>
          </div>
        </div>

        <div class="table-card">
        <div class="table-toolbar">
          <div class="table-toolbar-left">
            <el-button v-action="'import_untaxed'" type="primary" @click="openImport"><el-icon><Upload /></el-icon> {{ t('otbPlan.shopTarget.importUntaxed') }}</el-button>
            <el-button v-action="'export'" @click="exportData"><el-icon><Download /></el-icon> {{ t('otbPlan.common.export') }}</el-button>
            <el-button v-action="'confirm'" type="success" :loading="acting" @click="confirmAll"><el-icon><Select /></el-icon> {{ t('otbPlan.common.confirm') }}</el-button>
            <el-button v-action="'gen_country'" type="warning" :loading="acting" @click="toCountry"><el-icon><Promotion /></el-icon> {{ t('otbPlan.shopTarget.genCountry') }}</el-button>
            <el-tag v-if="selectedKey" closable size="small" effect="plain" @close="selectAll">{{ selectedPath }}</el-tag>
          </div>
          <div class="table-toolbar-right">
            <span class="legend-tag legend-untaxed">{{ t('otbPlan.shopTarget.legendUntaxed') }}</span>
          </div>
        </div>

        <div class="amount-legend">
          <span class="legend-note">{{ t('otbPlan.shopTarget.note') }}</span>
        </div>

        <div class="table-flex">
          <el-table :data="filtered" v-loading="loading" border stripe size="small" height="100%" show-summary :summary-method="summaryMethod">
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
            <!-- 每月仅未税原币；导入后金额只读，不可修改（需调整请重新导入） -->
            <el-table-column
              v-for="(m, i) in MONTHS" :key="m" :label="m" :prop="`m${i + 1}`"
              width="128" align="right" label-class-name="col-untaxed"
            >
              <template #default="{ row }"><span class="untaxed-text">{{ fmt3(row[`m${i + 1}`]) }}</span></template>
            </el-table-column>
            <el-table-column :label="t('otbPlan.shopTarget.colAnnualUntaxed')" prop="annual_untaxed" width="165" align="right" fixed="right" label-class-name="col-untaxed">
              <template #default="{ row }"><b class="untaxed-text">{{ fmt3(annualUntaxed(row)) }}</b></template>
            </el-table-column>
            <el-table-column prop="status" :label="t('otbPlan.common.status')" width="100" align="center" fixed="right">
              <template #default="{ row }">
                <el-tag size="small" :type="row.status === 'confirmed' ? 'success' : 'warning'">
                  {{ row.status === 'confirmed' ? t('otbPlan.shopTarget.confirmed') : t('otbPlan.shopTarget.unconfirmed') }}
                </el-tag>
              </template>
            </el-table-column>
          </el-table>
        </div>

        <div class="totals">
          <span class="total-untaxed">{{ t('otbPlan.shopTarget.totalUntaxed') }}</span>
          <span v-for="(v, cur) in untaxedByCurrency" :key="cur" class="total-untaxed"><b>{{ cur }} {{ fmt3(v) }}</b></span>
          <span class="muted">　{{ t('otbPlan.shopTarget.totalShops', { n: filtered.length }) }}</span>
          <span class="totals-flow">{{ t('otbPlan.shopTarget.flow') }}</span>
        </div>
      </div>
      </div>
    </div>

    <el-dialog v-model="importVisible" :title="t('otbPlan.shopTarget.importTitle')" width="560px">
      <div class="import-tip">
        {{ t('otbPlan.shopTarget.importTip1') }}<br />
        {{ t('otbPlan.shopTarget.importTip2') }}
      </div>
      <el-upload drag :auto-upload="false" :limit="1" accept=".xlsx,.xlsm" :on-change="onFileChange" :file-list="[]">
        <el-icon class="el-icon--upload"><UploadFilled /></el-icon>
        <div class="el-upload__text">{{ t('otbPlan.common.uploadDrag') }} <em>{{ t('otbPlan.common.uploadClick') }}</em></div>
      </el-upload>
      <template #footer>
        <el-button @click="importVisible = false">{{ t('otbPlan.common.cancel') }}</el-button>
        <el-button v-action="'start_import'" type="primary" :loading="importing" @click="submitImport">{{ t('otbPlan.common.startImport') }}</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, nextTick, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Refresh, RefreshRight, Upload, Download, Select, Promotion, UploadFilled, Search, Files, ArrowLeft, ArrowRight } from '@element-plus/icons-vue'
import { otbPlanningApi, downloadBlob } from '../../../api/otbPlanning'
import { FISCAL_YEARS, MONTHS, fmt3, rawFile } from './shared'

const { t } = useI18n()

const fiscalYear = ref(FISCAL_YEARS[0])
const kwShopId = ref('')
const kwShopName = ref('')
const filterBrand = ref('')
const filterStatus = ref('')
const rows = ref<any[]>([])
const loading = ref(false)
const acting = ref(false)
const importing = ref(false)
const importVisible = ref(false)
const importFile = ref<File | null>(null)

// ---- 左侧国家/区域树 ----
interface TreeNode { key: string; label: string; count: number; country?: string; region?: string; children?: TreeNode[] }
const treeVisible = ref(false)  // 国家 / 区域 左树默认隐藏，由边缘箭头开启
const treeFilter = ref('')
const treeRef = ref<any>(null)
const selectedKey = ref('')
const selectedCountry = ref('')
const selectedRegion = ref('')
const selectedPath = ref('')

/** 从当前财年的目标行按 国家 → 区域 聚合出两级树（与右侧表格同一批数据） */
const treeData = computed<TreeNode[]>(() => {
  const countries = new Map<string, { label: string; count: number; regions: Map<string, { label: string; count: number }> }>()
  rows.value.forEach((r) => {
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
// 数据是异步加载的，default-expanded-keys 只在初始化生效，需手动展开国家层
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
  rows.value.forEach((r) => {
    const b = String(r.brand || '')
    if (b && !map.has(b)) map.set(b, String(r.brand_name || b))
  })
  return [...map].map(([value, label]) => ({ value, label }))
})

const filtered = computed(() => {
  const id = kwShopId.value.trim().toLowerCase()      // 门店编码：精确匹配
  const name = kwShopName.value.trim().toLowerCase()  // 门店名称：模糊匹配
  return rows.value.filter((r) => {
    if (selectedKey.value) {
      if (String(r.country || '') !== selectedCountry.value) return false
      if (selectedRegion.value && String(r.region_code || '') !== selectedRegion.value) return false
    }
    if (filterBrand.value && String(r.brand || '') !== filterBrand.value) return false
    if (filterStatus.value && String(r.status || '') !== filterStatus.value) return false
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
  filterStatus.value = ''
  selectAll()
}

/** 单店年度未税额（原币）= 12 个月未税之和 */
function annualUntaxed(row: any): number {
  let sum = 0
  for (let i = 1; i <= 12; i++) sum += Number(row[`m${i}`] || 0)
  return sum
}

/** 表格底部汇总行：每月未税合计、年度未税合计（不含税） */
function summaryMethod({ columns, data }: { columns: any[]; data: any[] }) {
  return columns.map((col) => {
    const prop = String(col.property || '')
    // 合计标签放在「门店编号」列，与 fixed 列重排无关
    if (prop === 'shopid') return t('otbPlan.shopTarget.subtotal')
    if (/^m(\d{1,2})$/.test(prop)) return fmt3(data.reduce((s, r) => s + Number(r[prop] || 0), 0))
    if (prop === 'annual_untaxed') return fmt3(data.reduce((s, r) => s + annualUntaxed(r), 0))
    return ''
  })
}

/** 未税金额跨币种不能直接相加，合计按币种分组展示 */
const untaxedByCurrency = computed(() => {
  const map: Record<string, number> = {}
  filtered.value.forEach((r) => {
    const cur = String(r.src_currency || '—')
    map[cur] = (map[cur] || 0) + annualUntaxed(r)
  })
  return map
})

async function loadData() {
  loading.value = true
  try {
    const res = await otbPlanningApi.shopTargetList(fiscalYear.value)
    rows.value = res.items || []
  } finally { loading.value = false }
}

function openImport() {
  importFile.value = null
  importVisible.value = true
}

function onFileChange(file: any) {
  importFile.value = rawFile(file)
}

async function submitImport() {
  if (!importFile.value) { ElMessage.warning(t('otbPlan.shopTarget.msgFile')); return }
  importing.value = true
  try {
    const res = await otbPlanningApi.shopTargetImport(importFile.value, fiscalYear.value)
    ElMessage.success(t('otbPlan.shopTarget.importOk', { n: res.imported }))
    importVisible.value = false
    await loadData()
  } finally { importing.value = false }
}

async function exportData() {
  const blob = await otbPlanningApi.shopTargetExport(fiscalYear.value)
  downloadBlob(blob, t('otbPlan.shopTarget.exportFileName', { y: fiscalYear.value }))
}

async function confirmAll() {
  await ElMessageBox.confirm(t('otbPlan.shopTarget.confirmAllMsg', { year: fiscalYear.value }), t('otbPlan.common.tip'), { type: 'warning' })
  acting.value = true
  try {
    const res = await otbPlanningApi.shopTargetConfirm(fiscalYear.value)
    ElMessage.success(t('otbPlan.shopTarget.confirmOk', { n: res.confirmed }))
    await loadData()
  } finally { acting.value = false }
}

async function toCountry() {
  await ElMessageBox.confirm(t('otbPlan.shopTarget.toCountryMsg'), t('otbPlan.common.tip'), { type: 'warning' })
  acting.value = true
  try {
    const res = await otbPlanningApi.salesFromShops(fiscalYear.value)
    ElMessage.success(t('otbPlan.shopTarget.toCountryOk', { n: res.countries, c: res.created }))
  } finally { acting.value = false }
}

onMounted(loadData)
</script>

<style scoped>
.muted { color: var(--el-text-color-secondary); font-size: 12px; }
.totals { padding: 8px 12px; border-top: 1px solid var(--el-border-color-lighter); font-size: 13px; display: flex; align-items: center; gap: 4px; }
.totals-flow { margin-left: auto; color: var(--el-text-color-secondary); font-size: 12px; }
.import-tip { font-size: 12px; color: var(--el-text-color-secondary); line-height: 1.8; margin-bottom: 10px; }

.legend-tag {
  display: inline-flex; align-items: center; gap: 5px;
  font-size: 12px; padding: 3px 9px; border-radius: 4px; line-height: 1.4;
}
.legend-tag::before { content: ''; width: 8px; height: 8px; border-radius: 2px; flex: 0 0 8px; }
.legend-untaxed { color: #0f766e; background: #f0fdfa; border: 1px solid #99f6e4; }
.legend-untaxed::before { background: #14b8a6; }
.amount-legend { padding: 6px 2px 8px; font-size: 12px; }
.legend-note { color: var(--el-text-color-secondary); }

/* 左右分栏：左树可折叠且与右侧查询框同高，右侧 查询区 + 表格 纵向排列 */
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

:deep(.el-table__header th.col-untaxed) { background: #f0fdfa !important; color: #0f766e; font-weight: 600; }
:deep(.el-table__header th.col-untaxed .cell) { color: inherit; }
.untaxed-text { color: #0f766e; }
.total-untaxed { color: #0f766e; }
:deep(.el-table__footer td) { background: #f8fafc !important; }
:deep(.el-table__footer .cell) { color: #0f766e; font-weight: 600; }
</style>
