<template>
  <div class="list-page">
    <!-- 查询框（折叠后隐藏） -->
    <div class="search-card" v-show="!collapsed">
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
      </el-form>

      <!-- 季度新老品确认（点击卡片切换查看季度；引入商品企划也在此） -->
      <div class="confirm-bar">
        <div class="confirm-title">
          {{ t('otbPlan.categoryRule.confirmTitle') }}
          <span class="confirm-unit">{{ t('otbPlan.categoryRule.confirmUnit') }}</span>
        </div>
        <div class="confirm-quarters">
          <div v-for="s in seasonCards" :key="s.season_code" class="q-card" :class="{ act: activeSeason === s.season_code }" @click="selectSeason(s.season_code)">
            <div class="q-head">{{ s.season_code }}<span v-if="s.months && s.months.length" class="q-months">{{ monthRangeLabel(s) }}</span></div>
            <div class="q-line">
              <span class="tag-k">{{ t('otbPlan.categoryRule.newStatus') }}</span>
              <el-tag size="small" :type="statusType(seasonStat(s.season_code).new_status)">{{ statusText(seasonStat(s.season_code).new_status) }}</el-tag>
              <span class="amt">{{ fmtAED(seasonStat(s.season_code).new_amount) }} AED</span>
            </div>
            <div class="q-line">
              <span class="tag-k">{{ t('otbPlan.categoryRule.oldStatus') }}</span>
              <el-tag size="small" :type="statusType(seasonStat(s.season_code).old_status)">{{ statusText(seasonStat(s.season_code).old_status) }}</el-tag>
              <span class="amt">{{ fmtAED(seasonStat(s.season_code).old_amount) }} AED</span>
            </div>
            <div class="q-line q-total">
              <span class="tag-k">{{ t('otbPlan.categoryRule.tcAmount') }}</span>
              <span class="amt total">{{ fmtAED(seasonStat(s.season_code).tc_amount) }} AED</span>
            </div>
          </div>
        </div>
        <!-- 全年度采买金额：从 Q1 卡片分离为独立面板，分新品/老品/合计（只读） -->
        <div class="annual-panel">
          <div class="annual-title">{{ t('otbPlan.categoryRule.annualAmount') }}</div>
          <div class="annual-row">
            <span class="annual-k">{{ t('otbPlan.categoryRule.newStatus') }}</span>
            <b class="annual-v">{{ fmtAED(annualNew) }} AED</b>
          </div>
          <div class="annual-row">
            <span class="annual-k">{{ t('otbPlan.categoryRule.oldStatus') }}</span>
            <b class="annual-v">{{ fmtAED(annualOld) }} AED</b>
          </div>
          <div class="annual-row annual-total">
            <span class="annual-k">{{ t('otbPlan.categoryRule.annualTotal') }}</span>
            <b class="annual-v total">{{ fmtAED(annualPurchase) }} AED</b>
          </div>
        </div>
        <div class="confirm-actions">
          <el-button v-action="'import'" size="small" type="primary" :loading="importing" :disabled="!categoryId" @click="doImport">
            <el-icon><Download /></el-icon> {{ t('otbPlan.categoryRule.btnImport') }}
          </el-button>
        </div>
      </div>
    </div>

    <!-- 表格（品类按钮 + 筛选条 + 保存，均在网格上方） -->
    <div class="table-card">
      <!-- 品类按钮组：品牌下属品类较多，用按钮直接切换（显示 编码 + 名称） -->
      <div class="cat-btn-bar">
        <el-button size="small" class="collapse-btn" @click="collapsed = !collapsed">
          {{ collapsed ? t('otbPlan.categoryRule.expand') : t('otbPlan.categoryRule.collapse') }}
        </el-button>
        <span class="cat-btn-label">{{ t('otbPlan.categoryRule.colCategory') }}</span>
        <div class="cat-btns">
          <button
            v-for="c in catOpts"
            :key="c.categoryid"
            class="cat-btn"
            :class="{ active: String(categoryId) === String(c.categoryid) }"
            @click="pickCategory(c.categoryid)"
          >
            <span class="c-code">{{ c.categoryid }}</span>
            <span class="c-name">{{ c.category_note || c.categoryname }}</span>
          </button>
          <span v-if="!catOpts.length" class="cat-empty">{{ t('otbPlan.categoryRule.noCategory') }}</span>
        </div>
      </div>
      <!-- 筛选条（全部大类/中类/小类/价格带 + 视图开关） -->
      <div class="cr-filterbar">
        <div class="cr-filters">
          <el-select v-model="fGroup" clearable filterable size="small" class="flt" :placeholder="t('otbPlan.categoryRule.fAllGroup')">
            <el-option v-for="v in groupOpts" :key="v" :label="v" :value="v" />
          </el-select>
          <el-select v-model="fSubgroup" clearable filterable size="small" class="flt" :placeholder="t('otbPlan.categoryRule.fAllSubgroup')">
            <el-option v-for="v in subgroupOpts" :key="v" :label="v" :value="v" />
          </el-select>
          <el-select v-model="fSubsub" clearable filterable size="small" class="flt" :placeholder="t('otbPlan.categoryRule.fAllSubsub')">
            <el-option v-for="v in subsubOpts" :key="v" :label="v" :value="v" />
          </el-select>
          <el-select v-model="fBand" clearable filterable size="small" class="flt" :placeholder="t('otbPlan.categoryRule.fAllBand')">
            <el-option v-for="v in bandOpts" :key="v" :label="v" :value="v" />
          </el-select>
          <el-button size="small" @click="resetFilters">{{ t('otbPlan.categoryRule.btnReset') }}</el-button>
          <button class="toggle" :class="{ act: onlyTTL }" @click="onlyTTL = !onlyTTL">{{ t('otbPlan.categoryRule.tgOnlyTtl') }}</button>
          <button class="toggle" :class="{ act: enVisible }" @click="enVisible = !enVisible">{{ t('otbPlan.categoryRule.tgEn') }}</button>
          <button class="toggle" :class="{ act: hideGroup }" @click="hideGroup = !hideGroup">{{ t('otbPlan.categoryRule.tgHideGroup') }}</button>
          <button class="toggle" :class="{ act: hideSubgroup }" @click="hideSubgroup = !hideSubgroup">{{ t('otbPlan.categoryRule.tgHideSubgroup') }}</button>
          <el-button v-action="'export'" class="export-btn" size="small" :disabled="!rows.length" @click="exportData">
            <el-icon><Download /></el-icon> {{ t('otbPlan.categoryRule.exportBtn') }}
          </el-button>
          <el-button v-action="'save'" class="save-btn" size="small" type="primary" :loading="saving" :disabled="!rows.length" @click="doSave">
            {{ t('otbPlan.categoryRule.saveBtn') }}
          </el-button>
        </div>
      </div>

      <div class="table-flex cr-flex">
        <table class="cr-grid">
          <colgroup>
            <col style="width:56px" />
            <col v-if="!hideGroup" style="width:120px" />
            <col v-if="!hideSubgroup" style="width:120px" />
            <col style="width:150px" />
            <col style="width:110px" /><col style="width:110px" /><col style="width:110px" />
            <col style="width:120px" /><col style="width:90px" /><col style="width:120px" /><col style="width:110px" />
            <col v-for="d in DEPTH_COLS" :key="'dcol-' + d.key" :style="{ width: d.w + 'px' }" />
            <col v-for="i in INV_COLS" :key="'icol-' + i.key" :style="{ width: i.w + 'px' }" />
            <col v-for="m in activeMonths" :key="'mc-' + m" style="width: 100px" />
            <col v-for="m in activeMonths" :key="'ma-' + m" style="width: 110px" />
            <col style="width:100px" /><col style="width:100px" /><col style="width:100px" />
            <col style="width:100px" /><col style="width:100px" /><col style="width:100px" />
            <col v-for="m in activeMonths" :key="'mq-' + m" style="width: 100px" />
            <col style="width:200px" />
          </colgroup>
          <thead>
            <tr class="grp">
              <th rowspan="2" class="seq-th">{{ t('otbPlan.categoryRule.colSeq') }}</th>
              <th :colspan="structureColspan">{{ t('otbPlan.mms.grpStructure') }}</th>
              <th colspan="3">{{ t('otbPlan.mms.grpStrategyPrice') }}</th>
              <th colspan="4">{{ t('otbPlan.mms.grpBuyShare') }}</th>
              <th :colspan="DEPTH_COLS.length">{{ t('otbPlan.mms.grpDepth') }}</th>
              <th :colspan="INV_COLS.length">{{ t('otbPlan.mms.grpInv') }}</th>
              <th :colspan="activeMonths.length">{{ t('otbPlan.mms.grpMonthCoef') }}</th>
              <th :colspan="activeMonths.length">{{ t('otbPlan.mms.grpMonthAmt') }}</th>
              <th colspan="3">{{ t('otbPlan.mms.grpFullPlan') }}</th>
              <th colspan="3">{{ t('otbPlan.mms.grpPlan') }}</th>
              <th :colspan="activeMonths.length">{{ t('otbPlan.mms.grpNewQty') }}</th>
              <th colspan="1">{{ t('otbPlan.mms.grpDevReq') }}</th>
            </tr>
            <tr class="colh">
              <th v-if="!hideGroup">{{ t('otbPlan.categoryRule.colGroup') }}</th>
              <th v-if="!hideSubgroup">{{ t('otbPlan.categoryRule.colSubgroup') }}</th>
              <th>{{ t('otbPlan.categoryRule.colSubsub') }}</th>
              <th>{{ t('otbPlan.categoryRule.colStrategy') }}</th>
              <th>Planned Price</th>
              <th>{{ t('otbPlan.categoryRule.colBand') }}</th>
              <th>Sale Mix</th><th>OTB Mix</th><th>{{ t('otbPlan.mms.colPurchaseAmount') }}</th><th>Planned Buy Qty</th>
              <th v-for="d in DEPTH_COLS" :key="'dh-' + d.key">{{ d.label }}</th>
              <th v-for="i in INV_COLS" :key="'ih-' + i.key">{{ i.label }}</th>
              <th v-for="m in activeMonths" :key="`c-${m}`">{{ monthName(m) }}</th>
              <th v-for="m in activeMonths" :key="`a-${m}`">{{ monthName(m) }}</th>
              <th>Full Plan SPU</th><th>Full Plan SKC</th><th>Full Plan SKU</th>
              <th>Plan SPU</th><th>Plan SKC</th><th>Plan SKU</th>
              <th v-for="m in activeMonths" :key="`q-${m}`">{{ monthName(m) }}</th>
              <th>{{ t('otbPlan.mms.colDevReq') }}</th>
            </tr>
          </thead>
          <tbody>
            <!-- ① 顶部总 TTL：总分配比例汇总（只读）+ 采买总额 -->
            <tr v-if="rows.length" class="ttl-row grand">
              <td class="lbl">TTL</td>
              <td v-if="!hideGroup"></td>
              <td v-if="!hideSubgroup"></td>
              <td></td>
              <td class="num ratio">{{ grandRatioText }}</td>
              <td></td><td></td>
              <td></td>
              <td></td>
              <td class="num otb-total">{{ fmtAED(ttl.tc) }}</td>
              <td></td>
              <td v-for="n in DEPTH_COLS.length" :key="'gd-' + n"></td>
              <td v-for="n in INV_COLS.length" :key="'gi-' + n"></td>
              <td v-for="m in activeMonths" :key="'gm-' + m"></td>
              <td v-for="m in activeMonths" :key="'ga-' + m"></td>
              <td></td><td></td><td></td>
              <td></td><td></td><td></td>
              <td v-for="m in activeMonths" :key="'gq-' + m"></td>
              <td></td>
            </tr>

            <!-- ② 每个小类：TTL 小类行（采购分配占比可编辑）+ 价格带明细 -->
            <template v-for="(g, gi) in groups" :key="g.key">
              <tr class="ttl-row sub-ttl">
                <td class="seq">{{ gi + 1 }}</td>
                <td v-if="!hideGroup">{{ enVisible ? (g.group_name_en || g.group_name) : g.group_name }}</td>
                <td v-if="!hideSubgroup">{{ enVisible ? (g.subgroup_name_en || g.subgroup_name) : g.subgroup_name }}</td>
                <td class="sub-name">{{ enVisible ? (g.subsub_name_en || g.subsub_name) : g.subsub_name }}</td>
                <td class="yin ratio-edit">
                  <el-input-number :model-value="g.rows[0]?.subsub_ratio" :controls="false" :precision="2" :min="0" :max="100" size="small" @change="(v:any)=>setGroupRatio(g, v)" />
                </td>
                <td></td><td></td>
                <td></td>
                <td class="num">{{ groupOtbMix(g) }}</td>
                <td class="num">{{ groupBuyAmt(g) }}</td>
                <td></td>
                <td v-for="n in DEPTH_COLS.length" :key="'sd-' + n"></td>
                <td v-for="n in INV_COLS.length" :key="'si-' + n"></td>
                <td v-for="m in activeMonths" :key="'sm-' + m"></td>
                <td v-for="m in activeMonths" :key="'sa-' + m"></td>
                <td></td><td></td><td></td>
                <td></td><td></td><td></td>
                <td v-for="m in activeMonths" :key="'sq-' + m"></td>
                <td></td>
              </tr>
              <template v-if="!onlyTTL">
                <tr v-for="(r, i) in g.rows" :key="r.id || i" class="detail-row">
                  <td></td>
                  <td v-if="!hideGroup">{{ enVisible ? (r.group_name_en || r.group_name) : r.group_name }}</td>
                  <td v-if="!hideSubgroup">{{ enVisible ? (r.subgroup_name_en || r.subgroup_name) : r.subgroup_name }}</td>
                  <td>{{ enVisible ? (r.subsub_name_en || r.subsub_name) : r.subsub_name }}</td>
                  <td class="yin">
                    <el-select v-model="r.strategy" size="small" clearable :disabled="!!(r.band && String(r.band).trim())">
                      <el-option :label="t('otbPlan.categoryRule.strategyKey')" value="key" />
                      <el-option :label="t('otbPlan.categoryRule.strategyNormal')" value="normal" />
                      <el-option :label="t('otbPlan.categoryRule.strategyOther')" value="other" />
                    </el-select>
                  </td>
                  <td class="num">{{ r.avg_price ? fmt(r.avg_price, 2) : '' }}</td>
                  <td>{{ r.band || '' }}</td>
                  <td class="derived"></td>
                  <td class="yin"><el-input-number v-model="r.otb_mix" :controls="false" :precision="2" :min="0" :max="100" size="small" /></td>
                  <td class="num">{{ rowBuyAmt(g, r) }}</td>
                  <td class="num derived">{{ plannedBuyQty(g, r) }}</td>
                  <td v-for="d in DEPTH_COLS" :key="'dd-' + d.key" class="derived">{{ d.key === 'depth_sku' ? depthSkuVal(g, r) : depthVal(r, d.key) }}</td>
                  <td v-for="iv in INV_COLS" :key="'di-' + iv.key" class="derived">{{ depthVal(r, iv.key) }}</td>
                  <!-- 月份分配系数（可编辑，合计不得超过 100%） -->
                  <td v-for="(m, mi) in activeMonths" :key="'rmc-' + m" class="yin">
                    <el-input-number v-model="r['month_coef' + (mi + 1)]" :controls="false" :precision="2" :min="0" :max="100" size="small" @change="() => onMonthCoefChange(r, mi)" />
                  </td>
                  <!-- 月份分配金额（只读计算）= 采买金额 × 月份分配系数% -->
                  <td v-for="(m, mi) in activeMonths" :key="'rma-' + m" class="num derived">{{ rowMonthAmt(g, r, mi) }}</td>
                  <!-- Full Plan SPU/SKC/SKU（只读，来自季度类别设定） -->
                  <td class="num derived">{{ r.full_plan_spu ?? '' }}</td>
                  <td class="num derived">{{ r.full_plan_skc ?? '' }}</td>
                  <td class="num derived">{{ r.full_plan_sku ?? '' }}</td>
                  <!-- Plan SPU/SKC/SKU（可编辑） -->
                  <td class="yin"><el-input-number v-model="r.plan_spu" :controls="false" :precision="0" :min="0" size="small" /></td>
                  <td class="yin"><el-input-number v-model="r.plan_skc" :controls="false" :precision="0" :min="0" size="small" /></td>
                  <td class="yin"><el-input-number v-model="r.plan_sku" :controls="false" :precision="0" :min="0" size="small" /></td>
                  <!-- 新品数量（可编辑） -->
                  <td v-for="(m, mi) in activeMonths" :key="'rq-' + m" class="yin">
                    <el-input-number v-model="r['new_qty' + (mi + 1)]" :controls="false" :precision="0" :min="0" size="small" />
                  </td>
                  <!-- 开发需求（可编辑文本） -->
                  <td class="yin"><el-input v-model="r.dev_req" size="small" clearable /></td>
                </tr>
              </template>
            </template>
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
import { Download } from '@element-plus/icons-vue'
import { otbCategoryRuleApi } from '../../../api/otbCategoryRule'
import { otbPlanningApi } from '../../../api/otbPlanning'
import { FISCAL_YEARS, MONTHS as ALL_MONTHS, fmt } from './shared'

