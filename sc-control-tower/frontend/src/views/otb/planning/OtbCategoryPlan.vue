<template>
  <div class="list-page">
    <!-- 查询框 -->
    <div class="search-card">
      <el-form class="search-grid" @submit.prevent>
        <el-form-item :label="t('otbPlan.common.fiscalYear')">
          <el-select v-model="fiscalYear" @change="reloadAll">
            <el-option v-for="y in FISCAL_YEARS" :key="y" :label="y" :value="y" />
          </el-select>
        </el-form-item>
        <el-form-item :label="t('otbPlan.common.bu')">
          <el-select v-model="buCode" filterable @change="onBuChange">
            <el-option v-for="b in buList" :key="b.bu_code" :label="`${b.bu_code} ${b.bu_name || ''}`" :value="b.bu_code" />
          </el-select>
        </el-form-item>
        <el-form-item :label="t('otbPlan.shop.brand')">
          <el-select v-model="brand" clearable filterable :placeholder="t('otbPlan.common.all')" @change="onBrandChange">
            <el-option v-for="o in brandOpts" :key="o.value" :label="o.label" :value="o.value" />
          </el-select>
        </el-form-item>
        <el-form-item :label="t('otbPlan.categoryRule.colCategory')">
          <el-select v-model="categoryId" filterable :placeholder="t('otbPlan.common.all')" @change="loadAll">
            <el-option v-for="c in catOpts" :key="c.categoryid" :label="`${c.categoryid} ${c.category_note || c.categoryname || ''}`" :value="c.categoryid" />
          </el-select>
        </el-form-item>
      </el-form>
      <div class="search-card-actions">
        <span v-if="restricted" class="restrict-tip">{{ t('otbPlan.categoryRule.restrictedTip') }}</span>
        <el-button :loading="loading" @click="loadAll"><el-icon><Search /></el-icon> {{ t('otbPlan.categoryRule.search') }}</el-button>
      </div>
    </div>

    <!-- 季度新老品确认状态条 -->
    <div class="confirm-bar">
      <div class="confirm-title">{{ t('otbPlan.categoryRule.confirmTitle') }}</div>
      <div class="confirm-quarters">
        <div v-for="q in QKEYS" :key="q" class="q-card">
          <div class="q-head">Q{{ q }}</div>
          <div class="q-line">
            <span class="tag-k">{{ t('otbPlan.categoryRule.newStatus') }}</span>
            <el-tag size="small" :type="statusType(conf.q(q).new_status)">{{ statusText(conf.q(q).new_status) }}</el-tag>
            <span class="amt">{{ fmt(conf.q(q).new_amount, 0) }}</span>
          </div>
          <div class="q-line">
            <span class="tag-k">{{ t('otbPlan.categoryRule.oldStatus') }}</span>
            <el-tag size="small" :type="statusType(conf.q(q).old_status)">{{ statusText(conf.q(q).old_status) }}</el-tag>
            <span class="amt">{{ fmt(conf.q(q).old_amount, 0) }}</span>
          </div>
        </div>
      </div>
    </div>

    <!-- 表格 -->
    <div class="table-card">
      <div class="table-toolbar">
        <div class="table-toolbar-left">
          <el-tag size="small" type="info">{{ t('otbPlan.categoryRule.title') }}</el-tag>
          <span class="muted">{{ t('otbPlan.categoryRule.importTip') }}</span>
        </div>
        <div class="table-toolbar-right">
          <el-button size="small" type="primary" :loading="importing" :disabled="!categoryId" @click="doImport">
            <el-icon><Download /></el-icon> {{ t('otbPlan.categoryRule.btnImport') }}
          </el-button>
          <el-button size="small" :loading="saving" :disabled="!rows.length" @click="doSave">
            {{ t('otbPlan.categoryRule.saveBtn') }}
          </el-button>
        </div>
      </div>

      <div class="table-flex">
        <el-table :data="rows" v-loading="loading" border size="small" height="100%">
          <el-table-column type="index" :label="t('otbPlan.categoryRule.colSeq')" width="56" align="center" />
          <el-table-column prop="category_name" :label="t('otbPlan.categoryRule.colCategory')" width="120" show-overflow-tooltip>
            <template #default="{ row }">
              <span>{{ row.category_name || row.category_name_en }}</span>
            </template>
          </el-table-column>
          <el-table-column prop="group_name" :label="t('otbPlan.categoryRule.colGroup')" width="130" show-overflow-tooltip />
          <el-table-column prop="subgroup_name" :label="t('otbPlan.categoryRule.colSubgroup')" width="130" show-overflow-tooltip />
          <el-table-column prop="subsub_name" :label="t('otbPlan.categoryRule.colSubsub')" width="150" show-overflow-tooltip />
          <el-table-column :label="t('otbPlan.categoryRule.colStrategy')" width="120" align="center">
            <template #default="{ row }">
              <el-select v-model="row.strategy" size="small" clearable :placeholder="t('otbPlan.common.all')">
                <el-option :label="t('otbPlan.categoryRule.strategyKey')" value="key" />
                <el-option :label="t('otbPlan.categoryRule.strategyNormal')" value="normal" />
                <el-option :label="t('otbPlan.categoryRule.strategyOther')" value="other" />
              </el-select>
            </template>
          </el-table-column>
          <el-table-column :label="t('otbPlan.categoryRule.colAvg')" width="120" align="right">
            <template #default="{ row }">
              <el-input-number v-model="row.avg_price" :controls="false" :precision="2" size="small" style="width: 100%" />
            </template>
          </el-table-column>
          <el-table-column :label="t('otbPlan.categoryRule.colBand')" width="140" align="center">
            <template #default="{ row }">
              <el-input v-model="row.band" size="small" />
            </template>
          </el-table-column>
        </el-table>
        <div v-if="!loading && !rows.length" class="empty-hint">
          {{ ready ? t('otbPlan.categoryRule.emptyHint') : t('otbPlan.categoryRule.notReady') }}
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage } from 'element-plus'
import { Search, Download } from '@element-plus/icons-vue'
import { otbCategoryRuleApi } from '../../../api/otbCategoryRule'
import { otbPlanningApi } from '../../../api/otbPlanning'
import { FISCAL_YEARS, fmt } from './shared'

