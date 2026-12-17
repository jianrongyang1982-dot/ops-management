<template>
  <div class="list-page">
    <div class="search-card">
      <el-form :inline="true" @submit.prevent>
        <el-form-item :label="wt('关键字','Keyword')">
          <el-input v-model="keyword" :placeholder="wt('小组编码/名称','Code / Name')" clearable style="width:200px" @keyup.enter="loadData" />
        </el-form-item>
        <el-form-item :label="wt('岗位','Post')">
          <el-select v-model="postCode" clearable :placeholder="wt('全部','All')" style="width:200px">
            <el-option v-for="p in postOptions" :key="p.postcode" :label="`${p.postcode} ${p.postname}`" :value="p.postcode" />
          </el-select>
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
          <el-button type="primary" @click="openCreate"><el-icon><Plus /></el-icon> {{ wt('新增小组','Add Team') }}</el-button>
        </div>
        <div class="table-toolbar-right"><span class="muted">{{ wt('共','Total') }} {{ rows.length }}</span></div>
      </div>
      <el-alert v-if="notReady" type="warning" :closable="false" show-icon :title="message" style="margin:8px 12px" />
      <div class="table-flex">
        <el-table :data="rows" v-loading="loading" border stripe size="small" height="100%">
          <el-table-column prop="team_code" :label="wt('小组编码','Code')" min-width="150" />
          <el-table-column prop="team_name" :label="wt('小组名称','Name')" min-width="150" />
          <el-table-column prop="post_name" :label="wt('作业岗位','Post')" min-width="130" />
          <el-table-column prop="team_type" :label="wt('组类型','Type')" width="110" />
          <el-table-column prop="bu_code" :label="'BU'" width="100" />
          <el-table-column prop="member_count" :label="wt('成员数','Members')" width="90" align="center" />
          <el-table-column prop="status" :label="wt('状态','Status')" width="90" align="center">
            <template #default="{ row }"><el-tag :type="row.status ? 'success' : 'info'" size="small">{{ row.status ? wt('启用','On') : wt('停用','Off') }}</el-tag></template>
          </el-table-column>
          <el-table-column :label="wt('操作','Actions')" width="210" fixed="right" align="center">
            <template #default="{ row }">
              <el-button link type="primary" @click="openMembers(row)">{{ wt('成员','Members') }}</el-button>
              <el-button link @click="openEdit(row)"><el-icon><EditPen /></el-icon></el-button>
              <el-button link class="is-del" @click="del(row)"><el-icon><Delete /></el-icon></el-button>
            </template>
          </el-table-column>
        </el-table>
      </div>
    </div>

    <!-- 新增/编辑小组 -->
    <el-dialog v-model="dialogVisible" :title="editing ? wt('编辑小组','Edit Team') : wt('新增小组','Add Team')" width="520px" destroy-on-close>
      <el-form :model="form" label-width="110px">
        <el-form-item :label="wt('小组编码','Code')" required><el-input v-model="form.team_code" :disabled="editing" /></el-form-item>
        <el-form-item :label="wt('小组名称','Name')" required><el-input v-model="form.team_name" /></el-form-item>
        <el-form-item :label="wt('作业岗位','Post')">
          <el-select v-model="form.post_code" filterable clearable style="width:100%" @change="onPostChange">
            <el-option v-for="p in postOptions" :key="p.postcode" :label="`${p.postcode} ${p.postname}`" :value="p.postcode" />
          </el-select>
        </el-form-item>
        <el-form-item :label="wt('组类型','Type')">
          <el-select v-model="form.team_type" clearable style="width:100%">
            <el-option v-for="t in teamTypes" :key="t" :label="t" :value="t" />
          </el-select>
        </el-form-item>
        <el-form-item :label="'BU'">
          <el-select v-model="form.bu_code" clearable filterable style="width:100%">
            <el-option v-for="b in buList" :key="b.bu_code" :label="b.label || b.bu_code" :value="b.bu_code" />
          </el-select>
        </el-form-item>
        <el-form-item :label="wt('状态','Status')"><el-switch v-model="form.status" :active-value="1" :inactive-value="0" /></el-form-item>
        <el-form-item :label="wt('备注','Remark')"><el-input v-model="form.remark" type="textarea" :rows="2" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible=false">{{ wt('取消','Cancel') }}</el-button>
        <el-button type="primary" :loading="saving" @click="save">{{ wt('保存','Save') }}</el-button>
      </template>
    </el-dialog>

    <!-- 成员管理 -->
    <el-dialog v-model="memberVisible" :title="wt('小组成员','Team Members') + '：' + memberTeam" width="640px" destroy-on-close>
      <div style="margin-bottom:8px">
        <el-button size="small" type="primary" @click="addMemberRow"><el-icon><Plus /></el-icon> {{ wt('添加成员','Add member') }}</el-button>
        <span class="muted" style="margin-left:10px">{{ wt('填写工号与姓名；保存后全量替换该组成员。','Enter code & name; saving replaces all members.') }}</span>
      </div>
      <el-table :data="memberRows" border size="small" max-height="380">
        <el-table-column :label="wt('工号','Code')" width="180">
          <template #default="{ row }"><el-input v-model="row.usercode" size="small" /></template>
        </el-table-column>
        <el-table-column :label="wt('姓名','Name')" min-width="160">
          <template #default="{ row }"><el-input v-model="row.accountname" size="small" /></template>
        </el-table-column>
        <el-table-column :label="wt('角色','Role')" width="130">
          <template #default="{ row }">
            <el-select v-model="row.role" size="small" style="width:100%">
              <el-option :label="wt('组员','Member')" value="member" />
              <el-option :label="wt('组长','Leader')" value="leader" />
            </el-select>
          </template>
        </el-table-column>
        <el-table-column :label="wt('操作','Actions')" width="80" align="center">
          <template #default="{ $index }"><el-button link class="is-del" @click="memberRows.splice($index,1)"><el-icon><Delete /></el-icon></el-button></template>
        </el-table-column>
      </el-table>
      <template #footer>
        <el-button @click="memberVisible=false">{{ wt('取消','Cancel') }}</el-button>
        <el-button type="primary" :loading="memberSaving" @click="saveMembers">{{ wt('保存成员','Save Members') }}</el-button>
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
const postOptions = ref<any[]>([])
const loading = ref(false)
const saving = ref(false)
const keyword = ref('')
const postCode = ref('')
const notReady = ref(false)
const message = ref('')
const dialogVisible = ref(false)
const editing = ref(false)
const form = ref<any>({})
const teamTypes = ['卸货', '验收', '上架', '扫描', '补货', '装柜', '配送']

