<template>
  <div class="list-page">
    <div class="search-card">
      <el-form :inline="true" @submit.prevent>
        <el-form-item :label="wt('BU','BU')">
          <el-select v-model="buCode" clearable :placeholder="wt('全部','All')" style="width:200px">
            <el-option v-for="b in buList" :key="b.bu_code" :label="b.label || b.bu_code" :value="b.bu_code" />
          </el-select>
        </el-form-item>
        <el-form-item :label="wt('关键字','Keyword')">
          <el-input v-model="keyword" :placeholder="wt('仓库编码/名称','Warehouse code/name')" clearable style="width:220px" @keyup.enter="loadData" />
        </el-form-item>
      </el-form>
      <div class="search-card-actions">
        <el-button v-action="'query'" type="primary" @click="loadData"><el-icon><Search /></el-icon> {{ wt('查询','Search') }}</el-button>
        <el-button @click="reset"><el-icon><Refresh /></el-icon> {{ wt('重置','Reset') }}</el-button>
      </div>
    </div>

    <div class="table-card">
      <div class="table-toolbar">
        <div class="table-toolbar-left">
          <el-button v-action="'create'" type="primary" @click="openCreate"><el-icon><Plus /></el-icon> {{ wt('新增对照','Add') }}</el-button>
        </div>
        <div class="table-toolbar-right"><span class="muted">{{ wt('共', 'Total') }} {{ rows.length }}</span></div>
      </div>
      <el-alert v-if="notReady" type="warning" :closable="false" show-icon :title="message" style="margin:8px 12px" />
      <div class="table-flex">
        <el-table :data="rows" v-loading="loading" border stripe size="small" height="100%">
          <el-table-column prop="bu_code" :label="'BU'" width="130" />
          <el-table-column prop="bu_name" :label="wt('BU名称','BU Name')" min-width="140" />
          <el-table-column prop="warehouse_code" :label="wt('仓库编码','Warehouse Code')" min-width="160" />
          <el-table-column prop="warehouse_name" :label="wt('仓库名称','Warehouse Name')" min-width="180" />
          <el-table-column prop="status" :label="wt('状态','Status')" width="90" align="center">
            <template #default="{ row }"><el-tag :type="row.status ? 'success' : 'info'" size="small">{{ row.status ? wt('启用','On') : wt('停用','Off') }}</el-tag></template>
          </el-table-column>
          <el-table-column prop="sort_no" :label="wt('排序','Sort')" width="80" align="center" />
          <el-table-column prop="remark" :label="wt('备注','Remark')" min-width="150" show-overflow-tooltip />
          <el-table-column :label="wt('操作','Actions')" width="120" fixed="right" align="center">
            <template #default="{ row }">
              <el-button link class="op-btn" @click="openEdit(row)"><el-icon><EditPen /></el-icon></el-button>
              <el-button link class="op-btn is-del" @click="del(row)"><el-icon><Delete /></el-icon></el-button>
            </template>
          </el-table-column>
        </el-table>
      </div>
    </div>

    <el-dialog v-model="dialogVisible" :title="editing ? wt('编辑对照','Edit') : wt('新增对照','Add')" width="500px" destroy-on-close>
      <el-form :model="form" label-width="120px">
        <el-form-item :label="'BU'" required>
          <el-select v-model="form.bu_code" :disabled="editing" filterable style="width:100%" :placeholder="wt('请选择BU','Select BU')">
            <el-option v-for="b in buList" :key="b.bu_code" :label="b.label || b.bu_code" :value="b.bu_code" />
          </el-select>
        </el-form-item>
        <el-form-item :label="wt('仓库编码','Warehouse Code')" required><el-input v-model="form.warehouse_code" :disabled="editing" /></el-form-item>
        <el-form-item :label="wt('仓库名称','Warehouse Name')"><el-input v-model="form.warehouse_name" /></el-form-item>
        <el-form-item :label="wt('状态','Status')"><el-switch v-model="form.status" :active-value="1" :inactive-value="0" /></el-form-item>
        <el-form-item :label="wt('排序','Sort')"><el-input-number v-model="form.sort_no" :min="0" style="width:100%" /></el-form-item>
        <el-form-item :label="wt('备注','Remark')"><el-input v-model="form.remark" type="textarea" :rows="2" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible=false">{{ wt('取消','Cancel') }}</el-button>
        <el-button v-action="'save'" type="primary" :loading="saving" @click="save">{{ wt('保存','Save') }}</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search, Refresh, Plus, EditPen, Delete } from '@element-plus/icons-vue'
import { whperfApi } from '../../api/whperf'
import { useWt } from './useWt'

const { wt } = useWt()
const rows = ref<any[]>([])
const buList = ref<any[]>([])
const loading = ref(false)
const saving = ref(false)
const keyword = ref('')
const buCode = ref('')
const notReady = ref(false)
const message = ref('')
const dialogVisible = ref(false)
const editing = ref(false)
const form = ref<any>({})

async function loadBu() {
  try { const res: any = await whperfApi.buOptions(false); buList.value = res.items || [] } catch { buList.value = [] }
}
async function loadData() {
  loading.value = true
  try {
    const res: any = await whperfApi.bwList({ keyword: keyword.value || undefined, bu_code: buCode.value || undefined })
    rows.value = res.items || []
    notReady.value = res.tableReady === false
    message.value = res.message || ''
  } finally { loading.value = false }
}
function reset() { keyword.value = ''; buCode.value = ''; loadData() }
function resetForm() { return { bu_code: '', warehouse_code: '', warehouse_name: '', status: 1, sort_no: 0, remark: '' } }
function openCreate() { editing.value = false; form.value = resetForm(); dialogVisible.value = true }
function openEdit(row: any) { editing.value = true; form.value = { ...row }; dialogVisible.value = true }

async function save() {
  if (!form.value.bu_code || !form.value.warehouse_code) { ElMessage.warning(wt('BU 与仓库编码必填', 'BU and warehouse code are required')); return }
  saving.value = true
  try {
    if (editing.value) await whperfApi.bwUpdate(form.value.id, form.value)
    else await whperfApi.bwCreate(form.value)
    ElMessage.success(wt('已保存', 'Saved'))
    dialogVisible.value = false
    await loadData()
  } finally { saving.value = false }
}
async function del(row: any) {
  await ElMessageBox.confirm(wt(`确认删除仓库 ${row.warehouse_code}？`, `Delete warehouse ${row.warehouse_code}?`), wt('提示', 'Tip'), { type: 'warning' })
  await whperfApi.bwDelete(row.id)
  ElMessage.success(wt('已删除', 'Deleted'))
  await loadData()
}

onMounted(async () => { await loadBu(); await loadData() })
</script>

<style scoped>
.muted { color: var(--el-text-color-secondary); font-size: 12px; }
</style>
