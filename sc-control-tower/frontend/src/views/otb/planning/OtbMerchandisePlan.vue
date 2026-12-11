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
          <el-select v-model="buCode" clearable filterable style="width: 180px" @change="loadData">
            <el-option v-for="b in buList" :key="b.bu_code" :label="`${b.bu_code} ${b.bu_name || ''}`" :value="b.bu_code" />
          </el-select>
        </el-form-item>
        <el-form-item :label="t('otbPlan.merch.keyword')">
          <el-input v-model="keyword" :placeholder="t('otbPlan.merch.keywordPh')" clearable />
        </el-form-item>
      </el-form>
      <div class="search-card-actions">
        <el-button :loading="loading" @click="loadData"><el-icon><Refresh /></el-icon> {{ t('otbPlan.common.refresh') }}</el-button>
      </div>
    </div>

    <div class="table-card">
      <div class="table-toolbar">
        <div class="table-toolbar-left">
          <el-button type="primary" @click="openCreate"><el-icon><Plus /></el-icon> {{ t('otbPlan.common.add') }}</el-button>
          <el-button type="success" :loading="generating" @click="autoGenerate">
            <el-icon><MagicStick /></el-icon> {{ t('otbPlan.merch.autoGen') }}
          </el-button>
        </div>
        <div class="table-toolbar-right">
          <span class="muted">{{ t('otbPlan.merch.tip') }}</span>
        </div>
      </div>

      <div class="table-flex">
        <el-table :data="filtered" v-loading="loading" border stripe size="small" height="100%">
          <el-table-column type="index" :label="t('otbPlan.common.seq')" width="60" align="center" />
          <el-table-column prop="category_id" :label="t('otbPlan.merch.colCatId')" width="140" />
          <el-table-column prop="category_name" :label="t('otbPlan.merch.colCat')" width="120" show-overflow-tooltip />
          <el-table-column prop="category_name_en" :label="t('otbPlan.merch.colCatEn')" width="150" show-overflow-tooltip />
          <el-table-column prop="group_name" :label="t('otbPlan.merch.colGroup')" width="110" show-overflow-tooltip />
          <el-table-column prop="group_name_en" :label="t('otbPlan.merch.colGroupEn')" width="130" show-overflow-tooltip />
          <el-table-column prop="subgroup_name" :label="t('otbPlan.merch.colSubgroup')" width="110" show-overflow-tooltip />
          <el-table-column prop="subgroup_name_en" :label="t('otbPlan.merch.colSubgroupEn')" width="130" show-overflow-tooltip />
          <el-table-column prop="subsub_name" :label="t('otbPlan.merch.colSubsub')" width="110" show-overflow-tooltip />
          <el-table-column prop="subsub_name_en" :label="t('otbPlan.merch.colSubsubEn')" width="130" show-overflow-tooltip />
          <el-table-column prop="band" :label="t('otbPlan.merch.colBand')" width="110" />
          <el-table-column prop="avg_price" :label="t('otbPlan.merch.colAvg')" width="100" align="right">
            <template #default="{ row }">{{ fmt(row.avg_price) }}</template>
          </el-table-column>
          <el-table-column prop="sku_qty" :label="t('otbPlan.merch.colSku')" width="90" align="right" />
          <el-table-column prop="source" :label="t('otbPlan.merch.colSource')" width="90" align="center">
            <template #default="{ row }">
              <el-tag size="small" :type="row.source === 'auto' ? 'info' : 'success'">{{ row.source === 'auto' ? t('otbPlan.merch.auto') : t('otbPlan.merch.manual') }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column :label="t('otbPlan.common.operation')" width="120" fixed="right">
            <template #default="{ row }">
              <el-button link class="op-btn" @click="openEdit(row)"><el-icon><EditPen /></el-icon></el-button>
              <el-button link class="op-btn is-del" @click="del(row)"><el-icon><Delete /></el-icon></el-button>
            </template>
          </el-table-column>
        </el-table>
      </div>
    </div>

    <el-dialog v-model="dialogVisible" :title="editing ? t('otbPlan.merch.editTitle') : t('otbPlan.merch.addTitle')" width="720px" destroy-on-close>
      <el-form :model="form" label-width="100px">
        <el-row :gutter="12">
          <el-col :span="12"><el-form-item :label="t('otbPlan.merch.fldCatId')" required><el-input v-model="form.category_id" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item :label="t('otbPlan.merch.fldBand')"><el-input v-model="form.band" :placeholder="t('otbPlan.merch.phBand')" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item :label="t('otbPlan.merch.fldCatZh')"><el-input v-model="form.category_name" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item :label="t('otbPlan.merch.fldCatEn')"><el-input v-model="form.category_name_en" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item :label="t('otbPlan.merch.fldGroupZh')"><el-input v-model="form.group_name" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item :label="t('otbPlan.merch.fldGroupEn')"><el-input v-model="form.group_name_en" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item :label="t('otbPlan.merch.fldSubgroupZh')"><el-input v-model="form.subgroup_name" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item :label="t('otbPlan.merch.fldSubgroupEn')"><el-input v-model="form.subgroup_name_en" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item :label="t('otbPlan.merch.fldSubsubZh')"><el-input v-model="form.subsub_name" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item :label="t('otbPlan.merch.fldSubsubEn')"><el-input v-model="form.subsub_name_en" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item :label="t('otbPlan.merch.fldAvg')"><el-input-number v-model="form.avg_price" :min="0" :precision="2" style="width: 100%" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item :label="t('otbPlan.merch.fldSku')"><el-input-number v-model="form.sku_qty" :min="0" style="width: 100%" /></el-form-item></el-col>
        </el-row>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">{{ t('otbPlan.common.cancel') }}</el-button>
        <el-button type="primary" :loading="saving" @click="save">{{ t('otbPlan.common.save') }}</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Refresh, MagicStick, EditPen, Delete } from '@element-plus/icons-vue'