const memberVisible = ref(false)
const memberSaving = ref(false)
const memberTeam = ref('')
const memberTeamId = ref(0)
const memberRows = ref<any[]>([])

async function loadMeta() {
  try { const r: any = await whperfApi.postOptions(); postOptions.value = r.items || [] } catch { postOptions.value = [] }
  try { const r: any = await whperfApi.buOptions(false); buList.value = r.items || [] } catch { buList.value = [] }
}
async function loadData() {
  loading.value = true
  try {
    const res: any = await whperfApi.teamList({ keyword: keyword.value || undefined, post_code: postCode.value || undefined })
    rows.value = res.items || []
    notReady.value = res.tableReady === false
    message.value = res.message || ''
  } finally { loading.value = false }
}
function reset() { keyword.value = ''; postCode.value = ''; loadData() }
function resetForm() { return { team_code: '', team_name: '', post_code: '', post_name: '', team_type: '', bu_code: '', status: 1, remark: '' } }
function openCreate() { editing.value = false; form.value = resetForm(); dialogVisible.value = true }
function openEdit(row: any) { editing.value = true; form.value = { ...row }; dialogVisible.value = true }
function onPostChange(code: string) { const p = postOptions.value.find((x) => x.postcode === code); form.value.post_name = p ? p.postname : '' }

async function save() {
  if (!form.value.team_code || !form.value.team_name) { ElMessage.warning(wt('小组编码与名称必填', 'Code and name required')); return }
  saving.value = true
  try {
    if (editing.value) await whperfApi.teamUpdate(form.value.id, form.value)
    else await whperfApi.teamCreate(form.value)
    ElMessage.success(wt('已保存', 'Saved'))
    dialogVisible.value = false
    await loadData()
  } finally { saving.value = false }
}
async function del(row: any) {
  await ElMessageBox.confirm(wt(`确认删除小组 ${row.team_code} 及其成员？`, `Delete team ${row.team_code} and its members?`), wt('提示', 'Tip'), { type: 'warning' })
  await whperfApi.teamDelete(row.id)
  ElMessage.success(wt('已删除', 'Deleted'))
  await loadData()
}

async function openMembers(row: any) {
  memberTeam.value = row.team_name || row.team_code
  memberTeamId.value = row.id
  memberRows.value = []
  memberVisible.value = true
  const res: any = await whperfApi.teamMembers(row.id)
  memberRows.value = (res.items || []).map((m: any) => ({ usercode: m.usercode, accountname: m.accountname, role: m.role || 'member' }))
}
function addMemberRow() { memberRows.value.push({ usercode: '', accountname: '', role: 'member' }) }
async function saveMembers() {
  memberSaving.value = true
  try {
    const items = memberRows.value.filter((m) => m.usercode)
    await whperfApi.teamMembersSave(memberTeamId.value, items)
    ElMessage.success(wt('成员已保存', 'Members saved'))
    memberVisible.value = false
    await loadData()
  } finally { memberSaving.value = false }
}

onMounted(async () => { await loadMeta(); await loadData() })
</script>

<style scoped>
.muted { color: var(--el-text-color-secondary); font-size: 12px; }
</style>
