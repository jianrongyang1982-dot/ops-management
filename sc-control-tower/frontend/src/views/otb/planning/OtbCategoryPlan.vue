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
        <div v-for="q in QKEYS" :key="q" class="q-card" :class="{ act: activeQ === q }">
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

    <!-- 表格（原型分组表头版式） -->
    <div class="table-card">
      <div class="table-toolbar">
        <div class="table-toolbar-left">
          <el-tag size="small" type="info">{{ t('otbPlan.categoryRule.title') }}</el-tag>
          <span class="muted">{{ t('otbPlan.categoryRule.importTip') }}</span>
        </div>
        <div class="table-toolbar-right">
          <div class="q-switch">
            <span class="q-switch-k">{{ t('otbPlan.categoryRule.viewQuarter') }}</span>
            <button v-for="q in QKEYS" :key="q" :class="{ act: activeQ === q }" @click="activeQ = q">Q{{ q }}</button>
          </div>
          <el-button size="small" type="primary" :loading="importing" :disabled="!categoryId" @click="doImport">
            <el-icon><Download /></el-icon> {{ t('otbPlan.categoryRule.btnImport') }}
          </el-button>
          <el-button size="small" :loading="saving" :disabled="!rows.length" @click="doSave">
            {{ t('otbPlan.categoryRule.saveBtn') }}
          </el-button>
        </div>
      </div>

      <div class="table-flex cr-flex">
        <table class="cr-grid">
          <colgroup>
            <col style="width:120px" /><col style="width:120px" /><col style="width:120px" /><col style="width:150px" />
            <col style="width:110px" /><col style="width:110px" /><col style="width:110px" />
            <col style="width:120px" /><col style="width:90px" /><col style="width:120px" /><col style="width:110px" />
            <col style="width:90px" />
            <col style="width:100px" /><col style="width:120px" />
            <col v-for="n in 9" :key="`m${n}`" style="width: 72px" />
            <col style="width:110px" /><col style="width:110px" /><col style="width:110px" />
            <col style="width:200px" />
          </colgroup>
          <thead>
            <tr class="grp">
              <th colspan="4">{{ t('otbPlan.mms.grpStructure') }}</th>
              <th colspan="3">{{ t('otbPlan.mms.grpStrategyPrice') }}</th>
              <th colspan="4">{{ t('otbPlan.mms.grpBuyShare') }}</th>
              <th colspan="1">{{ t('otbPlan.mms.grpDepth') }}</th>
              <th colspan="2">{{ t('otbPlan.mms.grpNewAlloc') }}</th>
              <th colspan="3">{{ t('otbPlan.mms.grpMonthCoef') }}</th>
              <th colspan="3">{{ t('otbPlan.mms.grpMonthAmt') }}</th>
              <th colspan="3">{{ t('otbPlan.mms.grpNewQty') }}</th>
              <th colspan="3">{{ t('otbPlan.mms.grpFullPlan') }}</th>
              <th colspan="1">{{ t('otbPlan.mms.grpDevReq') }}</th>
            </tr>
            <tr class="colh">
              <th>{{ t('otbPlan.categoryRule.colCategory') }}</th>
              <th>{{ t('otbPlan.categoryRule.colGroup') }}</th>
              <th>{{ t('otbPlan.categoryRule.colSubgroup') }}</th>
              <th>{{ t('otbPlan.categoryRule.colSubsub') }}</th>
              <th>{{ t('otbPlan.categoryRule.colStrategy') }}</th>
              <th>Planned Price</th>
              <th>{{ t('otbPlan.categoryRule.colBand') }}</th>
              <th>26YTD Sales Mix%</th><th>OTB Mix</th><th>{{ t('otbPlan.mms.colPurchaseAmount') }}</th><th>Planned Buy Qty</th>
              <th>Depth SKU</th>
              <th>{{ t('otbPlan.mms.colRatioAmount') }}</th><th>{{ t('otbPlan.mms.colAllocTotal') }}</th>
              <th v-for="m in MONTHS" :key="`c-${m}`">{{ m }}</th>
              <th v-for="m in MONTHS" :key="`a-${m}`">{{ m }}</th>
              <th v-for="m in MONTHS" :key="`q-${m}`">{{ m }}</th>
              <th>Full Plan SPU</th><th>Full Plan SKC</th><th>Full Plan SKU</th>
              <th>{{ t('otbPlan.mms.colDevReq') }}</th>
            </tr>
          </thead>
          <tbody>
            <!-- TTL 汇总行（按当前查看季度取采购分解总额） -->
            <tr v-if="rows.length" class="ttl-row">
              <td class="lbl">TTL</td>
              <td></td><td></td><td></td>
              <td></td><td></td><td></td>
              <td></td>
              <td class="num">100.00%</td>
              <td class="num otb-total">{{ fmt(ttl.tc, 0) }}</td>
              <td></td>
              <td></td>
              <td></td>
              <td class="num">{{ fmt(ttl.alloc, 0) }}</td>
              <td class="num">33.3</td><td class="num">33.3</td><td class="num">33.3</td>
              <td></td><td></td><td></td>
              <td></td><td></td><td></td>
              <td></td><td></td><td></td>
              <td></td>
            </tr>
            <tr v-for="(r, i) in rows" :key="r.id || i">
              <td class="lbl">{{ r.category_name || r.category_name_en }}</td>
              <td>{{ r.group_name }}</td>
              <td>{{ r.subgroup_name }}</td>
              <td>{{ r.subsub_name }}</td>
              <td class="yin">
                <el-select v-model="r.strategy" size="small" clearable>
                  <el-option :label="t('otbPlan.categoryRule.strategyKey')" value="key" />
                  <el-option :label="t('otbPlan.categoryRule.strategyNormal')" value="normal" />
                  <el-option :label="t('otbPlan.categoryRule.strategyOther')" value="other" />
                </el-select>
              </td>
              <td class="yin"><el-input-number v-model="r.avg_price" :controls="false" :precision="2" size="small" /></td>
              <td class="yin"><el-input v-model="r.band" size="small" /></td>
              <td v-for="n in 20" :key="`d${n}`" class="derived"></td>
            </tr>
          </tbody>
        </table>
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
const MONTHS = ['JAN', 'FEB', 'MAR']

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
const activeQ = ref(1)

