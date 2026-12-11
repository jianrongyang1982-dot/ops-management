<template>
  <div class="list-page">
    <div class="search-card">
      <el-form :inline="true" @submit.prevent>
        <el-form-item :label="t('otbPlan.common.fiscalYear')">
          <el-select v-model="fiscalYear" style="width: 130px" @change="loadState">
            <el-option v-for="y in FISCAL_YEARS" :key="y" :label="y" :value="y" />
          </el-select>
        </el-form-item>
        <el-form-item :label="t('otbPlan.common.bu')">
          <el-select v-model="buCode" filterable style="width: 180px" @change="onBuChange">
            <el-option v-for="b in buList" :key="b.bu_code" :label="`${b.bu_code} ${b.bu_name || ''}`" :value="b.bu_code" />
          </el-select>
        </el-form-item>
        <el-form-item :label="t('otbPlan.shop.brand')">
          <el-select v-model="filterBrand" clearable filterable :placeholder="t('otbPlan.common.all')" style="width: 160px" @change="onBrandChange">
            <el-option v-for="o in brandOpts" :key="o.value" :label="o.label" :value="o.value" />
          </el-select>
        </el-form-item>
        <el-form-item :label="t('otbPlan.categoryPlan.colCategory')">
          <el-select v-model="categoryId" filterable style="width: 220px" @change="loadState">
            <el-option v-for="c in filteredCategories" :key="c.categoryid" :label="`${c.categoryid} ${c.category_note || ''}`" :value="c.categoryid" />
          </el-select>
        </el-form-item>
        <el-form-item :label="t('otbPlan.categoryPlan.colQuarter')">
          <el-radio-group v-model="quarter" size="small" @change="onQuarter">
            <el-radio-button v-for="q in QUARTER_KEYS" :key="q" :value="q">Q{{ q }}</el-radio-button>
          </el-radio-group>
        </el-form-item>
      </el-form>
      <div class="search-card-actions">
        <el-button :loading="loading" @click="loadState"><el-icon><Refresh /></el-icon> {{ t('otbPlan.common.refresh') }}</el-button>
      </div>
    </div>

    <!-- 带出条 -->
    <div class="carry-bar">
      <div class="carry-item">
        <span class="k">{{ t('otbPlan.categoryPlan.carryC') }}</span>
        <span class="v">{{ carryText }}</span>
      </div>
      <div class="carry-item">
        <span class="k">{{ t('otbPlan.categoryPlan.carryAmount') }}</span>
        <span class="v">{{ fmt(carryAmount) }} AED 万元</span>
      </div>
      <div class="carry-item">
        <span class="k">{{ t('otbPlan.categoryPlan.carryAllocated') }}</span>
        <span class="v">{{ fmt(allocated) }}（{{ mixSum.toFixed(2) }}%）</span>
      </div>
      <div class="carry-item">
        <span class="k">{{ t('otbPlan.categoryPlan.carryRemaining') }}</span>
        <span class="v" :class="{ neg: remaining < 0 }">{{ fmt(remaining) }}</span>
      </div>
      <div class="carry-actions">
        <el-button size="small" :loading="loading" @click="initDoc">{{ t('otbPlan.categoryPlan.initBtn') }}</el-button>
        <el-button size="small" type="primary" :loading="loading" @click="carryFromC">{{ t('otbPlan.categoryPlan.carryBtn') }}</el-button>
      </div>
    </div>

    <div class="table-card">
      <div class="table-toolbar">
        <div class="table-toolbar-left">
          <el-tag size="small" type="info">{{ t('otbPlan.categoryPlan.ruleTag') }}</el-tag>
        </div>
        <div class="table-toolbar-right">
          <span class="muted">{{ t('otbPlan.categoryPlan.ruleTip') }}</span>
        </div>
      </div>

      <div class="table-flex">
        <el-table :data="displayRows" v-loading="loading" border size="small" height="100%" :row-class-name="rowClass">
          <el-table-column prop="level" :label="t('otbPlan.categoryPlan.colLevel')" width="90" align="center" />
          <el-table-column prop="group_name" :label="t('otbPlan.categoryPlan.colGroup')" width="130" show-overflow-tooltip />
          <el-table-column prop="subgroup_name" :label="t('otbPlan.categoryPlan.colSubgroup')" width="130" show-overflow-tooltip />
          <el-table-column prop="subsub_name" :label="t('otbPlan.categoryPlan.colSubsub')" width="130" show-overflow-tooltip />
          <el-table-column prop="band" :label="t('otbPlan.categoryPlan.colBand')" width="120" />
          <el-table-column :label="t('otbPlan.categoryPlan.colStrategy')" width="130" align="right">
            <template #default="{ row }">
              <el-input-number
                v-if="row.editable"
                :model-value="Number(cells[`strategy|${row.key}`] ?? 1)"
                :controls="false" :precision="4" :step="0.01" size="small" style="width: 100%"
                @change="(v: number | undefined) => setCell(`strategy|${row.key}`, v)"
              />
              <span v-else>—</span>
            </template>
          </el-table-column>
          <el-table-column :label="t('otbPlan.categoryPlan.colMix')" width="120" align="right">
            <template #default="{ row }">
              <el-input-number
                v-if="row.editable"
                :model-value="Number(cells[`mix|${row.key}`] ?? 0)"
                :controls="false" :precision="2" :min="0" :max="100" size="small" style="width: 100%"
                @change="(v: number | undefined) => setCell(`mix|${row.key}`, v)"
              />
              <span v-else>{{ Number(row.mix || 0).toFixed(2) }}</span>
            </template>
          </el-table-column>
          <el-table-column :label="t('otbPlan.categoryPlan.colAmount')" width="130" align="right">
            <template #default="{ row }"><b>{{ fmt(row.amount) }}</b></template>
          </el-table-column>
          <el-table-column v-for="q in QUARTER_KEYS" :key="`n-${q}`" :label="t('otbPlan.categoryPlan.colNewQty', { q })" width="112" align="right">
            <template #default="{ row }">
              <el-input-number
                v-if="row.editable"
                :model-value="Number(cells[`qty${q}|${row.key}`] ?? 0)"
                :controls="false" :precision="0" :min="0" size="small" style="width: 100%"
                @change="(v: number | undefined) => setCell(`qty${q}|${row.key}`, v)"
              />
              <span v-else>{{ Number(row[`qty${q}`] || 0) }}</span>
            </template>
          </el-table-column>
          <el-table-column :label="t('otbPlan.categoryPlan.colSku')" width="100" align="right">
            <template #default="{ row }">{{ Number(row.sku || 0) }}</template>
          </el-table-column>
        </el-table>
      </div>

      <div class="totals">
        <span class="muted">
          {{ t('otbPlan.categoryPlan.totalsLine', { q: quarter, months: QUARTER_MONTHS[quarter].join(' / ') }) }}
        </span>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage } from 'element-plus'