const { t } = useI18n()
const QKEYS = [1, 2, 3, 4]

const fiscalYear = ref(FISCAL_YEARS[0])
const buCode = ref('')
const brand = ref('')
const categoryId = ref('')
const buList = ref<any[]>([])
const brandOpts = ref<any[]>([])
const catOpts = ref<any[]>([])
const rows = ref<any[]>([])
const quarters = ref<any>({})
const ready = ref(true)
const restricted = ref(false)
const loading = ref(false)
const importing = ref(false)
const saving = ref(false)

const conf = {
  q: (q: number) => quarters.value?.[`q${q}`] || { new_status: 'draft', old_status: 'draft', new_amount: 0, old_amount: 0 },
}

function statusType(s: string) {
  return s === 'confirmed' ? 'success' : 'info'
}
function statusText(s: string) {
  return s === 'confirmed' ? t('otbPlan.categoryRule.confirmed') : t('otbPlan.categoryRule.draft')
}

async function loadBu() {
  const b = await otbPlanningApi.buOptions()
  buList.value = b.items || []
  if (buList.value.length && !buCode.value) buCode.value = buList.value[0].bu_code
}

async function loadBrands() {
  const res = await otbCategoryRuleApi.brands(buCode.value)
  brandOpts.value = res.items || []
  if (!brand.value && brandOpts.value.length) brand.value = brandOpts.value[0].value
}

async function loadCategories() {
  const res = await otbCategoryRuleApi.categories(buCode.value, brand.value)
  catOpts.value = res.items || []
  restricted.value = !!res.restricted
  if (!catOpts.value.some((c: any) => String(c.categoryid) === String(categoryId.value))) {
    categoryId.value = catOpts.value.length ? catOpts.value[0].categoryid : ''
  }
}

