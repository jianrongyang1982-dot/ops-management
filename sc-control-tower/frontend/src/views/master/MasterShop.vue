<template>
  <div class="master-split">
    <!-- 左：国家 → 城市 两级树 -->
    <div class="master-tree-pane">
      <div class="master-pane-head">
        <span>{{ t('master.countries') }}</span>
        <el-tooltip :content="t('common.refresh')" placement="top">
          <span class="table-toolbar-icon" @click="loadTree"><el-icon><Refresh /></el-icon></span>
        </el-tooltip>
      </div>
      <!-- 数据分块：门店 / 配送中心 -->
      <div class="master-scope-switch">
        <span
          class="scope-btn" :class="{ active: scope === 'shop' }"
          @click="setScope('shop')"
        >{{ t('master.scopeShop') }}</span>
        <span
          class="scope-btn" :class="{ active: scope === 'dc' }"
          @click="setScope('dc')"
        >{{ t('master.scopeDc') }}</span>
      </div>
      <div class="master-tree-search">
        <el-input v-model="treeFilter" :placeholder="t('master.filterCountries')" clearable size="small">
          <template #prefix><el-icon><Search /></el-icon></template>
        </el-input>
      </div>
      <div class="master-tree-body" v-loading="treeLoading">
        <div
          class="master-tree-item"
          :class="{ active: !selectedNode }"
          @click="selectAll"
        >
          <el-icon><Files /></el-icon><span>{{ t('master.all') }}</span>
          <span class="master-tree-count">{{ allTotal }}</span>
        </div>
        <el-tree
          ref="treeRef"
          :data="treeData"
          node-key="key"
          :props="{ label: 'label', children: 'children' }"
          :filter-node-method="filterNode"
          highlight-current
          :expand-on-click-node="false"
          @node-click="onNodeClick"
        >
          <template #default="{ data }">
            <span class="tree-node" :class="{ 'is-city': !!data.children }">
              <span class="tree-node-label" :title="data.label">{{ data.label }}</span>
              <span class="tree-node-count">{{ data.count }}</span>
            </span>
          </template>
        </el-tree>
        <div v-if="!treeData.length && !treeLoading" class="master-tree-empty">{{ t('master.noData') }}</div>
      </div>
    </div>

    <!-- 右：门店列表 + 详情 -->
    <div class="master-detail-pane">
      <div class="search-card">
        <el-form @submit.prevent>
          <div class="search-grid">
            <el-form-item :label="t('master.shopCode')">
              <el-input v-model="codeKw" :placeholder="t('master.shopCodeHint')" clearable @keyup.enter="loadData" />
            </el-form-item>
            <el-form-item :label="t('master.shopName')">
              <el-input v-model="nameKw" :placeholder="t('master.shopNameHint')" clearable @keyup.enter="loadData" />
            </el-form-item>
            <el-form-item :label="t('master.companyName')">
              <el-select v-model="filterCompany" clearable filterable :placeholder="t('master.all')">
                <el-option v-for="o in companyOpts" :key="o.value" :label="o.label" :value="o.value" />
              </el-select>
            </el-form-item>
            <el-form-item :label="t('master.shopBrand')">
              <el-select v-model="filterBrand" clearable :placeholder="t('master.all')">
                <el-option v-for="o in brandOpts" :key="o.value" :label="o.label" :value="o.value" />
              </el-select>
            </el-form-item>
            <el-form-item :label="t('master.shopStatus')">
              <el-select v-model="filterStatus" clearable :placeholder="t('master.all')">
                <el-option v-for="o in statusOpts" :key="o.value" :label="o.label" :value="o.value" />
              </el-select>
            </el-form-item>
            <el-form-item :label="t('master.shopClass')">
              <el-select v-model="filterClass" clearable :placeholder="t('master.all')">
                <el-option v-for="o in classOpts" :key="o.value" :label="o.label" :value="o.value" />
              </el-select>
            </el-form-item>
            <el-form-item :label="t('master.shopLevel')">
              <el-select v-model="filterLevel" clearable :placeholder="t('master.all')">
                <el-option v-for="o in levelOpts" :key="o.value" :label="o.label" :value="o.value" />
              </el-select>
            </el-form-item>
            <el-form-item :label="t('master.tradeArea')">
              <el-select v-model="filterArea" clearable :placeholder="t('master.all')">
                <el-option v-for="o in areaOpts" :key="o.value" :label="o.label" :value="o.value" />
              </el-select>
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
            <el-tag v-if="selectedNode" closable size="small" @close="selectAll">
              {{ selectedPath }}
            </el-tag>
          </div>
          <div class="table-toolbar-right">
            <el-tooltip :content="t('common.refresh')" placement="top">
              <span class="table-toolbar-icon" @click="loadData"><el-icon><Refresh /></el-icon></span>
            </el-tooltip>
          </div>
        </div>
        <div class="table-flex">
          <el-table :data="rows" v-loading="loading" border stripe size="small" height="100%" highlight-current-row
                    @row-click="openDetail">
            <el-table-column type="index" :label="t('master.index')" width="55" align="center" />
            <el-table-column
              v-for="c in columns" :key="c.field" :prop="c.field" :label="colLabel(c)"
              :min-width="120" show-overflow-tooltip sortable
            >
              <template #default="{ row }">{{ displayValue(c.field, row[c.field], c.format) }}</template>
            </el-table-column>
            <el-table-column :label="t('master.action')" width="90" align="center" fixed="right">
              <template #default="{ row }">
                <el-button v-action="'view'" link type="primary" size="small" @click.stop="openDetail(row)">{{ t('master.view') }}</el-button>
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

    <!-- 门店详情抽屉 -->
    <el-drawer v-model="detailVisible" :title="t('master.shopDetail')" size="55%">
      <div v-if="detailRow" class="master-detail-grid">
        <div v-for="c in columns" :key="c.field" class="master-detail-item">
          <div class="master-detail-label">{{ colLabel(c) }}</div>
          <div class="master-detail-value">{{ displayValue(c.field, detailRow[c.field], c.format) }}</div>
        </div>
      </div>
      <el-empty v-else :description="t('master.noData')" />
    </el-drawer>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, nextTick, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage } from 'element-plus'