const { t } = useI18n()

// 「深度与贡献」列定义：Depth SKU + 各项深度/贡献指标（数据源接入前先占位）
const DEPTH_COLS = [
  { key: 'depth_sku',     label: 'Depth SKU',        w: 90 },
  { key: 'stock_gt10',    label: '库存量(SKU>10)',    w: 120 },
  { key: 'top80_sku',     label: 'Top80% SKU数',      w: 110 },
  { key: 'carryover_sku', label: 'Carryover SKU',     w: 110 },
  { key: 'new_sku_qty',   label: 'New SKU Qty',       w: 100 },
  { key: 'carryover_qty', label: 'Carryover Qty',     w: 110 },
  { key: 'not_order_qty', label: 'Not Order Qty',     w: 110 },
  { key: 'obsolete_qty',  label: 'Obsolete Qty',      w: 110 },
]
// 「库存」列组：库存(店+仓+在途) / 月销量(近28天) / MOS TTL
const INV_COLS = [
  { key: 'inv_total', label: '库存(店+仓+在途)', w: 130 },
  { key: 'sales_28d', label: '月销量(近28天)',   w: 120 },
  { key: 'mos_ttl',   label: 'MOS TTL',         w: 100 },
]
/** 深度/库存列值：数据源接入前先占位；MOS TTL 保留 1 位小数，其余整数 */
function depthVal(row: any, key: string): string {
  const src = (row && (row.depth || row.inv)) || {}
  const v = src[key]
  if (v === undefined || v === null || v === '') return ''
  if (key === 'mos_ttl') return Number(v).toFixed(1)
  return fmt(Number(v), 0)
}

