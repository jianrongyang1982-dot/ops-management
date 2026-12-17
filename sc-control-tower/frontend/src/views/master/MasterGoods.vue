<template>
  <div class="master-split">
    <!-- 左：类别树（可作为查询条件） -->
    <div class="master-tree-pane">
      <div class="master-pane-head">
        <span>{{ t('master.categoryTree') }}</span>
        <el-tooltip :content="t('common.refresh')" placement="top">
          <span class="table-toolbar-icon" @click="loadTree"><el-icon><Refresh /></el-icon></span>
        </el-tooltip>
      </div>
      <div class="master-tree-search">
        <el-input v-model="treeFilter" :placeholder="t('master.filterCategories')" clearable size="small">
          <template #prefix><el-icon><Search /></el-icon></template>
        </el-input>
      </div>
      <div class="master-tree-body" v-loading="treeLoading">
        <div class="master-tree-item" :class="{ active: !catNode }" @click="selectAll">
          <el-icon><Files /></el-icon><span>{{ t('master.all') }}</span>
        </div>
        <el-tree
          ref="treeRef"
          :data="treeData"
          :props="treeProps"
          node-key="id"
          :filter-node-method="filterNode"
          highlight-current
          @node-click="onNodeClick"
        >
          <template #default="{ data }">
            <span class="master-tree-node">
              <el-icon><Folder /></el-icon>
              <span class="tree-node-label" :title="data.name">{{ data.name }}</span>
              <span v-if="data.count" class="tree-node-count">{{ data.count }}</span>
            </span>
          </template>
        </el-tree>
        <div v-if="!treeData.length && !treeLoading" class="master-tree-empty">{{ t('master.noData') }}</div>
      </div>
    </div>

    <!-- 右：商品列表 + 详情 -->
    <div class="master-detail-pane">
      <div class="search-card">
        <el-form @submit.prevent>
          <div class="search-grid">
          <el-form-item :label="t('master.keyword')">
            <el-input v-model="keyword" :placeholder="t('master.goodsHint')" clearable @keyup.enter="loadData" />
          </el-form-item>
          <el-form-item :label="t('master.barcode')">
            <el-input v-model="barcodeKw" :placeholder="t('master.barcodeHint')" clearable @keyup.enter="loadData" />
          </el-form-item>
          <el-form-item :label="t('master.goodsBrand')">
            <el-select v-model="filterBrand" clearable filterable :placeholder="t('master.all')">
              <el-option v-for="o in brandOpts" :key="o.value" :label="o.label" :value="o.value" />
            </el-select>
          </el-form-item>
          <el-form-item :label="t('master.subBrand')">
            <el-input v-model="subBrandKw" :placeholder="t('master.subBrandHint')" clearable @keyup.enter="loadData">
              <template #append>
                <el-button :icon="Search" @click="openSubBrand" />
              </template>
            </el-input>
          </el-form-item>
          <el-form-item :label="t('master.goodsStatus')">
            <el-select v-model="filterStatus" clearable :placeholder="t('master.all')">
              <el-option v-for="o in statusOpts" :key="o.value" :label="o.label" :value="o.value" />
            </el-select>
          </el-form-item>
          <el-form-item :label="t('master.styleNo')">
            <el-input v-model="styleNoKw" :placeholder="t('master.styleNoHint')" clearable @keyup.enter="loadData" />
          </el-form-item>
          <el-form-item :label="t('master.colorNo')">
            <el-input v-model="colorNoKw" :placeholder="t('master.colorNoHint')" clearable @keyup.enter="loadData" />
          </el-form-item>
          </div>
        </el-form>
        <div class="search-card-actions">
          <el-button v-action="'export'" :loading="exporting" @click="exportCsv"><el-icon><Download /></el-icon> {{ t('common.export') }}</el-button>
          <el-button @click="reset"><el-icon><RefreshRight /></el-icon> {{ t('master.reset') }}</el-button>
          <el-button v-action="'query'" type="primary" @click="loadData"><el-icon><Search /></el-icon> {{ t('master.search') }}</el-button>
        </div>
      </div>

      <div class="table-card">
        <div class="table-toolbar">
          <div class="table-toolbar-left">
            <span class="master-readonly-tip"><el-icon><Lock /></el-icon> {{ t('master.readOnly') }}</span>
            <el-tag v-if="catNode" closable size="small" @close="selectAll">{{ catPath }}</el-tag>
          </div>
          <div class="table-toolbar-right">
            <el-tooltip :content="t('common.refresh')" placement="top">
              <span class="table-toolbar-icon" @click="loadData"><el-icon><Refresh /></el-icon></span>
            </el-tooltip>
          </div>
        </div>
        <div class="table-flex">
          <el-table :data="rows" v-loading="loading" border stripe size="small" height="100%">
            <el-table-column type="index" :label="t('master.index')" width="55" align="center" />
            <el-table-column
              v-for="c in columns" :key="c.field" :prop="c.field" :label="colLabel(c)"
              :min-width="130" show-overflow-tooltip sortable
            >
              <template #default="{ row }">{{ displayValue(c.field, row[c.field], c.format) }}</template>
            </el-table-column>
            <el-table-column :label="t('master.action')" width="90" align="center" fixed="right">
              <template #default="{ row }">
                <el-button v-action="'view'" link type="primary" size="small" @click="openDetail(row)">{{ t('master.view') }}</el-button>
              </template>
            </el-table-column>
          </el-table>
        </div>
        <div class="pager">
          <el-pagination
            v-model:current-page="page" v-model:page-size="pageSize"
            :total="total" :page-sizes="[20, 50, 100, 200]"
            layout="total, sizes, prev, pager, next, jumper"
            @size-change="loadData" @current-change="loadData"
          />
        </div>
      </div>
    </div>

    <!-- 商品详情：多标签，全只读 -->
    <el-drawer v-model="detailVisible" :title="t('master.goodsDetail')" size="70%">
      <div v-if="detailRow">
        <el-tabs v-model="activeTab">
          <el-tab-pane :label="t('master.basicInfo')" name="basic">
            <div class="master-detail-grid">
              <div v-for="c in columns" :key="c.field" class="master-detail-item">
                <div class="master-detail-label">{{ colLabel(c) }}</div>
                <div class="master-detail-value">{{ displayValue(c.field, detailRow[c.field], c.format) }}</div>
              </div>
            </div>
          </el-tab-pane>
          <el-tab-pane :label="t('master.barcodeInfo')" name="barcode">
            <div class="master-readonly-tip" style="margin-bottom:8px">
              <el-icon><Lock /></el-icon> {{ t('master.readOnly') }}
            </div>
            <el-table :data="barcodeRows" v-loading="barcodeLoading" border stripe size="small" max-height="60vh">
              <el-table-column type="index" :label="t('master.index')" width="55" align="center" />
              <el-table-column
                v-for="c in barcodeColumns" :key="c.field" :prop="c.field" :label="colLabel(c)"
                :min-width="120" show-overflow-tooltip
              />
              <el-empty v-if="!barcodeColumns.length" :description="t('master.noData')" />
            </el-table>
          </el-tab-pane>
        </el-tabs>
      </div>
      <el-empty v-else :description="t('master.noData')" />
    </el-drawer>

    <!-- 子品牌搜索选择弹框（同时支持在查询框手工录入编码） -->
    <el-dialog v-model="subBrandDialogVisible" :title="t('master.subBrandDialogTitle')" width="560px" append-to-body>
      <el-input v-model="subBrandSearch" :placeholder="t('master.subBrandSearchHint')" clearable style="margin-bottom:10px">
        <template #prefix><el-icon><Search /></el-icon></template>
      </el-input>
      <el-table :data="subBrandFiltered" height="360" border stripe size="small" highlight-current-row @row-click="pickSubBrand">
        <el-table-column prop="value" :label="t('master.subBrandCodeCol')" width="170" />
        <el-table-column prop="label" :label="t('master.subBrandNameCol')" show-overflow-tooltip />
        <el-table-column :label="t('master.action')" width="80" align="center">
          <template #default="{ row }">
            <el-button link type="primary" size="small" @click.stop="pickSubBrand(row)">{{ t('master.choose') }}</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, nextTick, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage } from 'element-plus'
