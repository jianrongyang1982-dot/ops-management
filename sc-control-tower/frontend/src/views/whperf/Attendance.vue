<template>
  <div class="list-page">
    <div class="search-card">
      <el-form :inline="true" @submit.prevent>
        <el-form-item :label="wt('期间','Period')">
          <el-date-picker v-model="period" type="month" value-format="YYYY-MM" style="width:160px" @change="loadData" />
        </el-form-item>
        <el-form-item :label="wt('关键字','Keyword')">
          <el-input v-model="keyword" :placeholder="wt('工号/姓名','Code/Name')" clearable style="width:200px" @keyup.enter="loadData" />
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
          <el-button type="primary" @click="openEdit(null)"><el-icon><Plus /></el-icon> {{ wt('录入考勤','Add') }}</el-button>
          <el-button type="warning" @click="openImport"><el-icon><Upload /></el-icon> {{ wt('导入Excel','Import') }}</el-button>
          <el-button @click="downloadTemplate"><el-icon><Download /></el-icon> {{ wt('下载模板','Template') }}</el-button>
        </div>
        <div class="table-toolbar-right"><span class="muted">{{ wt('共','Total') }} {{ rows.length }}</span></div>
      </div>
      <el-alert v-if="notReady" type="warning" :closable="false" show-icon :title="message" style="margin:8px 12px" />
      <div class="table-flex">
        <el-table :data="rows" v-loading="loading" border stripe size="small" height="100%">
          <el-table-column prop="period" :label="wt('期间','Period')" width="100" />
          <el-table-column prop="usercode" :label="wt('工号','Code')" width="120" />
          <el-table-column prop="accountname" :label="wt('姓名','Name')" min-width="110" />
          <el-table-column prop="attendance_days" :label="wt('出勤天数','Att.Days')" width="100" align="right" />
          <el-table-column prop="leave_days" :label="wt('请假天数','Leave d')" width="100" align="right" />
          <el-table-column prop="leave_times" :label="wt('请假次数','Leave #')" width="100" align="right" />
          <el-table-column prop="unapproved_absent" :label="wt('未批缺勤','Unapproved')" width="110" align="right" />
          <el-table-column prop="probation" :label="wt('试用期','Probation')" width="90" align="center">
            <template #default="{ row }">{{ row.probation ? wt('是','Yes') : wt('否','No') }}</template>
          </el-table-column>
          <el-table-column prop="points_level" :label="wt('积分等级','Points')" width="100" align="center" />
          <el-table-column prop="eligible" :label="wt('资格','Eligible')" width="90" align="center">
            <template #default="{ row }"><el-tag :type="row.eligible ? 'success' : 'danger'" size="small">{{ row.eligible ? wt('有','Yes') : wt('归零','Zero') }}</el-tag></template>
          </el-table-column>
          <el-table-column prop="monthly_factor" :label="wt('月度系数','Factor')" width="110" align="right">
            <template #default="{ row }"><b>{{ (Number(row.monthly_factor || 0) * 100).toFixed(0) }}%</b></template>
          </el-table-column>
          <el-table-column :label="wt('操作','Actions')" width="100" fixed="right" align="center">
            <template #default="{ row }">
              <el-button link @click="openEdit(row)"><el-icon><EditPen /></el-icon></el-button>
              <el-button link class="is-del" @click="del(row)"><el-icon><Delete /></el-icon></el-button>
            </template>
          </el-table-column>
        </el-table>
      </div>
    </div>

    <el-dialog v-model="dialogVisible" :title="wt('考勤录入','Attendance')" width="560px" destroy-on-close>
      <el-form :model="form" label-width="120px">
        <el-form-item :label="wt('期间','Period')" required>
          <el-date-picker v-model="form.period" type="month" value-format="YYYY-MM" style="width:100%" />
        </el-form-item>
        <el-form-item :label="wt('工号','Code')" required><el-input v-model="form.usercode" :disabled="editing" /></el-form-item>
        <el-form-item :label="wt('姓名','Name')"><el-input v-model="form.accountname" /></el-form-item>
        <el-form-item :label="wt('出勤天数','Att. Days')"><el-input-number v-model="form.attendance_days" :min="0" :precision="1" style="width:100%" /></el-form-item>
        <el-form-item :label="wt('请假天数','Leave Days')"><el-input-number v-model="form.leave_days" :min="0" :precision="1" style="width:100%" @change="calcFactor" /></el-form-item>
        <el-form-item :label="wt('请假次数','Leave Times')"><el-input-number v-model="form.leave_times" :min="0" style="width:100%" @change="calcFactor" /></el-form-item>
        <el-form-item :label="wt('未批缺勤','Unapproved')"><el-input-number v-model="form.unapproved_absent" :min="0" style="width:100%" @change="calcFactor" /></el-form-item>
        <el-form-item :label="wt('试用期','Probation')"><el-switch v-model="form.probation" :active-value="1" :inactive-value="0" @change="calcFactor" /></el-form-item>
        <el-form-item :label="wt('积分等级','Points')">
          <el-select v-model="form.points_level" clearable style="width:100%" @change="calcFactor">
            <el-option v-for="l in levels" :key="l" :label="l" :value="l" />
          </el-select>
        </el-form-item>
        <el-form-item :label="wt('月度系数','Factor')">
          <el-input :model-value="(Number(previewFactor) * 100).toFixed(0) + '%'" readonly>
            <template #append>{{ previewEligible ? wt('具备资格','Eligible') : wt('归零','Zero') }}</template>
          </el-input>
        </el-form-item>
      </el-form>
      <el-alert type="info" :closable="false" :title="wt('规则：试用期/请假>3天或>2次/未批缺勤 → 归零；否则按积分等级 A100% B95% C90% D80% E70% F50% G0%。','Rules: probation / leave>3d or >2 times / unapproved → zero; else points ratio.')" />
      <template #footer>
        <el-button @click="dialogVisible=false">{{ wt('取消','Cancel') }}</el-button>
        <el-button type="primary" :loading="saving" @click="save">{{ wt('保存','Save') }}</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="importVisible" :title="wt('导入考勤','Import Attendance')" width="520px">
      <div class="muted" style="margin-bottom:8px">{{ wt('请使用「下载模板」的表头：period/usercode/accountname/attendance_days/leave_days/leave_times/unapproved_absent/probation/points_level/remark','Use the downloaded template headers.') }}</div>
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
const levels = ['A', 'B', 'C', 'D', 'E', 'F', 'G']
const rows = ref<any[]>([])
const loading = ref(false)
const saving = ref(false)
const period = ref(new Date().toISOString().slice(0, 7))
const keyword = ref('')
const notReady = ref(false)
const message = ref('')
const dialogVisible = ref(false)
const editing = ref(false)
const form = ref<any>({})
const previewFactor = ref(0)
const previewEligible = ref(1)
const importVisible = ref(false)
const importing = ref(false)
const importFile = ref<File | null>(null)

