<template>
  <div class="master-split">
    <!-- 左：国家 → 城市 两级树 -->
    <div class="master-tree-pane">
      <div class="master-pane-head">
        <span>{{ t('otbPlan.shop.treeTitle') }}</span>
        <el-tooltip :content="t('otbPlan.common.refresh')" placement="top">
          <span class="table-toolbar-icon" @click="loadData"><el-icon><Refresh /></el-icon></span>
        </el-tooltip>
      </div>
      <div class="master-tree-search">
        <el-input v-model="treeFilter" :placeholder="t('otbPlan.shop.treeFilterPh')" clearable size="small">
          <template #prefix><el-icon><Search /></el-icon></template>
        </el-input>
      </div>
      <div class="master-tree-body" v-loading="loading">
        <div class="master-tree-item" :class="{ active: !selectedKey }" @click="selectAll">
          <el-icon><Files /></el-icon><span>{{ t('otbPlan.common.all') }}</span>
          <span class="master-tree-count">{{ rows.length }}</span>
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
        <div v-if="!treeData.length && !loading" class="master-tree-empty">{{ t('otbPlan.common.noData') }}</div>
      </div>
    </div>

    <!-- 右：门店列表 + 详情 -->
    <div class="master-detail-pane">
      <div class="search-card">
        <el-form @submit.prevent>
          <div class="search-grid">
            <el-form-item :label="t('otbPlan.shop.keyword')">
              <el-input v-model="keyword" :placeholder="t('otbPlan.shop.keywordPh')" clearable @keyup.enter="applyFilter" />
            </el-form-item>
            <el-form-item :label="t('otbPlan.shop.country')">
              <el-select v-model="filterCountry" clearable filterable :placeholder="t('otbPlan.common.all')" @change="applyFilter">
                <el-option v-for="o in countryOpts" :key="o.value" :label="o.label" :value="o.value" />
              </el-select>
            </el-form-item>
            <el-form-item :label="t('otbPlan.shop.brand')">
              <el-select v-model="filterBrand" clearable filterable :placeholder="t('otbPlan.common.all')" @change="applyFilter">
                <el-option v-for="o in brandOpts" :key="o.value" :label="o.label" :value="o.value" />
              </el-select>
            </el-form-item>
            <el-form-item :label="t('otbPlan.shop.shopstatus')">
              <el-select v-model="filterStatus" clearable filterable :placeholder="t('otbPlan.common.all')" @change="applyFilter">
                <el-option v-for="o in statusOpts" :key="o.value" :label="o.label" :value="o.value" />
              </el-select>
            </el-form-item>
          </div>
        </el-form>
        <div class="search-card-actions">
          <el-button @click="reset"><el-icon><RefreshRight /></el-icon> {{ t('otbPlan.common.reset') }}</el-button>
          <el-button v-action="'query'" type="primary" @click="applyFilter"><el-icon><Search /></el-icon> {{ t('otbPlan.common.search') }}</el-button>
        </div>
      </div>

      <div class="table-card">
        <div class="table-toolbar">
          <div class="table-toolbar-left">
            <el-button v-action="'create'" type="primary" @click="openCreate"><el-icon><Plus /></el-icon> {{ t('otbPlan.common.add') }}</el-button>
            <el-button v-action="'import'" type="warning" @click="openImport"><el-icon><Upload /></el-icon> {{ t('otbPlan.shop.importBtn') }}</el-button>
            <el-button v-action="'sync'"
              type="success" :loading="syncing" :disabled="!canSync" @click="sync"
              :title="canSync ? '' : t('otbPlan.common.syncTip')"
            ><el-icon><Refresh /></el-icon> {{ t('otbPlan.common.sync') }}</el-button>
            <el-button v-action="'export'" @click="exportData"><el-icon><Download /></el-icon> {{ t('otbPlan.common.export') }}</el-button>
            <el-tag v-if="selectedKey" closable size="small" @close="selectAll">{{ selectedPath }}</el-tag>
          </div>
          <div class="table-toolbar-right">
            <span class="master-readonly-tip">{{ t('otbPlan.shop.totalShops', { n: filtered.length }) }}</span>
            <el-tooltip :content="t('otbPlan.common.refresh')" placement="top">
              <span class="table-toolbar-icon" @click="loadData"><el-icon><Refresh /></el-icon></span>
            </el-tooltip>
          </div>
        </div>
        <div class="table-flex">
          <el-table
            :data="pagedRows" v-loading="loading" border stripe size="small" height="100%"
            highlight-current-row @row-click="openDetail"
          >
            <el-table-column type="index" label="#" width="55" align="center" :index="indexOf" />
            <el-table-column prop="shopid" :label="t('otbPlan.shop.colShopId')" min-width="120" show-overflow-tooltip sortable />
            <el-table-column prop="shoplname" :label="t('otbPlan.shop.colShopLname')" min-width="200" show-overflow-tooltip />
            <el-table-column prop="shopname" :label="t('otbPlan.shop.colShopName')" min-width="140" show-overflow-tooltip />
            <el-table-column prop="brand" :label="t('otbPlan.shop.brand')" min-width="110" show-overflow-tooltip>
              <template #default="{ row }">{{ nameOf('brand', row.brand) }}</template>
            </el-table-column>
            <el-table-column prop="country" :label="t('otbPlan.shop.country')" width="110">
              <template #default="{ row }">{{ nameOf('country', row.country) }}</template>
            </el-table-column>
            <el-table-column prop="city" :label="t('otbPlan.shop.city')" width="120" show-overflow-tooltip>
              <template #default="{ row }">{{ nameOf('city', row.city) }}</template>
            </el-table-column>
            <el-table-column prop="shoplevel" :label="t('otbPlan.shop.colLevel')" width="170" show-overflow-tooltip>
              <template #default="{ row }">{{ nameOf('shoplevel', row.shoplevel) }}</template>
            </el-table-column>
            <el-table-column prop="shopclass" :label="t('otbPlan.shop.colClass')" width="90">
              <template #default="{ row }">{{ nameOf('shopclass', row.shopclass) }}</template>
            </el-table-column>
            <el-table-column prop="shoptype" :label="t('otbPlan.shop.colType')" width="150" show-overflow-tooltip>
              <template #default="{ row }">{{ nameOf('shoptype', row.shoptype) }}</template>
            </el-table-column>
            <el-table-column prop="shopstatus" :label="t('otbPlan.shop.colStatus')" width="150" show-overflow-tooltip>
              <template #default="{ row }">{{ nameOf('shopstatus', row.shopstatus) }}</template>
            </el-table-column>
            <el-table-column prop="openingtime" :label="t('otbPlan.shop.colOpen')" width="110">
              <template #default="{ row }">{{ dateOf(row.openingtime) }}</template>
            </el-table-column>
            <el-table-column prop="closetime" :label="t('otbPlan.shop.colClose')" width="110">
              <template #default="{ row }">{{ dateOf(row.closetime) }}</template>
            </el-table-column>
            <el-table-column :label="t('otbPlan.common.operation')" width="120" align="center" fixed="right">
              <template #default="{ row }">
                <el-button v-action="'view'" link type="primary" size="small" @click.stop="openDetail(row)">{{ t('otbPlan.common.view') }}</el-button>
                <el-button v-action="'edit'" link type="primary" size="small" @click.stop="openEdit(row)">{{ t('otbPlan.common.edit') }}</el-button>
              </template>
            </el-table-column>
          </el-table>
        </div>
        <div class="pager">
          <el-pagination
            v-model:current-page="page" v-model:page-size="pageSize"
            :total="filtered.length" :page-sizes="[20, 50, 100, 200]"
            layout="total, sizes, prev, pager, next, jumper"
          />
        </div>
      </div>
    </div>

    <!-- 门店详情抽屉 -->
    <el-drawer v-model="detailVisible" :title="t('otbPlan.shop.detailTitle')" size="55%">
      <div v-if="detailRow" class="master-detail-grid">
        <div v-for="f in detailFields" :key="f.field" class="master-detail-item">
          <div class="master-detail-label">{{ f.label }}</div>
          <div class="master-detail-value">{{ displayValue(f.field, detailRow[f.field]) }}</div>
        </div>
      </div>
      <el-empty v-else :description="t('otbPlan.common.noData')" />
      <template #footer>
        <el-button v-action="'delete'" type="danger" plain @click="del(detailRow)">{{ t('otbPlan.common.delete') }}</el-button>
        <el-button @click="detailVisible = false">{{ t('otbPlan.common.close') }}</el-button>
        <el-button v-action="'edit'" type="primary" @click="openEdit(detailRow)">{{ t('otbPlan.common.edit') }}</el-button>
      </template>
    </el-drawer>

    <!-- 导入 -->
    <el-dialog v-model="importVisible" :title="t('otbPlan.shop.importTitle')" width="600px" destroy-on-close>
      <div class="import-tip">
        {{ t('otbPlan.shop.importTip1') }}<br />
        {{ t('otbPlan.shop.importTip2') }}
      </div>
      <div class="import-actions">
        <el-button v-action="'download_template'" link type="primary" @click="downloadTemplate"><el-icon><Download /></el-icon> {{ t('otbPlan.shop.downloadTpl') }}</el-button>
      </div>
      <el-upload
        drag :auto-upload="false" :limit="1" accept=".xlsx,.xlsm"
        :on-change="onFileChange" :file-list="[]"
      >
        <el-icon class="el-icon--upload"><UploadFilled /></el-icon>
        <div class="el-upload__text">{{ t('otbPlan.common.uploadDrag') }} <em>{{ t('otbPlan.common.uploadClick') }}</em></div>
      </el-upload>
      <template #footer>
        <el-button @click="importVisible = false">{{ t('otbPlan.common.cancel') }}</el-button>
        <el-button v-action="'start_import'" type="primary" :loading="importing" @click="submitImport">{{ t('otbPlan.common.startImport') }}</el-button>
      </template>
    </el-dialog>

    <!-- 新增/编辑 -->
    <el-dialog v-model="dialogVisible" :title="editing ? t('otbPlan.shop.editTitle') : t('otbPlan.shop.addTitle')" width="760px" destroy-on-close>
      <el-form :model="form" label-width="100px">
        <el-row :gutter="12">
          <el-col :span="12"><el-form-item :label="t('otbPlan.shop.fldShopId')" required>
            <el-input v-model="form.shopid" :disabled="editing" :placeholder="t('otbPlan.shop.phShopId')" />
          </el-form-item></el-col>
          <el-col :span="12"><el-form-item :label="t('otbPlan.shop.fldShopName')">
            <el-input v-model="form.shopname" :placeholder="t('otbPlan.shop.phShopName')" />
          </el-form-item></el-col>
          <el-col :span="24"><el-form-item :label="t('otbPlan.shop.fldShopLname')">
            <el-input v-model="form.shoplname" :placeholder="t('otbPlan.shop.phShopLname')" />
          </el-form-item></el-col>
          <el-col :span="12"><el-form-item :label="t('otbPlan.shop.fldBrand')">
            <el-select v-model="form.brand" filterable clearable :placeholder="t('otbPlan.shop.phBrand')">
              <el-option v-for="o in dictOpts('brand')" :key="o.value" :label="o.label" :value="o.value" />
            </el-select>
          </el-form-item></el-col>
          <el-col :span="12"><el-form-item :label="t('otbPlan.shop.fldCountry')">
            <el-select v-model="form.country" filterable clearable :placeholder="t('otbPlan.shop.phCountry')" @change="onCountryChange">
              <el-option v-for="o in dictOpts('country')" :key="o.value" :label="o.label" :value="o.value" />
            </el-select>
          </el-form-item></el-col>
          <el-col :span="12"><el-form-item :label="t('otbPlan.shop.fldCity')">
            <el-select v-model="form.city" filterable clearable :placeholder="t('otbPlan.shop.phCity')">
              <el-option v-for="o in dictOpts('city')" :key="o.value" :label="o.label" :value="o.value" />
            </el-select>
          </el-form-item></el-col>
          <el-col :span="12"><el-form-item :label="t('otbPlan.shop.fldLevel')">
            <el-select v-model="form.shoplevel" filterable clearable :placeholder="t('otbPlan.shop.phLevel')">
              <el-option v-for="o in dictOpts('shoplevel')" :key="o.value" :label="o.label" :value="o.value" />
            </el-select>
          </el-form-item></el-col>
          <el-col :span="12"><el-form-item :label="t('otbPlan.shop.fldClass')">
            <el-select v-model="form.shopclass" filterable clearable :placeholder="t('otbPlan.shop.phClass')">
              <el-option v-for="o in dictOpts('shopclass')" :key="o.value" :label="o.label" :value="o.value" />
            </el-select>
          </el-form-item></el-col>
          <el-col :span="12"><el-form-item :label="t('otbPlan.shop.fldType')">
            <el-select v-model="form.shoptype" filterable clearable :placeholder="t('otbPlan.shop.phType')">
              <el-option v-for="o in dictOpts('shoptype')" :key="o.value" :label="o.label" :value="o.value" />
            </el-select>
          </el-form-item></el-col>
          <el-col :span="12"><el-form-item :label="t('otbPlan.shop.fldStatus')">
            <el-select v-model="form.shopstatus" filterable clearable :placeholder="t('otbPlan.shop.phStatus')">
              <el-option v-for="o in dictOpts('shopstatus')" :key="o.value" :label="o.label" :value="o.value" />
            </el-select>
          </el-form-item></el-col>
          <el-col :span="12"><el-form-item :label="t('otbPlan.shop.fldOpen')">
            <el-date-picker
              v-model="form.openingtime" type="date" value-format="YYYY-MM-DD"
              :placeholder="t('otbPlan.shop.phOpenDate')" style="width: 100%"
            />
          </el-form-item></el-col>
          <el-col :span="12"><el-form-item :label="t('otbPlan.shop.fldClose')">
            <el-date-picker
              v-model="form.closetime" type="date" value-format="YYYY-MM-DD"
              :placeholder="t('otbPlan.shop.phCloseDate')" style="width: 100%"
            />
          </el-form-item></el-col>
        </el-row>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">{{ t('otbPlan.common.cancel') }}</el-button>
        <el-button v-action="'save'" type="primary" :loading="saving" @click="save">{{ t('otbPlan.common.save') }}</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, nextTick, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Search, Plus, Download, Refresh, RefreshRight, Files, Upload, UploadFilled,
} from '@element-plus/icons-vue'
import { otbPlanningApi, downloadBlob } from '../../../api/otbPlanning'
import { rawFile } from './shared'

