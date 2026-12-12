<template>
  <div class="list-page">
    <div class="search-card">
      <el-form :inline="true" @submit.prevent>
        <el-form-item :label="t('personnel.kw')">
          <el-input
            v-model="keyword" :placeholder="t('personnel.kwPh')" clearable
            style="width: 220px" @keyup.enter="onSearch"
          />
        </el-form-item>
        <el-form-item :label="t('personnel.type')">
          <el-select v-model="accounttype" clearable :placeholder="t('personnel.typeAll')" style="width: 140px">
            <el-option v-for="o in typeOpts" :key="o.value" :label="o.label" :value="o.value" />
          </el-select>
        </el-form-item>
        <el-form-item :label="t('personnel.status')">
          <el-select v-model="status" clearable :placeholder="t('personnel.statusAll')" style="width: 120px">
            <el-option :label="t('personnel.statusOn')" :value="1" />
            <el-option :label="t('personnel.statusOff')" :value="0" />
          </el-select>
        </el-form-item>
      </el-form>
      <div class="search-card-actions">
        <el-button type="primary" :loading="loading" @click="onSearch">
          <el-icon><Search /></el-icon> {{ t('common.search') }}
        </el-button>
        <el-button @click="resetSearch"><el-icon><Refresh /></el-icon> {{ t('common.reset') }}</el-button>
      </div>
    </div>

    <div class="table-card">
      <div class="table-toolbar">
        <div class="table-toolbar-left">
          <span class="muted">{{ t('personnel.tip') }}</span>
        </div>
        <div class="table-toolbar-right">
          <span class="muted">{{ t('personnel.total', { n: total }) }}</span>
        </div>
      </div>

      <div class="table-flex">
        <el-table :data="rows" v-loading="loading" border stripe size="small" height="100%">
          <el-table-column type="index" :label="t('personnel.seq')" :index="indexMethod" width="60" align="center" />
          <el-table-column prop="usercode" :label="t('personnel.colUser')" width="120" fixed show-overflow-tooltip />
          <el-table-column prop="accountname" :label="t('personnel.colName')" width="160" show-overflow-tooltip>
            <template #default="{ row }">{{ row.accountname || '—' }}</template>
          </el-table-column>
          <el-table-column :label="t('personnel.colAccType')" width="110" align="center">
            <template #default="{ row }">
              <el-tag size="small" :type="row.accounttype === 9 ? 'info' : (row.accounttype === 1 ? 'warning' : 'success')" effect="plain">
                {{ row.accounttype_label }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column :label="t('personnel.colStaffType')" min-width="150">
            <template #default="{ row }">
              <template v-if="row.staff_types.length">
                <el-tag v-for="s in row.staff_types" :key="s" size="small" type="warning" class="cell-tag">{{ s }}</el-tag>
              </template>
              <span v-else class="muted">—</span>
            </template>
          </el-table-column>
          <el-table-column :label="t('personnel.colPost')" min-width="240">
            <template #default="{ row }">
              <template v-if="row.posts.length">
                <el-tag v-for="p in row.posts" :key="p" size="small" class="cell-tag">{{ p }}</el-tag>
              </template>
              <span v-else class="muted">—</span>
            </template>
          </el-table-column>
          <el-table-column :label="t('personnel.colDept')" min-width="200">
            <template #default="{ row }">
              <template v-if="row.depts.length">
                <el-tag v-for="d in row.depts" :key="d" size="small" type="success" class="cell-tag">{{ d }}</el-tag>
              </template>
              <span v-else class="muted">—</span>
            </template>
          </el-table-column>
          <el-table-column :label="t('personnel.colStatus')" width="90" align="center">
            <template #default="{ row }">
              <el-tag size="small" :type="row.status === 1 ? 'success' : 'danger'">
                {{ row.status === 1 ? t('personnel.statusOn') : t('personnel.statusOff') }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column :label="t('personnel.action')" width="120" align="center" fixed="right">
            <template #default="{ row }">
              <el-button
                link type="primary" :loading="resetting === row.usercode"
                :disabled="!row.usercode" @click="resetPwd(row)"
              >
                <el-icon><Key /></el-icon> {{ t('personnel.resetPwd') }}
              </el-button>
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
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search, Refresh, Key } from '@element-plus/icons-vue'
import { personnelApi } from '../../api/personnel'

const { t } = useI18n()

const keyword = ref('')
const accounttype = ref<number | ''>('')
const status = ref<number | ''>('')
const rows = ref<any[]>([])
const loading = ref(false)
const resetting = ref('')
const page = ref(1)
const pageSize = ref(20)
const total = ref(0)

/** 账号类型下拉（与 ucsdb.account.accounttype 字典一致） */
const typeOpts = computed(() => [
  { value: 0, label: t('personnel.typeNormal') },
  { value: 1, label: t('personnel.typeTemp') },
  { value: 9, label: t('personnel.typeSystem') },
])

function indexMethod(i: number) {
  return (page.value - 1) * pageSize.value + i + 1
}
function onSizeChange() {
  page.value = 1
  loadData()
}
function onSearch() {
  page.value = 1
  loadData()
}
function resetSearch() {
  keyword.value = ''
  accounttype.value = ''
  status.value = ''
  page.value = 1
  loadData()
}

async function loadData() {
  loading.value = true
  try {
    const params: any = {
      keyword: keyword.value.trim(),
      page: page.value,
      page_size: pageSize.value,
    }
    // 空值不发送，避免后端把空串当参数（422）
    if (accounttype.value !== '') params.accounttype = accounttype.value
    if (status.value !== '') params.status = status.value
    const res: any = await personnelApi.list(params)
    rows.value = res.items || []
    total.value = res.total || 0
  } finally {
    loading.value = false
  }
}

async function resetPwd(row: any) {
  try {
    await ElMessageBox.confirm(
      t('personnel.resetConfirm', { name: row.accountname || row.usercode, code: row.usercode }),
      t('common.tip'),
      { type: 'warning' },
    )
  } catch {
    return
  }
  resetting.value = row.usercode
  try {
    const res: any = await personnelApi.resetPassword(row.usercode)
    ElMessage.success(t('personnel.resetOk', { pwd: res.default_password || '123456' }))
  } catch (e: any) {
    ElMessage.error((t('personnel.resetFailed') || '') + (e?.message || ''))
  } finally {
    resetting.value = ''
  }
}

onMounted(loadData)
</script>

<style scoped>
.muted { color: var(--el-text-color-secondary); font-size: 12px; }
.cell-tag { margin: 1px 4px 1px 0; }
</style>
