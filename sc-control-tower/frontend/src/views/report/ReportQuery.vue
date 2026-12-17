<template>
  <div :class="code === 'inventory' ? 'master-split' : 'list-page'">
    <!-- 左侧：类别树 / 品牌列表 选项卡（默认收起，通用可折叠侧栏） -->
    <CollapsibleSidePanel v-if="code === 'inventory'" v-model:open="leftOpen" :width="260">
      <el-tabs v-model="leftTab" class="master-left-tabs" size="small">
        <el-tab-pane :label="t('report.categoryTree')" name="category">
          <div class="master-tree-toolbar">
            <el-tooltip :content="t('common.refresh')" placement="top">
              <span class="table-toolbar-icon" @click="loadCategoryTree"><el-icon><Refresh /></el-icon></span>
            </el-tooltip>
          </div>
          <div class="master-tree-search">
            <el-input v-model="treeFilter" :placeholder="t('report.filterCategories')" clearable size="small">
              <template #prefix><el-icon><Search /></el-icon></template>
            </el-input>
          </div>
          <div class="master-tree-body" v-loading="treeLoading">
            <div class="master-tree-item" :class="{ active: !selectedCat }" @click="selectAllCat">
              <el-icon><Files /></el-icon><span>{{ t('report.allCategories') }}</span>
            </div>
            <el-tree
              ref="treeRef" :data="categoryTree" node-key="key"
              :props="{ label: 'name', children: 'children' }"
              :filter-node-method="filterTreeNode"
              highlight-current :expand-on-click-node="false"
              @node-click="onCatClick"
            >
              <template #default="{ data }">
                <span class="tree-node">
                  <span class="tree-node-label" :title="data.name">{{ data.name }}</span>
                  <span class="tree-node-code">{{ data.code }}</span>
                </span>
              </template>
            </el-tree>
            <div v-if="!categoryTree.length && !treeLoading" class="master-tree-empty">{{ t('master.noData') }}</div>
          </div>
        </el-tab-pane>

        <el-tab-pane :label="t('report.brandList')" name="brand">
          <div class="master-tree-toolbar">
            <el-tooltip :content="t('common.refresh')" placement="top">
              <span class="table-toolbar-icon" @click="loadBrandList"><el-icon><Refresh /></el-icon></span>
            </el-tooltip>
          </div>
          <div class="master-tree-search">
            <el-input v-model="brandFilter" :placeholder="t('report.filterBrands')" clearable size="small">
              <template #prefix><el-icon><Search /></el-icon></template>
            </el-input>
          </div>
          <div class="master-tree-body" v-loading="brandLoading">
            <div class="master-tree-item" :class="{ active: !query.brandid }" @click="selectAllBrand">
              <el-icon><Files /></el-icon><span>{{ t('report.allBrands') }}</span>
            </div>
            <div
              v-for="b in filteredBrands" :key="b.code"
              class="master-tree-item" :class="{ active: query.brandid === b.code }"
              :title="`${b.code} ${b.name}`" @click="onBrandClick(b)"
            >
              <el-icon><Files /></el-icon>
              <span class="tree-node-label">{{ b.name }}</span>
              <span class="tree-node-code">{{ b.code }}</span>
            </div>
            <div v-if="!filteredBrands.length && !brandLoading" class="master-tree-empty">{{ t('master.noData') }}</div>
          </div>
        </el-tab-pane>
      </el-tabs>
    </CollapsibleSidePanel>

    <!-- 右侧：查询条件 + 库存明细 -->
    <!-- 非库存报表时该层必须是 flex 列容器，否则内部 .table-card 的 flex:1 不生效，
         表格无法撑满页面高度（只按内容高度收缩）。 -->
    <div class="report-detail-pane" :class="code === 'inventory' ? 'master-detail-pane' : ''">
    <div class="notice-bar">
      <el-icon><InfoFilled /></el-icon>
      <span>{{ config.tip || t('report.sqlPending') }}</span>
    </div>

    <div class="search-card" v-if="config.ready && config.filters.length">
      <!-- 查询区与订货单查询保持一致：4 列等宽网格（每行最多 4 项），label 在左、控件在右 -->
      <el-form @submit.prevent>
        <div class="search-grid">
          <el-form-item v-for="f in config.filters" :key="f.key" :label="f.label">
            <!-- 字典多选：文本框 + 弹出查询按钮 -->
            <el-input
              v-if="f.type === 'dict'"
              :model-value="dictText[f.key] || ''" clearable
              :placeholder="t('report.dictInputPlaceholder')"
              @input="(v) => onDictInput(f.key, v)"
            >
              <template #suffix>
                <el-tooltip :content="t('report.dictSelect')" placement="top">
                  <el-icon class="dict-search-icon" @click.stop="openDict(f)"><Search /></el-icon>
                </el-tooltip>
              </template>
            </el-input>
            <el-select
              v-else-if="f.type === 'select'" v-model="query[f.key]" :placeholder="f.label" clearable
            >
              <el-option v-for="o in optionsFor(f)" :key="o.value" :label="o.label" :value="o.value" />
            </el-select>
            <!-- 日期区间：与订货单查询「验收日期」同风格（快捷选项 + 默认最近 7 天）
                 分隔符用「至」；结束位不再显示「结束日期」文案，但保留一个不换行空格占位，
                 避免 input 因 placeholder 为空而塌陷 -->
            <el-date-picker
              v-else-if="f.type === 'daterange'" v-model="query[f.key]" type="daterange"
              range-separator="至" :start-placeholder="t('report.from')"
              end-placeholder=" " value-format="YYYY-MM-DD"
              :clearable="false" :shortcuts="dateShortcuts"
            />
            <el-date-picker
              v-else-if="f.type === 'date'" v-model="query[f.key]" type="date"
              value-format="YYYY-MM-DD"
            />
            <el-input
              v-else v-model="query[f.key]" :placeholder="f.label" clearable @keyup.enter="loadData"
            />
          </el-form-item>
        </div>
      </el-form>
      <div class="search-card-actions">
        <el-button v-action="'export'" :disabled="!config.ready" @click="exportCsv"><el-icon><Download /></el-icon> {{ t('report.export') }}</el-button>
        <el-button @click="reset"><el-icon><RefreshRight /></el-icon> {{ t('report.reset') }}</el-button>
        <el-button v-action="'query'" type="primary" @click="loadData"><el-icon><Search /></el-icon> {{ t('report.search') }}</el-button>
      </div>
    </div>

    <div v-if="config.tabs.length" class="result-tabs">
      <el-tabs v-model="activeTab" size="small">
        <el-tab-pane v-for="tb in config.tabs" :key="tb.key" :label="tb.label" :name="tb.key" />
      </el-tabs>
    </div>

    <div class="table-card">
      <div class="table-toolbar">
        <div class="table-toolbar-left">
          <el-button v-action="'export'" :disabled="!config.ready" @click="exportCsv">
            <el-icon><Download /></el-icon> {{ t('report.export') }}
          </el-button>
        </div>
        <div class="table-toolbar-right">
          <el-tooltip :content="t('common.refresh')" placement="top">
            <span class="table-toolbar-icon" @click="refreshCurrent"><el-icon><Refresh /></el-icon></span>
          </el-tooltip>
        </div>
      </div>

      <div class="table-flex">
        <!-- 合计行：用 el-table 自带 show-summary，合计值天然落在对应列正下方，
             列宽/对齐与表体完全一致（不能用表格外的文字条，那样对不齐列）。
             数值由后端在全量结果上算好，这里只负责格式化和定位。
             注意：表格设了 height="100%"，合计行会固定在表体下方、不随滚动移动。 -->
        <el-table
          :data="rows" v-loading="loading" border stripe size="small" height="100%"
          :show-summary="showSummaryRow" :summary-method="buildSummaryRow"
        >
          <el-table-column type="index" :label="t('report.index')" width="60" align="center" />
          <el-table-column
            v-for="c in currentColumns" :key="c.prop" :prop="c.prop" :label="c.label"
            :width="c.width || undefined" :min-width="c.width ? undefined : 120"
            :align="c.align || 'left'" sortable show-overflow-tooltip
          >
            <template #default="{ row }">{{ formatCell(row[c.prop], c.fmt) }}</template>
          </el-table-column>
          <el-table-column v-if="!currentColumns.length" :label="t('report.noData')" min-width="200">
            <template #default><span class="empty-hint">{{ config.tip || t('report.sqlPending') }}</span></template>
          </el-table-column>
          <template #empty>
            <el-empty :description="queried ? t('report.noData') : t('report.queryHint')" :image-size="80" />
          </template>
        </el-table>
      </div>

      <div class="pager" v-if="config.ready">
        <el-pagination
          v-model:current-page="page" v-model:page-size="pageSize"
          :total="total" :page-sizes="[20, 50, 100, 200]"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="loadTabPage" @current-change="loadTabPage"
        />
      </div>
    </div>
    </div>
    <!-- /右侧明细 -->

    <!-- 字典信息弹窗（机构/品牌/类别 多选） -->
    <el-dialog v-model="dictDialog.visible" :title="t('report.dictTitle')" width="920px" destroy-on-close>
      <div class="dict-dialog">
        <div class="dict-search">
          <el-input
            v-model="dictDialog.keyword" :placeholder="t('report.dictSearchPlaceholder')"
            clearable @keyup.enter="dictQuery" style="width: 320px"
          >
            <template #prefix><el-icon><Search /></el-icon></template>
          </el-input>
          <el-button v-action="'query'" type="primary" @click="dictQuery">{{ t('report.dictQuery') }}</el-button>
          <el-button @click="dictReset">{{ t('report.reset') }}</el-button>
        </div>
        <div class="dict-body">
          <div class="dict-list">
            <el-table
              :data="dictDialog.items" v-loading="dictDialog.loading" border size="small" height="360"
              @row-click="toggleRow"
            >
              <el-table-column width="42" align="center">
                <template #default="{ row }">
                  <el-checkbox :model-value="isSelected(row)" @click.stop @change="(v) => toggleSelect(row, v)" />
                </template>
              </el-table-column>
              <el-table-column type="index" :label="t('report.dictSeq')" width="80" align="center" />
              <el-table-column prop="code" :label="t('report.dictCode')" width="140" sortable show-overflow-tooltip />
              <el-table-column prop="name" :label="t('report.dictName')" sortable show-overflow-tooltip />
            </el-table>
            <div class="dict-pager">
              <el-pagination
                v-model:current-page="dictDialog.page" v-model:page-size="dictDialog.pageSize"
                :total="dictDialog.total" :page-sizes="[20, 50, 100]"
                layout="total, sizes, prev, pager, next, jumper" small
                @size-change="loadDictPage" @current-change="loadDictPage"
              />
            </div>
          </div>
          <div class="dict-selected">
            <div class="dict-selected-head">{{ t('report.dictSelected') }}</div>
            <div class="dict-selected-body">
              <div
                v-for="item in dictDialog.selected" :key="item.code" class="dict-selected-item"
                :title="`${item.code} ${item.name}`"
              >
                <span>{{ item.code }} {{ item.name }}</span>
                <el-icon class="dict-selected-remove" @click="removeSelected(item)"><Close /></el-icon>
              </div>
              <el-empty v-if="!dictDialog.selected.length" :description="t('report.dictNoData')" :image-size="60" />
            </div>
          </div>
        </div>
      </div>
      <template #footer>
        <el-button @click="dictDialog.visible = false">{{ t('report.cancel') }}</el-button>
        <el-button type="primary" @click="confirmDict">{{ t('report.ok') }}</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { InfoFilled, Search, RefreshRight, Refresh, Download, Close, Files } from '@element-plus/icons-vue'
