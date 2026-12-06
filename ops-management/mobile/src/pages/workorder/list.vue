<template>
  <view class="page">
    <!-- 状态 Tab -->
    <scroll-view class="tabs" scroll-x>
      <view class="tabs-inner">
        <view v-for="t in tabs" :key="t.value" class="tab" :class="{ active: current === t.value }" @tap="switchTab(t.value)">
          {{ t.label }}
        </view>
      </view>
    </scroll-view>

    <view class="list-wrap">
      <view v-if="items.length" class="list">
        <view v-for="it in items" :key="it.id" class="issue-card" @tap="detail(it.id)">
          <view class="issue-head">
            <text class="issue-no">{{ it.issue_no }}</text>
            <text class="status" :class="'s' + it.status">{{ it.status_name }}</text>
          </view>
          <text class="issue-title">{{ it.title }}</text>
          <text class="issue-desc">{{ it.description }}</text>
          <view class="issue-foot">
            <text class="priority" :class="'p' + it.priority">{{ it.priority_name }}</text>
            <text class="assignee">{{ it.assignee_name || '未指派' }}</text>
            <text class="time">{{ fmt(it.created_time) }}</text>
          </view>
        </view>
      </view>
      <view v-else class="empty">暂无工单</view>
      <view v-if="loadingMore" class="loading-more">加载中…</view>
      <view v-else-if="items.length && page < totalPages" class="load-more" @tap="loadMore">加载更多</view>
    </view>
  </view>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { onLoad, onShow, onPullDownRefresh } from '@dcloudio/uni-app'
import { issueApi } from '../../api'

const tabs = [
  { label: '全部', value: 0 },
  { label: '待处理', value: 1 },
  { label: '已指派', value: 2 },
  { label: '处理中', value: 3 },
  { label: '待验证', value: 4 },
  { label: '已关闭', value: 5 },
]
const current = ref(0)
const scope = ref('my')
const items = ref<any[]>([])
const page = ref(1)
const pageSize = 20
const total = ref(0)
const totalPages = ref(1)
const loadingMore = ref(false)

onLoad((opt: any) => {
  scope.value = opt?.scope || 'my'
  current.value = Number(opt?.status || 0)
})

function switchTab(v: number) { current.value = v; page.value = 1; load(true) }
function detail(id: number) { uni.navigateTo({ url: `/pages/workorder/detail?id=${id}` }) }
function fmt(v: string) { return v ? String(v).slice(0, 10) : '' }

async function load(reset = false) {
  if (reset) { items.value = []; page.value = 1 }
  try {
    const res: any = await issueApi.list({
      scope: scope.value,
      status: current.value || undefined,
      page: page.value,
      page_size: pageSize,
    })
    items.value = reset ? (res.items || []) : [...items.value, ...(res.items || [])]
    total.value = res.total || 0
    totalPages.value = Math.ceil(total.value / pageSize)
  } catch { /* ignore */ }
}

async function loadMore() { page.value += 1; loadingMore.value = true; await load(); loadingMore.value = false }
onShow(() => load(true))
onPullDownRefresh(async () => { await load(true); uni.stopPullDownRefresh() })
</script>

<style scoped>
.page { min-height: 100vh; background: #F4F5FA; }
.tabs { background: #fff; white-space: nowrap; }
.tabs-inner { display: inline-flex; padding: 0 12rpx; }
.tab { padding: 28rpx 24rpx; font-size: 28rpx; color: #8A90A2; position: relative; }
.tab.active { color: #6B5CE7; font-weight: 700; }
.tab.active::after { content: ''; position: absolute; left: 24rpx; right: 24rpx; bottom: 0; height: 6rpx; background: #6B5CE7; border-radius: 6rpx; }
.list-wrap { padding: 24rpx 28rpx; }
.issue-card { background: #fff; border-radius: 20rpx; padding: 28rpx; margin-bottom: 20rpx; }
.issue-head { display: flex; align-items: center; justify-content: space-between; }
.issue-no { font-size: 24rpx; color: #9AA0B0; }
.status { font-size: 22rpx; padding: 4rpx 16rpx; border-radius: 20rpx; background: #F0F1F6; color: #8A90A2; }
.s1, .s2 { background: #FFF3E6; color: #E89B3C; } .s3 { background: #E8F2FF; color: #4A90E2; }
.s4 { background: #EEEBFF; color: #6B5CE7; } .s5 { background: #E8F7F1; color: #3BAE82; }
.issue-title { display: block; font-size: 30rpx; font-weight: 700; color: #1F2330; margin-top: 16rpx; }
.issue-desc { display: block; font-size: 25rpx; color: #8A90A2; margin-top: 10rpx; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.issue-foot { display: flex; align-items: center; margin-top: 20rpx; gap: 16rpx; }
.priority { font-size: 22rpx; padding: 2rpx 12rpx; border-radius: 12rpx; background: #F0F1F6; color: #8A90A2; }
.p1 { background: #FFECEC; color: #E05353; } .p2 { background: #FFF3E6; color: #E89B3C; }
.assignee { font-size: 24rpx; color: #6B7280; }
.time { margin-left: auto; font-size: 22rpx; color: #B0B5C3; }
.empty { text-align: center; color: #B0B5C3; font-size: 26rpx; padding: 120rpx 0; }
.loading-more, .load-more { text-align: center; color: #9AA0B0; font-size: 25rpx; padding: 24rpx; }
</style>