interface TreeNode { key: string; label: string; count: number; children?: TreeNode[] }

const { t } = useI18n()

const rows = ref<any[]>([])
const loading = ref(false)
const syncing = ref(false)
const saving = ref(false)

/** 仅当明细一条数据都没有时，才允许从源表同步 */
const canSync = computed(() => !loading.value && rows.value.length === 0)

const keyword = ref('')
const filterCountry = ref('')
const filterBrand = ref('')
const filterStatus = ref('')

const treeRef = ref<any>(null)
const treeData = ref<TreeNode[]>([])
const treeFilter = ref('')
const selectedKey = ref('')
const selectedPath = ref('')

const page = ref(1)
const pageSize = ref(50)

const detailVisible = ref(false)
const detailRow = ref<any>(null)

const dialogVisible = ref(false)
const editing = ref(false)
const form = ref<any>({})

const importVisible = ref(false)
const importing = ref(false)
const importFile = ref<File | null>(null)

/** 与主数据「机构资料」同一套编码字典：{字段: {编码: 名称}} */
const lookups = ref<Record<string, Record<string, string>>>({})

const detailFields = computed(() => [
  { field: 'shopid', label: t('otbPlan.shop.fldShopId') },
  { field: 'shopname', label: t('otbPlan.shop.fldShopName') },
  { field: 'shoplname', label: t('otbPlan.shop.fldShopLname') },
  { field: 'brand', label: t('otbPlan.shop.fldBrand') },
  { field: 'country', label: t('otbPlan.shop.fldCountry') },
  { field: 'city', label: t('otbPlan.shop.fldCity') },
  { field: 'shoplevel', label: t('otbPlan.shop.fldLevel') },
  { field: 'shopclass', label: t('otbPlan.shop.fldClass') },
  { field: 'shoptype', label: t('otbPlan.shop.fldType') },
  { field: 'shopstatus', label: t('otbPlan.shop.fldStatus') },
  { field: 'openingtime', label: t('otbPlan.shop.fldOpen') },
  { field: 'closetime', label: t('otbPlan.shop.fldClose') },
  { field: 'creator', label: t('otbPlan.common.creator') },
  { field: 'createtime', label: t('otbPlan.common.createTime') },
  { field: 'modifier', label: t('otbPlan.common.modifier') },
  { field: 'modifytime', label: t('otbPlan.common.modifyTime') },
  { field: 'sync_time', label: t('otbPlan.shop.fldSyncTime') },
])

