<template>
  <div class="list-page">
    <div class="search-card">
      <el-form :inline="true" @submit.prevent>
        <el-form-item :label="'BU'">
          <el-select v-model="buCode" filterable :placeholder="wt('选择BU','Select BU')" style="width:200px">
            <el-option v-for="b in buList" :key="b.bu_code" :label="b.label || b.bu_code" :value="b.bu_code" />
          </el-select>
        </el-form-item>
        <el-form-item :label="wt('期间','Period')">
          <el-date-picker v-model="period" type="month" value-format="YYYY-MM" style="width:160px" />
        </el-form-item>
        <el-form-item :label="wt('试算配送额','Trial Delivery')">
          <el-input-number v-model="delivery" :min="0" :precision="2" :controls="false" style="width:160px" :placeholder="wt('可选','Optional')" />
        </el-form-item>
      </el-form>
      <div class="search-card-actions">
        <el-button v-action="'calc'" type="primary" :loading="loading" @click="loadPreview"><el-icon><Tools /></el-icon> {{ wt('测算预览','Preview') }}</el-button>
      </div>
    </div>

    <el-alert v-if="message" type="warning" :closable="false" show-icon :title="message" style="margin-bottom:10px" />

    <el-row :gutter="12" v-if="data">
      <el-col :span="8">
        <el-card shadow="never" class="stat">
          <div class="stat-label">{{ wt('绩效池(AED)','Pool (AED)') }}</div>
          <div class="stat-val">{{ fmt(data.pool && data.pool.pool_amount) }}</div>
          <div class="stat-sub">{{ wt('配送额','Delivery') }} {{ fmt(data.pool && data.pool.delivery_amount) }} × k₀ {{ Number((data.pool && data.pool.k0) || 0).toFixed(6) }}</div>
        </el-card>
      </el-col>
      <el-col :span="8">
        <el-card shadow="never" class="stat">
          <div class="stat-label">{{ wt('岗位级别数','Grades') }}</div>
          <div class="stat-val">{{ (data.position_wage_grades || []).length }}</div>
        </el-card>
      </el-col>
      <el-col :span="8">
        <el-card shadow="never" class="stat">
          <div class="stat-label">{{ wt('岗位系数数','Coefficients') }}</div>
          <div class="stat-val">{{ (data.position_coefficients || []).length }}</div>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="12" v-if="data" style="margin-top:12px">
      <el-col :span="12">
        <el-card shadow="never" :header="wt('岗位工资标准（分级固定额）','Position Wage Standard')">
          <el-table :data="data.position_wage_grades || []" size="small" border max-height="320">
            <el-table-column prop="grade_code" :label="wt('级别','Grade')" width="90" />
            <el-table-column prop="grade_name" :label="wt('名称','Name')" min-width="140" />
            <el-table-column prop="position_wage_std" :label="wt('岗位工资(AED)','Wage (AED)')" width="140" align="right">
              <template #default="{ row }">{{ fmt(row.position_wage_std) }}</template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
      <el-col :span="12">
        <el-card shadow="never" :header="wt('岗位系数（from ent_post）','Position Coefficient')">
          <el-table :data="data.position_coefficients || []" size="small" border max-height="320">
            <el-table-column prop="postcode" :label="wt('岗位编码','Code')" min-width="140" />
            <el-table-column prop="postname" :label="wt('岗位名称','Name')" min-width="150" />
            <el-table-column prop="coefficient" :label="wt('系数','Coef')" width="100" align="right">
              <template #default="{ row }">{{ Number(row.coefficient || 0).toFixed(4) }}</template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
    </el-row>

    <el-card v-if="data" shadow="never" :header="wt('正式测算待确认项','Pending Confirmation')" style="margin-top:12px">
      <ul class="pending">
        <li v-for="(p, i) in data.pending || []" :key="i">{{ p }}</li>
      </ul>
      <el-alert type="info" :closable="false" :title="wt('完成后启用个人明细测算与发放。','Personal detail calculation and payroll run will be enabled once the above are confirmed.')" />
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { Tools } from '@element-plus/icons-vue'
import { whperfApi } from '../../api/whperf'
import { useWt } from './useWt'

const { wt } = useWt()
const buList = ref<any[]>([])
const buCode = ref('')
const period = ref(new Date().toISOString().slice(0, 7))
const delivery = ref<number | undefined>(undefined)
const loading = ref(false)
const data = ref<any>(null)
const message = ref('')

function fmt(v: any) { return Number(v || 0).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) }

async function loadPreview() {
  if (!buCode.value) { message.value = wt('请选择 BU', 'Please select BU'); return }
  loading.value = true
  message.value = ''
  try {
    const params: any = { bu_code: buCode.value, period: period.value }
    if (delivery.value !== undefined && delivery.value !== null) params.delivery_amount = delivery.value
    data.value = await whperfApi.payrollPreview(params)
    if (data.value && data.value.message) message.value = data.value.message
  } finally { loading.value = false }
}

onMounted(async () => {
  try { const res: any = await whperfApi.buOptions(true); buList.value = res.items || [] } catch { buList.value = [] }
})
</script>

<style scoped>
.stat :deep(.el-card__body) { padding: 14px 16px; }
.stat-label { font-size: 12px; color: var(--el-text-color-secondary); }
.stat-val { font-size: 24px; font-weight: 600; margin: 4px 0; color: var(--el-color-primary); }
.stat-sub { font-size: 12px; color: var(--el-text-color-secondary); }
.pending { margin: 0 0 8px; padding-left: 18px; font-size: 13px; line-height: 1.9; }
</style>
