<template>
  <div class="list-page ps-page">
    <!-- 查询卡：品牌 / 品类 / 装柜时间(区间) / 发货类型 + 导入/模板/导出 -->
    <div class="search-card">
      <el-form :inline="true" @submit.prevent>
        <el-form-item label="品牌">
          <el-select v-model="q.brand" clearable filterable placeholder="全部" style="width: 150px" @change="search">
            <el-option v-for="b in brandOpts" :key="b" :label="b" :value="b" />
          </el-select>
        </el-form-item>
        <el-form-item label="品类">
          <el-select v-model="q.category" clearable filterable placeholder="全部" style="width: 170px" @change="search">
            <el-option v-for="c in categoryOpts" :key="c" :label="c" :value="c" />
          </el-select>
        </el-form-item>
        <el-form-item label="装柜时间">
          <el-date-picker
            v-model="loadRange" type="daterange" value-format="YYYY-MM-DD"
            start-placeholder="开始日期" end-placeholder="结束日期"
            range-separator="至" style="width: 260px" clearable @change="search"
          />
        </el-form-item>
        <el-form-item label="发货类型">
          <el-select v-model="q.ship_type" clearable placeholder="全部" style="width: 130px" @change="search">
            <el-option v-for="s in shipTypeOpts" :key="s" :label="s" :value="s" />
          </el-select>
        </el-form-item>
      </el-form>
      <div class="search-card-actions">
        <el-button v-action="'/otb/product-shipment:query'" type="primary" :loading="loading" @click="search"><el-icon><Refresh /></el-icon> 查询</el-button>
        <el-button @click="reset"><el-icon><RefreshRight /></el-icon> 重置</el-button>
        <el-button v-action="'/otb/product-shipment:import'" :loading="importing" @click="openImport"><el-icon><Upload /></el-icon> 导入</el-button>
        <el-button v-action="'/otb/product-shipment:download_template'" @click="downloadTpl"><el-icon><Download /></el-icon> 下载模板</el-button>
        <el-button v-action="'/otb/product-shipment:export'" :disabled="!rows.length" @click="doExport"><el-icon><Download /></el-icon> 导出</el-button>
      </div>
    </div>

    <div class="table-card">
      <div class="table-flex">
        <el-table :data="rows" v-loading="loading" border stripe size="small" height="100%">
          <el-table-column type="index" label="序号" width="58" align="center" fixed />
          <el-table-column prop="load_date" label="装柜时间" width="108" fixed align="center" />
          <el-table-column prop="container_no" label="集装箱编号" width="140" fixed show-overflow-tooltip />
          <el-table-column prop="brand" label="品牌" width="100" show-overflow-tooltip />
          <el-table-column prop="category" label="品类" width="120" show-overflow-tooltip />
          <el-table-column prop="cat_code" label="CAT." width="90" show-overflow-tooltip />
          <el-table-column prop="national_code" label="国标码" width="130" show-overflow-tooltip />
          <el-table-column prop="product_name" label="品名" min-width="180" show-overflow-tooltip />
          <el-table-column prop="qty" label="数量" width="90" align="right">
            <template #default="{ row }">{{ fmtNum(row.qty) }}</template>
          </el-table-column>
          <el-table-column prop="first_arrival_date" label="首次到仓时间" width="120" align="center" />
          <el-table-column prop="ship_type" label="发货类型" width="100" align="center">
            <template #default="{ row }">
              <el-tag v-if="row.ship_type" size="small" :type="row.ship_type === '新品' ? 'success' : 'info'">{{ row.ship_type }}</el-tag>
              <span v-else>—</span>
            </template>
          </el-table-column>
          <el-table-column prop="retail_price" label="零售价" width="110" align="right">
            <template #default="{ row }">{{ fmtNum(row.retail_price) }}</template>
          </el-table-column>
          <el-table-column prop="amount" label="金额" width="120" align="right">
            <template #default="{ row }">{{ fmtNum(row.amount) }}</template>
          </el-table-column>
          <el-table-column prop="actual_arrival_date" label="实际到仓时间" width="120" align="center" />
          <el-table-column prop="transport_cycle" label="运输周期(天)" width="100" align="center" />
          <el-table-column prop="expected_arrival_month" label="预计到货月份" width="120" align="center" />
          <el-table-column prop="sales_quarter" label="满足销售的季度" width="120" align="center" />
          <el-table-column prop="remark" label="备注" min-width="160" show-overflow-tooltip />
          <template #empty>
            <span class="muted">暂无数据，可点「导入」上传已发货集装箱商品清单</span>
          </template>
        </el-table>
      </div>
      <div class="pager">
        <el-pagination
          background layout="total, sizes, prev, pager, next, jumper"
          :total="total" :current-page="q.page" :page-size="q.page_size"
          :page-sizes="[20, 50, 100, 200]"
          @current-change="onPage" @size-change="onSize"
        />
      </div>
    </div>

    <!-- 导入弹窗 -->
    <el-dialog v-model="importVisible" title="导入商品发货明细" width="560px" destroy-on-close append-to-body>
      <div class="import-tip">
        <p>请按「下载模板」的列名填写后导入；日期格式 YYYY-MM-DD。</p>
        <p class="muted">重复行按「集装箱编号 + 国标码 + 装柜时间 + 品名」自动更新；模板首行示例仅供参考，导入前请删除。</p>
        <el-button v-action="'download_template'" link type="primary" @click="downloadTpl">下载模板</el-button>
      </div>
      <el-upload
        drag :auto-upload="false" :limit="1" :show-file-list="true"
        accept=".xlsx,.xls" :on-change="onFileChange" :on-remove="() => (importFile = null)"
      >
        <el-icon class="el-icon--upload"><UploadFilled /></el-icon>
        <div class="el-upload__text">拖拽文件到此处，或<em>点击选择</em></div>
      </el-upload>
      <template #footer>
        <el-button @click="importVisible = false">取消</el-button>
        <el-button v-action="'start_import'" type="primary" :loading="importing" :disabled="!importFile" @click="doImport">开始导入</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Refresh, RefreshRight, Upload, Download, UploadFilled } from '@element-plus/icons-vue'
