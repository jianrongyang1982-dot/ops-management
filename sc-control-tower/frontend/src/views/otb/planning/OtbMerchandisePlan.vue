<template>
  <div class="list-page">
    <div class="target-split">
      <!-- 左：品类树（品类→大类→中类→小类），可折叠 -->
      <div v-show="treeVisible" class="tree-pane">
        <div class="tree-head">
          <span>{{ t('otbPlan.merch.treeTitle') }}</span>
          <el-tooltip :content="t('otbPlan.priceBand.collapseTree')" placement="top">
            <span class="tree-toggle" @click="treeVisible = false"><el-icon><ArrowLeft /></el-icon></span>
          </el-tooltip>
        </div>
        <div class="tree-search">
          <el-input v-model="treeFilter" :placeholder="t('otbPlan.priceBand.treeFilterPh')" clearable size="small">
            <template #prefix><el-icon><Search /></el-icon></template>
          </el-input>
        </div>
        <div class="tree-body">
          <div class="tree-all" :class="{ active: !selectedNode }" @click="selectAll">
            <el-icon><Files /></el-icon><span>{{ t('otbPlan.common.all') }}</span>
          </div>
          <el-tree
            ref="treeRef" :data="treeData" node-key="id"
            :props="{ label: 'name', children: 'children' }"
            :filter-node-method="filterNode" highlight-current :expand-on-click-node="false"
            :default-expanded-keys="expandedKeys" @node-click="onNodeClick"
          >
            <template #default="{ data }">
              <span class="tree-node">
                <span class="tree-node-label" :title="data.name">{{ data.name }}</span>
                <span class="tree-node-level">L{{ data.level }}</span>
              </span>
            </template>
          </el-tree>
          <div v-if="!treeData.length" class="tree-empty">{{ t('otbPlan.priceBand.treeEmpty') }}</div>
        </div>
      </div>
      <el-tooltip v-if="!treeVisible" :content="t('otbPlan.priceBand.expandTree')" placement="right">
        <span class="tree-open-handle" @click="treeVisible = true"><el-icon><ArrowRight /></el-icon></span>
      </el-tooltip>

      <!-- 右：查询区 + 商品企划网格 -->
      <div class="right-pane">
        <div class="search-card">
          <el-form :inline="true" @submit.prevent>
            <el-form-item :label="t('otbPlan.common.fiscalYear')">
              <el-select v-model="fiscalYear" style="width: 120px" @change="onFiscalChange">
                <el-option v-for="y in FISCAL_YEARS" :key="y" :label="y" :value="y" />
              </el-select>
            </el-form-item>
            <el-form-item :label="t('otbPlan.common.bu')">
              <el-select v-model="buCode" filterable style="width: 170px" @change="onBuChange">
                <el-option v-for="b in buList" :key="b.bu_code" :label="`${b.bu_code} ${b.bu_name || ''}`" :value="b.bu_code" />
              </el-select>
            </el-form-item>
            <el-form-item :label="t('otbPlan.shop.brand')">
              <el-select v-model="brand" filterable :placeholder="t('otbPlan.common.all')" style="width: 170px" @change="onBrandChange">
                <el-option v-for="b in brandOpts" :key="b" :label="b" :value="b" />
              </el-select>
            </el-form-item>
            <el-form-item :label="t('otbPlan.merch.colSeason')">
              <el-select v-model="season" clearable filterable :placeholder="t('otbPlan.common.all')" style="width: 150px" @change="loadData">
                <el-option v-for="s in seasonOpts" :key="s" :label="s" :value="s" />
              </el-select>
            </el-form-item>
          </el-form>
          <div class="search-card-actions">
            <el-button :loading="loading" @click="loadData"><el-icon><Refresh /></el-icon> {{ t('otbPlan.common.refresh') }}</el-button>
          </div>
        </div>

        <div class="table-card">
          <div class="table-toolbar">
            <div class="table-toolbar-left">
              <el-button v-action="'create'" type="primary" @click="openCreate"><el-icon><Plus /></el-icon> {{ t('otbPlan.common.add') }}</el-button>
              <el-button v-action="'init'" type="success" :loading="generating" @click="initFromBand">
                <el-icon><MagicStick /></el-icon> {{ t('otbPlan.merch.initFromBand') }}
              </el-button>
              <el-button v-action="'import'" :loading="importing" @click="openImport"><el-icon><Upload /></el-icon> {{ t('otbPlan.merch.importBtn') }}</el-button>
              <el-button v-action="'download_template'" @click="downloadTpl"><el-icon><Download /></el-icon> {{ t('otbPlan.merch.downloadTpl') }}</el-button>
            </div>
            <div class="table-toolbar-right">
              <span class="muted">{{ t('otbPlan.merch.tip') }}</span>
            </div>
          </div>

          <div class="table-flex">
            <el-table :data="displayRows" v-loading="loading" border stripe size="small" height="100%">
              <el-table-column type="index" :label="t('otbPlan.common.seq')" width="56" align="center" />
              <el-table-column prop="brand" :label="t('otbPlan.merch.colBrand')" width="120" show-overflow-tooltip />
              <el-table-column prop="season" :label="t('otbPlan.merch.colSeason')" width="120" />
              <el-table-column prop="category_id" :label="t('otbPlan.merch.colCatId')" width="100" />
              <el-table-column :label="t('otbPlan.merch.colCat')" width="150" show-overflow-tooltip>
                <template #default="{ row }">
                  <div>{{ row.category_name }}</div>
                  <div class="sub-en">{{ row.category_name_en }}</div>
                </template>
              </el-table-column>
              <el-table-column prop="group_name" :label="t('otbPlan.merch.colGroup')" width="110" show-overflow-tooltip />
              <el-table-column prop="subgroup_name" :label="t('otbPlan.merch.colSubgroup')" width="130" show-overflow-tooltip />
              <el-table-column prop="subsub_name" :label="t('otbPlan.merch.colSubsub')" min-width="160" show-overflow-tooltip />
              <el-table-column prop="band" :label="t('otbPlan.merch.colBand')" width="110" />
              <el-table-column prop="avg_price" :label="t('otbPlan.merch.colAvg')" width="100" align="right">
                <template #default="{ row }">{{ fmt(row.avg_price) }}</template>
              </el-table-column>
              <el-table-column prop="spu_qty" :label="t('otbPlan.merch.colSpu')" width="100" align="right" />
              <el-table-column prop="skc_qty" :label="t('otbPlan.merch.colSkc')" width="110" align="right" />
              <el-table-column prop="sku_qty" :label="t('otbPlan.merch.colSku')" width="100" align="right" />
              <el-table-column prop="source" :label="t('otbPlan.merch.colSource')" width="90" align="center">
                <template #default="{ row }">
                  <el-tag size="small" :type="row.source === 'auto' ? 'info' : 'success'">{{ row.source === 'auto' ? t('otbPlan.merch.auto') : t('otbPlan.merch.manual') }}</el-tag>
                </template>
              </el-table-column>
              <el-table-column :label="t('otbPlan.common.operation')" width="110" fixed="right">
                <template #default="{ row }">
                  <el-button link class="op-btn" @click="openEdit(row)"><el-icon><EditPen /></el-icon></el-button>
                  <el-button link class="op-btn is-del" @click="del(row)"><el-icon><Delete /></el-icon></el-button>
                </template>
              </el-table-column>
            </el-table>
          </div>
        </div>
      </div>
    </div>

    <!-- 新增/编辑 -->
    <el-dialog v-model="dialogVisible" :title="editing ? t('otbPlan.merch.editTitle') : t('otbPlan.merch.addTitle')" width="760px" destroy-on-close append-to-body>
      <el-form :model="form" label-width="110px">
        <el-row :gutter="12">
          <el-col :span="12"><el-form-item :label="t('otbPlan.merch.colBrand')"><el-input v-model="form.brand" :placeholder="brand || t('otbPlan.common.all')" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item :label="t('otbPlan.merch.colSeason')"><el-select v-model="form.season" filterable allow-create clearable :placeholder="t('otbPlan.merch.phSeason')" style="width: 100%"><el-option v-for="s in formSeasonOpts" :key="s" :label="s" :value="s" /></el-select></el-form-item></el-col>
          <el-col :span="12"><el-form-item :label="t('otbPlan.merch.fldCatId')" required><el-input v-model="form.category_id" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item :label="t('otbPlan.merch.fldCatZh')"><el-input v-model="form.category_name" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item :label="t('otbPlan.merch.fldCatEn')"><el-input v-model="form.category_name_en" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item :label="t('otbPlan.merch.fldGroupZh')"><el-input v-model="form.group_name" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item :label="t('otbPlan.merch.fldGroupEn')"><el-input v-model="form.group_name_en" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item :label="t('otbPlan.merch.fldSubgroupZh')"><el-input v-model="form.subgroup_name" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item :label="t('otbPlan.merch.fldSubgroupEn')"><el-input v-model="form.subgroup_name_en" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item :label="t('otbPlan.merch.fldSubsubZh')"><el-input v-model="form.subsub_name" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item :label="t('otbPlan.merch.fldSubsubEn')"><el-input v-model="form.subsub_name_en" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item :label="t('otbPlan.merch.fldBand')"><el-input v-model="form.band" :placeholder="t('otbPlan.merch.phBand')" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item :label="t('otbPlan.merch.fldAvg')"><el-input-number v-model="form.avg_price" :min="0" :precision="2" style="width: 100%" /></el-form-item></el-col>
          <el-col :span="8"><el-form-item :label="t('otbPlan.merch.fldSpu')"><el-input-number v-model="form.spu_qty" :min="0" :controls="false" style="width: 100%" /></el-form-item></el-col>
          <el-col :span="8"><el-form-item :label="t('otbPlan.merch.fldSkc')"><el-input-number v-model="form.skc_qty" :min="0" :controls="false" style="width: 100%" /></el-form-item></el-col>
          <el-col :span="8"><el-form-item :label="t('otbPlan.merch.fldSku')"><el-input-number v-model="form.sku_qty" :min="0" :controls="false" style="width: 100%" /></el-form-item></el-col>
        </el-row>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">{{ t('otbPlan.common.cancel') }}</el-button>
        <el-button v-action="'save'" type="primary" :loading="saving" @click="save">{{ t('otbPlan.common.save') }}</el-button>
      </template>
    </el-dialog>

    <!-- 导入 -->
    <el-dialog v-model="importVisible" :title="t('otbPlan.merch.importTitle')" width="540px" destroy-on-close append-to-body>
      <div class="import-tip">
        <p>{{ t('otbPlan.merch.importTip1') }}</p>
        <p class="muted">{{ t('otbPlan.merch.importTip2') }}</p>
        <el-button v-action="'download_template'" link type="primary" @click="downloadTpl">{{ t('otbPlan.merch.downloadTpl') }}</el-button>
      </div>
      <el-upload
        drag :auto-upload="false" :limit="1" :show-file-list="true"
        accept=".xlsx,.xls" :on-change="onFileChange" :on-remove="() => (importFile = null)"
      >
        <el-icon class="el-icon--upload"><UploadFilled /></el-icon>
        <div class="el-upload__text">{{ t('otbPlan.common.uploadDrag') }}<em>{{ t('otbPlan.common.uploadClick') }}</em></div>
      </el-upload>
      <template #footer>
        <el-button @click="importVisible = false">{{ t('otbPlan.common.cancel') }}</el-button>
        <el-button v-action="'start_import'" type="primary" :loading="importing" :disabled="!importFile" @click="doImport">{{ t('otbPlan.common.startImport') }}</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, onMounted, nextTick } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Refresh, MagicStick, EditPen, Delete, ArrowLeft, ArrowRight, Search, Files, Upload, Download, UploadFilled } from '@element-plus/icons-vue'
