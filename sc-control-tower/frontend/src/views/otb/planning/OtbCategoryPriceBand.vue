<template>
  <div class="list-page">
    <div class="target-split">
      <!-- 左：品类树（品类→大类→中类→小类），可折叠 -->
      <div v-show="treeVisible" class="tree-pane">
        <div class="tree-head">
          <span>{{ t('otbPlan.priceBand.treeTitle') }}</span>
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

      <!-- 右：查询区 + 小类设定网格 -->
      <div class="right-pane">
        <div class="search-card">
          <el-form :inline="true" @submit.prevent>
            <el-form-item :label="t('otbPlan.common.fiscalYear')">
              <el-select v-model="fiscalYear" style="width: 120px" @change="onFiscal">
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
                <el-option :label="t('otbPlan.common.all')" value="" />
                <el-option v-for="b in brandOpts" :key="b" :label="b" :value="b" />
              </el-select>
            </el-form-item>
          </el-form>
          <div class="search-card-actions">
            <el-button :loading="loading" @click="reload"><el-icon><Refresh /></el-icon> {{ t('otbPlan.common.refresh') }}</el-button>
          </div>
        </div>

        <div class="table-card">
          <div class="table-toolbar">
            <div class="table-toolbar-left">
              <el-button v-action="'save'" type="primary" :loading="saving" @click="save"><el-icon><Select /></el-icon> {{ t('otbPlan.common.save') }}</el-button>
              <el-button :disabled="saving" @click="loadRows(selectedNodeId)"><el-icon><RefreshRight /></el-icon> {{ t('otbPlan.common.reset') }}</el-button>
              <el-button v-action="'import'" :loading="importing" @click="openImport"><el-icon><Upload /></el-icon> {{ t('otbPlan.priceBand.importBtn') }}</el-button>
              <el-button v-action="'download_template'" @click="downloadTpl"><el-icon><Download /></el-icon> {{ t('otbPlan.priceBand.downloadTpl') }}</el-button>
              <el-tag size="small" type="info">{{ t('otbPlan.priceBand.nodeLabel') }}：{{ selectedNodeName || t('otbPlan.common.all') }}</el-tag>
            </div>
            <div class="table-toolbar-right">
              <span class="muted">{{ t('otbPlan.priceBand.setCount', { s: setCount, t: editRows.length }) }}</span>
            </div>
          </div>
          <div class="table-flex">
            <el-table :data="editRows" v-loading="loading" border stripe size="small" height="100%" row-key="subsub_id">
              <el-table-column type="expand" width="44">
                <template #default="{ row }">
                  <div class="band-editor">
                    <div class="band-editor-ttl">
                      {{ t('otbPlan.priceBand.bandDetail') }}
                      <span class="muted">（{{ row.subsub_name }}）</span>
                    </div>
                    <el-table :data="row.bands" size="small" border class="band-subtable">
                      <el-table-column type="index" :label="t('otbPlan.common.seq')" width="56" align="center" />
                      <el-table-column :label="t('otbPlan.priceBand.colBand')" min-width="180">
                        <template #default="{ row: b }">
                          <el-input v-model="b.band" size="small" :placeholder="t('otbPlan.priceBand.phBand')" clearable />
                        </template>
                      </el-table-column>
                      <el-table-column :label="t('otbPlan.priceBand.colAvg')" width="160" align="right">
                        <template #default="{ row: b }">
                          <el-input-number v-model="b.avg_price" :controls="false" :precision="2" :min="0" size="small" style="width: 100%" />
                        </template>
                      </el-table-column>
                      <el-table-column :label="t('otbPlan.common.operation')" width="90" align="center">
                        <template #default="{ $index }">
                          <el-button v-action="'delete'" text type="danger" size="small" @click="removeBand(row, $index)">{{ t('otbPlan.priceBand.delBand') }}</el-button>
                        </template>
                      </el-table-column>
                      <template #empty>
                        <span class="muted">{{ t('otbPlan.priceBand.emptyBand') }}</span>
                      </template>
                    </el-table>
                    <div class="band-editor-actions">
                      <el-button v-action="'create'" text type="primary" size="small" @click="addBand(row)">
                        <el-icon><Plus /></el-icon> {{ t('otbPlan.priceBand.addBand') }}
                      </el-button>
                    </div>
                  </div>
                </template>
              </el-table-column>
              <el-table-column type="index" :label="t('otbPlan.common.seq')" width="56" align="center" />
              <el-table-column :label="t('otbPlan.priceBand.colCat')" width="130" show-overflow-tooltip>
                <template #default="{ row }">{{ row.category_name }} <span class="code-tag">{{ row.category_id }}</span></template>
              </el-table-column>
              <el-table-column prop="group_name" :label="t('otbPlan.priceBand.colGroup')" width="120" show-overflow-tooltip />
              <el-table-column prop="subgroup_name" :label="t('otbPlan.priceBand.colSubgroup')" width="140" show-overflow-tooltip />
              <el-table-column :label="t('otbPlan.priceBand.colSubsub')" min-width="200" show-overflow-tooltip>
                <template #default="{ row }">{{ row.subsub_name }} <span class="code-tag">{{ row.subsub_id }}</span></template>
              </el-table-column>
              <el-table-column :label="t('otbPlan.priceBand.colBand')" min-width="180" show-overflow-tooltip>
                <template #default="{ row }">
                  <span v-if="bandSummary(row)">{{ bandSummary(row) }}</span>
                  <span v-else class="muted">{{ t('otbPlan.priceBand.noneBand') }}</span>
                </template>
              </el-table-column>
              <el-table-column :label="t('otbPlan.priceBand.colAvg')" width="150" align="right" show-overflow-tooltip>
                <template #default="{ row }">
                  <span v-if="bandSummary(row)">{{ avgSummary(row) }}</span>
                  <span v-else class="muted">—</span>
                </template>
              </el-table-column>
              <el-table-column :label="t('otbPlan.priceBand.colTag')" width="130">
                <template #default="{ row }">
                  <el-select v-model="row.category_tag" size="small" clearable :placeholder="t('otbPlan.common.all')">
                    <el-option :label="t('otbPlan.priceBand.tagKey')" value="key" />
                    <el-option :label="t('otbPlan.priceBand.tagNormal')" value="normal" />
                    <el-option :label="t('otbPlan.priceBand.tagOther')" value="other" />
                  </el-select>
                </template>
              </el-table-column>
            </el-table>
          </div>
        </div>
      </div>
    </div>

    <!-- 价格带设定导入 -->
    <el-dialog v-model="importVisible" :title="t('otbPlan.priceBand.importTitle')" width="540px" destroy-on-close append-to-body>
      <div class="import-tip">
        <p>{{ t('otbPlan.priceBand.importTip1') }}</p>
        <p class="muted">{{ t('otbPlan.priceBand.importTip2') }}</p>
        <el-button v-action="'download_template'" link type="primary" @click="downloadTpl">{{ t('otbPlan.priceBand.downloadTpl') }}</el-button>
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
import { ElMessage } from 'element-plus'
import { Search, Refresh, RefreshRight, ArrowLeft, ArrowRight, Select, Plus, Upload, Download, UploadFilled } from '@element-plus/icons-vue'
import { otbPlanningApi } from '../../../api/otbPlanning'
import { otbPriceBandApi } from '../../../api/otbPriceBand'
import { downloadBlob } from '../../../api/otbPlanning'
import { FISCAL_YEARS, rawFile } from './shared'

