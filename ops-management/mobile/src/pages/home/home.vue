<template>
  <view class="page">
    <view class="hero">
      <text class="hero-greeting">{{ greeting }}</text>
      <text class="hero-name">{{ displayName }}</text>
      <text class="hero-sub">今天也要高效工作哦</text>
    </view>
    <view class="content">
      <view class="card">
        <view class="card-head"><text class="card-title">数据概览</text></view>
        <view class="stat-row">
          <view class="stat" @tap="go('/pages/workorder/list?status=1')">
            <text class="stat-num stat-orange">{{ stats['待处理'] || 0 }}</text>
            <text class="stat-label">待处理</text>
          </view>
          <view class="stat" @tap="go('/pages/workorder/list?status=3')">
            <text class="stat-num stat-blue">{{ stats['处理中'] || 0 }}</text>
            <text class="stat-label">处理中</text>
          </view>
          <view class="stat" @tap="go('/pages/workorder/list?status=4')">
            <text class="stat-num stat-green">{{ stats['待验证'] || 0 }}</text>
            <text class="stat-label">待验证</text>
          </view>
          <view class="stat" @tap="go('/pages/workorder/list')">
            <text class="stat-num stat-purple">{{ stats['全部'] || 0 }}</text>
            <text class="stat-label">全部工单</text>
          </view>
        </view>
      </view>

      <view class="card">
        <view class="card-head"><text class="card-title">常用功能</text></view>
        <view class="list">
          <view class="list-row" @tap="go('/pages/workorder/list?scope=my')">
            <text class="row-icon">▤</text><text class="row-title">我的工单</text><text class="row-arrow">›</text>
          </view>
          <view class="list-row" @tap="go('/pages/workorder/create')">
            <text class="row-icon">✎</text><text class="row-title">发起申请</text><text class="row-arrow">›</text>
          </view>
          <view class="list-row" @tap="go('/pages/notice/list')">
            <text class="row-icon">◈</text><text class="row-title">通知公告</text><text class="row-arrow">›</text>
          </view>
          <view class="list-row" @tap="go('/pages/report/list')">
            <text class="row-icon">▥</text><text class="row-title">报表中心</text><text class="row-arrow">›</text>
          </view>
        </view>
      </view>
    </view>
  </view>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { onShow } from '@dcloudio/uni-app'
import { issueApi } from '../../api'
import { useAuthStore } from '../../stores/auth'

const auth = useAuthStore()
const stats = ref<Record<string, number>>({})
const displayName = computed(() => auth.user?.accountname || auth.user?.usercode || '用户')
const greeting = computed(() => {
  const h = new Date().getHours()
  return h < 12 ? '早上好' : h < 18 ? '下午好' : '晚上好'
})
function go(url: string) { uni.navigateTo({ url }) }

onShow(async () => {
  if (!auth.isLogged) return
  try { stats.value = await issueApi.dashboard('my') } catch { /* ignore */ }
})
</script>

<style scoped>
.page { min-height: 100vh; background: #F4F5FA; }
.hero {
  padding: 80rpx 40rpx 64rpx;
  background: linear-gradient(160deg, #7B6CF0, #6B5CE7);
  border-radius: 0 0 32rpx 32rpx;
  display: flex; flex-direction: column;
}
.hero-greeting { color: rgba(255,255,255,0.8); font-size: 26rpx; }
.hero-name { color: #fff; font-size: 40rpx; font-weight: 700; margin-top: 8rpx; }
.hero-sub { color: rgba(255,255,255,0.7); font-size: 24rpx; margin-top: 8rpx; }
.content { padding: 28rpx; }
.card { background: #fff; border-radius: 24rpx; padding: 32rpx 28rpx; margin-bottom: 24rpx; }
.card-head { margin-bottom: 20rpx; }
.card-title { font-size: 30rpx; font-weight: 700; color: #1F2330; }
.stat-row { display: flex; }
.stat { flex: 1; display: flex; flex-direction: column; align-items: center; }
.stat-num { font-size: 40rpx; font-weight: 700; }
.stat-orange { color: #E89B3C; } .stat-blue { color: #4A90E2; }
.stat-green { color: #3BAE82; } .stat-purple { color: #6B5CE7; }
.stat-label { font-size: 24rpx; color: #8A90A2; margin-top: 8rpx; }
.list-row { display: flex; align-items: center; min-height: 92rpx; border-bottom: 2rpx solid #F2F3F8; }
.list-row:last-child { border-bottom: none; }
.row-icon { font-size: 34rpx; color: #6B5CE7; margin-right: 20rpx; }
.row-title { flex: 1; font-size: 28rpx; color: #343949; }
.row-arrow { color: #C4C8D4; font-size: 32rpx; }
</style>