const fiscalYear = ref(FISCAL_YEARS[0])
const buCode = ref('')
const brand = ref('')
const categoryId = ref('')
const buList = ref<any[]>([])
const brandOpts = ref<any[]>([])
const catOpts = ref<any[]>([])
const rows = ref<any[]>([])
const ready = ref(true)
const restricted = ref(false)
const loading = ref(false)
const importing = ref(false)
const saving = ref(false)
const collapsed = ref(false)
const activeSeason = ref('')
// 采购分解季节数据（用于季节确认卡 + TTL 金额；未启用季节表时回退 Q1–Q4）
const purchaseSeasons = ref<any[]>([])
const purchaseTables = ref<Record<'a' | 'b' | 'c', any[]>>({ a: [], b: [], c: [] })
const legacyQuarters = ref<any>({})

function monthName(m: number): string { return ALL_MONTHS[m - 1] || `M${m}` }
function monthRangeLabel(s: any): string {
  const ms = s.months || []
  if (!ms.length) return ''
  return `${monthName(ms[0])}–${monthName(ms[ms.length - 1])}`
}
/** 金额：内部单位「万元(含税 AED)」→ 完整 AED（万元 ×10000）。AED = 万元 × 1e4 */
function fmtAED(v: any, digits = 0): string {
  const n = Number(v || 0) * 10000
  return n.toLocaleString('en-US', { minimumFractionDigits: digits, maximumFractionDigits: digits })
}