import { otbPlanningApi } from '../../../api/otbPlanning'
import { otbPriceBandApi } from '../../../api/otbPriceBand'
import { downloadBlob } from '../../../api/otbPlanning'
import { FISCAL_YEARS, fmt, rawFile } from './shared'

const { t } = useI18n()

const fiscalYear = ref(FISCAL_YEARS[0])
const buCode = ref('')
const brand = ref('')
const season = ref('')
const buList = ref<any[]>([])
const brandOpts = ref<string[]>([])
const seasonOpts = ref<string[]>([])
const brandSeasonMap = ref<Record<string, string[]>>({})
const treeData = ref<any[]>([])
const treeFilter = ref('')
const treeRef = ref<any>(null)
const treeVisible = ref(true)
const selectedNode = ref<any>(null)
const rows = ref<any[]>([])
const loading = ref(false)
const saving = ref(false)
const generating = ref(false)
const importing = ref(false)
const dialogVisible = ref(false)
const editing = ref(false)
const form = ref<any>({})
const importVisible = ref(false)
const importFile = ref<File | null>(null)

const expandedKeys = computed(() => treeData.value.map((n) => n.id))

/** 编辑弹窗的季节下拉：优先按当前行品牌取季节，回退到全年季节合集（避免品牌筛选=全部时无选项） */
const formSeasonOpts = computed(() => {
  const b = String(form.value.brand || '').trim()
  return (b && brandSeasonMap.value[b]) ? brandSeasonMap.value[b] : seasonOpts.value
})