async function loadAll() {
  if (!categoryId.value) { rows.value = []; quarters.value = {}; return }
  loading.value = true
  try {
    const [r, c] = await Promise.all([
      otbCategoryRuleApi.rows({
        fiscalYear: fiscalYear.value, buCode: buCode.value, brand: brand.value, categoryId: categoryId.value,
      }),
      otbCategoryRuleApi.confirm({
        fiscalYear: fiscalYear.value, buCode: buCode.value, categoryId: categoryId.value,
      }),
    ])
    rows.value = (r.items || []).map((x: any) => ({ ...x, avg_price: Number(x.avg_price || 0) }))
    quarters.value = c.quarters || {}
    ready.value = r.ready !== false
  } finally {
    loading.value = false
  }
}

async function reloadAll() {
  await loadAll()
}

async function onBuChange() {
  brand.value = ''
  catOpts.value = []
  categoryId.value = ''
  rows.value = []
  quarters.value = {}
  await loadBrands()
  await loadCategories()
  await loadAll()
}

async function onBrandChange() {
  await loadCategories()
  await loadAll()
}

async function doImport() {
  if (!categoryId.value) { ElMessage.warning(t('otbPlan.categoryRule.msgPickCat')); return }
  importing.value = true
  try {
    const res = await otbCategoryRuleApi.importFromPlan({
      fiscalYear: fiscalYear.value, buCode: buCode.value, brand: brand.value, categoryId: categoryId.value,
    })
    const { inserted = 0, updated = 0, skipped = 0, total = 0 } = res || {}
    if (!total) {
      ElMessage.warning(t('otbPlan.categoryRule.importEmpty'))
    } else {
      ElMessage.success(t('otbPlan.categoryRule.importOk', { inserted, updated, skipped }))
    }
    await loadAll()
  } finally {
    importing.value = false
  }
}

async function doSave() {
  saving.value = true
  try {
    await otbCategoryRuleApi.save({
      fiscalYear: fiscalYear.value, buCode: buCode.value, brand: brand.value, categoryId: categoryId.value,
      rows: rows.value.map((r: any) => ({
        id: r.id, strategy: r.strategy, band: r.band, avg_price: r.avg_price,
        subsub_name: r.subsub_name, subsub_name_en: r.subsub_name_en,
      })),
    })
    ElMessage.success(t('otbPlan.categoryRule.saveOk'))
    await loadAll()
  } finally {
    saving.value = false
  }
}

onMounted(async () => {
  await loadBu()
  await loadBrands()
  await loadCategories()
  await loadAll()
})
</script>

<style scoped>
.muted { color: var(--el-text-color-secondary); font-size: 12px; margin-left: 8px; }
.restrict-tip { color: var(--el-text-color-secondary); font-size: 12px; margin-right: 12px; align-self: center; }

.confirm-bar {
  flex-shrink: 0;
  display: flex; align-items: center; gap: 16px;
  padding: 10px 16px;
  background: var(--el-fill-color-light);
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 6px;
}
.confirm-title { font-size: 13px; font-weight: 600; color: var(--el-text-color-regular); white-space: nowrap; }
.confirm-quarters { display: flex; gap: 12px; flex-wrap: wrap; flex: 1; }
.q-card {
  display: flex; flex-direction: column; gap: 4px;
  min-width: 190px; padding: 6px 12px;
  background: var(--el-bg-color); border: 1px solid var(--el-border-color-lighter); border-radius: 6px;
}
.q-head { font-size: 12px; font-weight: 700; color: var(--el-color-primary); }
.q-line { display: flex; align-items: center; gap: 8px; font-size: 12px; }
.q-line .tag-k { color: var(--el-text-color-secondary); width: 28px; }
.q-line .amt { margin-left: auto; font-weight: 600; font-variant-numeric: tabular-nums; }

.table-flex { position: relative; }
.empty-hint {
  position: absolute; inset: 0;
  display: flex; align-items: center; justify-content: center;
  color: var(--el-text-color-secondary); font-size: 13px;
  pointer-events: none;
}
</style>
