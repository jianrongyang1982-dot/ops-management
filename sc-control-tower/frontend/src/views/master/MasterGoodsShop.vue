<template>
  <div class="master-split">
    <!-- 左：类别树（查询条件） -->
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

    <!-- 右：查询 + 合并表格 -->
    <div class="master-detail-pane">
      <div class="search-card">
        <el-form @submit.prevent>
          <div class="search-grid">
            <el-form-item :label="t('master.goodsCode')">
              <el-input v-model="gdcodeKw" :placeholder="t('master.goodsCodeHint')" clearable @keyup.enter="loadData" />
            </el-form-item>
            <el-form-item :label="t('master.barcodeData')">
              <el-input v-model="barcodeKw" :placeholder="t('master.barcodeDataHint')" clearable @keyup.enter="loadData" />
            </el-form-item>
            <el-form-item :label="t('master.vendorCode')">
              <el-input v-model="vendercodeKw" :placeholder="t('master.vendorCodeHint')" clearable @keyup.enter="loadData" />
            </el-form-item>
            <el-form-item :label="t('master.country')">
              <el-select v-model="countryKw" clearable filterable :placeholder="t('master.all')">
                <el-option v-for="o in countryOpts" :key="o.value" :label="o.label" :value="o.value" />
              </el-select>
            </el-form-item>
            <el-form-item :label="t('master.shopType')">
              <el-select v-model="shoptypeKw" clearable filterable :placeholder="t('master.all')">
                <el-option v-for="o in shoptypeOpts" :key="o.value" :label="o.label" :value="o.value" />
              </el-select>
            </el-form-item>
          </div>
        </el-form>
        <div class="search-card-actions">
          <el-button v-action="'/master/goods-shop:export'" :loading="exporting" @click="exportCsv"><el-icon><Download /></el-icon> {{ t('common.export') }}</el-button>
          <el-button @click="reset"><el-icon><RefreshRight /></el-icon> {{ t('master.reset') }}</el-button>
          <el-button v-action="'/master/goods-shop:query'" type="primary" @click="loadData"><el-icon><Search /></el-icon> {{ t('master.search') }}</el-button>
        </div>
      </div>

      <div class="table-card">
        <div class="table-toolbar">
          <div class="table-toolbar-left">
            <span class="master-readonly-tip"><el-icon><Lock /></el-icon> {{ t('master.readOnly') }}</span>
            <el-tag v-if="catNode" closable size="small" @close="selectAll">{{ catPath }}</el-tag>
            <el-tooltip :content="t('master.statusDiffTip')" placement="top">
              <el-tag v-if="diffCount" type="danger" effect="plain" size="small">
                <el-icon><WarningFilled /></el-icon> {{ t('master.statusDiffCount') }}: {{ diffCount }}
              </el-tag>
            </el-tooltip>
          </div>
          <div class="table-toolbar-right">
            <el-tooltip :content="t('common.refresh')" placement="top">
              <span class="table-toolbar-icon" @click="loadData"><el-icon><Refresh /></el-icon></span>
            </el-tooltip>
          </div>
        </div>
        <div class="table-flex">
          <el-table
            :data="flatRows"
            v-loading="loading"
            border
            size="small"
            height="100%"
            row-key="_rid"
            :span-method="spanMethod"
            :cell-class-name="cellClassName"
            :row-class-name="rowClassName"
          >
            <el-table-column prop="seq" :label="t('master.index')" width="60" align="center" />
            <el-table-column prop="gdcode" :label="t('master.goodsCode')" min-width="110" show-overflow-tooltip />
            <el-table-column prop="gdname" :label="t('master.goodsName')" min-width="220" show-overflow-tooltip />
            <el-table-column prop="gdbarcode" :label="t('master.barcodeData')" min-width="150" show-overflow-tooltip />
            <el-table-column prop="vendercode" :label="t('master.vendorCode')" min-width="110" show-overflow-tooltip />
            <el-table-column prop="vendername" :label="t('master.vendorName')" min-width="180" show-overflow-tooltip />
            <el-table-column prop="default_text" :label="t('master.defaultVendor')" width="100" align="center" />
            <el-table-column prop="country_name" :label="t('master.country')" min-width="110" show-overflow-tooltip />
            <el-table-column prop="region_name" :label="t('master.region')" min-width="130" show-overflow-tooltip />
            <el-table-column prop="shoptype_name" :label="t('master.shopType')" min-width="150">
              <template #default="{ row }">
                <span>{{ row.shoptype_name }}</span>
                <el-tag v-if="row.status_diff" type="danger" size="small" effect="dark" style="margin-left:4px">
                  {{ t('master.statusDiffMark') }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="shopLabel" :label="t('master.storeInfo')" min-width="200">
              <template #default="{ row }">
                <span>{{ row.shopLabel }}</span>
                <el-tag v-if="row.store_conflict" type="danger" size="small" effect="plain" style="margin-left:4px">
                  {{ t('master.statusDiffMark') }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="status_name" :label="t('master.bizStatus')" min-width="150" show-overflow-tooltip />
          </el-table>
        </div>
        <div class="pager">
          <el-pagination
            v-model:current-page="page" v-model:page-size="pageSize"
            :total="total" :page-sizes="[10, 20, 50, 100]"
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
import { Search, Refresh, RefreshRight, Lock, Folder, Files, Download, WarningFilled } from '@element-plus/icons-vue'
import api from '../../api'
import { downloadCsv, stamp } from '../../utils/export'

const { t } = useI18n()

interface TreeNode { id: string; name: string; parent_id: string; count?: number; children?: TreeNode[] }
interface Store { shopid: string; shopname: string; goodsstatus: any; status_name: string; status_conflict?: boolean }
interface Format { shoptype: string; shoptype_name: string; status_diff: boolean; store_count: number; stores: Store[] }
interface Region { region_code: string; region_name: string; store_count: number; formats: Format[] }
interface Country { country: string; country_name: string; store_count: number; regions: Region[] }
interface GsItem {
  gdid: string; venderid: string; gdcode: string; gdname: string; gdbarcode: string;
  vendercode: string; vendername: string; default_text: string; store_count: number;
  has_status_diff: boolean; countries: Country[];
}

const flatRows = ref<any[]>([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(10)
const gdcodeKw = ref('')
const barcodeKw = ref('')
const vendercodeKw = ref('')
const countryKw = ref('')
const shoptypeKw = ref('')
const loading = ref(false)
const exporting = ref(false)
const diffCount = ref(0)

// 国家 / 机构业态 下拉字典
const countryOpts = ref<{ value: string; label: string }[]>([])
const shoptypeOpts = ref<{ value: string; label: string }[]>([])

async function loadLookups() {
  try {
    const res: any = await api.get('/master-data/goods-shop/lookups')
    const lk = res.lookups || {}
    countryOpts.value = lk.countries || []
    shoptypeOpts.value = lk.shoptypes || []
  } catch { countryOpts.value = []; shoptypeOpts.value = [] }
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
  if (node && node.childNodes && node.childNodes.length) node.expanded = true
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

/** 展平为表格行，并为合并单元格预计算 span（商品×供应商 -> 国家 -> 区域 -> 业态 -> 门店） */
function flatten(items: GsItem[]) {
  const rows: any[] = []
  const seqBase = (page.value - 1) * pageSize.value
  items.forEach((it, idx) => {
    const itemRowSpan = it.countries.reduce(
      (acc, c) => acc + c.regions.reduce(
        (a2, r) => a2 + r.formats.reduce((a3, f) => a3 + f.stores.length, 0), 0), 0,
    )
    let itemFirst = true
    it.countries.forEach((c) => {
      const countryRowSpan = c.regions.reduce(
        (a2, r) => a2 + r.formats.reduce((a3, f) => a3 + f.stores.length, 0), 0)
      let countryFirst = true
      c.regions.forEach((r) => {
        const regionRowSpan = r.formats.reduce((a3, f) => a3 + f.stores.length, 0)
        let regionFirst = true
        r.formats.forEach((f) => {
          const formatRowSpan = f.stores.length
          let formatFirst = true
          f.stores.forEach((s) => {
            const row: any = {
              _rid: `${it.gdid}-${it.venderid}-${c.country}-${r.region_code}-${f.shoptype}-${s.shopid}`,
              seq: itemFirst ? seqBase + idx + 1 : '',
              gdcode: it.gdcode,
              gdname: it.gdname,
              gdbarcode: it.gdbarcode,
              vendercode: it.vendercode,
              vendername: it.vendername,
              default_text: it.default_text,
              country_name: c.country_name,
              region_name: r.region_name,
              shoptype_name: f.shoptype_name,
              shopLabel: `${s.shopid} ${s.shopname}`.trim(),
              status_name: s.status_name,
              status_diff: f.status_diff,
              store_conflict: !!s.status_conflict,
              has_status_diff: it.has_status_diff,
              _span: {
                seq: itemFirst ? [itemRowSpan, 1] : [0, 0],
                gdcode: itemFirst ? [itemRowSpan, 1] : [0, 0],
                gdname: itemFirst ? [itemRowSpan, 1] : [0, 0],
                gdbarcode: itemFirst ? [itemRowSpan, 1] : [0, 0],
                vendercode: itemFirst ? [itemRowSpan, 1] : [0, 0],
                vendername: itemFirst ? [itemRowSpan, 1] : [0, 0],
                default_text: itemFirst ? [itemRowSpan, 1] : [0, 0],
                country_name: countryFirst ? [countryRowSpan, 1] : [0, 0],
                region_name: regionFirst ? [regionRowSpan, 1] : [0, 0],
                shoptype_name: formatFirst ? [formatRowSpan, 1] : [0, 0],
              },
            }
            rows.push(row)
            itemFirst = false
            countryFirst = false
            regionFirst = false
            formatFirst = false
          })
        })
      })
    })
  })
  return rows
}

// 列顺序 -> 需要合并的字段
const SPAN_KEYS = ['seq', 'gdcode', 'gdname', 'gdbarcode', 'vendercode', 'vendername', 'default_text', 'country_name', 'region_name', 'shoptype_name']

function spanMethod({ row, columnIndex }: any) {
  const key = SPAN_KEYS[columnIndex]
  if (!key || !row._span) return [1, 1]
  return row._span[key] || [1, 1]
}

function cellClassName({ row, column }: any) {
  if (!row.status_diff && !row.store_conflict) return ''
  if (['shoptype_name', 'shopLabel', 'status_name'].includes(column.property)) return 'cell-status-diff'
  return ''
}

function rowClassName({ row }: any) {
  return row.has_status_diff ? 'row-has-diff' : ''
}

function buildPayload(p: number, ps: number) {
  return {
    pageNo: p,
    pageSize: ps,
    gdcode: gdcodeKw.value.trim(),
    barcode: barcodeKw.value.trim(),
    vendercode: vendercodeKw.value.trim(),
    country: countryKw.value || '',
    shoptype: shoptypeKw.value || '',
    cat_node: catNode.value ? catNode.value.id : '',
  }
}

async function loadData() {
  loading.value = true
  try {
    const res: any = await api.post('/master-data/goods-shop/query', buildPayload(page.value, pageSize.value))
    if (!res || res.returncode !== '0') throw new Error(res?.error || 'query failed')
    const data = res.data || {}
    total.value = data.total || 0
    const items: GsItem[] = data.items || []
    flatRows.value = flatten(items)
    diffCount.value = items.filter((i) => i.has_status_diff).length
  } catch (e) {
    flatRows.value = []; total.value = 0; diffCount.value = 0
  } finally { loading.value = false }
}

async function exportCsv() {
  exporting.value = true
  try {
    const all: GsItem[] = []
    const ps = 100
    let p = 1
    for (;;) {
      const res: any = await api.post('/master-data/goods-shop/query', buildPayload(p, ps))
      if (!res || res.returncode !== '0') break
      const items: GsItem[] = res.data?.items || []
      all.push(...items)
      if (all.length >= (res.data?.total || 0) || !items.length) break
      p += 1
    }
    const header = [
      t('master.index'), t('master.goodsCode'), t('master.goodsName'), t('master.barcodeData'),
      t('master.vendorCode'), t('master.vendorName'), t('master.defaultVendor'),
      t('master.country'), t('master.region'), t('master.shopType'), t('master.storeInfo'), t('master.bizStatus'),
    ]
    const data: (string | number)[][] = []
    let seq = 0
    all.forEach((it) => {
      seq += 1
      it.countries.forEach((c) => {
        c.regions.forEach((r) => {
          r.formats.forEach((f) => {
            f.stores.forEach((s) => {
              data.push([
                seq, it.gdcode, it.gdname, it.gdbarcode, it.vendercode, it.vendername,
                it.default_text, c.country_name, r.region_name, f.shoptype_name,
                `${s.shopid} ${s.shopname}`.trim(), s.status_name,
              ])
            })
          })
        })
      })
    })
    downloadCsv(`goods_shop_${stamp()}.csv`, header, data)
  } catch (e: any) {
    ElMessage.error((t('common.exportFailed') || '') + (e?.message || ''))
  } finally {
    exporting.value = false
  }
}

function reset() {
  gdcodeKw.value = ''
  barcodeKw.value = ''
  vendercodeKw.value = ''
  countryKw.value = ''
  shoptypeKw.value = ''
  page.value = 1
  loadData()
}

onMounted(() => { loadLookups(); loadTree(); loadData() })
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

.search-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px 16px; }
.search-grid :deep(.el-form-item) { display: flex; flex-direction: row; align-items: center; margin-bottom: 0; }
.search-grid :deep(.el-form-item__label) {
  width: 90px !important; flex: 0 0 90px; text-align: right; padding: 0 8px 0 0;
  line-height: 32px; font-size: 12px; color: var(--fa-text-3, #6b7280);
}
.search-grid :deep(.el-form-item__content) { flex: 1; min-width: 0; }
.search-grid :deep(.el-input), .search-grid :deep(.el-select) { width: 100%; }
@media (max-width: 1400px) { .search-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }

/* 状态差异高亮 */
:deep(.cell-status-diff) { background: #fef0f0 !important; color: #d03050; font-weight: 600; }
:deep(.row-has-diff td) { background: #fffafa; }
</style>