/** 选中节点对应的品类编码（编码带层级前缀，前 3 位即品类） */
const selectedCategoryId = computed(() => selectedNode.value ? String(selectedNode.value.id).slice(0, 3) : '')

const displayRows = computed(() => {
  const node = selectedNode.value
  if (!node) return rows.value
  const cid = String(node.id).slice(0, 3)
  let rs = rows.value.filter((r) => String(r.category_id) === cid)
  if (node.level === 5) rs = rs.filter((r) => r.subsub_name === node.name || r.subsub_name_en === node.name_en)
  else if (node.level === 4) rs = rs.filter((r) => r.subgroup_name === node.name || r.subgroup_name_en === node.name_en)
  else if (node.level === 3) rs = rs.filter((r) => r.group_name === node.name || r.group_name_en === node.name_en)
  return rs
})

watch(treeFilter, (v) => treeRef.value?.filter(v))

function filterNode(value: string, data: any) {
  if (!value) return true
  return String(data.name || '').toLowerCase().includes(value.toLowerCase())
}

function emptyForm() {
  return {
    brand: brand.value, season: season.value || '', category_id: '', category_name: '', category_name_en: '',
    group_name: '', group_name_en: '', subgroup_name: '', subgroup_name_en: '',
    subsub_name: '', subsub_name_en: '', band: '', avg_price: 0, spu_qty: 0, skc_qty: 0, sku_qty: 0,
  }
}