import api from '../../api'
import { currentLocale, localeRef } from '../../i18n'
import { useAppStore } from '../../stores/app'
import CollapsibleSidePanel from '../../components/CollapsibleSidePanel.vue'

const { t } = useI18n()
const appStore = useAppStore()

interface Filter { key: string; label: string; type: string; dict?: string; options?: { label: string; value: string }[] }
interface Column { prop: string; label: string; width?: number; align?: string; fmt?: string }
interface TabDef { key: string; label: string; columns: Column[] }
interface SummaryDef { prop: string; label: string; fmt?: string }
interface Config { code: string; name: string; tip: string; ready: boolean; filters: Filter[]; columns: Column[]; tabs: TabDef[]; summary: SummaryDef[] }
interface DictItem { code: string; name: string }
interface SummaryItem extends SummaryDef { value: any }

const configs = ref<Config[]>([])
const query = ref<Record<string, any>>({})
const page = ref(1)
const pageSize = ref(50)
const total = ref(0)
const rows = ref<any[]>([])
const loading = ref(false)
// 汇总值：由查询接口返回，针对全部匹配记录（不只是当前页）
const summaryItems = ref<SummaryItem[]>([])
// 是否已点击查询：未查询时不显示数据，仅给出提示
// 【报表通用约定，后续所有报表页面沿用】
// 1) 页面首次打开、路由切换、切换筛选条件时都不自动请求报表数据；
// 2) 只有用户点击「查询」按钮（或输入框回车）才调用 loadData()；
// 3) 未查询时表格为空，并显示 report.queryHint 提示。
const queried = ref(false)