/** 季节卡：优先用品牌季节设定（采购分解季节数据），否则回退默认 Q1–Q4 */
const seasonCards = computed<any[]>(() => {
  if (purchaseSeasons.value.length) return purchaseSeasons.value
  return [1, 2, 3, 4].map((q) => ({
    season_code: `Q${q}`, months: [(q - 1) * 3 + 1, (q - 1) * 3 + 2, (q - 1) * 3 + 3], _fallbackQ: q,
  }))
})
/** 当前季度的月份列表（数字 1–12）；驱动「月份分配系数/金额/新品数量」三组的动态表头 */
const activeMonths = computed<number[]>(() => {
  const s = seasonCards.value.find((x: any) => x.season_code === activeSeason.value)
  const ms: number[] = s?.months || []
  return ms.length ? ms : [1, 2, 3]
})
/** 某季节的确认状态与金额（按当前品类从采购分解 A/B/C 三表取该季总值） */
function seasonStat(code: string) {
  const cur = purchaseSeasons.value.find((x: any) => x.season_code === code)
  const cat = categoryId.value
  const totalOf = (list: any[]) => {
    const row = list.find((r: any) => String(r.category_id) === String(cat))
    return Number(row?.seasons?.[code]?.total || 0)
  }
  if (cur) {
    return {
      new_status: cur.new_status || 'draft', old_status: cur.old_status || 'draft',
      new_amount: totalOf(purchaseTables.value.a), old_amount: totalOf(purchaseTables.value.b),
      tc_amount: totalOf(purchaseTables.value.c) || totalOf(purchaseTables.value.a) + totalOf(purchaseTables.value.b),
    }
  }
  // 回退：旧季度确认数据
  const pos = seasonCards.value.findIndex((x: any) => x.season_code === code) + 1
  const qc = legacyQuarters.value?.[`q${pos}`] || {}
  return {
    new_status: qc.new_status || 'draft', old_status: qc.old_status || 'draft',
    new_amount: Number(qc.new_amount || 0), old_amount: Number(qc.old_amount || 0), tc_amount: Number(qc.tc_amount || 0),
  }
}

// TTL 汇总行：品类规则 = 新品规划，规划总额基数取「采购分解 表A 新品金额」，向下按小类占比 × 价格带 OTB Mix% 分解
const ttl = computed(() => {
  const st = seasonStat(activeSeason.value)
  const newAmt = Number(st.new_amount || 0)
  return { tc: newAmt, alloc: newAmt }
})

// 该品类「全年度采买金额」= 各季节总采购金额之和（用于年度金额面板合计）
const annualPurchase = computed(() => {
  let sum = 0
  seasonCards.value.forEach((s: any) => { sum += Number(seasonStat(s.season_code).tc_amount || 0) })
  return sum
})
// 全年度采买金额分新品 / 老品（各季节金额之和）
const annualNew = computed(() => {
  let sum = 0
  seasonCards.value.forEach((s: any) => { sum += Number(seasonStat(s.season_code).new_amount || 0) })
  return sum
})
const annualOld = computed(() => {
  let sum = 0
  seasonCards.value.forEach((s: any) => { sum += Number(seasonStat(s.season_code).old_amount || 0) })
  return sum
})

// ---- 筛选 / 视图状态 ----
const fGroup = ref('')
const fSubgroup = ref('')
const fSubsub = ref('')
const fBand = ref('')
const onlyTTL = ref(false)
const enVisible = ref(false)

function _uniq(field: string): string[] {
  const set = new Set<string>()
  rows.value.forEach((r: any) => { const v = (r[field] ?? '').toString().trim(); if (v) set.add(v) })
  return Array.from(set)
}
const groupOpts = computed(() => _uniq('group_name'))
const subgroupOpts = computed(() => _uniq('subgroup_name'))
const subsubOpts = computed(() => _uniq('subsub_name'))
const bandOpts = computed(() => _uniq('band'))