import { Refresh } from '@element-plus/icons-vue'
import { otbPlanningApi } from '../../../api/otbPlanning'
import { FISCAL_YEARS, QUARTER_KEYS, QUARTER_MONTHS, fmt } from './shared'

const { t } = useI18n()

interface GridRow {
  key: string
  level: string
  group_name: string
  subgroup_name: string
  subsub_name: string
  band: string
  mix: number
  amount: number
  sku: number
  editable: boolean
  kind: 'band' | 'subsub' | 'ttl'
  qty1?: number
  qty2?: number
  qty3?: number
  qty4?: number
}

const fiscalYear = ref(FISCAL_YEARS[0])
const buCode = ref('')
const categoryId = ref('')
const filterBrand = ref('')
const quarter = ref(1)
const buList = ref<any[]>([])
const categories = ref<any[]>([])
const planRows = ref<any[]>([])
const cells = ref<Record<string, any>>({})
const carry = ref<any>({ cat: '', q: 1, amt: 0 })
const status = ref('none')
const loading = ref(false)

/** 品牌下拉：按当前 BU 下品类所属品牌（brand_name，来自品牌-品类关系）聚合 */
const brandOpts = computed(() => {
  const set = new Set<string>()
  categories.value.forEach((c) => { const b = String(c.brand_name || ''); if (b) set.add(b) })
  return [...set].map((b) => ({ value: b, label: b }))
})
/** 按品牌过滤后的品类选项 */
const filteredCategories = computed(() =>
  categories.value.filter((c) => !filterBrand.value || String(c.brand_name || '') === filterBrand.value))