async function loadBu() {
  const b = await otbPlanningApi.buOptions()
  buList.value = b.items || []
  if (buList.value.length && !buCode.value) buCode.value = buList.value[0].bu_code
}

async function loadBrands() {
  const r = await otbPriceBandApi.brands(buCode.value)
  brandOpts.value = (r.items || []).map((x: any) => x.brand_name)
  if (!brand && brandOpts.value.length) brand.value = brandOpts.value[0]
}

/** 加载该财年全部品牌的季节设定：union 供顶部筛选，按品牌建映射供编辑弹窗使用 */
async function loadSeasonOpts() {
  seasonOpts.value = []
  brandSeasonMap.value = {}
  try {
    const r = await otbPlanningApi.brandSeasonList(fiscalYear.value, '')
    const union = new Set<string>()
    const map: Record<string, Set<string>> = {}
    ;(r.items || []).forEach((x: any) => {
      const v = String(x.season_year || x.season_code || '').trim()
      if (!v) return
      union.add(v)
      const name = String(x.brand_name || '').trim()
      const code = String(x.brand_code || '').trim()
      ;[name, code].forEach((k) => { if (k) { if (!map[k]) map[k] = new Set<string>(); map[k].add(v) } })
    })
    seasonOpts.value = Array.from(union)
    const out: Record<string, string[]> = {}
    Object.keys(map).forEach((k) => { out[k] = Array.from(map[k]) })
    brandSeasonMap.value = out
  } catch { seasonOpts.value = []; brandSeasonMap.value = {} }
}

async function loadTree() {
  const r = await otbPriceBandApi.tree(buCode.value, brand.value)
  treeData.value = r.items || []
  await nextTick()
}

async function loadData() {
  if (!buCode.value) return
  loading.value = true
  try {
    const res = await otbPlanningApi.planList(fiscalYear.value, buCode.value, brand.value, season.value)
    rows.value = res.items || []
  } finally { loading.value = false }
}

function selectAll() {
  selectedNode.value = null
  treeRef.value?.setCurrentKey(null)
}

function onNodeClick(data: any) {
  selectedNode.value = data
}

async function onBuChange() {
  brand.value = ''
  season.value = ''
  selectedNode.value = null
  await loadBrands()
  await loadSeasonOpts()
  await loadTree()
  await loadData()
}

async function onBrandChange() {
  season.value = ''
  selectedNode.value = null
  await loadSeasonOpts()
  await loadTree()
  await loadData()
}

async function onFiscalChange() {
  season.value = ''
  await loadSeasonOpts()
  await loadData()
}