import { Search, Refresh, RefreshRight, Files, Lock, Download } from '@element-plus/icons-vue'
import api from '../../api'
import { queryMaster, ConditionBuilder } from '../../api/masterQuery'
import { downloadCsv, collectAllPages, stamp } from '../../utils/export'

const { t, te } = useI18n()

/** 列名国际化：后端字段名 -> master.fields 词条，缺失时回退后端 label */
function colLabel(c: Column): string {
  const key = 'master.fields.' + String(c.field || '').toLowerCase()
  return te(key) ? t(key) : (c.label || c.field)
}

interface Column { field: string; label: string; type: string; key: string; format?: string }
interface TreeNode { key: string; value: string; label: string; count: number; children?: TreeNode[] }

const columns = ref<Column[]>([])
const rows = ref<any[]>([])
const total = ref(0)
const allTotal = ref(0)
const page = ref(1)
const pageSize = ref(50)
const codeKw = ref('')
const nameKw = ref('')
const filterCompany = ref('')
const filterBrand = ref('')
const filterStatus = ref('')
const filterClass = ref('')
const filterLevel = ref('')
const filterArea = ref('')
const loading = ref(false)
const exporting = ref(false)

const treeRef = ref<any>(null)
const treeData = ref<TreeNode[]>([])
const treeFilter = ref('')
const treeLoading = ref(false)
const selectedNode = ref<TreeNode | null>(null)
const selectedPath = ref('')
// 数据分块：shop=门店（国家→城市→品牌）/ dc=配送中心（仅国家）
const scope = ref<'shop' | 'dc'>('shop')

const detailVisible = ref(false)
const detailRow = ref<any>(null)

// 编码 -> 名称 字典（门店等级/店型/品牌/业态/状态/商圈/国家/城市）
const lookups = ref<Record<string, Record<string, string>>>({})

interface Option { value: string; label: string }

/** 把字典转成下拉选项 */
function toOpts(field: string): Option[] {
  const map = lookups.value[field] || {}
  return Object.entries(map).map(([value, label]) => ({ value, label }))
}