/** 编码 → 名称；字典缺失时原样返回编码 */
function nameOf(field: string, code: any): string {
  if (code === null || code === undefined || code === '') return '—'
  const map = lookups.value[field]
  const hit = map ? map[String(code)] : ''
  return hit || String(code)
}

/** 编码 → 名称，空值归入「未分类」 */
function labelOf(field: string, code: any): string {
  if (code === null || code === undefined || String(code).trim() === '') return t('otbPlan.shop.uncategorized')
  return nameOf(field, code)
}

/** 字典字段转下拉选项（value=编码，label=名称） */
function lookupOpts(field: string): Array<{ value: string; label: string }> {
  const map = lookups.value[field] || {}
  return Object.entries(map)
    .map(([value, label]) => ({ value, label: label || value }))
    .sort((a, b) => a.label.localeCompare(b.label))
}

/** 弹窗用：字典选项 + 当前值兜底（源表存在名称/脏值时也能看见并改掉） */
function dictOpts(field: string): Array<{ value: string; label: string }> {
  const opts = lookupOpts(field)
  const cur = form.value[field]
  if (cur !== null && cur !== undefined && String(cur).trim() !== '') {
    const key = String(cur)
    if (!opts.some((o) => o.value === key)) {
      opts.unshift({ value: key, label: `${key}${t('otbPlan.common.unmatchedDict')}` })
    }
  }
  return opts
}