import { Search, Refresh, RefreshRight, Lock, Folder, Files, Download } from '@element-plus/icons-vue'
import api from '../../api'
import { queryMaster, ConditionBuilder } from '../../api/masterQuery'
import { downloadCsv, collectAllPages, stamp } from '../../utils/export'

const { t, te } = useI18n()

/** 列名国际化：后端字段名 -> master.fields 词条，缺失时回退后端 label */
function colLabel(c: Column): string {
  const key = 'master.fields.' + String(c.field || '').toLowerCase()
  return te(key) ? t(key) : (c.label || c.field)
}

interface Column { field: string; label: string; type: string; key: string, table?: string, format?: string }
interface TreeNode { id: string; name: string; parent_id: string; count?: number; children?: TreeNode[] }

const columns = ref<Column[]>([])
const rows = ref<any[]>([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(50)
const keyword = ref('')
const barcodeKw = ref('')
const filterBrand = ref('')
const filterStatus = ref('')
const subBrandKw = ref('')
const styleNoKw = ref('')
const colorNoKw = ref('')
const subBrandDialogVisible = ref(false)
const subBrandSearch = ref('')
const loading = ref(false)
const exporting = ref(false)

const detailVisible = ref(false)
const detailRow = ref<any>(null)
const activeTab = ref('basic')
const barcodeColumns = ref<Column[]>([])
const barcodeRows = ref<any[]>([])
const barcodeLoading = ref(false)

// goods 与 barcode 的关联字段候选（按真实表结构智能匹配）
const barcodeLinkField = ref('')

// 编码 -> 名称 字典（品牌、商品状态）
const lookups = ref<Record<string, Record<string, string>>>({})

interface Option { value: string; label: string }

/** 把字典转成下拉选项 */
function toOpts(field: string): Option[] {
  const map = lookups.value[field] || {}
  return Object.entries(map).map(([value, label]) => ({ value, label }))
}

const brandOpts = computed<Option[]>(() => toOpts('brandid'))
const statusOpts = computed<Option[]>(() => toOpts('gdstatus'))
// 子品牌字典（greenlabel -> 名称），用于弹框搜索选择
const subBrandOpts = computed<Option[]>(() => toOpts('greenlabel'))
const subBrandFiltered = computed<Option[]>(() => {
  const kw = subBrandSearch.value.trim().toLowerCase()
  if (!kw) return subBrandOpts.value
  return subBrandOpts.value.filter(
    (o) => o.value.toLowerCase().includes(kw) || String(o.label).toLowerCase().includes(kw),
  )
})

/** 打开子品牌搜索弹框 */
function openSubBrand() {
  subBrandSearch.value = ''
  subBrandDialogVisible.value = true
}

/** 选中子品牌：回填编码到查询框（也允许直接手工录入编码） */
function pickSubBrand(row: any) {
  if (row && row.value !== undefined) subBrandKw.value = String(row.value)
  subBrandDialogVisible.value = false
}

/** 把编码值按字典转换为显示名称；format=date 时只保留日期部分 */
function displayValue(field: string, val: any, format?: string): string {
  if (val === null || val === undefined || val === '') return '—'
  if (format === 'date') return String(val).slice(0, 10)
  const map = lookups.value[field]
  if (map) {
    const hit = map[String(val)]
    if (hit) return hit
  }
  return String(val)
}

async function loadLookups() {
  try {
    const res: any = await api.get('/master-data/goods/lookups')
    lookups.value = res.lookups || {}
  } catch { lookups.value = {} }
}

// 左侧类别树
const tree = ref<TreeNode[]>([])
const treeFilter = ref('')
const treeLoading = ref(false)
const treeRef = ref<any>(null)
const catNode = ref<TreeNode | null>(null)
const catPath = ref('')
const treeProps = { children: 'children', label: 'name' }

const treeData = computed(() => buildTree(tree.value))
watch(treeFilter, (v) => treeRef.value?.filter(v))

function buildTree(list: TreeNode[]): TreeNode[] {
  const map = new Map<string, TreeNode>()
  list.forEach((n) => map.set(n.id, { ...n, children: [] }))
  const roots: TreeNode[] = []
  list.forEach((n) => {
    const node = map.get(n.id)!
    if (n.parent_id && map.has(n.parent_id)) map.get(n.parent_id)!.children!.push(node)
    else roots.push(node)
  })
  const clean = (nodes: TreeNode[]): TreeNode[] =>
    nodes.map((n) => {
      if (n.children && !n.children.length) delete n.children
      else if (n.children) clean(n.children)
      return n
    })
  return clean(roots)
}

function filterNode(value: string, data: TreeNode) {
  if (!value) return true
  return data.name.toLowerCase().includes(value.toLowerCase()) || data.id.includes(value)
}

/** 递归拼接树节点路径 */
function nodePath(node: any): string {
  const parts: string[] = []
  let cur = node
  while (cur && cur.data) {
    if (cur.data.name) parts.unshift(cur.data.name)
    cur = cur.parent
  }
  return parts.join(' / ')
}

async function loadTree() {
  treeLoading.value = true
  try {
    const res: any = await api.get('/master-data/category/tree', { params: { with_goods_count: 1 } })
    tree.value = res.items || []
    await nextTick()
    // 默认只展开一级，二级及以下按需点开
    treeData.value.forEach((n) => {
      const node = treeRef.value?.getNode(n.id)
      if (node) node.expanded = true
    })
  } catch { tree.value = [] }
  finally { treeLoading.value = false }
}

function onNodeClick(data: TreeNode, node: any) {
  catNode.value = data
  catPath.value = nodePath(node)
  // 选中节点后自动展开其下一级
  if (node && node.childNodes && node.childNodes.length) {
    node.expanded = true
  }
  page.value = 1
  loadData()
}

function selectAll() {
  catNode.value = null
  catPath.value = ''
  treeRef.value?.setCurrentKey(null)
  page.value = 1
  loadData()
}

async function loadColumns() {
  try {
    const res: any = await api.get('/master-data/goods/columns')
    columns.value = res.columns || []
  } catch { columns.value = [] }
}

/** 组装查询条件（查询与导出共用） */
function buildCondition() {
  const cond = new ConditionBuilder()
  cond.add('keyword', 'eq', keyword.value.trim())
  // goods 表的条码字段为 gdbarcode，后端按此字段做模糊匹配
  cond.add('barcode_kw', 'eq', barcodeKw.value.trim())
  cond.add('greenlabel_kw', 'eq', subBrandKw.value.trim())
  cond.add('style_no_kw', 'eq', styleNoKw.value.trim())
  cond.add('color_no_kw', 'eq', colorNoKw.value.trim())
  cond.addFilters({ brandid: filterBrand.value, gdstatus: filterStatus.value })
  if (catNode.value) cond.add('cat_node', 'tree', catNode.value.id)
  return cond.build()
}

async function loadData() {
  loading.value = true
  try {
    const res = await queryMaster('goods', page.value, pageSize.value, buildCondition())
    rows.value = res.pageData
    total.value = res.total
    if (!columns.value.length && res.columns.length) columns.value = res.columns
  } catch { rows.value = []; total.value = 0 }
  finally { loading.value = false }
}

async function exportCsv() {
  exporting.value = true
  try {
    const all = await collectAllPages<any>(async (p, ps) => {
      const r = await queryMaster('goods', p, ps, buildCondition())
      return { items: r.pageData, total: r.total }
    }, 500)
    const header = columns.value.map((c) => colLabel(c))
    const data = all.map((row) => columns.value.map((c) => displayValue(c.field, row[c.field], c.format)))
    downloadCsv(`goods_${stamp()}.csv`, header, data)
  } catch (e: any) {
    ElMessage.error((t('common.exportFailed') || '') + (e?.message || ''))
  } finally {
    exporting.value = false
  }
}

async function loadBarcodeCols() {
  try {
    const res: any = await api.get('/master-data/barcode/columns')
    barcodeColumns.value = res.columns || []
    const goodsFields = new Set(columns.value.map((c) => c.field.toLowerCase()))
    barcodeLinkField.value = (res.columns || [])
      .map((c: Column) => c.field)
      .find((f: string) => goodsFields.has(f.toLowerCase())) || ''
  } catch { barcodeColumns.value = [] }
}

async function loadBarcode(row: any) {
  barcodeLoading.value = true
  try {
    const cond = new ConditionBuilder()
    if (barcodeLinkField.value && row[barcodeLinkField.value] !== undefined) {
      cond.add(barcodeLinkField.value, 'exact', row[barcodeLinkField.value])
    }
    const res = await queryMaster('barcode', 1, 200, cond.build())
    barcodeRows.value = res.pageData
    if (!barcodeColumns.value.length && res.columns.length) barcodeColumns.value = res.columns
  } catch { barcodeRows.value = [] }
  finally { barcodeLoading.value = false }
}

function openDetail(row: any) {
  detailRow.value = row
  activeTab.value = 'basic'
  detailVisible.value = true
  loadBarcode(row)
}

function reset() {
  keyword.value = ''
  barcodeKw.value = ''
  filterBrand.value = ''
  filterStatus.value = ''
  subBrandKw.value = ''
  styleNoKw.value = ''
  colorNoKw.value = ''
  page.value = 1
  loadData()
}

onMounted(() => { loadColumns().then(loadBarcodeCols); loadLookups(); loadTree(); loadData() })
</script>

<style scoped>
.master-split { display: flex; gap: 12px; height: 100%; min-height: 0; }
.master-tree-pane {
  width: 260px; flex-shrink: 0; display: flex; flex-direction: column;
  background: var(--fa-surface, #fff); border-radius: var(--fa-radius-xs, 6px);
  border: 1px solid var(--fa-border, #e6e8ec); overflow: hidden;
}
.master-pane-head {
  height: 40px; display: flex; align-items: center; justify-content: space-between;
  padding: 0 12px; font-weight: 600; font-size: 13px; border-bottom: 1px solid var(--fa-border, #e6e8ec);
}
.master-tree-search { padding: 8px; }
.master-tree-body { flex: 1; min-height: 0; overflow-y: auto; padding: 0 8px 8px; }
.master-tree-item {
  display: flex; align-items: center; gap: 6px; padding: 7px 8px; border-radius: 4px;
  cursor: pointer; font-size: 13px; color: var(--fa-text-2, #4b5563); white-space: nowrap;
}
.master-tree-item:hover { background: var(--fa-surface-2, #fafbfc); }
.master-tree-item.active { background: #ecf5ff; color: var(--el-color-primary); font-weight: 600; }
.master-tree-empty { text-align: center; color: var(--fa-text-3, #6b7280); font-size: 12px; padding: 20px 0; }
.master-tree-body :deep(.el-tree) { background: transparent; font-size: 13px; }
.master-tree-body :deep(.el-tree-node__content) { height: 30px; border-radius: 4px; }
.master-tree-body :deep(.el-tree-node__content:hover) { background: var(--fa-surface-2, #fafbfc); }
.master-tree-body :deep(.el-tree-node.is-current > .el-tree-node__content) {
  background: #ecf5ff; color: var(--el-color-primary); font-weight: 600;
}
.master-tree-node { display: flex; align-items: center; gap: 5px; font-size: 13px; min-width: 0; width: 100%; }
.tree-node-label { flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.tree-node-count {
  flex-shrink: 0; font-size: 11px; color: var(--fa-text-3, #6b7280);
  background: var(--fa-surface-2, #f3f4f6); border-radius: 8px; padding: 0 6px; margin-right: 4px;
}

.master-detail-pane { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 12px; }
.master-detail-pane .table-card { flex: 1; min-height: 0; display: flex; flex-direction: column; }
.master-readonly-tip { display: inline-flex; align-items: center; gap: 4px; font-size: 12px; color: var(--fa-text-3, #6b7280); }
.master-detail-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px 20px; padding-top: 8px; }
.master-detail-item { border-bottom: 1px solid var(--fa-border-subtle, #eef0f3); padding-bottom: 8px; }
.master-detail-label { font-size: 12px; color: var(--fa-text-3, #6b7280); margin-bottom: 4px; }
.master-detail-value { font-size: 13px; color: var(--fa-text-1, #111827); word-break: break-all; }

/* 查询区：4 列等宽网格，覆盖全局 input/select 固定宽度，确保逐列对齐 */
.search-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 8px 16px;
}
.search-grid :deep(.el-form-item) {
  display: flex;
  flex-direction: row;
  align-items: center;
  margin-bottom: 0;
}
.search-grid :deep(.el-form-item__label) {
  width: 90px !important;
  flex: 0 0 90px;
  text-align: right;
  padding: 0 8px 0 0;
  line-height: 32px;
  font-size: 12px;
  color: var(--fa-text-3, #6b7280);
}
.search-grid :deep(.el-form-item__content) { flex: 1; min-width: 0; }
.search-grid :deep(.el-input),
.search-grid :deep(.el-select),
.search-grid :deep(.el-date-editor) { width: 100%; }
@media (max-width: 1400px) { .search-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
</style>
