<template>
  <div class="list-page">
    <div class="search-card">
      <el-form :inline="true" @submit.prevent>
        <el-form-item :label="'BU'">
          <el-select v-model="buCode" clearable :placeholder="wt('全部','All')" style="width:170px">
            <el-option v-for="b in buList" :key="b.bu_code" :label="b.label || b.bu_code" :value="b.bu_code" />
          </el-select>
        </el-form-item>
        <el-form-item :label="wt('岗位级别','Grade')">
          <el-select v-model="gradeCode" clearable :placeholder="wt('全部','All')" style="width:170px">
            <el-option v-for="g in gradeList" :key="g.grade_code" :label="g.grade_name || g.grade_code" :value="g.grade_code" />
          </el-select>
        </el-form-item>
        <el-form-item :label="wt('关键字','Keyword')">
          <el-input v-model="keyword" :placeholder="wt('工号/姓名/岗位','Code/Name/Post')" clearable style="width:200px" @keyup.enter="loadData" />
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
          <el-button v-action="'create'" type="primary" @click="openCreate"><el-icon><Plus /></el-icon> {{ wt('员工定级','Set Grade') }}</el-button>
        </div>
        <div class="table-toolbar-right"><span class="muted">{{ wt('共', 'Total') }} {{ rows.length }}</span></div>
      </div>
      <el-alert v-if="notReady" type="warning" :closable="false" show-icon :title="message" style="margin:8px 12px" />
      <div class="table-flex">
        <el-table :data="rows" v-loading="loading" border stripe size="small" height="100%">
          <el-table-column prop="usercode" :label="wt('工号','Code')" width="120" />
          <el-table-column prop="accountname" :label="wt('姓名','Name')" width="140" />
          <el-table-column prop="postname" :label="wt('岗位','Post')" min-width="150" />
          <el-table-column prop="grade_code" :label="wt('级别','Grade')" width="110" align="center">
            <template #default="{ row }"><el-tag size="small" type="info">{{ gradeLabel(row.grade_code) }}</el-tag></template>
          </el-table-column>
          <el-table-column prop="bu_code" :label="'BU'" width="110" />
          <el-table-column prop="warehouse_code" :label="wt('仓库','Warehouse')" width="120" />
          <el-table-column prop="status" :label="wt('状态','Status')" width="90" align="center">
            <template #default="{ row }"><el-tag :type="row.status ? 'success' : 'info'" size="small">{{ row.status ? wt('在岗','Active') : wt('离岗','Off') }}</el-tag></template>
          </el-table-column>
          <el-table-column prop="remark" :label="wt('备注','Remark')" min-width="140" show-overflow-tooltip />
          <el-table-column :label="wt('操作','Actions')" width="120" fixed="right" align="center">
            <template #default="{ row }">
              <el-button link class="op-btn" @click="openEdit(row)"><el-icon><EditPen /></el-icon></el-button>
              <el-button link class="op-btn is-del" @click="del(row)"><el-icon><Delete /></el-icon></el-button>
            </template>
          </el-table-column>
        </el-table>
      </div>
    </div>

    <el-dialog v-model="dialogVisible" :title="editing ? wt('编辑员工定级','Edit Employee Grade') : wt('员工定级','Set Employee Grade')" width="540px" destroy-on-close>
      <el-form :model="form" label-width="110px">
        <el-form-item :label="wt('工号','Code')" required><el-input v-model="form.usercode" :disabled="editing" :placeholder="wt('员工工号','Employee code')" /></el-form-item>
        <el-form-item :label="wt('姓名','Name')"><el-input v-model="form.accountname" /></el-form-item>
        <el-form-item :label="wt('岗位','Post')">
          <el-select v-model="form.postcode" filterable clearable style="width:100%" :placeholder="wt('选择岗位','Select post')" @change="onPostChange">
            <el-option v-for="p in postList" :key="p.postcode" :label="`${p.postcode} ${p.postname || ''}`" :value="p.postcode" />
          </el-select>
        </el-form-item>
        <el-form-item :label="wt('岗位级别','Grade')" required>
          <el-select v-model="form.grade_code" style="width:100%" :placeholder="wt('选择级别','Select grade')">
            <el-option v-for="g in gradeList" :key="g.grade_code" :label="`${g.grade_code} ${g.grade_name || ''}`" :value="g.grade_code" />
          </el-select>
        </el-form-item>
        <el-form-item :label="'BU'">
          <el-select v-model="form.bu_code" clearable style="width:100%" :placeholder="wt('选择BU','Select BU')">
            <el-option v-for="b in buList" :key="b.bu_code" :label="b.label || b.bu_code" :value="b.bu_code" />
          </el-select>
        </el-form-item>
        <el-form-item :label="wt('仓库编码','Warehouse')"><el-input v-model="form.warehouse_code" /></el-form-item>
        <el-form-item :label="wt('状态','Status')"><el-switch v-model="form.status" :active-value="1" :inactive-value="0" :active-text="wt('在岗','Active')" :inactive-text="wt('离岗','Off')" /></el-form-item>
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
const gradeList = ref<any[]>([])
const postList = ref<any[]>([])
const loading = ref(false)
const saving = ref(false)
const keyword = ref('')
const buCode = ref('')
const gradeCode = ref('')
const notReady = ref(false)
const message = ref('')
const dialogVisible = ref(false)
const editing = ref(false)
const form = ref<any>({})