const countryOpts = computed(() => lookupOpts('country'))
const brandOpts = computed(() => lookupOpts('brand'))
const statusOpts = computed(() => lookupOpts('shopstatus'))

/** 列表过滤：左侧树节点 + 顶部查询条件，统一按「显示名称」比对 */
const filtered = computed(() => {
  const kw = keyword.value.trim().toLowerCase()
  const [ck, cc] = selectedKey.value.split('|')
  return rows.value.filter((r) => {
    if (ck && ck.startsWith('c:') && labelOf('country', r.country) !== ck.slice(2)) return false
    if (cc && cc.startsWith('t:') && labelOf('city', r.city) !== cc.slice(2)) return false
    if (filterCountry.value && labelOf('country', r.country) !== nameOf('country', filterCountry.value)) return false
    if (filterBrand.value && labelOf('brand', r.brand) !== nameOf('brand', filterBrand.value)) return false
    if (filterStatus.value && labelOf('shopstatus', r.shopstatus) !== nameOf('shopstatus', filterStatus.value)) return false
    if (!kw) return true
    return [r.shopid, r.shopname, r.shoplname].some((v) => String(v ?? '').toLowerCase().includes(kw))
  })
})

const pagedRows = computed(() => {
  const start = (page.value - 1) * pageSize.value
  return filtered.value.slice(start, start + pageSize.value)
})