// 报表结果 TAB：查询按钮一次拉取所有 TAB，切换 TAB 只显示缓存，不自动查询
const activeTab = ref('')
const tabCache = ref<Record<string, { items: any[]; total: number }>>({})
const tabState = ref<Record<string, { page: number; pageSize: number }>>({})
const currentColumns = computed<Column[]>(() => {
  const tab = config.value.tabs.find((x) => x.key === activeTab.value)
  return tab?.columns?.length ? tab.columns : config.value.columns
})

// ===== 合计行（落在对应列正下方）=====
// 是否显示：已查询且后端返回了汇总项
const showSummaryRow = computed(() => queried.value && summaryItems.value.length > 0)

/**
 * 合计行取值：按列的 prop 匹配后端返回的 summary 项，把合计值放到该列正下方。
 * el-table 的回调签名：({ columns, data }) => (string | VNode)[]
 * columns 与渲染出的列一一对应（含序号列），故用列索引返回，保证不错位。
 */
function buildSummaryRow({ columns }: any) {
  const byProp = new Map(summaryItems.value.map((s) => [s.prop, s]))
  return (columns || []).map((col: any, i: number) => {
    // 序号列显示「汇总」二字，作为合计行的标签
    if (i === 0) return t('report.summary')
    const s = byProp.get(col.property)
    if (s) return formatCell(s.value, s.fmt)
    return ''
  })
}