// 排序：大类 → 中类 → 小类 → 价格带(数值起始)
function _bandStart(b: any): number {
  const m = String(b || '').match(/\d+(\.\d+)?/)
  return m ? Number(m[0]) : Number.MAX_SAFE_INTEGER
}
function _cmpC(a: any, b: any): number {
  return String(a || '').localeCompare(String(b || ''), 'zh')
}
const sortedRows = computed(() => {
  return [...rows.value].sort((x: any, y: any) => {
    return _cmpC(x.group_name, y.group_name)
      || _cmpC(x.subgroup_name, y.subgroup_name)
      || _cmpC(x.subsub_name, y.subsub_name)
      || (_bandStart(x.band) - _bandStart(y.band))
      || _cmpC(x.band, y.band)
  })
})

const filteredRows = computed(() => sortedRows.value.filter((r: any) => {
  if (fGroup.value && (r.group_name || '') !== fGroup.value) return false
  if (fSubgroup.value && (r.subgroup_name || '') !== fSubgroup.value) return false
  if (fSubsub.value && (r.subsub_name || '') !== fSubsub.value) return false
  if (fBand.value && (r.band || '') !== fBand.value) return false
  return true
}))

// 视图：隐藏大类/中类列（省位置）
const hideGroup = ref(false)
const hideSubgroup = ref(false)
const structureColspan = computed(() => 3 - (hideGroup.value ? 1 : 0) - (hideSubgroup.value ? 1 : 0))

// 按「大类|中类|小类」分组成 TTL 小类行 + 其下价格带明细
const groups = computed(() => {
  const out: any[] = []
  const map = new Map<string, any>()
  filteredRows.value.forEach((r: any) => {
    const key = `${r.group_name || ''}|${r.subgroup_name || ''}|${r.subsub_name || ''}`
    let g = map.get(key)
    if (!g) {
      g = {
        key,
        group_name: r.group_name, subgroup_name: r.subgroup_name, subsub_name: r.subsub_name,
        group_name_en: r.group_name_en, subgroup_name_en: r.subgroup_name_en, subsub_name_en: r.subsub_name_en,
        rows: [],
      }
      map.set(key, g)
      out.push(g)
    }
    g.rows.push(r)
  })
  return out
})

// 顶部总 TTL：各小类采购分配占比之和（只读汇总）
const grandRatio = computed(() => {
  let s = 0
  groups.value.forEach((g: any) => { s += Number(g.rows[0]?.subsub_ratio || 0) })
  return Math.round(s * 100) / 100
})
const grandRatioText = computed(() => grandRatio.value.toFixed(2) + '%')

// 小类汇总行的 OTB Mix% = 该小类下所有价格带 otb_mix 之和（未填则空）
function groupOtbMix(g: any): string {
  const vals = g.rows.map((r: any) => Number(r.otb_mix || 0)).filter((v: number) => v > 0)
  if (!vals.length) return ''
  const sum = vals.reduce((a: number, b: number) => a + b, 0)
  return sum.toFixed(2) + '%'
}
// 小类汇总行的「采购分配占比」编辑：同步到该小类下所有价格带行
function setGroupRatio(g: any, v: any) {
  const val = Number(v) || 0
  g.rows.forEach((r: any) => { r.subsub_ratio = val })
}

// 价格带采买金额（数值，内部万元）= 新品规划总额 × 该小类分配占比(subsub_ratio) × 该行 OTB Mix%
function rowBuyAmtNum(g: any, r: any): number {
  const ratio = Number(r.subsub_ratio ?? g.rows[0]?.subsub_ratio ?? 0)
  const mix = Number(r.otb_mix || 0)
  return ttl.value.tc * (ratio / 100) * (mix / 100)
}
function rowBuyAmt(g: any, r: any): string {
  const v = rowBuyAmtNum(g, r)
  return v ? fmtAED(v) : ''
}
// 月份分配金额 = 采买金额 × 该月分配系数%（只读计算，内部万元 → AED）
function rowMonthAmt(g: any, r: any, mi: number): string {
  const coef = Number(r['month_coef' + (mi + 1)] || 0)
  const v = rowBuyAmtNum(g, r) * (coef / 100)
  return v ? fmtAED(v) : ''
}
// Planned Buy Qty = 采买金额(AED) / Planned Price(AED)（只读；采买金额内部为万元，需 ×10000）
function plannedBuyQtyNum(g: any, r: any): number | null {
  const price = Number(r.avg_price || 0)
  if (!price) return null
  return (rowBuyAmtNum(g, r) * 10000) / price
}
function plannedBuyQty(g: any, r: any): string {
  const v = plannedBuyQtyNum(g, r)
  return v == null ? '' : fmt(Math.round(v), 0)
}
// Depth SKU = Planned Buy Qty / Full Plan SKU（只读，保留 1 位小数）
function depthSkuVal(g: any, r: any): string {
  const qty = plannedBuyQtyNum(g, r)
  const fp = Number(r.full_plan_sku || 0)
  if (qty == null || !fp) return ''
  return (qty / fp).toFixed(1)
}
// 月份分配系数合计（当前季节各月之和），用于「不超过 100」校验
function rowCoefSum(r: any): number {
  let s = 0
  const n = activeMonths.value.length
  for (let i = 0; i < n; i++) s += Number(r['month_coef' + (i + 1)] || 0)
  return Math.round(s * 100) / 100
}
// 月份系数变更：合计超过 100% 时提示并自动收敛到 100%
function onMonthCoefChange(r: any, mi: number) {
  const sum = rowCoefSum(r)
  if (sum <= 100) return
  const key = 'month_coef' + (mi + 1)
  const others = sum - Number(r[key] || 0)
  const allowed = Math.max(0, Math.round((100 - others) * 100) / 100)
  r[key] = allowed
  ElMessage.warning(t('otbPlan.categoryRule.monthCoefExceed'))
}
// 小类 TTL 行采买金额 = 新品规划总额 × 小类占比 × 该小类各价格带 OTB Mix 之和（只读）
function groupBuyAmt(g: any): string {
  const ratio = Number(g.rows[0]?.subsub_ratio ?? 0)
  const sumMix = g.rows.reduce((a: number, r: any) => a + Number(r.otb_mix || 0), 0)
  const v = ttl.value.tc * (ratio / 100) * (sumMix / 100)
  return v ? fmtAED(v) : ''
}

function resetFilters() {
  fGroup.value = ''
  fSubgroup.value = ''
  fSubsub.value = ''
  fBand.value = ''
  onlyTTL.value = false
}