import { otbPlanningApi } from '../../../api/otbPlanning'
import { FISCAL_YEARS, fmt } from './shared'

const { t } = useI18n()

const fiscalYear = ref(FISCAL_YEARS[0])
const buCode = ref('')
const keyword = ref('')
const rows = ref<any[]>([])
const buList = ref<any[]>([])
const loading = ref(false)
const saving = ref(false)
const generating = ref(false)
const dialogVisible = ref(false)
const editing = ref(false)
const form = ref<any>({})

/** 时间戳统一显示为 YYYY-MM-DD HH:mm:ss */
function timeOf(v: any) {
  if (!v) return '—'
  const s = String(v).replace('T', ' ')
  return s.length >= 19 ? s.slice(0, 19) : s.slice(0, 16)
}

const filtered = computed(() => {
  const kw = keyword.value.trim().toLowerCase()
  if (!kw) return rows.value
  return rows.value.filter((r) =>
    [r.category_id, r.category_name, r.group_name, r.subgroup_name, r.subsub_name]
      .some((v) => String(v || '').toLowerCase().includes(kw)),
  )
})

function emptyForm() {
  return {
    category_id: '', category_name: '', category_name_en: '',
    group_name: '', group_name_en: '', subgroup_name: '', subgroup_name_en: '',
    subsub_name: '', subsub_name_en: '', band: 'DEFAULT', avg_price: 0, sku_qty: 0,
  }
}

async function loadData() {
  loading.value = true
  try {
    const res = await otbPlanningApi.planList(fiscalYear.value, buCode.value)
    rows.value = res.items || []
  } finally { loading.value = false }
}

async function autoGenerate() {
  if (!buCode.value) { ElMessage.warning(t('otbPlan.merch.msgBu')); return }
  generating.value = true
  try {
    const res = await otbPlanningApi.planAutoGenerate(fiscalYear.value, buCode.value)
    ElMessage.success(t('otbPlan.merch.autoOk', { n: res.created, t: res.total }))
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
    const data = { ...form.value, fiscal_year: fiscalYear.value, bu_code: buCode.value }
    delete data.id
    delete data.createtime
    delete data.modifytime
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

onMounted(async () => {
  const b = await otbPlanningApi.buOptions()
  buList.value = b.items || []
  await loadData()
})
</script>

<style scoped>
.muted { color: var(--el-text-color-secondary); font-size: 12px; }
</style>
