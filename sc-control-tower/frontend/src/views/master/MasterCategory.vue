<template>
  <div class="master-split">
    <!-- 左：类别树 -->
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
        <el-tree
          :data="treeData" :props="treeProps" node-key="id"
          :filter-node-method="filterNode" ref="treeRef"
          highlight-current @node-click="onNodeClick"
        >
          <template #default="{ data }">
            <span class="master-tree-node">
              <el-icon><Folder /></el-icon>
              <span>{{ data.name }}</span>
              <span class="master-tree-id">{{ data.id }}</span>
            </span>
          </template>
        </el-tree>
        <div v-if="!treeData.length && !treeLoading" class="master-tree-empty">{{ t('master.noData') }}</div>
      </div>
    </div>

    <!-- 右：类别表格 -->
    <div class="master-detail-pane">
      <div class="search-card">
        <el-form @submit.prevent>
          <div class="search-grid">
            <el-form-item :label="t('master.categoryCode')">
              <el-input v-model="codeKw" :placeholder="t('master.categoryCodeHint')" clearable @keyup.enter="loadData" />
            </el-form-item>
            <el-form-item :label="t('master.categoryName')">
              <el-input v-model="nameKw" :placeholder="t('master.categoryNameHint')" clearable @keyup.enter="loadData" />
            </el-form-item>
            <el-form-item :label="t('master.categoryStatus')">
              <el-select v-model="filterStatus" clearable :placeholder="t('master.all')">
                <el-option v-for="o in statusOpts" :key="o.value" :label="o.label" :value="o.value" />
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
            <span v-if="selectedNode" class="master-group-tag">{{ selectedNode.name }}</span>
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
              :min-width="120" show-overflow-tooltip sortable
            >
              <template #default="{ row }">{{ displayValue(c.field, row[c.field], c.format) }}</template>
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
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, nextTick, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage } from 'element-plus'
import { Search, Refresh, RefreshRight, Folder, Lock, Download } from '@element-plus/icons-vue'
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
interface TreeNode { id: string; name: string; parent_id: string; children?: TreeNode[] }

const columns = ref<Column[]>([])
const rows = ref<any[]>([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(50)
const codeKw = ref('')
const nameKw = ref('')
const filterStatus = ref('')
const loading = ref(false)
const exporting = ref(false)

/** 类别状态选项（CATEGORYSTATUS：0 正常品类 / 1 待淘汰品类 / 2 待清理品类） */
const statusOpts = computed(() => [
  { value: '0', label: t('master.catStatusNormal') },
  { value: '1', label: t('master.catStatusEliminating') },
  { value: '2', label: t('master.catStatusClearing') },
])

/** 类别状态编码 -> 显示名（未知值原样返回） */
function statusLabel(v: any): string {
  const hit = statusOpts.value.find((o) => o.value === String(v))
  return hit ? hit.label : String(v)
}

/** 表格取值：状态列转名称，format=date 只保留日期部分 */
function displayValue(field: string, val: any, format?: string): string {
  if (val === null || val === undefined || val === '') return '—'
  if (format === 'date') return String(val).slice(0, 10)
  if (String(field).toLowerCase() === 'categorystatus') return statusLabel(val)
  return String(val)
}

const tree = ref<TreeNode[]>([])
const treeFilter = ref('')
const treeLoading = ref(false)
const selectedNode = ref<TreeNode | null>(null)
const treeRef = ref<any>(null)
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

function onNodeClick(data: TreeNode, node: any) {
  selectedNode.value = data
  // 选中节点后自动展开其下一级（二级→三级、三级→四级）
  if (node && node.childNodes && node.childNodes.length) {
    node.expanded = true
  }
  page.value = 1
  loadData()
}

async function loadColumns() {
  try {
    const res: any = await api.get('/master-data/category/columns')
    columns.value = res.columns || []
  } catch { columns.value = [] }
}

async function loadTree() {
  treeLoading.value = true
  try {
    const res: any = await api.get('/master-data/category/tree')
    tree.value = res.items || []
    await nextTick()
    // 默认只展开第一级：可见第一级与第二级，第三级需人工点击第二级才展开
    treeData.value.forEach((n) => {
      const node = treeRef.value?.getNode(n.id)
      if (node) node.expanded = true
    })
  } catch { tree.value = [] }
  finally { treeLoading.value = false }
}

/** 组装查询条件（查询与导出共用） */
function buildCondition() {
  const cond = new ConditionBuilder()
  // 类别编码 / 类别名称 分离搜索（后端 code_kw / name_kw 走 LIKE 模糊匹配）
  cond.add('code_kw', 'eq', codeKw.value.trim())
  cond.add('name_kw', 'eq', nameKw.value.trim())
  // 类别状态（真实表字段 categorystatus 精确匹配）
  cond.add('categorystatus', 'exact', filterStatus.value)
  // 点击树节点时显示该节点及其所有子孙类别
  if (selectedNode.value) cond.add('cat_node', 'tree', selectedNode.value.id)
  return cond.build()
}

async function loadData() {
  loading.value = true
  try {
    const res = await queryMaster('category', page.value, pageSize.value, buildCondition())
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
      const r = await queryMaster('category', p, ps, buildCondition())
      return { items: r.pageData, total: r.total }
    }, 500)
    const header = columns.value.map((c) => colLabel(c))
    const data = all.map((row) => columns.value.map((c) => displayValue(c.field, row[c.field], c.format)))
    downloadCsv(`category_${stamp()}.csv`, header, data)
  } catch (e: any) {
    ElMessage.error((t('common.exportFailed') || '') + (e?.message || ''))
  } finally {
    exporting.value = false
  }
}

function reset() {
  codeKw.value = ''
  nameKw.value = ''
  filterStatus.value = ''
  selectedNode.value = null
  page.value = 1
  loadData()
}

onMounted(() => {
  loadColumns()
  loadTree()
  loadData()
})
</script>

<style scoped>
.master-split { display: flex; gap: 12px; height: 100%; min-height: 0; }
.master-tree-pane {
  width: 280px; flex-shrink: 0; display: flex; flex-direction: column;
  background: var(--fa-surface, #fff); border-radius: var(--fa-radius-xs, 6px);
  border: 1px solid var(--fa-border, #e6e8ec); overflow: hidden;
}
.master-pane-head {
  height: 40px; display: flex; align-items: center; justify-content: space-between;
  padding: 0 12px; font-weight: 600; font-size: 13px; border-bottom: 1px solid var(--fa-border, #e6e8ec);
}
.master-tree-search { padding: 8px; }
.master-tree-body { flex: 1; min-height: 0; overflow-y: auto; padding: 0 8px 8px; }
.master-tree-node { display: inline-flex; align-items: center; gap: 5px; font-size: 13px; }
.master-tree-id { margin-left: 6px; font-size: 11px; color: var(--fa-text-3, #6b7280); font-family: var(--font-mono); }
.master-tree-empty { text-align: center; color: var(--fa-text-3, #6b7280); font-size: 12px; padding: 20px 0; }
.master-detail-pane { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 12px; }
.master-readonly-tip { display: inline-flex; align-items: center; gap: 4px; font-size: 12px; color: var(--fa-text-3, #6b7280); }
.master-group-tag { font-size: 12px; padding: 2px 8px; border-radius: 10px; background: #ecf5ff; color: var(--el-color-primary); }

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