const { t } = useI18n()

const fiscalYear = ref(FISCAL_YEARS[0])
const buCode = ref('')
const brand = ref('')
const buList = ref<any[]>([])
const brandOpts = ref<string[]>([])
const treeData = ref<any[]>([])
const treeFilter = ref('')
const treeRef = ref<any>(null)
const treeVisible = ref(true)
const selectedNodeId = ref('')
const selectedNodeName = ref('')
const editRows = ref<any[]>([])
const loading = ref(false)
const saving = ref(false)
const importing = ref(false)
const importVisible = ref(false)
const importFile = ref<File | null>(null)

const expandedKeys = computed(() => treeData.value.map((n) => n.id))
const setCount = computed(() => editRows.value.filter((r) =>
  (r.bands && r.bands.some((b: any) => (b.band && b.band !== '') || Number(b.avg_price) > 0)) ||
  (r.category_tag && r.category_tag !== ''),
).length)

function hasBand(b: any) { return (b.band && b.band !== '') || Number(b.avg_price) > 0 }
function bandSummary(row: any) {
  return (row.bands || []).filter(hasBand).map((b: any) => String(b.band || '').trim()).filter(Boolean).join(' / ')
}
function avgSummary(row: any) {
  return (row.bands || []).filter(hasBand).map((b: any) => Number(b.avg_price) > 0 ? Number(b.avg_price).toFixed(2) : '').filter(Boolean).join(' / ')
}
function addBand(row: any) {
  if (!Array.isArray(row.bands)) row.bands = []
  row.bands.push({ band: '', avg_price: 0 })
}
function removeBand(row: any, index: number) {
  row.bands.splice(index, 1)
}

watch(treeFilter, (v) => treeRef.value?.filter(v))

function filterNode(value: string, data: any) {
  if (!value) return true
  return String(data.name || '').toLowerCase().includes(value.toLowerCase())
}

async function loadBu() {
  const b = await otbPlanningApi.buOptions()
  buList.value = b.items || []
  if (buList.value.length && !buCode.value) buCode.value = buList.value[0].bu_code
}

async function loadBrands() {
  const r = await otbPriceBandApi.brands(buCode.value)
  brandOpts.value = (r.items || []).map((x: any) => x.brand_name)
  // 默认按「全部品牌(brand='')」维护，兼容已在全部品牌下配置的价格带；
  // 需要按品牌细分时再手动选择具体品牌。
}