// 左侧面板：类别树 / 品牌列表 选项卡（默认收起，点击按钮展开）
const leftTab = ref<'category' | 'brand'>('category')
const leftOpen = ref(false)

// 左侧品类类别树
interface CatNode { key: string; code: string; name: string; level: number; children: CatNode[] }
const categoryTree = ref<CatNode[]>([])
const treeFilter = ref('')
const treeLoading = ref(false)
const treeRef = ref<any>(null)
const selectedCat = ref<CatNode | null>(null)

// 左侧品牌列表（与类别树并排，点击品牌设置过滤条件）
interface BrandNode { key: string; code: string; name: string }
const brandList = ref<BrandNode[]>([])
const brandFilter = ref('')
const brandLoading = ref(false)
const filteredBrands = computed(() => {
  const v = brandFilter.value.trim().toLowerCase()
  if (!v) return brandList.value
  return brandList.value.filter(
    (b) => b.name.toLowerCase().includes(v) || b.code.toLowerCase().includes(v)
  )
})

// 字典条件：输入框显示编码，支持手工输入；弹窗确认后也回填编码
const dictText = ref<Record<string, string>>({})
// 字典弹窗：显示已选项（查询参数里只存 code 数组）
const dictSelections = ref<Record<string, DictItem[]>>({})
// 下拉型字典（品牌/类别）选项缓存：kind -> options
const dictOptions = ref<Record<string, { label: string; value: string }[]>>({})

const dictDialog = ref({
  visible: false,
  key: '',
  kind: '',
  keyword: '',
  page: 1,
  pageSize: 20,
  total: 0,
  items: [] as DictItem[],
  selected: [] as DictItem[],
  loading: false,
})

/**
 * 报表编码来源：取当前菜单路径的第二段。
 * 地址栏固定为 #/page 后不再有 route.path，改用 appStore.activePath：
 *   /inventory/in-transit  -> in-transit
 *   /report/purchase-order -> purchase-order
 */
const code = computed(() => (appStore.activePath.split('/').filter(Boolean)[1] || ''))
const config = computed<Config>(() =>
  configs.value.find((c) => c.code === code.value) ||
  { code: code.value, name: '', tip: '', ready: false, filters: [], columns: [], tabs: [], summary: [] }
)

/** 日期只取前 10 位：后端 createtime 是 timestamp，直接显示会带 09:05:03 */
function d10(v: any): string {
  return v ? String(v).slice(0, 10) : '-'
}

