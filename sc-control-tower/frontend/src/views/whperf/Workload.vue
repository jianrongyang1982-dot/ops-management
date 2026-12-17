<template>
  <div class="list-page">
    <div class="search-card">
      <el-form :inline="true" @submit.prevent>
        <el-form-item :label="wt('期间','Period')">
          <el-date-picker v-model="filters.period" type="month" value-format="YYYY-MM" style="width:150px" @change="loadData" />
        </el-form-item>
        <el-form-item :label="wt('岗位','Post')">
          <el-select v-model="filters.post_code" clearable filterable :placeholder="wt('全部','All')" style="width:200px">
            <el-option v-for="p in postOptions" :key="p.postcode" :label="`${p.postcode} ${p.postname}`" :value="p.postcode" />
          </el-select>
        </el-form-item>
        <el-form-item :label="wt('维度','Scope')">
          <el-select v-model="filters.scope" clearable :placeholder="wt('全部','All')" style="width:120px">
            <el-option :label="wt('个人','Personal')" value="个人" />
            <el-option :label="wt('组','Group')" value="组" />
          </el-select>
        </el-form-item>
        <el-form-item :label="wt('关键字','Keyword')">
          <el-input v-model="filters.keyword" :placeholder="wt('工号/组编码','Code')" clearable style="width:160px" @keyup.enter="loadData" />
        </el-form-item>
      </el-form>
      <div class="search-card-actions">
        <el-button type="primary" @click="loadData"><el-icon><Search /></el-icon> {{ wt('查询','Search') }}</el-button>
        <el-button @click="reset"><el-icon><Refresh /></el-icon> {{ wt('重置','Reset') }}</el-button>
      </div>
    </div>

    <div class="table-card">
      <div class="table-toolbar">
        <div class="table-toolbar-left">
          <el-button type="primary" @click="openEdit(null)"><el-icon><Plus /></el-icon> {{ wt('录入作业量','Add') }}</el-button>
          <el-button type="warning" @click="openImport"><el-icon><Upload /></el-icon> {{ wt('导入Excel','Import') }}</el-button>
          <el-button @click="downloadTemplate"><el-icon><Download /></el-icon> {{ wt('下载模板','Template') }}</el-button>
        </div>
        <div class="table-toolbar-right"><span class="muted">{{ wt('共','Total') }} {{ rows.length }}</span></div>
      </div>
      <el-alert v-if="notReady" type="warning" :closable="false" show-icon :title="message" style="margin:8px 12px" />
      <div class="table-flex">
        <el-table :data="rows" v-loading="loading" border stripe size="small" height="100%">
          <el-table-column prop="period" :label="wt('期间','Period')" width="95" />
          <el-table-column prop="post_name" :label="wt('岗位','Post')" min-width="130" />
          <el-table-column prop="scope" :label="wt('维度','Scope')" width="80" align="center" />
          <el-table-column prop="ref_name" :label="wt('对象','Object')" min-width="120">
            <template #default="{ row }">{{ row.ref_name || row.ref_code }}</template>
          </el-table-column>
          <el-table-column prop="category" :label="'Category'" min-width="100" />
          <el-table-column prop="brand" :label="'Brand'" min-width="90" />
          <el-table-column prop="line" :label="'Line'" min-width="80" />
          <el-table-column prop="qty" :label="wt('作业量','Qty')" width="110" align="right">
            <template #default="{ row }"><b>{{ Number(row.qty || 0).toLocaleString('en-US') }}</b></template>
          </el-table-column>
          <el-table-column prop="unit" :label="wt('单位','Unit')" width="80" align="center" />
          <el-table-column :label="wt('操作','Actions')" width="100" fixed="right" align="center">
            <template #default="{ row }">
              <el-button link @click="openEdit(row)"><el-icon><EditPen /></el-icon></el-button>
              <el-button link class="is-del" @click="del(row)"><el-icon><Delete /></el-icon></el-button>
            </template>
          </el-table-column>
        </el-table>
      </div>
    </div>

    <el-dialog v-model="dialogVisible" :title="editing ? wt('编辑作业量','Edit Workload') : wt('录入作业量','Add Workload')" width="580px" destroy-on-close>
      <el-form :model="form" label-width="110px">
        <el-form-item :label="wt('期间','Period')" required>
          <el-date-picker v-model="form.period" type="month" value-format="YYYY-MM" style="width:100%" />
        </el-form-item>
        <el-form-item :label="wt('岗位','Post')" required>
          <el-select v-model="form.post_code" filterable style="width:100%" @change="onPostChange">
            <el-option v-for="p in postOptions" :key="p.postcode" :label="`${p.postcode} ${p.postname}`" :value="p.postcode" />
          </el-select>
        </el-form-item>
        <el-form-item :label="'BU'">
          <el-select v-model="form.bu_code" clearable filterable style="width:100%">
            <el-option v-for="b in buList" :key="b.bu_code" :label="b.label || b.bu_code" :value="b.bu_code" />
          </el-select>
        </el-form-item>
        <el-form-item :label="wt('维度','Scope')">
          <el-radio-group v-model="form.scope">
            <el-radio-button label="个人" />
            <el-radio-button label="组" />
          </el-radio-group>
        </el-form-item>
        <el-form-item :label="form.scope === '组' ? wt('小组编码','Team Code') : wt('工号','Employee Code')">
          <el-input v-model="form.ref_code" />
        </el-form-item>
        <el-form-item :label="wt('名称','Name')"><el-input v-model="form.ref_name" /></el-form-item>
        <el-form-item :label="'Category'"><el-input v-model="form.category" /></el-form-item>
        <el-form-item :label="'Brand'"><el-input v-model="form.brand" /></el-form-item>
        <el-form-item :label="'Line'"><el-input v-model="form.line" /></el-form-item>
        <el-form-item :label="wt('作业量','Qty')"><el-input-number v-model="form.qty" :min="0" :precision="3" style="width:100%" /></el-form-item>
        <el-form-item :label="wt('单位','Unit')"><el-input v-model="form.unit" placeholder="Container / Location / Pcs / Boxes" /></el-form-item>
        <el-form-item :label="wt('备注','Remark')"><el-input v-model="form.remark" type="textarea" :rows="2" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible=false">{{ wt('取消','Cancel') }}</el-button>
        <el-button type="primary" :loading="saving" @click="save">{{ wt('保存','Save') }}</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="importVisible" :title="wt('导入作业量','Import Workload')" width="520px">
      <div class="muted" style="margin-bottom:8px">{{ wt('使用「下载模板」表头：period/bu_code/post_code/post_name/scope/ref_code/ref_name/category/brand/line/qty/unit/remark','Use the template headers.') }}</div>
      <el-upload class="upload-area" drag :auto-upload="false" :limit="1" accept=".xlsx,.xlsm" :on-change="onFile" :file-list="[]">
        <el-icon class="el-icon--upload"><UploadFilled /></el-icon>
        <div class="el-upload__text">{{ wt('拖拽或','Drop or') }} <em>{{ wt('点击选择','click') }}</em></div>
      </el-upload>
      <template #footer>
        <el-button @click="importVisible=false">{{ wt('取消','Cancel') }}</el-button>
        <el-button type="primary" :loading="importing" @click="doImport">{{ wt('开始导入','Import') }}</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search, Refresh, Plus, Upload, Download, UploadFilled, EditPen, Delete } from '@element-plus/icons-vue'
