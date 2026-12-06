<template>
  <view class="page">
    <view class="list">
      <view v-for="n in items" :key="n.id" class="row" @tap="detail(n.id, n.is_read)">
        <view class="row-main">
          <view class="row-top">
            <text class="title" :class="{ unread: !n.is_read }">{{ n.title }}</text>
            <text v-if="!n.is_read" class="dot"></text>
          </view>
          <text class="summary">{{ n.summary || n.publisher_name || '' }}</text>
          <text class="time">{{ fmt(n.published_time) }}</text>
        </view>
        <text class="arrow">›</text>
      </view>
    </view>
    <view v-if="!items.length && !loading" class="empty">暂无通知公告</view>
    <view v-if="loading" class="loading">加载中…</view>
    <view v-else-if="page < totalPages" class="load-more" @tap="loadMore">加载更多</view>
  </view>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { onShow, onPullDownRefresh } from '@dcloudio/uni-app'
import { noticeApi } from '../../api'

const items = ref<any[]>([])
const page = ref(1)
const pageSize = 20
const total = ref(0)
const totalPages = ref(1)
const loading = ref(false)

function fmt(v: string) { return v ? String(v).slice(0, 16) : '' }
function detail(id: number, read: number) {
  uni.navigateTo({ url: `/pages/notice/detail?id=${id}&read=${read}` })
}

async function load(reset = false) {
  if (reset) { items.value = []; page.value = 1 }
  loading.value = true
  try {
    const res: any = await noticeApi.list({ page: page.value, page_size: pageSize })
    items.value = reset ? (res.items || []) : [...items.value, ...(res.items || [])]
    total.value = res.total || 0
    totalPages.value = Math.ceil(total.value / pageSize)
  } catch { /* ignore */ } finally { loading.value = false }
}
async function loadMore() { page.value += 1; await load() }

onShow(() => load(true))
onPullDownRefresh(async () => { await load(true); uni.stopPullDownRefresh() })
</script>

<style scoped>
.page { min-height: 100vh; background: #F4F5FA; }
.list { padding: 20rpx 28rpx; }
.row { display: flex; align-items: center; background: #fff; border-radius: 18rpx; padding: 28rpx; margin-bottom: 16rpx; }
.row-main { flex: 1; min-width: 0; }
.row-top { display: flex; align-items: center; }
.title { font-size: 29rpx; color: #343949; font-weight: 600; flex: 1; }
.title.unread { color: #1F2330; font-weight: 700; }
.dot { width: 14rpx; height: 14rpx; border-radius: 50%; background: #F05A5A; margin-left: 12rpx; }
.summary { display: block; font-size: 24rpx; color: #9AA0B0; margin-top: 10rpx; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.time { display: block; font-size: 22rpx; color: #B0B5C3; margin-top: 10rpx; }
.arrow { color: #C4C8D4; font-size: 32rpx; margin-left: 16rpx; }
.empty { text-align: center; color: #B0B5C3; padding: 160rpx 0; font-size: 26rpx; }
.loading, .load-more { text-align: center; color: #9AA0B0; padding: 24rpx; font-size: 25rpx; }
</style>