/** 相对今天前 n 天的日期（YYYY-MM-DD） */
function dAgo(n: number): string {
  const d = new Date()
  d.setDate(d.getDate() - n)
  const p = (x: number) => String(x).padStart(2, '0')
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`
}

/** 日期快捷选择，与订货单查询「验收日期」一致（结束日含今天，默认最近 7 天） */
const dateShortcuts = computed(() => [
  { text: t('order.today'), value: () => [dAgo(0), dAgo(0)] },
  { text: t('order.yesterday'), value: () => [dAgo(1), dAgo(1)] },
  { text: t('order.week'), value: () => [dAgo(6), dAgo(0)] },
  { text: t('order.month'), value: () => [dAgo(29), dAgo(0)] },
  { text: t('order.threeMonths'), value: () => [dAgo(89), dAgo(0)] },
])

/** 加载品类五级树（一级分类 → 品类 → 大类 → 中类 → 小类） */
async function loadCategoryTree() {
  treeLoading.value = true
  try {
    const res: any = await api.get('/report/category-tree')
    categoryTree.value = res.items || []
  } catch {
    categoryTree.value = []
  } finally {
    treeLoading.value = false
  }
}

/** 加载左侧品牌列表 */
async function loadBrandList() {
  brandLoading.value = true
  try {
    const res: any = await api.get('/report/brand-list')
    brandList.value = res.items || []
  } catch {
    brandList.value = []
  } finally {
    brandLoading.value = false
  }
}

/** 树节点筛选（按名称或编码） */
function filterTreeNode(value: string, data: CatNode) {
  if (!value) return true
  const v = value.toLowerCase()
  return data.name.toLowerCase().includes(v) || data.code.includes(v)
}

watch(treeFilter, (v) => treeRef.value?.filter(v))

/** 点击树节点：只设置编码前缀过滤（含子孙），不立即查询 */
function onCatClick(data: CatNode) {
  selectedCat.value = data
  query.value.cat_prefix = data.code
  page.value = 1
  // 用户要求：只有点击“查询”按钮才加载数据，切换过滤条件时清空旧结果
  queried.value = false
  rows.value = []
  total.value = 0
  summaryItems.value = []
}

/** 点击“全部”：清空前缀过滤，不立即查询 */
function selectAllCat() {
  selectedCat.value = null
  query.value.cat_prefix = ''
  treeRef.value?.setCurrentKey(null)
  page.value = 1
  queried.value = false
  rows.value = []
  total.value = 0
  summaryItems.value = []
}

/** 点击品牌：只设置品牌过滤，不立即查询 */
function onBrandClick(b: BrandNode) {
  query.value.brandid = b.code
  page.value = 1
  queried.value = false
  rows.value = []
  total.value = 0
  summaryItems.value = []
}

/** 点击“全部品牌”：清空品牌过滤，不立即查询 */
function selectAllBrand() {
  query.value.brandid = ''
  page.value = 1
  queried.value = false
  rows.value = []
  total.value = 0
  summaryItems.value = []
}

async function loadConfigs() {
  try {
    const res: any = await api.get('/report/configs', { params: { lang: currentLocale() } })
    configs.value = res.items || []
    resetQuery()
    loadDictOptions()
    if (code.value === 'inventory') {
      loadCategoryTree()
      loadBrandList()
    }
  } catch {
    configs.value = []
  }
}

function resetQuery() {
  const next: Record<string, any> = {}
  for (const f of config.value.filters) {
    // 日期区间默认最近 7 天（与订货单查询「验收日期」一致），其余条件默认为空
    next[f.key] = f.type === 'daterange' ? [dAgo(6), dAgo(0)] : ''
  }
  // 库存查询：类别树前缀过滤 + 左侧品牌列表过滤（均不在查询表单中展示）
  if (code.value === 'inventory') {
    next.cat_prefix = ''
    next.brandid = ''
  }
  query.value = next
  activeTab.value = config.value.tabs[0]?.key || ''
  tabCache.value = {}
  tabState.value = {}
  page.value = 1
  pageSize.value = 50
  dictText.value = {}
  dictSelections.value = {}
  selectedCat.value = null
  treeFilter.value = ''
  brandFilter.value = ''
  treeRef.value?.setCurrentKey(null)
}

// 切换 TAB：保存当前结果，恢复目标 TAB 缓存，不触发查询
watch(activeTab, (newKey, oldKey) => {
  if (oldKey) {
    tabCache.value[oldKey] = { items: rows.value, total: total.value }
    tabState.value[oldKey] = { page: page.value, pageSize: pageSize.value }
  }
  const st = tabState.value[newKey] || { page: 1, pageSize: 50 }
  page.value = st.page
  pageSize.value = st.pageSize
  const cached = tabCache.value[newKey]
  rows.value = cached?.items || []
  total.value = cached?.total || 0
})

function optionsFor(f: Filter) {
  // 注意：空数组 [] 在 JS 中是「真值」，直接 `f.options || dictOptions[...]`
  // 会让配置里的空 options 短路掉字典选项，导致下拉框始终为空。
  // 因此必须判断数组长度，非空才用静态选项。
  if (Array.isArray(f.options) && f.options.length) return f.options
  return dictOptions.value[f.dict || ''] || []
}

/** 预加载下拉型字典（品牌 / 类别 / 单据类型等），名称随当前语言 */
async function loadDictOptions() {
  const kinds = [...new Set(config.value.filters.filter((f) => f.type === 'select' && f.dict).map((f) => f.dict as string))]
  for (const kind of kinds) {
    try {
      const res: any = await api.get(`/report/dict/${kind}`, {
        params: { page_size: 500, lang: currentLocale() },
      })
      dictOptions.value[kind] = (res.items || []).map((x: DictItem) => ({ label: `${x.name} (${x.code})`, value: x.code }))
    } catch {
      dictOptions.value[kind] = []
    }
  }
}

/** 手工输入机构编码：逗号/空格/分号分隔，直接写入查询参数 */
function onDictInput(key: string, value: string) {
  dictText.value[key] = value
  const codes = String(value || '')
    .split(/[,，\s;；]+/)
    .map((x) => x.trim())
    .filter(Boolean)
  query.value[key] = codes
  if (dictSelections.value[key]) {
    dictSelections.value[key] = dictSelections.value[key].filter((x) => codes.includes(x.code))
  }
}

function openDict(f: Filter) {
  dictDialog.value.key = f.key
  dictDialog.value.kind = f.dict || 'shop'
  dictDialog.value.keyword = ''
  dictDialog.value.page = 1
  const current = query.value[f.key]
  const codes = (Array.isArray(current) ? current : current ? [current] : []).map((x) => String(x))
  const saved = dictSelections.value[f.key] || []
  // 手工输入的编码没有名称，弹窗里先用编码占位
  dictDialog.value.selected = codes.map(
    (code) => saved.find((x) => x.code === code) || { code, name: code }
  )
  dictDialog.value.items = []
  dictDialog.value.total = 0
  dictDialog.value.visible = true
  loadDictPage()
}

async function loadDictPage() {
  dictDialog.value.loading = true
  try {
    const res: any = await api.get(`/report/dict/${dictDialog.value.kind}`, {
      params: {
        keyword: dictDialog.value.keyword,
        page: dictDialog.value.page,
        page_size: dictDialog.value.pageSize,
      },
    })
    dictDialog.value.items = res.items || []
    dictDialog.value.total = res.total || 0
  } catch {
    dictDialog.value.items = []
    dictDialog.value.total = 0
  } finally {
    dictDialog.value.loading = false
  }
}

function dictQuery() {
  dictDialog.value.page = 1
  loadDictPage()
}

function dictReset() {
  dictDialog.value.keyword = ''
  dictDialog.value.page = 1
  loadDictPage()
}

function isSelected(row: DictItem): boolean {
  return dictDialog.value.selected.some((x) => x.code === row.code)
}

function toggleSelect(row: DictItem, checked: boolean) {
  const idx = dictDialog.value.selected.findIndex((x) => x.code === row.code)
  if (checked && idx < 0) dictDialog.value.selected.push({ code: row.code, name: row.name })
  else if (!checked && idx >= 0) dictDialog.value.selected.splice(idx, 1)
}

function toggleRow(row: DictItem) {
  toggleSelect(row, !isSelected(row))
}

function removeSelected(item: DictItem) {
  const idx = dictDialog.value.selected.findIndex((x) => x.code === item.code)
  if (idx >= 0) dictDialog.value.selected.splice(idx, 1)
}

function confirmDict() {
  const key = dictDialog.value.key
  const codes = dictDialog.value.selected.map((x) => x.code)
  dictSelections.value[key] = [...dictDialog.value.selected]
  query.value[key] = codes
  // 确认后输入框回填机构编码（不是名称），方便继续手工修改
  dictText.value[key] = codes.join(', ')
  dictDialog.value.visible = false
}

function buildParams(tab = '') {
  const params: Record<string, any> = { lang: currentLocale(), page: page.value, page_size: pageSize.value }
  if (tab) params.tab = tab
  for (const [k, v] of Object.entries(query.value)) {
    if (v === '' || v == null || (Array.isArray(v) && !v.length)) continue
    params[k] = v
  }
  return params
}

async function loadData() {
  if (!config.value.ready) { rows.value = []; total.value = 0; summaryItems.value = []; return }
  queried.value = true
  loading.value = true
  try {
    if (config.value.tabs.length) {
      // 点一次查询，后端一次返回所有 TAB 首页数据；切换 TAB 不再发请求
      const res: any = await api.get(`/report/${code.value}/query-all`, { params: buildParams() })
      const next: Record<string, { items: any[]; total: number }> = {}
      for (const tb of config.value.tabs) {
        const one = res[tb.key] || {}
        next[tb.key] = { items: one.items || [], total: one.total || 0 }
      }
      tabCache.value = next
      const st = { page: page.value, pageSize: pageSize.value }
      tabState.value = Object.fromEntries(config.value.tabs.map((tb) => [tb.key, { ...st }]))
      if (!activeTab.value || !next[activeTab.value]) activeTab.value = config.value.tabs[0].key
      const cur = next[activeTab.value] || { items: [], total: 0 }
      rows.value = cur.items
      total.value = cur.total
      summaryItems.value = (res[activeTab.value] || {}).summary || []
    } else {
      const res: any = await api.get(`/report/${code.value}/query`, { params: buildParams() })
      rows.value = res.items || []
      total.value = res.total || 0
      summaryItems.value = res.summary || []
    }
  } catch {
    rows.value = []; total.value = 0; summaryItems.value = []; tabCache.value = {}
  }
  finally { loading.value = false }
}

/** 当前 TAB 翻页/刷新：属于用户主动操作，单独请求当前 TAB */
async function loadTabPage() {
  if (!config.value.tabs.length) { await loadData(); return }
  if (!activeTab.value || !queried.value) return
  loading.value = true
  try {
    const res: any = await api.get(`/report/${code.value}/query`, { params: buildParams(activeTab.value) })
    const data = { items: res.items || [], total: res.total || 0 }
    tabCache.value[activeTab.value] = data
    tabState.value[activeTab.value] = { page: page.value, pageSize: pageSize.value }
    rows.value = data.items
    total.value = data.total
    summaryItems.value = res.summary || []
  } catch { rows.value = []; total.value = 0; summaryItems.value = [] }
  finally { loading.value = false }
}

function refreshCurrent() {
  if (queried.value) loadTabPage()
  else loadData()
}

function reset() {
  resetQuery()
  page.value = 1
  queried.value = false
  rows.value = []
  total.value = 0
  summaryItems.value = []
}

function formatCell(value: any, fmt?: string) {
  if (value == null || value === '') return '-'
  if (fmt === 'date') return d10(value)
  if (fmt === 'amount') {
    const n = Number(value)
    if (!isNaN(n)) return n.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
  }
  if (fmt === 'int') {
    const n = Number(value)
    if (!isNaN(n)) return n.toLocaleString('en-US', { maximumFractionDigits: 0 })
  }
  // 数量：DECIMAL(18,3) 来源，保留最多 3 位小数且去掉末尾 0（-1.000 → -1、532.400 → 532.4）
  if (fmt === 'qty') {
    const n = Number(value)
    if (!isNaN(n))
      return n.toLocaleString('en-US', { minimumFractionDigits: 0, maximumFractionDigits: 3 })
  }
  return String(value)
}

function exportCsv() {
  const params = buildParams(config.value.tabs.length ? activeTab.value : '')
  delete params.page
  delete params.page_size
  const qs = new URLSearchParams(
    Object.entries(params).filter(([, v]) => v !== '' && v != null)
      .map(([k, v]) => [k, Array.isArray(v) ? JSON.stringify(v) : String(v)])
  ).toString()
  const token = localStorage.getItem('token') || ''
  fetch(`/api/report/${code.value}/export?${qs}`, { headers: { Authorization: `Bearer ${token}` } })
    .then((r) => r.blob())
    .then((blob) => {
      const a = document.createElement('a')
      a.href = URL.createObjectURL(blob)
      a.download = `${code.value}.csv`
      a.click()
      URL.revokeObjectURL(a.href)
    })
}

// 切换报表（菜单切换不再走路由）：重置查询条件与结果，只加载配置与字典
watch(code, () => {
  resetQuery()
  leftOpen.value = false
  page.value = 1
  queried.value = false
  rows.value = []
  total.value = 0
  summaryItems.value = []
  loadDictOptions()
  if (code.value === 'inventory') {
    loadCategoryTree()
    loadBrandList()
  }
})
// 切换语言：只重载配置与字典标签（含下拉选项名称），不触发查询
watch(localeRef, (lang) => {
  loadConfigs().then(() => loadDictOptions())
})
// 只加载报表配置/字典/树，不自动加载报表数据（见上方约定）
onMounted(loadConfigs)
</script>

<style scoped>
.empty-hint { color: #909399; font-size: 12px; }
.result-tabs {
  padding: 0 8px; background: var(--fa-surface, #fff);
  border: 1px solid var(--fa-border, #e6e8ec); border-radius: var(--fa-radius-xs, 6px);
}
.result-tabs :deep(.el-tabs__header) { margin: 0; }
/* 表头文字与排序箭头保持同一行，避免窄列把排序图标挤到第二行 */
.table-flex :deep(.el-table th.el-table__cell .cell) { white-space: nowrap; }
.dict-search-icon { cursor: pointer; color: var(--fa-text-3, #6b7280); }
.dict-search-icon:hover { color: var(--el-color-primary); }

/* 查询条件与操作按钮分行：条件较多（含日期区间）时不与按钮重叠 */
.search-card-actions {
  display: flex; justify-content: flex-end; gap: var(--fa-space-2, 8px);
  padding: 4px 0 var(--fa-space-3, 12px);
  border-top: 1px solid var(--fa-border, #e6e8ec);
  margin-top: 4px;
}
.search-card .el-form-item:last-child { margin-bottom: 0; }
/* 查询区：与订货单查询完全一致的 4 列等宽网格（一行最多 4 列），label 在左、控件在右 */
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
  margin-right: 0;
}
.search-grid :deep(.el-form-item__label) {
  width: 78px !important;
  flex: 0 0 78px;
  text-align: right;
  padding: 0 8px 0 0;
  line-height: 32px;
  font-size: 12px;
  color: var(--fa-text-3, #6b7280);
}
.search-grid :deep(.el-form-item__content) {
  flex: 1;
  min-width: 0;
  line-height: normal;
}
/* 覆盖 main.css 中 .search-card 给输入控件定的固定宽度（200/250px），改为撑满单元格 */
.search-grid :deep(.el-input),
.search-grid :deep(.el-select),
.search-grid :deep(.el-date-editor) {
  width: 100%;
}
/* 日期区间控件：只占一列（与其它条件等宽）。
   一列宽度约 200px，装「开始日期 至 结束日期」两段偏紧，故压缩内部留白：
   横向 padding 收窄 + 分隔符两侧不占额外间距，保证两个日期都能完整显示 */
.search-grid :deep(.el-date-editor--daterange) {
  padding-left: 6px;
  padding-right: 6px;
}
.search-grid :deep(.el-date-editor--daterange .el-range-separator) {
  flex: 0 0 auto;
  padding: 0;
  width: auto;
  font-size: 11px;
  line-height: 32px;
}
.search-grid :deep(.el-date-editor--daterange .el-range-input) {
  min-width: 0;
  font-size: 12px;
}
@media (max-width: 1200px) { .search-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
@media (max-width: 700px) { .search-grid { grid-template-columns: 1fr; } }

/* 合计行样式：与订货单查询的合计行一致（浅灰底 + 加粗 + 主色数值），
   并强调数值列的字重与主题色，让合计值在列下方更醒目 */
.table-flex :deep(.el-table__footer-wrapper .el-table__footer td) {
  background: var(--el-fill-color-light) !important;
  font-weight: 600;
  color: var(--el-text-color-primary);
}
.table-flex :deep(.el-table__footer-wrapper .el-table__footer td .cell) {
  font-variant-numeric: tabular-nums;
}
.dict-dialog { display: flex; flex-direction: column; gap: 12px; }
.dict-search { display: flex; align-items: center; gap: 8px; }
.dict-body { display: flex; gap: 12px; min-height: 400px; }
.dict-list { flex: 1; min-width: 0; display: flex; flex-direction: column; }
.dict-pager { display: flex; justify-content: flex-end; margin-top: 8px; }
.dict-selected {
  width: 260px; flex-shrink: 0; border: 1px solid var(--fa-border, #e6e8ec);
  border-radius: 6px; display: flex; flex-direction: column; overflow: hidden;
}
.dict-selected-head {
  height: 40px; line-height: 40px; padding: 0 12px; font-weight: 600; font-size: 13px;
  border-bottom: 1px solid var(--fa-border, #e6e8ec); background: var(--fa-surface-2, #fafbfc);
}
.dict-selected-body { flex: 1; overflow-y: auto; padding: 8px; }
.dict-selected-item {
  display: flex; align-items: center; justify-content: space-between; gap: 6px;
  padding: 5px 8px; margin-bottom: 4px; border-radius: 4px;
  background: var(--fa-surface-2, #fafbfc); font-size: 12.5px;
}
.dict-selected-item span { flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.dict-selected-remove { cursor: pointer; color: #909399; flex-shrink: 0; }
.dict-selected-remove:hover { color: #f56c6c; }

/* 左侧类别树 / 品牌列表选项卡，右侧库存明细（仅库存查询） */
.master-split { display: flex; gap: 0; height: 100%; min-height: 0; }
.master-left-tabs { display: flex; flex-direction: column; height: 100%; min-height: 0; }
.master-left-tabs :deep(.el-tabs__header) { margin: 0; padding: 0 34px 0 8px; flex-shrink: 0; }
.master-left-tabs :deep(.el-tabs__content) { flex: 1; min-height: 0; display: flex; }
.master-left-tabs :deep(.el-tab-pane) { flex: 1; min-height: 0; display: flex; flex-direction: column; }
.master-tree-toolbar {
  height: 28px; flex-shrink: 0; display: flex; align-items: center; justify-content: flex-end;
  padding: 0 8px;
}
.master-tree-search { padding: 8px; }
.master-tree-body { flex: 1; min-height: 0; overflow-y: auto; padding: 0 8px 8px; }
.master-tree-item {
  display: flex; align-items: center; gap: 6px; padding: 7px 8px; border-radius: 4px;
  cursor: pointer; font-size: 13px; color: var(--fa-text-2, #4b5563); white-space: nowrap;
}
.master-tree-item:hover { background: var(--fa-surface-2, #fafbfc); }
.master-tree-item.active { background: #ecf5ff; color: var(--el-color-primary); font-weight: 600; }
.master-tree-item .tree-node-label { flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.master-tree-item .tree-node-code { margin-left: auto; font-size: 11px; color: var(--fa-text-3, #6b7280); }
.master-tree-empty { text-align: center; color: var(--fa-text-3, #6b7280); font-size: 12px; padding: 20px 0; }
.master-tree-body :deep(.el-tree) { background: transparent; font-size: 13px; }
.master-tree-body :deep(.el-tree-node__content) { height: 30px; border-radius: 4px; }
.master-tree-body :deep(.el-tree-node__content:hover) { background: var(--fa-surface-2, #fafbfc); }
.master-tree-body :deep(.el-tree-node.is-current > .el-tree-node__content) {
  background: #ecf5ff; color: var(--el-color-primary); font-weight: 600;
}
.tree-node { display: flex; align-items: center; gap: 6px; width: 100%; padding-right: 4px; min-width: 0; }
.tree-node-label { flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.tree-node-code { font-size: 11px; color: var(--fa-text-3, #6b7280); flex-shrink: 0; }
.master-detail-pane { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: var(--fa-space-3, 12px); }
/* 非库存报表（list-page 根节点下）的明细面板：同样需要撑满剩余高度，
   让表格区域填满页面、分页固定在底部 */
.report-detail-pane {
  flex: 1; min-width: 0; min-height: 0;
  display: flex; flex-direction: column; gap: var(--fa-space-3, 12px);
}
.report-detail-pane > .table-card { flex: 1; min-height: 0; }
</style>