const conf = {
  q: (q: number) => quarters.value?.[`q${q}`] || { new_status: 'draft', old_status: 'draft', new_amount: 0, old_amount: 0, tc_amount: 0 },
}

// TTL 汇总行：采买金额取「采购分解 表C 总目标」，分配总金额 = 新品 + 老品
const ttl = computed(() => {
  const q = conf.q(activeQ.value)
  return {
    tc: Number(q.tc_amount || 0),
    alloc: Number(q.new_amount || 0) + Number(q.old_amount || 0),
  }
})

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
.table-flex.cr-flex { overflow: auto; }

/* 季度切换 */
.q-switch { display: inline-flex; align-items: center; gap: 4px; margin-right: 8px; }
.q-switch-k { font-size: 12px; color: var(--el-text-color-secondary); margin-right: 2px; }
.q-switch button {
  border: 1px solid var(--el-border-color); background: var(--el-bg-color);
  border-radius: 4px; padding: 2px 9px; font-size: 12px; cursor: pointer;
  color: var(--el-text-color-regular); line-height: 18px;
}
.q-switch button.act { background: var(--el-color-primary); border-color: var(--el-color-primary); color: #fff; }

.cr-grid { border-collapse: separate; border-spacing: 0; width: max-content; min-width: 100%; font-size: 12px; }
.cr-grid th {
  position: sticky; top: 0; z-index: 2;
  background: #12365c; color: #fff;
  border-right: 1px solid rgba(255, 255, 255, 0.18);
  border-bottom: 1px solid rgba(255, 255, 255, 0.18);
  padding: 6px 8px; text-align: center; white-space: nowrap; font-weight: 600;
}
.cr-grid thead tr.grp th { background: #0f2b46; top: 0; }
.cr-grid thead tr.colh th { top: 31px; }
.cr-grid td {
  border-bottom: 1px solid #eef1f5; border-right: 1px solid #f1f3f6;
  padding: 4px 6px; white-space: nowrap; color: var(--el-text-color-regular);
}
.cr-grid td.lbl { font-weight: 600; position: sticky; left: 0; background: var(--el-bg-color); z-index: 1; }
.cr-grid .yin { background: #fff8d6; }
.cr-grid .yin .el-select, .cr-grid .yin .el-input-number { width: 100%; }
.cr-grid .derived { background: #fbfcfd; }
.cr-grid td.num { text-align: right; font-variant-numeric: tabular-nums; }
.cr-grid .otb-total { color: #c0392b; font-weight: 700; }
/* TTL 汇总行 */
.cr-grid tr.ttl-row td { background: #eef4fb; font-weight: 700; color: #1f2d3d; }
.cr-grid tr.ttl-row td.lbl { background: #dde8f6; position: sticky; left: 0; z-index: 1; }
.empty-hint {
  position: absolute; left: 0; right: 0; bottom: 0; top: 64px;
  display: flex; align-items: center; justify-content: center;
  color: var(--el-text-color-secondary); font-size: 13px;
  pointer-events: none;
}
</style>