async function initFromBand() {
  if (!brand.value) { ElMessage.warning(t('otbPlan.merch.msgBrand')); return }
  const cid = selectedCategoryId.value
  if (!cid) { ElMessage.warning(t('otbPlan.merch.msgPickCat')); return }
  generating.value = true
  try {
    const res = await otbPriceBandApi.initFromBand({
      fiscalYear: fiscalYear.value, buCode: buCode.value, brand: brand.value, categoryId: cid,
    })
    if (res.total === 0) ElMessage.warning(res.message || t('otbPlan.merch.initEmpty'))
    else if (res.created === 0 && (res.skipped || 0) > 0) ElMessage.warning(t('otbPlan.merch.initSkipped', { s: res.skipped }))
    else ElMessage.success(t('otbPlan.merch.initOk', { c: res.created, t: res.total }))
    await loadData()
  } finally { generating.value = false }
}

function openCreate() {
  editing.value = false
  form.value = emptyForm()
  dialogVisible.value = true
}

function openEdit(row: any) {
  editing.value = true
  form.value = { ...row }
  dialogVisible.value = true
}

async function save() {
  if (!form.value.category_id) { ElMessage.warning(t('otbPlan.merch.msgCatId')); return }
  if (!buCode.value) { ElMessage.warning(t('otbPlan.merch.msgBu')); return }
  saving.value = true
  try {
    const data = { ...form.value, fiscal_year: fiscalYear.value, bu_code: buCode.value, brand: form.value.brand || brand.value }
    delete data.id; delete data.createtime; delete data.modifytime
    if (editing.value) await otbPlanningApi.planUpdate(form.value.id, data)
    else await otbPlanningApi.planCreate(data)
    ElMessage.success(t('otbPlan.common.saveOk'))
    dialogVisible.value = false
    await loadData()
  } finally { saving.value = false }
}

async function del(row: any) {
  await ElMessageBox.confirm(t('otbPlan.merch.delConfirm', { c: row.category_id, b: row.band }), t('otbPlan.common.tip'), { type: 'warning' })
  await otbPlanningApi.planDelete(row.id)
  ElMessage.success(t('otbPlan.common.deleted'))
  await loadData()
}

function openImport() {
  importFile.value = null
  importVisible.value = true
}

function onFileChange(file: any) {
  importFile.value = rawFile(file)
}

async function downloadTpl() {
  const blob = await otbPriceBandApi.planTemplate()
  downloadBlob(blob as any, 'OTB商品企划导入模板.xlsx')
}

async function doImport() {
  if (!importFile.value) { ElMessage.warning(t('otbPlan.common.noData')); return }
  if (!brand.value) { ElMessage.warning(t('otbPlan.merch.msgBrand')); return }
  importing.value = true
  try {
    const res = await otbPriceBandApi.planImport(importFile.value, {
      fiscalYear: fiscalYear.value, buCode: buCode.value, brand: brand.value,
    })
    ElMessage.success(t('otbPlan.merch.importOk', { i: res.inserted, u: res.updated, s: res.skipped }))
    importVisible.value = false
    await loadData()
  } finally { importing.value = false }
}

onMounted(async () => {
  await loadBu()
  await loadBrands()
  await loadSeasonOpts()
  await loadTree()
  await loadData()
})
</script>

<style scoped>
.muted { color: var(--el-text-color-secondary); font-size: 12px; }
.sub-en { font-size: 11px; color: var(--el-text-color-secondary); }
.import-tip p { margin: 0 0 6px; font-size: 13px; line-height: 1.5; }
.target-split { flex: 1; min-height: 0; display: flex; gap: 10px; position: relative; }
.right-pane { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 12px; min-height: 0; }
.tree-pane {
  width: 240px; flex: 0 0 240px; display: flex; flex-direction: column;
  background: var(--fa-surface, #fff); border: 1px solid var(--fa-border, #e6e8ec);
  border-radius: 6px; box-shadow: var(--fa-shadow-card); overflow: hidden;
}
.tree-head {
  height: 38px; flex: 0 0 38px; display: flex; align-items: center; justify-content: space-between;
  padding: 0 10px; font-weight: 600; font-size: 13px; border-bottom: 1px solid var(--fa-border, #e6e8ec);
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
.tree-all { display: flex; align-items: center; gap: 6px; padding: 6px 10px; border-radius: 4px; font-size: 13px; cursor: pointer; margin-bottom: 2px; }
.tree-all:hover, .tree-all.active { background: var(--el-fill-color-light); color: var(--el-color-primary); }
.tree-node { display: flex; align-items: center; gap: 6px; width: 100%; padding-right: 6px; font-size: 13px; }
.tree-node-label { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.tree-node-level { margin-left: auto; font-size: 10px; color: var(--el-text-color-secondary); }
.tree-empty { text-align: center; color: var(--el-text-color-secondary); font-size: 12px; padding: 16px 0; }
</style>