import { otbProductShipmentApi } from '../../api/otbProductShipment'
import { downloadBlob } from '../../api/otbPlanning'
import { rawFile } from './planning/shared'

const loading = ref(false)
const rows = ref<any[]>([])
const total = ref(0)
const brandOpts = ref<string[]>([])
const categoryOpts = ref<string[]>([])
const shipTypeOpts = ref<string[]>(['补货', '新品'])
const loadRange = ref<[string, string] | null>(null)
const q = reactive({ brand: '', category: '', ship_type: '', page: 1, page_size: 20 })

const importing = ref(false)
const importVisible = ref(false)
const importFile = ref<File | null>(null)

function params() {
  return {
    brand: q.brand,
    category: q.category,
    ship_type: q.ship_type,
    load_start: loadRange.value?.[0] || '',
    load_end: loadRange.value?.[1] || '',
    page: q.page,
    page_size: q.page_size,
  }
}

async function loadData() {
  loading.value = true
  try {
    const res: any = await otbProductShipmentApi.list(params())
    rows.value = res.items || []
    total.value = res.total || 0
    if (res.table_missing) ElMessage.warning('商品发货表尚未创建，请先执行建表 SQL：deploy/sql/bidb_otb_product_shipment.sql')
  } finally {
    loading.value = false
  }
}

async function loadOptions() {
  try {
    const res: any = await otbProductShipmentApi.filterOptions()
    brandOpts.value = res.brands || []
    categoryOpts.value = res.categories || []
    if (res.ship_types && res.ship_types.length) shipTypeOpts.value = res.ship_types
  } catch { /* 表未建时忽略 */ }
}

function search() { q.page = 1; loadData() }
function reset() {
  q.brand = ''; q.category = ''; q.ship_type = ''
  loadRange.value = null; q.page = 1
  loadData()
}
function onPage(p: number) { q.page = p; loadData() }
function onSize(s: number) { q.page_size = s; q.page = 1; loadData() }

function fmtNum(v: any) {
  const n = Number(v)
  return (v !== null && v !== undefined && v !== '' && isFinite(n)) ? n.toLocaleString('en-US') : ''
}

function openImport() { importFile.value = null; importVisible.value = true }
function onFileChange(file: any) { importFile.value = rawFile(file) }
async function downloadTpl() {
  const blob = await otbProductShipmentApi.template()
  downloadBlob(blob as any, '商品发货导入模板.xlsx')
}
async function doExport() {
  const blob = await otbProductShipmentApi.export(params())
  downloadBlob(blob as any, '商品发货明细.xlsx')
}
async function doImport() {
  if (!importFile.value) { ElMessage.warning('请选择文件'); return }
  importing.value = true
  try {
    const res: any = await otbProductShipmentApi.importFile(importFile.value)
    ElMessage.success(`导入完成：新增 ${res.inserted}，更新 ${res.updated}，跳过 ${res.skipped}`)
    importVisible.value = false
    await loadOptions()
    await loadData()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || '导入失败')
  } finally {
    importing.value = false
  }
}

onMounted(async () => { await loadOptions(); await loadData() })
</script>

<style scoped>
.ps-page .muted { color: var(--el-text-color-secondary); font-size: 12px; }
.import-tip p { margin: 0 0 6px; font-size: 13px; line-height: 1.5; }
.import-tip .muted { color: var(--el-text-color-secondary); }
</style>