function gradeLabel(code: string) {
  const g = gradeList.value.find((x) => x.grade_code === code)
  return g ? (g.grade_name || code) : (code || '-')
}
async function loadBase() {
  try { const res: any = await whperfApi.buOptions(false); buList.value = res.items || [] } catch { buList.value = [] }
  try { const res: any = await whperfApi.gradeList(false); gradeList.value = res.items || [] } catch { gradeList.value = [] }
  try { const res: any = await whperfApi.postOptions(); postList.value = res.items || [] } catch { postList.value = [] }
}
async function loadData() {
  loading.value = true
  try {
    const res: any = await whperfApi.empList({
      keyword: keyword.value || undefined,
      bu_code: buCode.value || undefined,
      grade_code: gradeCode.value || undefined,
    })
    rows.value = res.items || []
    notReady.value = res.tableReady === false
    message.value = res.message || ''
  } finally { loading.value = false }
}
function reset() { keyword.value = ''; buCode.value = ''; gradeCode.value = ''; loadData() }
function resetForm() { return { usercode: '', accountname: '', postcode: '', postname: '', grade_code: '', bu_code: '', warehouse_code: '', status: 1, remark: '' } }
function openCreate() { editing.value = false; form.value = resetForm(); dialogVisible.value = true }
function openEdit(row: any) { editing.value = true; form.value = { ...row }; dialogVisible.value = true }
function onPostChange(code: string) {
  const p = postList.value.find((x) => x.postcode === code)
  if (p) form.value.postname = p.postname
}

async function save() {
  if (!form.value.usercode) { ElMessage.warning(wt('工号必填', 'Employee code is required')); return }
  if (!form.value.grade_code) { ElMessage.warning(wt('岗位级别必填', 'Grade is required')); return }
  saving.value = true
  try {
    if (editing.value) await whperfApi.empUpdate(form.value.id, form.value)
    else await whperfApi.empCreate(form.value)
    ElMessage.success(wt('已保存', 'Saved'))
    dialogVisible.value = false
    await loadData()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || e?.message || wt('保存失败', 'Save failed'))
  } finally { saving.value = false }
}
async function del(row: any) {
  await ElMessageBox.confirm(wt(`确认删除员工 ${row.usercode} 的定级？`, `Delete grade of ${row.usercode}?`), wt('提示', 'Tip'), { type: 'warning' })
  await whperfApi.empDelete(row.id)
  ElMessage.success(wt('已删除', 'Deleted'))
  await loadData()
}

onMounted(async () => { await loadBase(); await loadData() })
</script>

<style scoped>
.muted { color: var(--el-text-color-secondary); font-size: 12px; }
</style>