const carryAmount = computed(() => Number(carry.value?.amt || 0))
const carryText = computed(() =>
  carry.value?.cat ? `${carry.value.cat} · Q${carry.value.q} · ${fmt(carry.value.amt)} AED` : t('otbPlan.categoryPlan.carryEmpty'))

/** 价格带行 → 汇总行 */
const gridRows = computed<GridRow[]>(() => {
  const bands = planRows.value.filter((r) => String(r.category_id) === categoryId.value)
  const bandRows: GridRow[] = bands.map((r, i) => {
    const key = `${r.subsub_name_en || r.subsub_name || 'NA'}|${r.band || 'DEFAULT'}|${i}`
    const mix = Number(cells.value[`mix|${key}`] ?? 0)
    const strategy = Number(cells.value[`strategy|${key}`] ?? 1)
    return {
      key, level: t('otbPlan.categoryPlan.levelBand'), group_name: r.group_name, subgroup_name: r.subgroup_name,
      subsub_name: r.subsub_name, band: r.band || 'DEFAULT',
      mix, amount: carryAmount.value * strategy * (mix / 100), sku: Number(r.sku_qty || 0),
      editable: true, kind: 'band',
      qty1: Number(cells.value[`qty1|${key}`] ?? 0), qty2: Number(cells.value[`qty2|${key}`] ?? 0),
      qty3: Number(cells.value[`qty3|${key}`] ?? 0), qty4: Number(cells.value[`qty4|${key}`] ?? 0),
    }
  })
  // 小类汇总（只读）
  const bySub = new Map<string, GridRow>()
  bandRows.forEach((r) => {
    const k = r.subsub_name || t('otbPlan.categoryPlan.uncategorized')
    const cur = bySub.get(k) || {
      key: `sub|${k}`, level: t('otbPlan.categoryPlan.levelSub'), group_name: r.group_name, subgroup_name: r.subgroup_name,
      subsub_name: k, band: '', mix: 0, amount: 0, sku: 0, editable: false, kind: 'subsub',
      qty1: 0, qty2: 0, qty3: 0, qty4: 0,
    }
    cur.mix += r.mix
    cur.amount += r.amount
    cur.sku += r.sku
    cur.qty1 = (cur.qty1 || 0) + (r.qty1 || 0)
    cur.qty2 = (cur.qty2 || 0) + (r.qty2 || 0)
    cur.qty3 = (cur.qty3 || 0) + (r.qty3 || 0)
    cur.qty4 = (cur.qty4 || 0) + (r.qty4 || 0)
    bySub.set(k, cur)
  })
  const subs = Array.from(bySub.values())
  const ttl: GridRow = {
    key: 'ttl', level: t('otbPlan.categoryPlan.levelTtl'), group_name: '', subgroup_name: '', subsub_name: categoryId.value,
    band: '', mix: subs.reduce((s, r) => s + r.mix, 0), amount: subs.reduce((s, r) => s + r.amount, 0),
    sku: subs.reduce((s, r) => s + r.sku, 0), editable: false, kind: 'ttl',
    qty1: subs.reduce((s, r) => s + (r.qty1 || 0), 0), qty2: subs.reduce((s, r) => s + (r.qty2 || 0), 0),
    qty3: subs.reduce((s, r) => s + (r.qty3 || 0), 0), qty4: subs.reduce((s, r) => s + (r.qty4 || 0), 0),
  }
  return [...bandRows, ...subs, ttl]
})

