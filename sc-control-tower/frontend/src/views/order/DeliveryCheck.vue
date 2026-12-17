<template>
  <div class="list-page">
    <!-- 查询条件：机构号 + 存货地 + 导入明细 -->
    <div class="search-card">
      <el-form @submit.prevent>
        <div class="search-grid">
          <el-form-item :label="t('deliveryCheck.shopid')">
            <el-select
              v-model="shopid" filterable remote clearable
              :remote-method="searchShops" :loading="shopLoading"
              :placeholder="t('deliveryCheck.shopidPh')"
              @change="onShopChange"
            >
              <el-option
                v-for="s in shops" :key="s.shopid"
                :label="`${s.shopid} · ${s.shopname}`" :value="s.shopid"
              />
            </el-select>
          </el-form-item>
          <el-form-item :label="t('deliveryCheck.placeid')">
            <el-select
              v-model="placeid" :disabled="!shopid" :loading="placeLoading"
              clearable :placeholder="shopid ? t('deliveryCheck.placeidPh') : t('deliveryCheck.placeHint')"
              @change="onPlaceChange"
            >
              <el-option
                v-for="p in places" :key="p.placeid"
                :label="`${p.placeid} · ${p.placename}`" :value="p.placeid"
              />
            </el-select>
          </el-form-item>
          <el-form-item :label="t('deliveryCheck.upload')">
            <el-upload
              action="#" :show-file-list="false" :http-request="doUpload"
              accept=".xlsx,.xlsm,.xls"
            >
              <el-button v-action="'upload'" type="primary" plain :loading="importing">
                <el-icon><Upload /></el-icon> {{ t('deliveryCheck.upload') }}
              </el-button>
            </el-upload>
          </el-form-item>
        </div>
      </el-form>
      <div class="search-card-actions">
        <span class="dc-tip">{{ t('deliveryCheck.uploadTip') }}</span>
        <el-button @click="resetAll"><el-icon><RefreshRight /></el-icon> {{ t('deliveryCheck.reset') }}</el-button>
        <el-button v-action="'recheck'" type="primary" :loading="checking" :disabled="!canCheck" @click="doCheck">
          <el-icon><Search /></el-icon> {{ t('deliveryCheck.recheck') }}
        </el-button>
      </div>
    </div>

    <!-- 结果表格 -->
    <div class="table-card">
      <div class="table-toolbar">
        <div class="table-toolbar-left">
          <el-input
            v-model="codeFilter" :placeholder="t('deliveryCheck.filterCodePh')"
            clearable size="small" class="dc-filter-code"
          >
            <template #prefix><el-icon><Search /></el-icon></template>
          </el-input>
          <el-radio-group v-model="viewMode" size="small">
            <el-radio-button value="all">{{ t('deliveryCheck.viewAll') }}</el-radio-button>
            <el-radio-button value="short">{{ t('deliveryCheck.viewShort') }}</el-radio-button>
          </el-radio-group>
          <template v-if="queried">
            <span class="dc-stat">{{ t('deliveryCheck.statItems', { n: displayRows.length }) }}</span>
            <span class="dc-stat">{{ t('deliveryCheck.statTotalQty', { n: fmtNum(displayQty) }) }}</span>
            <el-tag v-if="shortCount > 0" type="danger" size="small">
              {{ t('deliveryCheck.statShort', { n: shortCount }) }}
            </el-tag>
            <el-tag v-else type="success" size="small">{{ t('deliveryCheck.allOk') }}</el-tag>
          </template>
          <span v-else class="dc-stat muted">{{ t('deliveryCheck.empty') }}</span>
        </div>
        <div class="table-toolbar-right">
          <span v-if="shopid || placeid" class="dc-scope">
            <el-icon><Location /></el-icon>
            {{ shopLabel }} <span v-if="placeLabel">/ {{ placeLabel }}</span>
          </span>
        </div>
      </div>

      <el-alert
        v-if="unmatched.length" type="warning" show-icon :closable="false"
        class="dc-alert"
        :title="t('deliveryCheck.unmatchedTitle') + ' ' + unmatched.join('、')"
      />

      <div class="table-flex">
        <el-table
          :data="displayRows" v-loading="checking" border stripe size="small" height="100%"
          show-summary :summary-method="summaryMethod" :empty-text="t('deliveryCheck.empty')"
        >
          <el-table-column type="index" :label="t('deliveryCheck.index')" width="60" align="center" />
          <el-table-column prop="gdid" :label="t('deliveryCheck.gdid')" width="110" />
          <el-table-column prop="gdbarcode" :label="t('deliveryCheck.gdbarcode')" width="150" />
          <el-table-column prop="gdname" :label="t('deliveryCheck.gdname')" min-width="220" show-overflow-tooltip />
          <el-table-column prop="goodsspec" :label="t('deliveryCheck.goodsspec')" width="90" />
          <el-table-column prop="size" :label="t('deliveryCheck.size')" width="80" />
          <el-table-column prop="unitname" :label="t('deliveryCheck.unitname')" width="80" />
          <el-table-column prop="order_qty" :label="t('deliveryCheck.orderQty')" width="110" align="right">
            <template #default="{ row }">{{ fmtNum(row.order_qty) }}</template>
          </el-table-column>
          <el-table-column prop="current_stock" :label="t('deliveryCheck.currentStock')" width="120" align="right">
            <template #default="{ row }">{{ fmtNum(row.current_stock) }}</template>
          </el-table-column>
          <el-table-column prop="exp_out" :label="t('deliveryCheck.expOut')" width="170" align="right">
            <template #default="{ row }">{{ fmtNum(row.exp_out) }}</template>
          </el-table-column>
          <el-table-column prop="avail_stock" :label="t('deliveryCheck.availStock')" width="120" align="right">
            <template #default="{ row }">
              <span :class="row.avail_stock < row.order_qty ? 'dc-danger' : 'dc-ok'">{{ fmtNum(row.avail_stock) }}</span>
            </template>
          </el-table-column>
          <el-table-column prop="short_qty" :label="t('deliveryCheck.shortQty')" width="110" align="right">
            <template #default="{ row }">
              <span :class="row.short_qty > 0 ? 'dc-danger' : ''">{{ fmtNum(row.short_qty) }}</span>
            </template>
          </el-table-column>
          <el-table-column prop="status" :label="t('deliveryCheck.status')" width="90" align="center">
            <template #default="{ row }">
              <el-tag :type="row.status === 'short' ? 'danger' : 'success'" size="small">
                {{ row.status === 'short' ? t('deliveryCheck.statusShort') : t('deliveryCheck.statusOk') }}
              </el-tag>
            </template>
          </el-table-column>
        </el-table>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage } from 'element-plus'
