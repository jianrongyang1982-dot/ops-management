<template>
  <view class="page">
    <view v-if="detail.id" class="card">
      <text class="title">{{ detail.title }}</text>
      <view class="meta">
        <text>{{ detail.publisher_name || '管理员' }}</text>
        <text>{{ fmt(detail.published_time) }}</text>
      </view>
      <view class="content">{{ plainContent }}</view>
    </view>
    <view v-else class="empty">加载中…</view>
  </view>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { onLoad } from '@dcloudio/uni-app'
import { noticeApi } from '../../api'

const detail = ref<any>({})
const plainContent = computed(() => {
  return String(detail.value.content || '').replace(/<[^>]+>/g, '').replace(/&nbsp;/g, ' ').trim() || '（无正文）'
})
function fmt(v: string) { return v ? String(v).slice(0, 16) : '' }

onLoad(async (opt: any) => {
  if (!opt?.id) return
  try {
    detail.value = await noticeApi.detail(Number(opt.id))
    // 进入详情即标记已读
    if (opt.read === '0') await noticeApi.markRead(Number(opt.id)).catch(() => {})
  } catch { /* ignore */ }
})
</script>

<style scoped>
.page { min-height: 100vh; background: #F4F5FA; padding: 24rpx 28rpx; }
.card { background: #fff; border-radius: 20rpx; padding: 32rpx; }
.title { display: block; font-size: 34rpx; font-weight: 700; color: #1F2330; }
.meta { display: flex; justify-content: space-between; margin-top: 16rpx; padding-bottom: 24rpx; border-bottom: 2rpx solid #F2F3F8; }
.meta text { font-size: 23rpx; color: #9AA0B0; }
.content { margin-top: 28rpx; font-size: 28rpx; color: #4B5060; line-height: 1.8; white-space: pre-wrap; }
.empty { text-align: center; color: #B0B5C3; padding: 160rpx 0; }
</style>
