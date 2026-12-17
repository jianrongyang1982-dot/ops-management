<template>
  <div class="list-page">
    <div class="search-card">
      <el-form :inline="true" @submit.prevent>
        <el-form-item :label="t('dataPerm.kw')">
          <el-input
            v-model="keyword" :placeholder="t('dataPerm.kwPh')" clearable
            style="width: 240px" @keyup.enter="loadData"
          />
        </el-form-item>
      </el-form>
      <div class="search-card-actions">
        <el-button v-action="'query'" type="primary" :loading="loading" @click="onSearch">
          <el-icon><Search /></el-icon> {{ t('common.search') }}
        </el-button>
        <el-button @click="resetSearch"><el-icon><Refresh /></el-icon> {{ t('common.reset') }}</el-button>
      </div>
    </div>

    <div class="table-card">
      <div class="table-toolbar">
        <div class="table-toolbar-left">
          <el-button v-action="'create'" type="primary" @click="openDialog()">
            <el-icon><Plus /></el-icon> {{ t('dataPerm.add') }}
          </el-button>
        </div>
        <div class="table-toolbar-right">
          <span class="muted">{{ t('dataPerm.tip') }}</span>
        </div>
      </div>

      <div class="table-flex">
        <el-table :data="rows" v-loading="loading" border stripe size="small" height="100%">
          <el-table-column type="index" :label="t('dataPerm.seq')" :index="indexMethod" width="60" align="center" />
          <el-table-column prop="usercode" :label="t('dataPerm.colUser')" width="150" show-overflow-tooltip />
          <el-table-column prop="accountname" :label="t('dataPerm.colName')" width="150" show-overflow-tooltip />
          <el-table-column prop="postname" :label="t('dataPerm.colPost')" width="180" show-overflow-tooltip>
            <template #default="{ row }">{{ row.postname || '—' }}</template>
          </el-table-column>

          <el-table-column :label="t('dataPerm.colCats')" min-width="240">
            <template #default="{ row }">
              <template v-if="row.categories.length">
                <el-tag
                  v-for="c in row.categories.slice(0, 3)" :key="c.categoryid"
                  size="small" class="perm-tag"
                >{{ c.categoryid }} {{ c.categoryname }}</el-tag>
                <el-tooltip v-if="row.categories.length > 3" :content="catText(row)" placement="top">
                  <el-tag size="small" type="info" class="perm-tag">+{{ row.categories.length - 3 }}</el-tag>
                </el-tooltip>
              </template>
              <span v-else class="muted">—</span>
            </template>
          </el-table-column>

          <el-table-column :label="t('dataPerm.colBrands')" min-width="240">
            <template #default="{ row }">
              <template v-if="row.brands.length">
                <el-tag
                  v-for="b in row.brands.slice(0, 3)" :key="b.brand_name"
                  size="small" type="success" class="perm-tag"
                >{{ b.brand_name }}</el-tag>
                <el-tooltip v-if="row.brands.length > 3" :content="brandText(row)" placement="top">
                  <el-tag size="small" type="info" class="perm-tag">+{{ row.brands.length - 3 }}</el-tag>
                </el-tooltip>
              </template>
              <span v-else class="muted">—</span>
            </template>
          </el-table-column>

          <el-table-column :label="t('dataPerm.colUpdated')" width="170">
            <template #default="{ row }">{{ timeOf(row.createtime) }}</template>
          </el-table-column>

          <el-table-column :label="t('common.action')" width="120" align="center">
            <template #default="{ row }">
              <el-tooltip :content="t('common.edit')" placement="top">
                <el-button link class="op-btn" @click="openDialog(row)"><el-icon><EditPen /></el-icon></el-button>
              </el-tooltip>
              <el-tooltip :content="t('common.delete')" placement="top">
                <el-button link class="op-btn is-del" @click="remove(row)"><el-icon><Delete /></el-icon></el-button>
              </el-tooltip>
            </template>
          </el-table-column>
        </el-table>
      </div>

      <div class="pager">
        <el-pagination
          v-model:current-page="page" v-model:page-size="pageSize"
          :total="total" :page-sizes="[20, 50, 100, 200]"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="onSizeChange" @current-change="loadData"
        />
      </div>
    </div>

    <el-dialog
      v-model="dialogVisible" :title="t('dataPerm.dialogTitle')" width="680px"
      destroy-on-close @closed="onDialogClosed"
    >
      <el-form :model="form" label-width="110px">
        <el-form-item :label="t('dataPerm.fldUser')" required>
          <el-select
            v-model="form.usercode" filterable remote clearable
            :remote-method="searchUsers" :loading="userLoading"
            :placeholder="t('dataPerm.phUser')" style="width: 100%" @change="onUserChange"
          >
            <el-option
              v-for="u in userOptions" :key="u.usercode"
              :label="`${u.usercode} ${u.accountname || ''}`" :value="u.usercode"
            />
          </el-select>
        </el-form-item>
        <el-form-item :label="t('dataPerm.fldPost')">
          <el-input :model-value="postname" readonly :placeholder="t('dataPerm.phPost')" />
        </el-form-item>
        <el-form-item :label="t('dataPerm.fldCats')">
          <el-select
            v-model="form.categoryids" multiple filterable clearable collapse-tags
            collapse-tags-tooltip style="width: 100%"
            :placeholder="t('dataPerm.phCats')"
          >
            <el-option
              v-for="c in categories" :key="c.categoryid"
              :label="`${c.categoryid} ${c.note || c.categoryname || ''}`" :value="c.categoryid"
            />
          </el-select>
        </el-form-item>
        <el-form-item :label="t('dataPerm.fldBrands')">
          <el-select
            v-model="form.brandNames" multiple filterable clearable collapse-tags
            collapse-tags-tooltip style="width: 100%"
            :placeholder="t('dataPerm.phBrands')"
          >
            <el-option
              v-for="b in brands" :key="b.brand_name"
              :label="b.note ? `${b.brand_name} (${b.note})` : b.brand_name" :value="b.brand_name"
            />
          </el-select>
        </el-form-item>
        <div class="perm-hint">{{ t('dataPerm.scopeHint') }}</div>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">{{ t('common.cancel') }}</el-button>
        <el-button v-action="'save'" type="primary" :loading="saving" @click="save">{{ t('common.save') }}</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search, Refresh, Plus, EditPen, Delete } from '@element-plus/icons-vue'
