<template>
  <div class="list-page">
    <div class="search-card">
      <el-form :inline="true" @submit.prevent>
        <el-form-item :label="t('otbPlan.common.fiscalYear')">
          <el-select v-model="fiscalYear" style="width: 130px" @change="loadData">
            <el-option v-for="y in FISCAL_YEARS" :key="y" :label="y" :value="y" />
          </el-select>
        </el-form-item>
        <el-form-item :label="t('otbPlan.common.bu')">
          <el-select v-model="buCode" clearable filterable style="width: 180px" @change="onBuChange">
            <el-option v-for="b in buList" :key="b.bu_code" :label="`${b.bu_code} ${b.bu_name || ''}`" :value="b.bu_code" />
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
          <el-button type="primary" @click="openAssign"><el-icon><Plus /></el-icon> {{ t('otbPlan.owner.assignTitle') }}</el-button>
        </div>
        <div class="table-toolbar-right">
          <span class="muted">{{ t('otbPlan.owner.tip') }}</span>
        </div>
      </div>

      <div class="table-flex">
        <el-table :data="rows" v-loading="loading" border stripe size="small" height="100%">
          <el-table-column type="index" :label="t('otbPlan.common.seq')" width="60" align="center" />
          <el-table-column prop="usercode" :label="t('otbPlan.owner.colUser')" width="140" />
          <el-table-column prop="accountname" :label="t('otbPlan.owner.colName')" width="140" />
          <el-table-column prop="postname" :label="t('otbPlan.owner.colPost')" width="180" show-overflow-tooltip />
          <el-table-column prop="categoryid" :label="t('otbPlan.owner.colCategory')" width="180" />
          <el-table-column prop="category_name" :label="t('otbPlan.owner.colCatZh')" width="150" show-overflow-tooltip />
          <el-table-column prop="category_name_en" :label="t('otbPlan.owner.colCatEn')" min-width="180" show-overflow-tooltip />
          <el-table-column prop="status" :label="t('otbPlan.common.status')" width="90" align="center">
            <template #default="{ row }">
              <el-tag size="small" :type="row.status === 1 ? 'success' : 'info'">{{ row.status === 1 ? t('otbPlan.common.valid') : t('otbPlan.common.disabled') }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="creator" :label="t('otbPlan.common.creator')" width="140">
            <template #default="{ row }">{{ row.creator || '—' }}</template>
          </el-table-column>
          <el-table-column prop="createtime" :label="t('otbPlan.common.createTime')" min-width="180">
            <template #default="{ row }">{{ timeOf(row.createtime) }}</template>
          </el-table-column>
        </el-table>
      </div>
    </div>

    <el-dialog v-model="dialogVisible" :title="t('otbPlan.owner.assignTitle')" width="620px" destroy-on-close>
      <el-form :model="form" label-width="100px">
        <el-form-item :label="t('otbPlan.owner.fldUser')" required>
          <el-select
            v-model="form.usercode" filterable remote clearable
            :remote-method="searchUsers" :loading="userLoading"
            :placeholder="t('otbPlan.owner.phUser')" style="width: 100%" @change="onUserChange"
          >
            <el-option v-for="u in userOptions" :key="u.usercode" :label="`${u.usercode} ${u.accountname || ''}`" :value="u.usercode" />
          </el-select>
        </el-form-item>
        <el-form-item :label="t('otbPlan.owner.fldPost')">
          <el-input :model-value="postname" readonly :placeholder="t('otbPlan.owner.phPost')" />
        </el-form-item>
        <el-form-item :label="t('otbPlan.owner.fldCats')" required>
          <el-select v-model="form.categoryids" multiple filterable collapse-tags collapse-tags-tooltip style="width: 100%">
            <el-option v-for="c in categories" :key="c.categoryid" :label="`${c.categoryid} ${c.category_note || c.categoryname || ''}`" :value="c.categoryid" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">{{ t('otbPlan.common.cancel') }}</el-button>
        <el-button type="primary" :loading="saving" @click="save">{{ t('otbPlan.common.save') }}</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage } from 'element-plus'
import { Plus, Refresh } from '@element-plus/icons-vue'
import { otbPlanningApi } from '../../../api/otbPlanning'
import { FISCAL_YEARS } from './shared'

const { t } = useI18n()
const fiscalYear = ref(FISCAL_YEARS[0])
const buCode = ref('')
const rows = ref<any[]>([])
const buList = ref<any[]>([])
const categories = ref<any[]>([])
const loading = ref(false)
const saving = ref(false)
const dialogVisible = ref(false)
const userOptions = ref<any[]>([])
const userLoading = ref(false)
const postname = ref('')
const form = ref<{ usercode: string; categoryids: string[] }>({ usercode: '', categoryids: [] })

/** 时间戳统一显示为 YYYY-MM-DD HH:mm:ss */
function timeOf(v: any) {
  if (!v) return '—'
  const s = String(v).replace('T', ' ')
  return s.length >= 19 ? s.slice(0, 19) : s.slice(0, 16)
}

async function loadData() {
  loading.value = true
  try {
    const res = await otbPlanningApi.ownerList(fiscalYear.value, buCode.value)
    rows.value = res.items || []
  } finally { loading.value = false }
}

async function loadCategories() {
  const res = await otbPlanningApi.planAutoPreview(fiscalYear.value, buCode.value)
  categories.value = res.items || []
}

function onBuChange() {
  loadCategories()
  loadData()
}

async function searchUsers(kw: string) {
  userLoading.value = true
  try {
    const res = await otbPlanningApi.ownerUsers(kw)
    userOptions.value = res.items || []
  } finally { userLoading.value = false }
}

async function onUserChange(code: string) {
  postname.value = ''
  if (!code) return
  const res = await otbPlanningApi.ownerPositions(code)
  postname.value = res.postname || ''
}

function openAssign() {
  form.value = { usercode: '', categoryids: [] }
  postname.value = ''
  dialogVisible.value = true
  if (!userOptions.value.length) searchUsers('')
}

async function save() {
  if (!form.value.usercode) { ElMessage.warning(t('otbPlan.owner.msgUser')); return }
  if (!form.value.categoryids.length) { ElMessage.warning(t('otbPlan.owner.msgCats')); return }
  if (!buCode.value) { ElMessage.warning(t('otbPlan.owner.msgBu')); return }
  saving.value = true
  try {
    await otbPlanningApi.ownerSave({
      usercode: form.value.usercode,
      fiscalYear: fiscalYear.value,
      buCode: buCode.value,
      categories: form.value.categoryids.map((cid) => {
        const c = categories.value.find((x) => x.categoryid === cid) || {}
        return { categoryid: cid, note: c.category_note || '', categoryname: c.categoryname || '' }
      }),
    })
    ElMessage.success(t('otbPlan.common.saveOk'))
    dialogVisible.value = false
    await loadData()
  } finally { saving.value = false }
}

onMounted(async () => {
  const b = await otbPlanningApi.buOptions()
  buList.value = b.items || []
  await loadCategories()
  await loadData()
})
</script>

<style scoped>
.muted { color: var(--el-text-color-secondary); font-size: 12px; }
</style>