// 统计条
const stats = computed(() => {
  const subsubSet = new Set<string>()
  rows.value.forEach((r: any) => { const v = (r.subsub_name || '').trim(); if (v) subsubSet.add(v) })
  return { ttlSummaries: subsubSet.size }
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

/** 点击品类按钮：切换品类并刷新该品类规则行；季度新老品确认卡片金额随之更新 */
async function pickCategory(id: string) {
  if (String(categoryId.value) === String(id)) return
  categoryId.value = id
  await loadAll()
}

async function loadAll() {
  if (!categoryId.value) { rows.value = []; return }
  loading.value = true
  try {
    const qkey = activeSeason.value || (seasonCards.value[0]?.season_code ?? 'Q1')
    const r = await otbCategoryRuleApi.rows({
      fiscalYear: fiscalYear.value, quarter: qkey,
      buCode: buCode.value, brand: brand.value, categoryId: categoryId.value,
    })
    rows.value = (r.items || []).map((x: any) => {
      const o: any = {
        ...x,
        avg_price: Number(x.avg_price || 0),
        otb_mix: Number(x.otb_mix || 0),
        subsub_ratio: Number(x.subsub_ratio || 0),
        // Full Plan（只读，来自季度类别设定）：null 表示该季未设定
        full_plan_spu: x.full_plan_spu == null ? null : Number(x.full_plan_spu),
        full_plan_skc: x.full_plan_skc == null ? null : Number(x.full_plan_skc),
        full_plan_sku: x.full_plan_sku == null ? null : Number(x.full_plan_sku),
        // Plan（可编辑）：后端已在 null 时回退为 Full Plan 值
        plan_spu: x.plan_spu == null ? 0 : Number(x.plan_spu),
        plan_skc: x.plan_skc == null ? 0 : Number(x.plan_skc),
        plan_sku: x.plan_sku == null ? 0 : Number(x.plan_sku),
        // 开发需求（可编辑文本）
        dev_req: x.dev_req == null ? '' : String(x.dev_req),
      }
      for (let i = 1; i <= 6; i++) {
        o['month_coef' + i] = Number(x['month_coef' + i] || 0)
        o['new_qty' + i] = Number(x['new_qty' + i] || 0)
      }
      return o
    })
    ready.value = r.ready !== false
    // 未启用季节表时，回退读取旧季度确认数据（金额/状态）
    if (!purchaseSeasons.value.length) {
      const c = await otbCategoryRuleApi.confirm({
        fiscalYear: fiscalYear.value, buCode: buCode.value, categoryId: categoryId.value,
      })
      legacyQuarters.value = c.quarters || {}
    }
    // 数据刷新后清空四个下拉筛选（保留视图开关）
    fGroup.value = ''; fSubgroup.value = ''; fSubsub.value = ''; fBand.value = ''
  } finally {
    loading.value = false
  }
}

/** 载入采购分解季节数据：季节清单 + A/B/C 三表（用于季节卡状态/金额与 TTL 汇总） */
async function loadSeasonData() {
  purchaseSeasons.value = []
  purchaseTables.value = { a: [], b: [], c: [] }
  if (!buCode.value) return
  try {
    const res = await otbPlanningApi.purchaseSeasonAll(fiscalYear.value, buCode.value)
    if (res.ready) {
      purchaseSeasons.value = res.seasons || []
      purchaseTables.value = { a: res.tables?.a || [], b: res.tables?.b || [], c: res.tables?.c || [] }
      if (!activeSeason.value && purchaseSeasons.value.length) activeSeason.value = purchaseSeasons.value[0].season_code
      if (activeSeason.value && !purchaseSeasons.value.some((s: any) => s.season_code === activeSeason.value)) {
        activeSeason.value = purchaseSeasons.value.length ? purchaseSeasons.value[0].season_code : ''
      }
    }
  } catch { /* 未启用季节表则走回退逻辑 */ }
}

// 点击季节确认卡切换查看季节（该季节未引入商品企划则为空）
async function selectSeason(code: string) {
  if (activeSeason.value === code) return
  activeSeason.value = code
  await loadAll()
}

async function reloadAll() {
  await loadSeasonData()
  await loadAll()
}

async function onBuChange() {
  brand.value = ''
  catOpts.value = []
  categoryId.value = ''
  rows.value = []
  activeSeason.value = ''
  await loadBrands()
  await loadCategories()
  await loadSeasonData()
  await loadAll()
}

async function onBrandChange() {
  await loadCategories()
  await loadAll()
}

async function doImport() {
  if (!categoryId.value) { ElMessage.warning(t('otbPlan.categoryRule.msgPickCat')); return }
  // 门禁：该季「新品」「老品」采购目标须均已在采购分解确认，否则总采买金额未定，不允许引入商品企划
  const st = seasonStat(activeSeason.value)
  if (st.new_status !== 'confirmed' || st.old_status !== 'confirmed') {
    ElMessage.warning(t('otbPlan.categoryRule.importNeedConfirm'))
    return
  }
  importing.value = true
  try {
    const res = await otbCategoryRuleApi.importFromPlan({
      fiscalYear: fiscalYear.value, quarter: activeSeason.value || 'Q1',
      buCode: buCode.value, brand: brand.value, categoryId: categoryId.value,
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
  // 保存前校验：任一明细行的月份分配系数合计不得超过 100%
  const bad = rows.value.find((r: any) => rowCoefSum(r) > 100)
  if (bad) {
    ElMessage.warning(t('otbPlan.categoryRule.monthCoefSaveBlock'))
    return
  }
  saving.value = true
  try {
    await otbCategoryRuleApi.save({
      fiscalYear: fiscalYear.value, buCode: buCode.value, brand: brand.value, categoryId: categoryId.value,
      rows: rows.value.map((r: any) => {
        const o: any = {
          id: r.id, strategy: r.strategy, band: r.band, avg_price: r.avg_price,
          otb_mix: r.otb_mix, subsub_ratio: r.subsub_ratio,
          subsub_name: r.subsub_name, subsub_name_en: r.subsub_name_en,
          plan_spu: r.plan_spu, plan_skc: r.plan_skc, plan_sku: r.plan_sku,
          dev_req: r.dev_req,
        }
        for (let i = 1; i <= 3; i++) {
          o['month_coef' + i] = r['month_coef' + i]
          o['new_qty' + i] = r['new_qty' + i]
        }
        return o
      }),
    })
    ElMessage.success(t('otbPlan.categoryRule.saveOk'))
    await loadAll()
  } finally {
    saving.value = false
  }
}

/** 导出「当前页面数据」：把当前筛选后展示的明细（含实时计算的采买金额/Planned Buy Qty/
 *  Depth SKU/月份金额等）导出为 Excel 可打开的表格文件（.xls，UTF-8）。 */
function exportData() {
  if (!rows.value.length) { ElMessage.warning(t('otbPlan.categoryRule.exportEmpty')); return }
  const months = activeMonths.value
  const heads = [
    t('otbPlan.categoryRule.colSeq'), t('otbPlan.categoryRule.colGroup'), t('otbPlan.categoryRule.colSubgroup'),
    t('otbPlan.categoryRule.colSubsub'), 'Strategy', 'Planned Price', t('otbPlan.categoryRule.colBand'),
    'OTB Mix', t('otbPlan.mms.colPurchaseAmount'), 'Planned Buy Qty', 'Depth SKU',
    'Full Plan SPU', 'Full Plan SKC', 'Full Plan SKU', 'Plan SPU', 'Plan SKC', 'Plan SKU',
    ...months.map((m: number) => monthName(m) + ' ' + t('otbPlan.mms.grpMonthCoef')),
    ...months.map((m: number) => monthName(m) + ' ' + t('otbPlan.mms.grpMonthAmt')),
    ...months.map((m: number) => monthName(m) + ' ' + t('otbPlan.mms.grpNewQty')),
    t('otbPlan.mms.colDevReq'),
  ]
  const esc = (v: any) => String(v == null ? '' : v)
    .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
  const body: string[] = []
  let seq = 0
  groups.value.forEach((g: any) => {
    g.rows.forEach((r: any) => {
      seq += 1
      const cells: any[] = [
        seq,
        enVisible.value ? (g.group_name_en || g.group_name) : g.group_name,
        enVisible.value ? (g.subgroup_name_en || g.subgroup_name) : g.subgroup_name,
        enVisible.value ? (g.subsub_name_en || g.subsub_name) : g.subsub_name,
        r.strategy, r.avg_price, r.band, r.otb_mix,
        rowBuyAmt(g, r), plannedBuyQty(g, r), depthSkuVal(g, r),
        r.full_plan_spu ?? '', r.full_plan_skc ?? '', r.full_plan_sku ?? '',
        r.plan_spu ?? '', r.plan_skc ?? '', r.plan_sku ?? '',
      ]
      months.forEach((_m: number, mi: number) => cells.push(r['month_coef' + (mi + 1)] ?? 0))
      months.forEach((_m: number, mi: number) => cells.push(rowMonthAmt(g, r, mi)))
      months.forEach((_m: number, mi: number) => cells.push(r['new_qty' + (mi + 1)] ?? 0))
      cells.push(r.dev_req ?? '')
      body.push('<tr>' + cells.map((c: any) => `<td>${esc(c)}</td>`).join('') + '</tr>')
    })
  })
  const html = '<html><head><meta charset="utf-8"></head><body><table border="1">'
    + '<thead><tr>' + heads.map((h: any) => `<th>${esc(h)}</th>`).join('') + '</tr></thead>'
    + '<tbody>' + body.join('') + '</tbody></table></body></html>'
  const blob = new Blob(['\ufeff' + html], { type: 'application/vnd.ms-excel;charset=utf-8' })
  const a = document.createElement('a')
  a.href = URL.createObjectURL(blob)
  a.download = `品类规划_${fiscalYear.value}_${buCode.value || 'ALL'}_${brand.value || 'ALL'}_${activeSeason.value || 'Q1'}.xls`
  document.body.appendChild(a)
  a.click()
  document.body.removeChild(a)
  setTimeout(() => URL.revokeObjectURL(a.href), 1000)
  ElMessage.success(t('otbPlan.categoryRule.exportOk'))
}

onMounted(async () => {
  await loadBu()
  await loadBrands()
  await loadCategories()
  await loadSeasonData()
  await loadAll()
})
</script>

<style scoped>
.muted { color: var(--el-text-color-secondary); font-size: 12px; margin-left: 8px; }
.restrict-tip { color: var(--el-text-color-secondary); font-size: 12px; margin-right: 12px; align-self: center; }

/* 品类按钮组 */
.cat-btn-bar { display: flex; align-items: flex-start; gap: 10px; padding: 4px 0 10px; }
.collapse-btn { flex: 0 0 auto; }
.cat-btn-label {
  flex: 0 0 auto; font-size: 13px; color: var(--el-text-color-regular);
  line-height: 30px; min-width: 40px;
}
.cat-btns { display: flex; flex-wrap: wrap; gap: 8px; flex: 1; }
.cat-btn {
  display: inline-flex; align-items: center; gap: 6px;
  height: 30px; padding: 0 12px; cursor: pointer;
  border: 1px solid var(--el-border-color); border-radius: 6px;
  background: var(--el-bg-color); color: var(--el-text-color-regular);
  font-size: 13px; line-height: 1; transition: all .12s ease;
}
.cat-btn:hover { border-color: var(--el-color-primary-light-5); color: var(--el-color-primary); }
.cat-btn .c-code { font-weight: 700; font-variant-numeric: tabular-nums; }
.cat-btn .c-name { color: var(--el-text-color-secondary); }
.cat-btn.active {
  background: var(--el-color-primary); border-color: var(--el-color-primary);
}
.cat-btn.active .c-code, .cat-btn.active .c-name { color: #fff; }
.cat-empty { font-size: 12px; color: var(--el-text-color-secondary); line-height: 30px; }
.confirm-unit { font-size: 11px; font-weight: 400; color: var(--el-text-color-secondary); margin-left: 6px; }

.confirm-bar {
  flex-shrink: 0;
  display: flex; align-items: center; gap: 16px;
  padding: 10px 16px;
  background: var(--el-fill-color-light);
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 6px;
}
.confirm-title { font-size: 13px; font-weight: 600; color: var(--el-text-color-regular); white-space: nowrap; }
.confirm-quarters { display: flex; gap: 18px; flex-wrap: wrap; flex: 1; row-gap: 12px; }
.q-months { margin-left: 6px; color: var(--el-text-color-secondary); font-size: 11px; font-weight: 400; }
.q-card {
  display: flex; flex-direction: column; gap: 4px;
  min-width: 190px; padding: 6px 12px;
  background: var(--el-bg-color); border: 1px solid var(--el-border-color-lighter); border-radius: 6px;
}
.q-head { font-size: 12px; font-weight: 700; color: var(--el-color-primary); }
.q-card.act { border-color: var(--el-color-primary); box-shadow: 0 0 0 1px var(--el-color-primary) inset; }
.q-line { display: flex; align-items: center; gap: 8px; font-size: 12px; }
.q-line .tag-k { color: var(--el-text-color-secondary); width: 28px; }
.q-line .amt { margin-left: auto; font-weight: 600; font-variant-numeric: tabular-nums; }
/* 每季总采购金额行：与新/老品行分隔，金额突出 */
.q-line.q-total { margin-top: 2px; padding-top: 5px; border-top: 1px dashed var(--el-border-color-lighter); }
.q-line.q-total .tag-k { width: auto; color: var(--el-text-color-regular); font-weight: 600; }
.q-line .amt.total { color: var(--el-color-primary); font-weight: 700; }
/* 全年度采买金额面板：从 Q1 卡片分离，分新品/老品/合计（只读框） */
.annual-panel {
  flex: 0 0 auto;
  padding: 8px 14px;
  display: flex; flex-direction: column; gap: 4px;
  background: var(--el-fill-color-light);
  border: 1px solid var(--el-color-success-light-5);
  border-radius: 6px;
  user-select: none; -webkit-user-select: none;
  cursor: default; min-width: 210px;
}
.annual-panel .annual-title { font-size: 12px; font-weight: 700; color: var(--el-text-color-regular); margin-bottom: 2px; }
.annual-panel .annual-row { display: flex; align-items: center; gap: 8px; font-size: 12px; }
.annual-panel .annual-k { color: var(--el-text-color-secondary); }
.annual-panel .annual-v { margin-left: auto; font-weight: 600; color: var(--el-text-color-primary); font-variant-numeric: tabular-nums; }
.annual-panel .annual-row.annual-total { margin-top: 2px; padding-top: 5px; border-top: 1px dashed var(--el-border-color-lighter); }
.annual-panel .annual-row.annual-total .annual-k { color: var(--el-text-color-regular); font-weight: 600; }
.annual-panel .annual-row.annual-total .annual-v.total { color: var(--el-color-success); font-weight: 700; }
.confirm-actions { margin-left: auto; display: flex; align-items: center; gap: 8px; align-self: center; }

.table-flex { position: relative; }
.table-flex.cr-flex { overflow: auto; }

/* 统计条 + 筛选条 */
.cr-filterbar { padding: 8px 0 10px; display: flex; flex-direction: column; gap: 8px; flex-shrink: 0; }
.cr-stats { display: flex; gap: 8px; flex-wrap: wrap; }
.stat-chip {
  display: inline-flex; align-items: center; gap: 8px;
  padding: 6px 14px; border: 1px solid var(--el-border-color); border-radius: 6px;
  background: var(--el-bg-color); font-size: 13px; color: var(--el-text-color-regular);
}
.stat-chip span { color: var(--el-text-color-secondary); }
.stat-chip b { font-size: 15px; font-weight: 700; color: var(--el-text-color-primary); font-variant-numeric: tabular-nums; }
.stat-chip.act { background: #12365c; border-color: #12365c; }
.stat-chip.act span { color: rgba(255, 255, 255, 0.85); }
.stat-chip.act b { color: #fff; }
.cr-filters { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
.cr-filters .flt { width: 132px; }
.cr-filters .toggle {
  border: 1px solid var(--el-border-color); background: var(--el-bg-color);
  border-radius: 6px; padding: 5px 14px; font-size: 12px; cursor: pointer;
  color: var(--el-text-color-regular); line-height: 18px;
}
.cr-filters .toggle.act { background: var(--el-color-primary-light-9); border-color: var(--el-color-primary); color: var(--el-color-primary); }
.cr-filters .save-btn { margin-left: auto; }

.cr-grid { border-collapse: separate; border-spacing: 0; width: max-content; min-width: 100%; font-size: 12px; }
/* 表头整体（两行）作为一块粘性，避免逐行 top 偏移不一致产生白缝 */
.cr-grid thead { position: sticky; top: 0; z-index: 3; }
.cr-grid th {
  background: #12365c; color: #fff;
  border-right: 1px solid rgba(255, 255, 255, 0.18);
  border-bottom: 1px solid rgba(255, 255, 255, 0.18);
  padding: 6px 8px; text-align: center; white-space: nowrap; font-weight: 600;
}
.cr-grid thead tr.grp th { background: #0f2b46; }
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
.cr-grid td.en { color: #5b6b7c; }
/* TTL 汇总行 */
.cr-grid tr.ttl-row td { background: #eef4fb; font-weight: 700; color: #1f2d3d; }
.cr-grid tr.ttl-row td.lbl { background: #dde8f6; position: sticky; left: 0; z-index: 1; }
.cr-grid tr.ttl-row.grand td { background: #e3ecf7; }
.cr-grid tr.ttl-row.sub-ttl td { background: #eef4fb; font-weight: 600; }
.cr-grid tr.ttl-row .sub-name { color: #12365c; font-weight: 700; }
.cr-grid tr.ttl-row .ratio { color: #12365c; }
.cr-grid tr.ttl-row td.yin, .cr-grid tr.ttl-row td.ratio-edit { background: #fff8d6; }
.cr-grid .ratio-edit .el-input-number { width: 100%; }
/* 序号列 */
.cr-grid th.seq-th { z-index: 3; }
.cr-grid td.seq { text-align: center; color: #5b6b7c; font-variant-numeric: tabular-nums; }
.empty-hint {
  position: absolute; left: 0; right: 0; bottom: 0; top: 64px;
  display: flex; align-items: center; justify-content: center;
  color: var(--el-text-color-secondary); font-size: 13px;
  pointer-events: none;
}
</style>