const displayRows = computed(() => gridRows.value)
const mixSum = computed(() => gridRows.value.filter((r) => r.kind === 'band').reduce((s, r) => s + r.mix, 0))
const allocated = computed(() => gridRows.value.filter((r) => r.kind === 'band').reduce((s, r) => s + r.amount, 0))
const remaining = computed(() => carryAmount.value - allocated.value)

function rowClass({ row }: { row: GridRow }) {
  return row.kind === 'band' ? '' : 'sum-row'
}

async function loadCategories() {
  const res = await otbPlanningApi.planAutoPreview(fiscalYear.value, buCode.value)
  categories.value = res.items || []
  const list = filteredCategories.value
  if (list.length && !list.some((c) => String(c.categoryid) === String(categoryId.value))) {
    categoryId.value = list[0].categoryid
  }
}

/** 切换 BU：清空品牌筛选并重载品类与状态 */
async function onBuChange() {
  filterBrand.value = ''
  categories.value = []
  await loadCategories()
  await loadState()
}

/** 切换品牌：把品类重置为该品牌下的第一个品类 */
async function onBrandChange() {
  const list = filteredCategories.value
  categoryId.value = list.length ? list[0].categoryid : ''
  if (categoryId.value) await loadState()
}

async function loadState() {
  if (!categoryId.value) return
  loading.value = true
  try {
    const [st, plan] = await Promise.all([
      otbPlanningApi.categoryPlanState(fiscalYear.value, buCode.value, categoryId.value),
      otbPlanningApi.planList(fiscalYear.value, buCode.value),
    ])
    const doc = st.doc || {}
    cells.value = doc.cells || {}
    carry.value = doc.carry || { cat: '', q: 1, amt: 0 }
    status.value = st.status || 'none'
    planRows.value = plan.items || []
  } finally { loading.value = false }
}

async function initDoc() {
  loading.value = true
  try {
    await otbPlanningApi.categoryPlanInit(fiscalYear.value, buCode.value, categoryId.value)
    ElMessage.success(t('otbPlan.categoryPlan.initOk'))
    await loadState()
  } finally { loading.value = false }
}

async function carryFromC() {
  loading.value = true
  try {
    const res = await otbPlanningApi.categoryPlanCarry(fiscalYear.value, buCode.value, categoryId.value, quarter.value)
    carry.value = { ...res.carry, amt: carry.value.amt }
    ElMessage.success(t('otbPlan.categoryPlan.carryOk', { cat: res.carry.cat, q: res.carry.q, months: res.months.join('/') }))
    await loadState()
  } finally { loading.value = false }
}

async function onQuarter() {
  await carryFromC()
}

async function setCell(field: string, value: number | undefined) {
  if (value === undefined || value === null) return
  cells.value = { ...cells.value, [field]: value }
  await otbPlanningApi.categoryPlanCell({
    field, value, fiscalYear: fiscalYear.value, buCode: buCode.value, categoryId: categoryId.value,
  })
}

onMounted(async () => {
  const b = await otbPlanningApi.buOptions()
  buList.value = b.items || []
  if (buList.value.length) buCode.value = buList.value[0].bu_code
  await loadCategories()
  await loadState()
})
</script>

<style scoped>
.muted { color: var(--el-text-color-secondary); font-size: 12px; }
.neg { color: var(--el-color-danger); }
.carry-bar {
  display: flex; flex-wrap: wrap; align-items: center; gap: 24px;
  padding: 10px 16px; margin-bottom: 12px;
  background: var(--el-fill-color-light); border: 1px solid var(--el-border-color-lighter); border-radius: 6px;
}
.carry-item { display: flex; align-items: baseline; gap: 8px; }
.carry-item .k { font-size: 12px; color: var(--el-text-color-secondary); }
.carry-item .v { font-size: 14px; font-weight: 600; }
.carry-actions { margin-left: auto; display: flex; gap: 8px; }
.totals { padding: 8px 12px; border-top: 1px solid var(--el-border-color-lighter); font-size: 13px; }
:deep(.sum-row) { background: var(--el-fill-color-lighter); font-weight: 600; }
</style>
