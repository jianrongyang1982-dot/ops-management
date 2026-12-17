<template>
  <div class="list-page">
    <div class="search-card">
      <div class="sc-left">
        <span class="page-tip">{{ wt('岗位级别定义：级别决定「岗位工资标准金额」与基本工资范围，不使用编制份额。', 'Position grade: defines the position wage standard and base-salary range. No headcount share.') }}</span>
      </div>
      <div class="search-card-actions">
        <el-checkbox v-model="enabledOnly" @change="loadData">{{ wt('仅启用', 'Enabled only') }}</el-checkbox>
        <el-button v-action="'create'" type="primary" @click="openCreate"><el-icon><Plus /></el-icon> {{ wt('新增级别', 'Add Grade') }}</el-button>
        <el-button @click="loadData"><el-icon><Refresh /></el-icon> {{ wt('刷新', 'Refresh') }}</el-button>
      </div>
    </div>

    <div class="table-card">
      <el-alert v-if="notReady" type="warning" :closable="false" show-icon :title="message" style="margin:8px 12px" />
      <div class="table-flex">
        <el-table :data="rows" v-loading="loading" border stripe size="small" height="100%">
          <el-table-column prop="grade_code" :label="wt('级别编码','Code')" width="120" />
          <el-table-column prop="grade_name" :label="wt('级别名称','Name')" min-width="180" />
          <el-table-column prop="grade_name_en" :label="wt('英文名','Name (EN)')" min-width="150" />
          <el-table-column prop="position_wage_std" :label="wt('岗位工资标准(AED)','Position Wage (AED)')" width="170" align="right">
            <template #default="{ row }">{{ fmt(row.position_wage_std) }}</template>
          </el-table-column>
          <el-table-column :label="wt('基本工资范围(AED)','Base Salary Range (AED)')" width="190" align="center">
            <template #default="{ row }">{{ fmt(row.salary_min) }} ~ {{ fmt(row.salary_max) }}</template>
          </el-table-column>
          <el-table-column prop="is_skill" :label="wt('技能岗','Skill Post')" width="90" align="center">
            <template #default="{ row }"><el-tag :type="row.is_skill ? 'success' : 'info'" size="small">{{ row.is_skill ? wt('是','Yes') : wt('否','No') }}</el-tag></template>
          </el-table-column>
          <el-table-column prop="sort_no" :label="wt('排序','Sort')" width="80" align="center" />
          <el-table-column prop="enabled" :label="wt('状态','Status')" width="90" align="center">
            <template #default="{ row }"><el-tag :type="row.enabled ? 'success' : 'info'" size="small">{{ row.enabled ? wt('启用','On') : wt('停用','Off') }}</el-tag></template>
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

    <el-dialog v-model="dialogVisible" :title="editing ? wt('编辑级别','Edit Grade') : wt('新增级别','Add Grade')" width="520px" destroy-on-close>
      <el-form :model="form" label-width="140px">
        <el-form-item :label="wt('级别编码','Code')" required><el-input v-model="form.grade_code" :disabled="editing" /></el-form-item>
        <el-form-item :label="wt('级别名称','Name')" required><el-input v-model="form.grade_name" /></el-form-item>
        <el-form-item :label="wt('英文名','Name (EN)')"><el-input v-model="form.grade_name_en" /></el-form-item>
        <el-form-item :label="wt('岗位工资标准(AED)','Position Wage (AED)')"><el-input-number v-model="form.position_wage_std" :min="0" :precision="2" style="width:100%" /></el-form-item>
        <el-form-item :label="wt('基本工资下限','Base Salary Min')"><el-input-number v-model="form.salary_min" :min="0" :precision="2" style="width:100%" /></el-form-item>
        <el-form-item :label="wt('基本工资上限','Base Salary Max')"><el-input-number v-model="form.salary_max" :min="0" :precision="2" style="width:100%" /></el-form-item>
        <el-form-item :label="wt('技能岗位','Skill Post')"><el-switch v-model="form.is_skill" :active-value="1" :inactive-value="0" /></el-form-item>
        <el-form-item :label="wt('排序','Sort')"><el-input-number v-model="form.sort_no" :min="0" style="width:100%" /></el-form-item>
        <el-form-item :label="wt('启用','Enabled')"><el-switch v-model="form.enabled" :active-value="1" :inactive-value="0" /></el-form-item>
        <el-form-item :label="wt('备注','Remark')"><el-input v-model="form.remark" type="textarea" :rows="2" /></el-form-item>
      </el-form>
      <el-alert type="info" :closable="false" :title="wt('岗位工资标准金额为示例演示值（200/300/500/600/800），待业务方确认。','Position wage amounts are demo values pending business confirmation.')" style="margin-top:6px" />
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
import { Plus, Refresh, EditPen, Delete } from '@element-plus/icons-vue'
import { whperfApi } from '../../api/whperf'
import { useWt } from './useWt'

const { wt } = useWt()
const rows = ref<any[]>([])
const loading = ref(false)
const saving = ref(false)
const enabledOnly = ref(false)
const notReady = ref(false)
const message = ref('')
const dialogVisible = ref(false)
const editing = ref(false)
const form = ref<any>({})

function fmt(v: any) { const n = Number(v || 0); return n.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) }

async function loadData() {
  loading.value = true
  try {
    const res: any = await whperfApi.gradeList(enabledOnly.value)
    rows.value = res.items || []
    notReady.value = res.tableReady === false
    message.value = res.message || ''
  } finally { loading.value = false }
}

function resetForm() {
  return { grade_code: '', grade_name: '', grade_name_en: '', position_wage_std: 0, salary_min: 0, salary_max: 0, is_skill: 1, sort_no: rows.value.length + 1, enabled: 1, remark: '' }
}
function openCreate() { editing.value = false; form.value = resetForm(); dialogVisible.value = true }
function openEdit(row: any) { editing.value = true; form.value = { ...row }; dialogVisible.value = true }

async function save() {
  if (!form.value.grade_code || !form.value.grade_name) { ElMessage.warning(wt('级别编码与名称必填', 'Code and name are required')); return }
  saving.value = true
  try {
    if (editing.value) await whperfApi.gradeUpdate(form.value.id, form.value)
    else await whperfApi.gradeCreate(form.value)
    ElMessage.success(wt('已保存', 'Saved'))
    dialogVisible.value = false
    await loadData()
  } finally { saving.value = false }
}

async function del(row: any) {
  await ElMessageBox.confirm(wt(`确认删除级别 ${row.grade_code}？`, `Delete grade ${row.grade_code}?`), wt('提示', 'Tip'), { type: 'warning' })
  await whperfApi.gradeDelete(row.id)
  ElMessage.success(wt('已删除', 'Deleted'))
  await loadData()
}

onMounted(loadData)
</script>

<style scoped>
.page-tip { color: var(--el-text-color-secondary); font-size: 12px; }
.sc-left { flex: 1; min-width: 0; }
</style>