import { dataPermissionApi } from '../../api/dataPermission'

const { t } = useI18n()

const keyword = ref('')
const rows = ref<any[]>([])
const loading = ref(false)
const saving = ref(false)
const page = ref(1)
const pageSize = ref(20)
const total = ref(0)

function indexMethod(i: number) {
  return (page.value - 1) * pageSize.value + i + 1
}
function onSizeChange() {
  page.value = 1
  loadData()
}

const dialogVisible = ref(false)
const userOptions = ref<any[]>([])
const userLoading = ref(false)
const postname = ref('')
const categories = ref<any[]>([])
const brands = ref<any[]>([])
const form = ref<{ usercode: string; categoryids: string[]; brandNames: string[] }>({
  usercode: '', categoryids: [], brandNames: [],
})

function timeOf(v: any) {
  if (!v) return '—'
  const s = String(v).replace('T', ' ')
  return s.length >= 19 ? s.slice(0, 19) : s.slice(0, 16)
}

function catText(row: any) {
  return row.categories.map((c: any) => `${c.categoryid} ${c.categoryname}`).join('、')
}

function brandText(row: any) {
  return row.brands.map((b: any) => b.brand_name).join('、')
}

async function loadData() {
  loading.value = true
  try {
    const res: any = await dataPermissionApi.list(keyword.value, page.value, pageSize.value)
    rows.value = res.items || []
    total.value = res.total || 0
  } finally { loading.value = false }
}

function onSearch() {
  page.value = 1
  loadData()
}

function resetSearch() {
  keyword.value = ''
  page.value = 1
  loadData()
}

async function loadOptions() {
  const [c, b]: any[] = await Promise.all([
    dataPermissionApi.categories(),
    dataPermissionApi.brands(),
  ])
  categories.value = c.items || []
  brands.value = b.items || []
}

async function searchUsers(kw: string) {
  userLoading.value = true
  try {
    const res: any = await dataPermissionApi.users(kw)
    userOptions.value = res.items || []
  } finally { userLoading.value = false }
}

async function onUserChange(code: string) {
  postname.value = ''
  form.value.categoryids = []
  form.value.brandNames = []
  if (!code) return
  const res: any = await dataPermissionApi.detail(code)
  postname.value = res.postname || ''
  form.value.categoryids = res.categoryids || []
  form.value.brandNames = (res.brands || []).map((x: any) => x.brand_name)
}

function openDialog(row?: any) {
  form.value = { usercode: '', categoryids: [], brandNames: [] }
  postname.value = ''
  dialogVisible.value = true
  if (!userOptions.value.length) searchUsers('')
  if (row) {
    // 保证下拉能显示「账号 姓名」，而不是只显示账号
    if (!userOptions.value.some((u) => u.usercode === row.usercode)) {
      userOptions.value = [{ usercode: row.usercode, accountname: row.accountname }, ...userOptions.value]
    }
    form.value.usercode = row.usercode
    onUserChange(row.usercode)
  }
}

function onDialogClosed() {
  postname.value = ''
}

async function save() {
  if (!form.value.usercode) { ElMessage.warning(t('dataPerm.msgUser')); return }
  if (!form.value.categoryids.length && !form.value.brandNames.length) {
    ElMessage.warning(t('dataPerm.msgEmpty'))
    return
  }
  const pickedCats = form.value.categoryids.map((cid) => {
    const c = categories.value.find((x) => x.categoryid === cid) || {}
    return { categoryid: cid, categoryname: c.categoryname || '', categoryname_en: c.categoryname || '' }
  })
  const pickedBrands = form.value.brandNames.map((name) => {
    const b = brands.value.find((x) => x.brand_name === name) || {}
    return { brandid: b.brandid || '', brand_name: name, brand_note: b.note || '' }
  })
  saving.value = true
  try {
    await dataPermissionApi.save({
      usercode: form.value.usercode, categories: pickedCats, brands: pickedBrands,
    })
    ElMessage.success(t('common.saved'))
    dialogVisible.value = false
    await loadData()
  } finally { saving.value = false }
}

async function remove(row: any) {
  await ElMessageBox.confirm(
    t('dataPerm.delConfirm', { name: `${row.usercode} ${row.accountname || ''}`.trim() }),
    t('common.tip'), { type: 'warning' },
  )
  await dataPermissionApi.remove(row.usercode)
  ElMessage.success(t('common.deleted'))
  await loadData()
}

onMounted(async () => {
  await loadOptions()
  await loadData()
})
</script>

<style scoped>
.muted { color: var(--el-text-color-secondary); font-size: 12px; }
.perm-tag { margin: 2px 4px 2px 0; }
.perm-hint { color: var(--el-text-color-secondary); font-size: 12px; padding-left: 110px; line-height: 1.6; }
</style>
