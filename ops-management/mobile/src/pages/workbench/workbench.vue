<template>
  <view class="page">
    <!-- 顶部紫色 banner -->
    <view class="hero">
      <text class="hero-title">工作台</text>
      <text class="hero-sub">按角色展示任务入口</text>
    </view>

    <view class="content">
      <!-- 四个快捷入口 -->
      <view class="card quick-card">
        <view class="quick-grid">
          <view v-for="q in quickEntries" :key="q.label" class="quick-item" @tap="q.onTap">
            <view class="quick-icon" :style="{ background: q.bg }">
              <text :style="{ color: q.color }">{{ q.icon }}</text>
            </view>
            <text class="quick-label">{{ q.label }}</text>
          </view>
        </view>
      </view>

      <!-- 通知公告 -->
      <view class="card">
        <view class="card-head">
          <text class="card-title">通知公告</text>
          <text class="card-more" @tap="go('/pages/notice/list')">更多 ›</text>
        </view>
        <view v-if="notices.length" class="list">
          <view v-for="n in notices" :key="n.id" class="list-row" @tap="goNotice(n.id)">
            <text class="row-title">{{ n.title }}</text>
            <text class="row-arrow">›</text>
          </view>
        </view>
        <view v-else class="empty">暂无通知公告</view>
      </view>

      <!-- 快捷入口 -->
      <view class="card">
        <view class="card-head"><text class="card-title">快捷入口</text></view>
        <view class="list">
          <view class="list-row" @tap="go('/pages/notice/messages')">
            <text class="row-title">站内消息</text>
            <text v-if="unread > 0" class="badge">{{ unread }}</text>
            <text class="row-arrow">›</text>
          </view>
          <view class="list-row" @tap="go('/pages/report/list')">
            <text class="row-title">报表中心</text>
            <text class="row-arrow">›</text>
          </view>
        </view>
      </view>
    </view>
  </view>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { onShow, onPullDownRefresh } from '@dcloudio/uni-app'
import { noticeApi, issueApi, reportApi } from '../../api'
import { useAuthStore } from '../../stores/auth'

const auth = useAuthStore()
const notices = ref<any[]>([])
const unread = ref(0)
const myReports = ref<any[]>([])

const quickEntries = [
  { label: '我的工单', icon: '▤', bg: '#EEEBFF', color: '#6B5CE7', onTap: () => go('/pages/workorder/list?scope=my') },
  { label: '到场打卡', icon: '◎', bg: '#E8F2FF', color: '#4A90E2', onTap: () => go('/pages/workorder/checkin') },
  { label: '成果拍照', icon: '▣', bg: '#FFF3E6', color: '#E89B3C', onTap: () => go('/pages/workorder/photo') },
  { label: '我的报表', icon: '▥', bg: '#E8F7F1', color: '#3BAE82', onTap: () => go('/pages/report/list?mine=1') },
]

function go(url: string) { uni.navigateTo({ url }) }
function goNotice(id: number) { uni.navigateTo({ url: `/pages/notice/detail?id=${id}` }) }

async function load() {
  if (!auth.isLogged) return
  try {
    const [noticeRes, msgRes, reportRes] = await Promise.all([
      noticeApi.list({ page: 1, page_size: 3 }).catch(() => ({ items: [] })),
      issueApi.messages({ unread_only: true, page: 1, page_size: 1 }).catch(() => ({ unread: 0 })),
      reportApi.configs().catch(() => ({ items: [] })),
    ])
    notices.value = noticeRes.items || []
    unread.value = msgRes.unread || 0
    myReports.value = (reportRes.items || []).filter((r: any) => r.ready).slice(0, 5)
  } catch { /* ignore */ }
}

onShow(load)
onPullDownRefresh(async () => { await load(); uni.stopPullDownRefresh() })
</script>

<style scoped>
.page { min-height: 100vh; background: #F4F5FA; }
.hero {
  padding: 80rpx 40rpx 48rpx;
  background: linear-gradient(160deg, #7B6CF0, #6B5CE7);
  border-radius: 0 0 32rpx 32rpx;
}
.hero-title { display: block; color: #fff; font-size: 40rpx; font-weight: 700; }
.hero-sub { display: block; color: rgba(255,255,255,0.82); font-size: 24rpx; margin-top: 10rpx; }

.content { padding: 24rpx 28rpx 40rpx; }
.card {
  background: #fff; border-radius: 24rpx; padding: 32rpx 28rpx;
  margin-bottom: 24rpx; box-shadow: 0 6rpx 20rpx rgba(60,50,140,0.04);
}
.quick-card { padding: 28rpx 16rpx; }
.quick-grid { display: flex; }
.quick-item { flex: 1; display: flex; flex-direction: column; align-items: center; }
.quick-icon {
  width: 92rpx; height: 92rpx; border-radius: 24rpx;
  display: flex; align-items: center; justify-content: center;
}
.quick-icon text { font-size: 44rpx; font-weight: 700; }
.quick-label { margin-top: 14rpx; font-size: 24rpx; color: #4B5060; }

.card-head { display: flex; align-items: center; justify-content: space-between; margin-bottom: 12rpx; }
.card-title { font-size: 30rpx; font-weight: 700; color: #1F2330; }
.card-more { font-size: 24rpx; color: #9AA0B0; }
.list { margin-top: 8rpx; }
.list-row {
  display: flex; align-items: center; min-height: 88rpx;
  border-bottom: 2rpx solid #F2F3F8;
}
.list-row:last-child { border-bottom: none; }
.row-title { flex: 1; font-size: 28rpx; color: #343949; }
.row-arrow { color: #C4C8D4; font-size: 32rpx; margin-left: 12rpx; }
.badge {
  background: #F05A5A; color: #fff; font-size: 20rpx;
  padding: 2rpx 12rpx; border-radius: 20rpx; margin-right: 12rpx;
}
.empty { text-align: center; color: #B0B5C3; font-size: 26rpx; padding: 32rpx 0; }
</style>