function indexOf(i: number) {
  return (page.value - 1) * pageSize.value + i + 1
}

function dateOf(v: any) {
  if (!v) return '—'
  return String(v).slice(0, 10)
}

/** 日期转 YYYY-MM-DD，供日期选择器回填 */
function dateStr(v: any) {
  if (!v) return ''
  return String(v).slice(0, 10)
}

const DICT_FIELDS = ['brand', 'country', 'city', 'shoplevel', 'shopclass', 'shoptype', 'shopstatus']

function displayValue(field: string, val: any) {
  if (field === 'openingtime' || field === 'closetime') return dateOf(val)
  if (field === 'modifytime' || field === 'createtime' || field === 'sync_time') {
    return val ? String(val).replace('T', ' ').slice(0, 19) : '—'
  }
  if (DICT_FIELDS.includes(field)) return nameOf(field, val)
  return val === null || val === undefined || val === '' ? '—' : String(val)
}

/**
 * 左侧树按「显示名称」聚合，而不是按原始编码。
 * 源表存在同一维度既有编码又有名称的情况（如 country='04' 与 country='BAHRAIN'），
 * 按编码聚合会裂成两个同名节点，按名称聚合才能真正合并。
 */
function buildTree() {
  const map = new Map<string, TreeNode>()
  rows.value.forEach((r) => {
    const countryLabel = labelOf('country', r.country)
    const cityLabel = labelOf('city', r.city)

    let cnode = map.get(countryLabel)
    if (!cnode) {
      cnode = { key: `c:${countryLabel}`, label: countryLabel, count: 0, children: [] }
      map.set(countryLabel, cnode)
    }
    cnode.count += 1

    const key = `c:${countryLabel}|t:${cityLabel}`
    const child = cnode.children!.find((x) => x.key === key)
    if (child) child.count += 1
    else cnode.children!.push({ key, label: cityLabel, count: 1 })
  })
  const list = Array.from(map.values()).sort((a, b) => b.count - a.count)
  list.forEach((n) => n.children!.sort((a, b) => b.count - a.count))
  treeData.value = list
}