import { whperfApi } from '../../api/whperf'
import { useWt } from './useWt'

const { wt } = useWt()
const rows = ref<any[]>([])
const buList = ref<any[]>([])
const postOptions = ref<any[]>([])
const loading = ref(false)
const saving = ref(false)
const notReady = ref(false)
const message = ref('')
const filters = ref<any>({ period: new Date().toISOString().slice(0, 7), post_code: '', scope: '', keyword: '' })
const dialogVisible = ref(false)
const editing = ref(false)
const form = ref<any>({})
const importVisible = ref(false)
const importing = ref(false)
const importFile = ref<File | null>(null)

async function loadMeta() {
  try { const r: any = await whperfApi.postOptions(); postOptions.value = r.items || [] } catch { postOptions.value = [] }
  try { const r: any = await whperfApi.buOptions(false); buList.value = r.items || [] } catch { buList.value = [] }
}
async function loadData() {
  loading.value = true
  try {
    const res: any = await whperfApi.wlList({
      period: filters.value.period || undefined, post_code: filters.value.post_code || undefined,
      scope: filters.value.scope || undefined, keyword: filters.value.keyword || undefined,
    })
    rows.value = res.items || []
    notReady.value = res.tableReady === false
    message.value = res.message || ''
  } finally { loading.value = false }
}
function reset() { filters.value = { period: new Date().toISOString().slice(0, 7), post_code: '', scope: '', keyword: '' }; loadData() }
function resetForm() { return { period: filters.value.period, bu_code: '', post_code: '', post_name: '', scope: '个人', ref_code: '', ref_name: '', category: '', brand: '', line: '', qty: 0, unit: '', remark: '' } }
function openEdit(row: any) { editing.value = !!row; form.value = row ? { ...row } : resetForm(); dialogVisible.value = true }
function onPostChange(code: string) { const p = postOptions.value.find((x) => x.postcode === code); form.value.post_name = p ? p.postname : '' }

async function save() {
  if (!form.value.period || !form.value.post_code) { ElMessage.warning(wt('期间与岗位必填', 'Period and post required')); return }
  saving.value = true
  try {
    if (editing.value) await whperfApi.wlUpdate(form.value.id, form.value)
    else await whperfApi.wlCreate(form.value)
    ElMessage.success(wt('已保存', 'Saved'))
    dialogVisible.value = false
    await loadData()
  } finally { saving.value = false }
}
async function del(row: any) {
  await ElMessageBox.confirm(wt('确认删除该作业量记录？', 'Delete this workload record?'), wt('提示', 'Tip'), { type: 'warning' })
  await whperfApi.wlDelete(row.id)
  ElMessage.success(wt('已删除', 'Deleted'))
  await loadData()
}
function openImport() { importFile.value = null; importVisible.value = true }
function onFile(file: any) { importFile.value = file.raw }
async function doImport() {
  if (!importFile.value) { ElMessage.warning(wt('请选择文件', 'Pick a file')); return }
  importing.value = true
  try {
    const res: any = await whperfApi.wlImport(importFile.value)
    ElMessage.success(wt(`导入成功 ${res.imported} 行，失败 ${res.failed} 行`, `Imported ${res.imported}, failed ${res.failed}`))
    importVisible.value = false
    await loadData()
  } finally { importing.value = false }
}
async function downloadTemplate() {
  const blob: any = await whperfApi.wlTemplate()
  const url = URL.createObjectURL(new Blob([blob]))
  const a = document.createElement('a'); a.href = url; a.download = 'workload_template.xlsx'; a.click(); URL.revokeObjectURL(url)
}
onMounted(async () => { await loadMeta(); await loadData() })
</script>

<style scoped>
.muted { color: var(--el-text-color-secondary); font-size: 12px; }
</style>
