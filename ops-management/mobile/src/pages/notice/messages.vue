<template>
  <view class="page">
    <view class="toolbar">
      <text class="count">未读 {{ unread }} 条</text>
      <text class="read-all" @tap="markAll">全部已读</text>
    </view>
    <view class="list">
      <view v-for="m in items" :key="m.id" class="row" @tap="read(m)">
        <view class="row-main">
          <view class="row-top">
            <text class="title" :class="{ unread: !m.is_read }">{{ m.title }}</text>
            <text v-if="!m.is_read" class="dot"></text>
          </view>
          <text class="content">{{ m.content }}</text>
          <text class="time">{{ fmt(m.created_time) }}</text>
        </view>
      </view>
    </view>
    <view v-if="!items.length && !loading" class="empty">暂无站内消息</view>
  </view>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { onShow } from '@dcloudio/uni-app'
import { issueApi } from '../../api'

const items = ref<any[]>([])
const unread = ref(0)
const loading = ref(false)
function fmt(v: string) { return v ? String(v).slice(0, 16) : '' }

async function load() {
  loading.value = true
  try {
    const res: any = await issueApi.messages({ page: 1, page_size: 100 })
    items.value = res.items || []
    unread.value = res.unread || 0
  } catch { /* ignore */ } finally { loading.value = false }
}
async function read(m: any) {
  if (!m.is_read) {
    try { await issueApi.markMessageRead(m.id); m.is_read = 1; unread.value = Math.max(0, unread.value - 1) } catch { /* ignore */ }
  }
  if (m.issue_id) uni.navigateTo({ url: `/pages/workorder/detail?id=${m.issue_id}` })
}
async function markAll() {
  try { await issueApi.markAllRead(); await load(); uni.showToast({ title: '已全部标记已读', icon: 'success' }) } catch { /* ignore */ }
}
onShow(load)
</script>

<style scoped>
.page { min-height: 100vh; background: #F4F5FA; }
.toolbar { display: flex; justify-content: space-between; padding: 28rpx; }
.count { font-size: 26rpx; color: #8A90A2; }
.read-all { font-size: 26rpx; color: #6B5CE7; }
.list { padding: 0 28rpx; }
.row { background: #fff; border-radius: 18rpx; padding: 28rpx; margin-bottom: 16rpx; }
.row-top { display: flex; align-items: center; }
.title { font-size: 28rpx; color: #6B7280; flex: 1; }
.title.unread { color: #1F2330; font-weight: 700; }
.dot { width: 14rpx; height: 14rpx; border-radius: 50%; background: #F05A5A; margin-left: 12rpx; }
.content { display: block; font-size: 25rpx; color: #9AA0B0; margin-top: 10rpx; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.time { display: block; font-size: 22rpx; color: #B0B5C3; margin-top: 10rpx; }
.empty { text-align: center; color: #B0B5C3; padding: 160rpx 0; font-size: 26rpx; }
</style>