watch(treeFilter, (v) => { treeRef.value?.filter(v) })

function filterNode(value: string, data: any) {
  if (!value) return true
  return String(data.label || '').toLowerCase().includes(value.toLowerCase())
}

function onNodeClick(data: TreeNode, node: any) {
  selectedKey.value = data.key
  const parts: string[] = []
  let cur = node
  while (cur && cur.data) {
    if (cur.data.label) parts.unshift(cur.data.label)
    cur = cur.parent
  }
  selectedPath.value = parts.join(' / ')
  page.value = 1
}

function selectAll() {
  selectedKey.value = ''
  selectedPath.value = ''
  treeRef.value?.setCurrentKey(null)
  page.value = 1
}

function applyFilter() {
  page.value = 1
}

function reset() {
  keyword.value = ''
  filterCountry.value = ''
  filterBrand.value = ''
  filterStatus.value = ''
  selectAll()
}

async function loadLookups() {
  try {
    const res = await otbPlanningApi.shopLookups()
    lookups.value = res.lookups || {}
  } catch { lookups.value = {} }
}

async function loadData() {
  loading.value = true
  try {
    const res = await otbPlanningApi.shopList()
    rows.value = res.items || []
    buildTree()
    await nextTick()
    treeData.value.forEach((n) => {
      const node = treeRef.value?.getNode(n.key)
      if (node) node.expanded = false
    })
  } finally { loading.value = false }
}

async function sync() {
  syncing.value = true
  try {
    const res = await otbPlanningApi.shopSync()
    ElMessage.success(t('otbPlan.shop.syncOk', { n: res.synced }))
    await loadData()
  } finally { syncing.value = false }
}

function emptyForm() {
  return {
    shopid: '', shopname: '', shoplname: '', brand: '', country: '', city: '',
    shoplevel: '', shopclass: '', shoptype: '', shopstatus: '', openingtime: '', closetime: '',
  }
}

function openCreate() {
  editing.value = false
  form.value = emptyForm()
  dialogVisible.value = true
}

