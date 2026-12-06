<template>
  <view class="page">
    <view class="card">
      <view class="card-head"><text class="card-title">{{ name }}</text></view>
      <view v-if="ready" class="table-wrap">
        <scroll-view scroll-x>
          <view class="table">
            <view v-if="columns.length" class="tr th">
              <text v-for="c in columns" :key="c.prop" class="td" :style="{ minWidth: c.width || 120 + 'rpx' }">{{ c.label }}</text>
            </view>
            <view v-for="(row, i) in items" :key="i" class="tr">
              <text v-for="c in columns" :key="c.prop" class="td" :style="{ minWidth: c.width || 120 + 'rpx' }">{{ fmt(row[c.prop]) }}</text>
            </view>
          </view>
        </scroll-view>
        <view v-if="!items.length && loaded" class="empty">暂无数据</view>
      </view>
      <view v-else class="empty">该报表暂未配置 SQL</view>
    </view>
    <view v-if="ready" class="pager">
      <text @tap="prev">‹ 上一页</text>
      <text class="page-info">{{ page }} / {{ totalPages }}</text>
      <text @tap="next">下一页 ›</text>
    </view>
  </view>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { onLoad } from '@dcloudio/uni-app'
import { reportApi } from '../../api'

const code = ref('')
const name = ref('报表查询')
const columns = ref<any[]>([])
const items = ref<any[]>([])
const ready = ref(true)
const loaded = ref(false)
const page = ref(1)
const total = ref(0)
const totalPages = ref(1)
const pageSize = 20

function fmt(v: any) {
  if (v === null || v === undefined || v === '') return '-'
  return String(v)
}
function prev() { if (page.value > 1) { page.value--; load() } }
function next() { if (page.value < totalPages.value) { page.value++; load() } }

async function load() {
  loaded.value = false
  try {
    const res: any = await reportApi.query(code.value, { page: page.value, page_size: pageSize })
    ready.value = res.ready !== false
    columns.value = res.columns || []
    items.value = res.items || []
    total.value = res.total || 0
    totalPages.value = Math.max(1, Math.ceil(total.value / pageSize))
  } catch { /* ignore */ } finally { loaded.value = true }
}

onLoad(async (opt: any) => {
  code.value = opt?.code || ''
  name.value = decodeURIComponent(opt?.name || '报表查询')
  await load()
})
</script>

<style scoped>
.page { min-height: 100vh; background: #F4F5FA; padding: 24rpx; }
.card { background: #fff; border-radius: 20rpx; padding: 28rpx; }
.card-head { margin-bottom: 16rpx; }
.card-title { font-size: 30rpx; font-weight: 700; color: #1F2330; }
.table-wrap { width: 100%; }
.table { display: flex; flex-direction: column; }
.tr { display: flex; flex-direction: row; border-bottom: 2rpx solid #F2F3F8; }
.th { background: #F8F9FC; }
.td { flex: 1; padding: 18rpx 12rpx; font-size: 23rpx; color: #4B5060; white-space: nowrap; }
.th .td { color: #1F2330; font-weight: 600; }
.pager { display: flex; justify-content: space-between; align-items: center; padding: 28rpx 8rpx; font-size: 26rpx; color: #6B5CE7; }
.page-info { color: #8A90A2; }
.empty { text-align: center; color: #B0B5C3; padding: 80rpx 0; font-size: 26rpx; }
</style>