import { Search, RefreshRight, Upload, Location } from '@element-plus/icons-vue'
import { deliveryCheckApi } from '../../api/deliveryCheck'

const { t } = useI18n()

const shops = ref<any[]>([])
const places = ref<any[]>([])
const shopid = ref('')
const placeid = ref('')
const shopLoading = ref(false)
const placeLoading = ref(false)
const importing = ref(false)
const checking = ref(false)
const items = ref<{ code: string; qty: number }[]>([])
const rows = ref<any[]>([])
const unmatched = ref<string[]>([])
const shortCount = ref(0)
const totalQty = ref(0)
const queried = ref(false)
const codeFilter = ref('')
const viewMode = ref<'all' | 'short'>('all')

// 商品编码过滤 + 只看不足项/所有项
const displayRows = computed(() => {
  const kw = codeFilter.value.trim().toLowerCase()
  return rows.value.filter((r: any) => {
    if (viewMode.value === 'short' && r.status !== 'short') return false
    if (kw) {
      const g = String(r.gdid || '').toLowerCase()
      const b = String(r.gdbarcode || '').toLowerCase()
      if (!g.includes(kw) && !b.includes(kw)) return false
    }
    return true
  })
})
const displayQty = computed(() =>
  displayRows.value.reduce((s: number, r: any) => s + Number(r.order_qty || 0), 0),
)

const canCheck = computed(() => !!shopid.value && !!placeid.value && items.value.length > 0)
const shopLabel = computed(() => {
  const s = shops.value.find((x) => x.shopid === shopid.value)
  return s ? `${s.shopid} · ${s.shopname}` : shopid.value
})
const placeLabel = computed(() => {
  const p = places.value.find((x) => x.placeid === placeid.value)
  return p ? `${p.placeid} · ${p.placename}` : placeid.value
})