function openEdit(row: any) {
  editing.value = true
  form.value = {
    ...row,
    openingtime: dateStr(row.openingtime),
    closetime: dateStr(row.closetime),
  }
  detailVisible.value = false
  dialogVisible.value = true
}

/** 城市字典是全局编码，切换国家后清空，避免残留跨国家的城市 */
function onCountryChange() {
  form.value.city = ''
}

function openDetail(row: any) {
  detailRow.value = row
  detailVisible.value = true
}

async function save() {
  if (!form.value.shopid) { ElMessage.warning(t('otbPlan.shop.msgShopId')); return }
  saving.value = true
  try {
    const data: any = { ...form.value }
    delete data.id
    delete data.createtime
    delete data.modifytime
    delete data.sync_time
    // 日期列不接受空串，未填则置空
    if (!data.openingtime) data.openingtime = null
    if (!data.closetime) data.closetime = null
    if (editing.value) await otbPlanningApi.shopUpdate(form.value.id, data)
    else await otbPlanningApi.shopCreate(data)
    ElMessage.success(t('otbPlan.common.saveOk'))
    dialogVisible.value = false
    await loadData()
  } finally { saving.value = false }
}

async function del(row: any) {
  if (!row) return
  await ElMessageBox.confirm(t('otbPlan.shop.delConfirm', { id: row.shopid }), t('otbPlan.common.tip'), { type: 'warning' })
  await otbPlanningApi.shopDelete(row.id)
  ElMessage.success(t('otbPlan.common.deleted'))
  detailVisible.value = false
  await loadData()
}

async function exportData() {
  const blob = await otbPlanningApi.shopExport()
  downloadBlob(blob, t('otbPlan.shop.exportFileName'))
}

function openImport() {
  importFile.value = null
  importVisible.value = true
}

function onFileChange(file: any) {
  importFile.value = rawFile(file)
}

async function downloadTemplate() {
  const blob = await otbPlanningApi.shopTemplate()
  downloadBlob(blob, t('otbPlan.shop.tplFileName'))
}

async function submitImport() {
  if (!importFile.value) { ElMessage.warning(t('otbPlan.shop.msgFile')); return }
  importing.value = true
  try {
    const res = await otbPlanningApi.shopImport(importFile.value)
    const errs: string[] = res.errors || []
    if (errs.length) {
      ElMessage.warning(t('otbPlan.shop.importWarn', { i: res.inserted, u: res.updated, n: errs.length, e: errs[0] }))
    } else {
      ElMessage.success(t('otbPlan.shop.importOk', { i: res.inserted, u: res.updated, s: res.skipped }))
    }
    importVisible.value = false
    await loadData()
  } finally { importing.value = false }
}

onMounted(async () => {
  await loadLookups()
  await loadData()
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
  margin-right: 8px;
}
.master-detail-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px 20px; }
.master-detail-item { border-bottom: 1px solid var(--fa-border-subtle, #eef0f3); padding-bottom: 8px; }
.master-detail-label { font-size: 12px; color: var(--fa-text-3, #6b7280); margin-bottom: 4px; }
.master-detail-value { font-size: 13px; color: var(--fa-text-1, #111827); word-break: break-all; }
.import-tip { font-size: 12px; color: var(--fa-text-3, #6b7280); line-height: 1.9; margin-bottom: 8px; }
.import-actions { margin-bottom: 8px; }

.search-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 8px 16px;
}
.search-grid :deep(.el-form-item) {
  display: flex; flex-direction: row; align-items: center; margin-bottom: 0;
}
.search-grid :deep(.el-form-item__label) {
  width: 100px !important; flex: 0 0 100px; text-align: right; padding: 0 8px 0 0;
  line-height: 32px; font-size: 12px; color: var(--fa-text-3, #6b7280);
}
.search-grid :deep(.el-form-item__content) { flex: 1; min-width: 0; }
.search-grid :deep(.el-input),
.search-grid :deep(.el-select),
.search-grid :deep(.el-date-editor) { width: 100%; }
@media (max-width: 1400px) { .search-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
</style>