async function loadData() {
  loading.value = true
  try {
    const res: any = await whperfApi.attList({ period: period.value || undefined, keyword: keyword.value || undefined })
    rows.value = res.items || []
    notReady.value = res.tableReady === false
    message.value = res.message || ''
  } finally { loading.value = false }
}
function reset() { keyword.value = ''; period.value = new Date().toISOString().slice(0, 7); loadData() }
function resetForm() { return { period: period.value, usercode: '', accountname: '', attendance_days: 0, leave_days: 0, leave_times: 0, unapproved_absent: 0, probation: 0, points_level: 'A' } }
function openEdit(row: any) {
  editing.value = !!row
  form.value = row ? { ...row } : resetForm()
  previewFactor.value = row ? Number(row.monthly_factor || 0) : 1
  previewEligible.value = row ? (row.eligible ?? 1) : 1
  dialogVisible.value = true
  if (!row) calcFactor()
}
async function calcFactor() {
  try {
    const res: any = await whperfApi.attFactorPreview({
      attendance_days: form.value.attendance_days, leave_days: form.value.leave_days,
      leave_times: form.value.leave_times, unapproved_absent: form.value.unapproved_absent,
      probation: form.value.probation, points_level: form.value.points_level,
    })
    previewFactor.value = res.monthly_factor; previewEligible.value = res.eligible
  } catch { /* ignore */ }
}
async function save() {
  if (!form.value.period || !form.value.usercode) { ElMessage.warning(wt('期间与工号必填', 'Period and code required')); return }
  saving.value = true
  try {
    await whperfApi.attSave(form.value)
    ElMessage.success(wt('已保存', 'Saved'))
    dialogVisible.value = false
    await loadData()
  } finally { saving.value = false }
}
async function del(row: any) {
  await ElMessageBox.confirm(wt(`确认删除 ${row.usercode} 的考勤？`, `Delete attendance of ${row.usercode}?`), wt('提示', 'Tip'), { type: 'warning' })
  await whperfApi.attDelete(row.id)
  ElMessage.success(wt('已删除', 'Deleted'))
  await loadData()
}
function openImport() { importFile.value = null; importVisible.value = true }
function onFile(file: any) { importFile.value = file.raw }
async function doImport() {
  if (!importFile.value) { ElMessage.warning(wt('请选择文件', 'Pick a file')); return }
  importing.value = true
  try {
    const res: any = await whperfApi.attImport(importFile.value)
    ElMessage.success(wt(`导入成功 ${res.imported} 行，失败 ${res.failed} 行`, `Imported ${res.imported}, failed ${res.failed}`))
    importVisible.value = false
    await loadData()
  } finally { importing.value = false }
}
async function downloadTemplate() {
  const blob: any = await whperfApi.attTemplate()
  const url = URL.createObjectURL(new Blob([blob]))
  const a = document.createElement('a'); a.href = url; a.download = 'attendance_template.xlsx'; a.click(); URL.revokeObjectURL(url)
}
onMounted(loadData)
</script>

<style scoped>
.muted { color: var(--el-text-color-secondary); font-size: 12px; }
</style>