const brandOpts = computed<Option[]>(() => toOpts('brand'))
const statusOpts = computed<Option[]>(() => toOpts('shopstatus'))
const classOpts = computed<Option[]>(() => toOpts('shopclass'))
const levelOpts = computed<Option[]>(() => toOpts('shoplevel'))
const companyOpts = computed<Option[]>(() => toOpts('company'))
const areaOpts = computed<Option[]>(() => toOpts('commercecircle'))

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

watch(treeFilter, (v) => { treeRef.value?.filter(v) })

function filterNode(value: string, data: any) {
  if (!value) return true
  return String(data.label || '').toLowerCase().includes(value.toLowerCase())
}

async function loadColumns() {
  try {
    const res: any = await api.get('/master-data/shop/columns')
    columns.value = res.columns || []
  } catch { columns.value = [] }
}

async function loadLookups() {
  try {
    const res: any = await api.get('/master-data/shop/lookups')
    lookups.value = res.lookups || {}
  } catch { lookups.value = {} }
}

async function loadTree() {
  treeLoading.value = true
  try {
    const res: any = await api.get('/master-data/shop/tree', { params: { scope: scope.value } })
    treeData.value = res.items || []
    allTotal.value = treeData.value.reduce((s, n) => s + (n.count || 0), 0)
    await nextTick()
    // 默认只展开一级（国家），城市与品牌折叠
    treeData.value.forEach((n) => {
      const node = treeRef.value?.getNode(n.key)
      if (node) node.expanded = true
    })
  } catch { treeData.value = []; allTotal.value = 0 }
  finally { treeLoading.value = false }
}

/** 组装查询条件（查询与导出共用） */
function buildCondition() {
  const cond = new ConditionBuilder()
  // scope 不是表字段，走参数名分支（后端按 shop/dc 追加机构类型过滤）
  cond.add('scope', 'eq', scope.value)
  cond.add('code_kw', 'eq', codeKw.value.trim())
  cond.add('name_kw', 'eq', nameKw.value.trim())
  // 公司名称：值取 payshopid，后端展开为 shop.entname 别名集合过滤
  cond.add('company', 'eq', filterCompany.value)
  cond.addFilters({
    brand: filterBrand.value,
    shopstatus: filterStatus.value,
    shopclass: filterClass.value,
    shoplevel: filterLevel.value,
    commercecircle: filterArea.value,
  })
  // node_key：左侧机构树节点（国家/城市/品牌），后端按前缀展开
  if (selectedNode.value) cond.add('node_key', 'tree', selectedNode.value.key)
  return cond.build()
}

async function loadData() {
  loading.value = true
  try {
    const res = await queryMaster('shop', page.value, pageSize.value, buildCondition())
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
      const r = await queryMaster('shop', p, ps, buildCondition())
      return { items: r.pageData, total: r.total }
    }, 500)
    const header = columns.value.map((c) => colLabel(c))
    const data = all.map((row) => columns.value.map((c) => displayValue(c.field, row[c.field], c.format)))
    downloadCsv(`shop_${stamp()}.csv`, header, data)
  } catch (e: any) {
    ElMessage.error((t('common.exportFailed') || '') + (e?.message || ''))
  } finally {
    exporting.value = false
  }
}

/** 递归拼接树节点路径（国家 / 城市 / 品牌） */
function nodePath(node: any): string {
  const parts: string[] = []
  let cur = node
  while (cur && cur.data) {
    if (cur.data.label) parts.unshift(cur.data.label)
    cur = cur.parent
  }
  return parts.join(' / ')
}

function onNodeClick(data: TreeNode, node: any) {
  selectedNode.value = data
  selectedPath.value = nodePath(node)
  page.value = 1
  loadData()
}

function setScope(s: 'shop' | 'dc') {
  if (scope.value === s) return
  scope.value = s
  selectedNode.value = null
  selectedPath.value = ''
  treeRef.value?.setCurrentKey(null)
  page.value = 1
  loadTree()
  loadData()
}

function selectAll() {
  selectedNode.value = null
  selectedPath.value = ''
  treeRef.value?.setCurrentKey(null)
  page.value = 1
  loadData()
}