function fmtNum(n: any) {
  const v = Number(n || 0)
  if (!isFinite(v)) return '0'
  return v.toLocaleString('en-US', { maximumFractionDigits: 3 })
}

async function searchShops(kw: string) {
  shopLoading.value = true
  try {
    const res: any = await deliveryCheckApi.shops(kw || '')
    shops.value = res.rows || []
  } finally {
    shopLoading.value = false
  }
}

async function loadPlaces(sid: string) {
  places.value = []
  placeLoading.value = true
  try {
    const res: any = await deliveryCheckApi.places(sid)
    places.value = res.rows || []
  } finally {
    placeLoading.value = false
  }
}

async function onShopChange(sid: string) {
  placeid.value = ''
  rows.value = []
  queried.value = false
  unmatched.value = []
  if (sid) await loadPlaces(sid)
}

async function onPlaceChange() {
  rows.value = []
  queried.value = false
  unmatched.value = []
  if (canCheck.value) await doCheck()
}

async function doUpload(options: any) {
  const file: File = options.file
  importing.value = true
  try {
    const res: any = await deliveryCheckApi.importExcel(file)
    const list = res.items || []
    items.value = list.map((x: any) => ({ code: String(x.code), qty: Number(x.qty) || 0 }))
    if (res.errors && res.errors.length) {
      ElMessage.warning(res.errors.slice(0, 3).join('；'))
    }
    if (!items.value.length) {
      ElMessage.warning(t('deliveryCheck.noItems'))
      rows.value = []
      queried.value = false
      return
    }
    ElMessage.success(t('deliveryCheck.imported', { n: items.value.length }))
    if (canCheck.value) {
      await doCheck()
    } else if (!shopid.value || !placeid.value) {
      ElMessage.info(t('deliveryCheck.needShopPlace'))
    }
  } catch (e: any) {
    ElMessage.error((t('deliveryCheck.importFailed') || '') + (e?.message || ''))
  } finally {
    importing.value = false
  }
}

async function doCheck() {
  if (!shopid.value || !placeid.value) {
    ElMessage.warning(t('deliveryCheck.needShopPlace'))
    return
  }
  if (!items.value.length) {
    ElMessage.warning(t('deliveryCheck.noItems'))
    return
  }
  checking.value = true
  try {
    const res: any = await deliveryCheckApi.check(shopid.value, placeid.value, items.value)
    if (res.error) {
      ElMessage.error(res.error)
      return
    }
    rows.value = res.rows || []
    unmatched.value = res.unmatched || []
    shortCount.value = res.short_count || 0
    totalQty.value = res.total_qty || 0
    queried.value = true
  } catch (e: any) {
    ElMessage.error((t('deliveryCheck.checkFailed') || '') + (e?.message || ''))
  } finally {
    checking.value = false
  }
}

function resetAll() {
  shopid.value = ''
  placeid.value = ''
  places.value = []
  items.value = []
  rows.value = []
  unmatched.value = []
  shortCount.value = 0
  totalQty.value = 0
  queried.value = false
  codeFilter.value = ''
  viewMode.value = 'all'
}

function summaryMethod({ columns, data }: any) {
  const sums: string[] = []
  const sumProps = ['order_qty', 'avail_stock', 'current_stock', 'exp_out', 'short_qty']
  columns.forEach((col: any, i: number) => {
    if (i === 0) {
      sums[i] = t('deliveryCheck.total')
      return
    }
    if (sumProps.includes(col.property)) {
      const total = data.reduce((s: number, r: any) => s + Number(r[col.property] || 0), 0)
      sums[i] = fmtNum(total)
    } else {
      sums[i] = ''
    }
  })
  return sums
}

onMounted(() => {
  searchShops('')
})
</script>

<style scoped>
.dc-tip {
  color: var(--fa-text-3, #909399);
  font-size: 12px;
  margin-right: auto;
  align-self: center;
}
.dc-stat {
  font-size: 13px;
  color: var(--fa-text-2, #606266);
  margin-right: 12px;
}
.dc-stat.muted { color: var(--fa-text-3, #909399); }
.dc-scope {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
  color: var(--fa-text-2, #606266);
}
.dc-alert { margin-bottom: 8px; }
.dc-filter-code { width: 190px; }
.dc-danger { color: #f56c6c; font-weight: 600; }
.dc-ok { color: #67c23a; }
</style>
