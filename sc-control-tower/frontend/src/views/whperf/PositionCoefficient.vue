<template>
  <div class="list-page">
    <div class="search-card">
      <el-form :inline="true" @submit.prevent>
        <el-form-item :label="wt('关键字','Keyword')">
          <el-input v-model="keyword" :placeholder="wt('岗位编码/名称','Code / Name')" clearable style="width:240px" @keyup.enter="loadData" />
        </el-form-item>
        <el-form-item :label="wt('岗位前缀','Code Prefix')">
          <el-input v-model="prefix" placeholder="P06" style="width:120px" />
        </el-form-item>
        <el-form-item>
          <el-checkbox v-model="includeChildren">{{ wt('含下级岗位','Include children') }}</el-checkbox>
        </el-form-item>
      </el-form>
      <div class="search-card-actions">
        <el-button v-action="'query'" type="primary" @click="loadData"><el-icon><Search /></el-icon> {{ wt('查询','Search') }}</el-button>
        <el-button @click="reset"><el-icon><Refresh /></el-icon> {{ wt('重置','Reset') }}</el-button>
      </div>
    </div>

    <div class="table-card">
      <div class="table-toolbar">
        <div class="table-toolbar-left">
          <span class="muted">{{ wt('岗位系数只读自 Posts 主数据 ucsdb.ent_post.coefficient，不在此维护。','Read-only from Posts master data ucsdb.ent_post.coefficient.') }}</span>
        </div>
        <div class="table-toolbar-right"><span class="muted">{{ wt('共', 'Total') }} {{ rows.length }}</span></div>
      </div>
      <el-alert v-if="message && !rows.length" type="info" :closable="false" show-icon :title="message" style="margin:8px 12px" />
      <div class="table-flex">
        <el-table :data="rows" v-loading="loading" border stripe size="small" height="100%">
          <el-table-column type="index" :label="wt('序号','#')" width="70" align="center" />
          <el-table-column prop="postcode" :label="wt('岗位编码','Post Code')" min-width="180" />
          <el-table-column prop="postname" :label="wt('岗位名称','Post Name')" min-width="220" />
          <el-table-column prop="coefficient" :label="wt('岗位系数','Coefficient')" width="140" align="right">
            <template #default="{ row }">{{ Number(row.coefficient || 0).toFixed(4) }}</template>
          </el-table-column>
        </el-table>
      </div>
      <el-alert type="info" :closable="false" :title="wt('说明：coefficient 是否即岗位系数 kᵢ、是否需归一化，仍需业务确认。','Note: whether coefficient equals kᵢ and needs normalization is pending business confirmation.')" style="margin:0 12px 10px" />
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { Search, Refresh } from '@element-plus/icons-vue'
import { whperfApi } from '../../api/whperf'
import { useWt } from './useWt'

const { wt } = useWt()
const rows = ref<any[]>([])
const loading = ref(false)
const keyword = ref('')
const prefix = ref('P06')
const includeChildren = ref(true)
const message = ref('')

async function loadData() {
  loading.value = true
  try {
    const res: any = await whperfApi.coefficientList({ keyword: keyword.value || undefined, prefix: prefix.value || 'P06', include_children: includeChildren.value })
    rows.value = res.items || []
    message.value = res.message || ''
  } finally { loading.value = false }
}
function reset() { keyword.value = ''; prefix.value = 'P06'; includeChildren.value = true; loadData() }
onMounted(loadData)
</script>

<style scoped>
.muted { color: var(--el-text-color-secondary); font-size: 12px; }
</style>