function reset() {
  codeKw.value = ''
  nameKw.value = ''
  filterCompany.value = ''
  filterBrand.value = ''
  filterStatus.value = ''
  filterClass.value = ''
  filterLevel.value = ''
  filterArea.value = ''
  page.value = 1
  loadData()
}

function openDetail(row: any) {
  detailRow.value = row
  detailVisible.value = true
}

onMounted(() => {
  loadColumns()
  loadLookups()
  loadTree()
  loadData()
})
</script>

<style scoped>
.master-split { display: flex; gap: 12px; height: 100%; min-height: 0; }
.master-tree-pane {
  width: 250px; flex-shrink: 0; display: flex; flex-direction: column;
  background: var(--fa-surface, #fff); border-radius: var(--fa-radius-xs, 6px);
  border: 1px solid var(--fa-border, #e6e8ec); overflow: hidden;
}
.master-pane-head {
  height: 40px; display: flex; align-items: center; justify-content: space-between;
  padding: 0 12px; font-weight: 600; font-size: 13px; border-bottom: 1px solid var(--fa-border, #e6e8ec);
}
.master-tree-search { padding: 8px; }

/* 数据分块切换：门店 / 配送中心 */
.master-scope-switch { display: flex; gap: 4px; padding: 8px 8px 0; }
.scope-btn {
  /* 用 flex 居中：父容器 align-items 默认 stretch 会把按钮拉成等高，
     仅靠 text-align:center 只能水平居中，文字会贴在两行按钮的顶部 */
  flex: 1; display: flex; align-items: center; justify-content: center;
  padding: 5px 8px; font-size: 12.5px; line-height: 1.25;
  border: 1px solid var(--fa-border, #e6e8ec); border-radius: 4px;
  cursor: pointer; color: var(--fa-text-2, #4b5563); user-select: none;
  text-align: center; transition: all .15s;
}
.scope-btn:hover { border-color: var(--el-color-primary); color: var(--el-color-primary); }
.scope-btn.active {
  background: var(--el-color-primary); border-color: var(--el-color-primary);
  color: #fff; font-weight: 600;
}
.master-tree-body { flex: 1; min-height: 0; overflow-y: auto; padding: 0 8px 8px; }
.master-tree-item {
  display: flex; align-items: center; gap: 6px; padding: 7px 8px; border-radius: 4px;
  cursor: pointer; font-size: 13px; color: var(--fa-text-2, #4b5563); white-space: nowrap;
}
.master-tree-item:hover { background: var(--fa-surface-2, #fafbfc); }
.master-tree-item.active { background: #ecf5ff; color: var(--el-color-primary); font-weight: 600; }
.master-tree-item > span:nth-child(2) { flex: 1; overflow: hidden; text-overflow: ellipsis; }
.master-tree-count { font-size: 11px; color: var(--fa-text-3, #6b7280); flex-shrink: 0; }
.master-tree-empty { text-align: center; color: var(--fa-text-3, #6b7280); font-size: 12px; padding: 20px 0; }

/* el-tree 紧凑化，贴合列表风格 */
.master-tree-body :deep(.el-tree) { background: transparent; font-size: 13px; }
.master-tree-body :deep(.el-tree-node__content) { height: 30px; border-radius: 4px; }
.master-tree-body :deep(.el-tree-node__content:hover) { background: var(--fa-surface-2, #fafbfc); }
.master-tree-body :deep(.el-tree-node.is-current > .el-tree-node__content) {
  background: #ecf5ff; color: var(--el-color-primary); font-weight: 600;
}
.tree-node { display: flex; align-items: center; gap: 6px; width: 100%; padding-right: 4px; min-width: 0; }
.tree-node-label { flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.tree-node-count { font-size: 11px; color: var(--fa-text-3, #6b7280); flex-shrink: 0; }
.tree-node.is-city .tree-node-label { font-size: 12.5px; }

.master-detail-pane { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 12px; }
.master-readonly-tip {
  display: inline-flex; align-items: center; gap: 4px; font-size: 12px; color: var(--fa-text-3, #6b7280);
}
.master-detail-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px 20px; }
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