async function loadTree() {
  const r = await otbPriceBandApi.tree(buCode.value, brand.value)
  treeData.value = r.items || []
  await nextTick()
  // 默认选中第一个品类根节点
  if (treeData.value.length && !selectedNodeId.value) {
    const first = treeData.value[0]
    selectNode(first.id, first.name)
  }
}

async function loadRows(nodeId: string) {
  if (!buCode.value) return
  loading.value = true
  try {
    const r = await otbPriceBandApi.rows({
      fiscalYear: fiscalYear.value, buCode: buCode.value, brand: brand.value, nodeId: nodeId || '',
    })
    editRows.value = (r.items || []).map((x: any) => ({
      ...x,
      category_tag: x.category_tag || '',
      bands: Array.isArray(x.bands)
        ? x.bands.map((b: any) => ({ band: b.band || '', avg_price: Number(b.avg_price) || 0 }))
        : [],
    }))
  } finally { loading.value = false }
}

function selectNode(id: string, name: string) {
  selectedNodeId.value = id
  selectedNodeName.value = name
  treeRef.value?.setCurrentKey(id)
  loadRows(id)
}

function onNodeClick(data: any) {
  selectedNodeId.value = data.id
  selectedNodeName.value = data.name
  loadRows(data.id)
}

async function onFiscal() {
  if (selectedNodeId.value) await loadRows(selectedNodeId.value)
}

async function onBuChange() {
  brand.value = ''
  selectedNodeId.value = ''
  await loadBrands()
  await loadTree()
  if (!selectedNodeId.value) await loadRows('')
}

async function onBrandChange() {
  selectedNodeId.value = ''
  await loadTree()
  if (!selectedNodeId.value) await loadRows('')
}

async function reload() {
  selectedNodeId.value = ''
  await loadBrands()
  await loadTree()
  if (!selectedNodeId.value) await loadRows(selectedNodeId.value)
}

async function save() {
  if (!buCode.value) { ElMessage.warning(t('otbPlan.priceBand.msgBu')); return }
  saving.value = true
  try {
    // 全部小类都提交：每个小类携带其 bands 明细（空 bands 表示清空该小类设定）
    const rows: any[] = editRows.value.map((r) => ({
      ...r,
      bands: (r.bands || []).filter(hasBand).map((b: any) => ({ band: String(b.band || '').trim(), avg_price: Number(b.avg_price) || 0 })),
    }))
    const savedCount = rows.reduce((n, r) => n + (r.bands.length || 0), 0)
    await otbPriceBandApi.save({ fiscalYear: fiscalYear.value, buCode: buCode.value, brand: brand.value, rows })
    ElMessage.success(t('otbPlan.priceBand.saveOk', { n: savedCount }))
    await loadRows(selectedNodeId.value)
  } finally { saving.value = false }
}

// ---- 价格带设定导入 / 模板下载 ----
function openImport() {
  importFile.value = null
  importVisible.value = true
}
function onFileChange(file: any) {
  importFile.value = rawFile(file)
}
async function downloadTpl() {
  const blob = await otbPriceBandApi.bandTemplate({
    fiscalYear: fiscalYear.value, buCode: buCode.value, brand: brand.value, nodeId: selectedNodeId.value,
  })
  downloadBlob(blob as any, 'OTB价格带设定导入模板.xlsx')
}
async function doImport() {
  if (!importFile.value) { ElMessage.warning(t('otbPlan.priceBand.msgFile')); return }
  if (!buCode.value) { ElMessage.warning(t('otbPlan.priceBand.msgBu')); return }
  importing.value = true
  try {
    const res: any = await otbPriceBandApi.bandImport(importFile.value, {
      fiscalYear: fiscalYear.value, buCode: buCode.value, brand: brand.value,
    })
    ElMessage.success(t('otbPlan.priceBand.importOk', { i: res.inserted, u: res.updated, s: res.skipped }))
    importVisible.value = false
    await loadTree()
    await loadRows(selectedNodeId.value)
  } finally { importing.value = false }
}

onMounted(async () => {
  await loadBu()
  await loadBrands()
  await loadTree()
  if (!selectedNodeId.value) await loadRows('')
})
</script>

<style scoped>
.muted { color: var(--el-text-color-secondary); font-size: 12px; }
.import-tip p { margin: 0 0 6px; font-size: 13px; line-height: 1.5; }
.code-tag { font-size: 11px; color: var(--el-text-color-secondary); margin-left: 4px; }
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
.tree-node { display: flex; align-items: center; gap: 6px; width: 100%; padding-right: 6px; font-size: 13px; }
.tree-node-label { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.tree-node-level { margin-left: auto; font-size: 10px; color: var(--el-text-color-secondary); }
.tree-empty { text-align: center; color: var(--el-text-color-secondary); font-size: 12px; padding: 16px 0; }
.band-editor { padding: 8px 16px 12px 52px; background: var(--el-fill-color-lighter); }
.band-editor-ttl { font-size: 12px; font-weight: 600; color: var(--el-text-color-regular); margin-bottom: 6px; }
.band-subtable { max-width: 560px; }
.band-editor-actions { margin-top: 6px; }
</style>
