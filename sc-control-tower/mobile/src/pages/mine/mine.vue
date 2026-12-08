<template>
  <view class="page">
    <!-- 顶部紫色区：标题 + 用户信息 -->
    <view class="hero">
      <text class="hero-title">我的</text>
      <view class="user-row">
        <view class="avatar"><text>{{ avatarLetter }}</text></view>
        <view class="user-info">
          <text class="user-name">{{ displayName }}</text>
          <text class="user-meta">{{ roleInfo }}</text>
        </view>
        <text class="gear" @tap="go('/pages/setting/profile')">⚙</text>
      </view>
      <!-- 三个统计卡（叠在紫色区下沿） -->
      <view class="stats">
        <view class="stat" @tap="go('/pages/workorder/list?status=1')">
          <text class="stat-num stat-orange">{{ stats.pending }}</text>
          <text class="stat-label">待处理</text>
        </view>
        <view class="stat" @tap="go('/pages/workorder/list?status=3')">
          <text class="stat-num stat-blue">{{ stats.processing }}</text>
          <text class="stat-label">服务中</text>
        </view>
        <view class="stat" @tap="go('/pages/workorder/list?status=4')">
          <text class="stat-num stat-green">{{ stats.verify }}</text>
          <text class="stat-label">待验证</text>
        </view>
      </view>
    </view>

    <view class="content">
      <!-- 功能入口 -->
      <view class="card">
        <view class="func-grid">
          <view v-for="f in funcs" :key="f.label" class="func-item" @tap="f.onTap">
            <view class="func-icon" :style="{ background: f.bg }">
              <text :style="{ color: f.color }">{{ f.icon }}</text>
            </view>
            <text class="func-label">{{ f.label }}</text>
          </view>
        </view>
      </view>

      <!-- 设置 -->
      <view class="card">
        <view class="card-head"><text class="card-title">设置</text></view>
        <view class="list">
          <view class="list-row" @tap="go('/pages/setting/profile')">
            <text class="row-title">个人资料</text><text class="row-arrow">›</text>
          </view>
          <view class="list-row" @tap="go('/pages/setting/password')">
            <text class="row-title">修改密码</text><text class="row-arrow">›</text>
          </view>
          <view class="list-row" @tap="go('/pages/setting/server')">
            <text class="row-title">配置中心</text>
            <text class="row-value">{{ serverBase }}</text>
            <text class="row-arrow">›</text>
          </view>
          <view class="list-row" @tap="go('/pages/setting/about')">
            <text class="row-title">关于我们</text><text class="row-arrow">›</text>
          </view>
        </view>
      </view>

      <button class="logout" @tap="doLogout">退出登录</button>
    </view>
  </view>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { onShow } from '@dcloudio/uni-app'
import { authApi, issueApi } from '../../api'
import { useAuthStore } from '../../stores/auth'
import { getApiBase } from '../../utils/config'

const auth = useAuthStore()
const role = ref<any>({})
const stats = ref({ pending: 0, processing: 0, verify: 0 })
const serverBase = ref(getApiBase())

const displayName = computed(() => {
  const u = auth.user
  return u?.accountname || u?.display_name || u?.usercode || '未登录'
})
const avatarLetter = computed(() => displayName.value.slice(0, 1))
const roleInfo = computed(() => {
  const r = role.value
  return [r.deptname, r.postname].filter(Boolean).join(' · ') || '供应链控制塔'
})

const funcs = [
  { label: '通知公告', icon: '◈', bg: '#EEEBFF', color: '#6B5CE7', onTap: () => go('/pages/notice/list') },
  { label: '工单管理', icon: '▤', bg: '#E8F2FF', color: '#4A90E2', onTap: () => go('/pages/workorder/list') },
  { label: 'AI助手', icon: '✦', bg: '#F0EBFF', color: '#8B6BE7', onTap: () => go('/pages/notice/messages') },
  { label: 'AI模型', icon: '◆', bg: '#FFF0F4', color: '#E36A9C', onTap: () => go('/pages/report/list') },
]

function go(url: string) { uni.navigateTo({ url }) }

async function load() {
  if (!auth.isLogged) return
  try {
    const [roleRes, dashRes] = await Promise.all([
      issueApi.myRole().catch(() => ({})),
      issueApi.dashboard('my').catch(() => ({})),
    ])
    role.value = roleRes || {}
    stats.value = {
      pending: dashRes['待处理'] || 0,
      processing: dashRes['处理中'] || 0,
      verify: dashRes['待验证'] || 0,
    }
  } catch { /* ignore */ }
}

function doLogout() {
  uni.showModal({
    title: '退出登录',
    content: '确定要退出登录吗？',
    success: (res) => { if (res.confirm) auth.logout() },
  })
}

onShow(() => {
  serverBase.value = getApiBase()
  load()
})
</script>

<style scoped>
.page { min-height: 100vh; background: #F4F5FA; }
.hero {
  padding: 80rpx 40rpx 0;
  background: linear-gradient(160deg, #7B6CF0, #6B5CE7);
  border-radius: 0 0 32rpx 32rpx;
  position: relative;
  padding-bottom: 100rpx;
}
.hero-title { display: block; color: #fff; font-size: 40rpx; font-weight: 700; }
.user-row { display: flex; align-items: center; margin-top: 40rpx; }
.avatar {
  width: 96rpx; height: 96rpx; border-radius: 50%;
  background: rgba(255,255,255,0.22);
  display: flex; align-items: center; justify-content: center;
}
.avatar text { color: #fff; font-size: 40rpx; font-weight: 700; }
.user-info { flex: 1; margin-left: 24rpx; display: flex; flex-direction: column; }
.user-name { color: #fff; font-size: 32rpx; font-weight: 700; }
.user-meta { color: rgba(255,255,255,0.8); font-size: 24rpx; margin-top: 8rpx; }
.gear { color: #fff; font-size: 36rpx; padding: 12rpx; }

.stats {
  position: absolute; left: 28rpx; right: 28rpx; bottom: -56rpx;
  display: flex; gap: 16rpx;
}
.stat {
  flex: 1; background: #fff; border-radius: 20rpx;
  padding: 24rpx 0; display: flex; flex-direction: column; align-items: center;
  box-shadow: 0 8rpx 24rpx rgba(60,50,140,0.08);
}
.stat-num { font-size: 44rpx; font-weight: 700; }
.stat-orange { color: #E89B3C; }
.stat-blue { color: #4A90E2; }
.stat-green { color: #3BAE82; }
.stat-label { font-size: 24rpx; color: #8A90A2; margin-top: 6rpx; }

.content { padding: 80rpx 28rpx 40rpx; }
.card {
  background: #fff; border-radius: 24rpx; padding: 32rpx 24rpx;
  margin-bottom: 24rpx; box-shadow: 0 6rpx 20rpx rgba(60,50,140,0.04);
}
.func-grid { display: flex; }
.func-item { flex: 1; display: flex; flex-direction: column; align-items: center; }
.func-icon {
  width: 92rpx; height: 92rpx; border-radius: 24rpx;
  display: flex; align-items: center; justify-content: center;
}
.func-icon text { font-size: 42rpx; font-weight: 700; }
.func-label { margin-top: 14rpx; font-size: 24rpx; color: #4B5060; }

.card-head { margin-bottom: 12rpx; }
.card-title { font-size: 30rpx; font-weight: 700; color: #1F2330; }
.list-row {
  display: flex; align-items: center; min-height: 88rpx;
  border-bottom: 2rpx solid #F2F3F8;
}
.list-row:last-child { border-bottom: none; }
.row-title { flex: 1; font-size: 28rpx; color: #343949; }
.row-value {
  max-width: 320rpx; margin-right: 8rpx;
  font-size: 22rpx; color: #9AA0B0;
  overflow: hidden; white-space: nowrap; text-overflow: ellipsis;
}
.row-arrow { color: #C4C8D4; font-size: 32rpx; }

.logout {
  width: 100%; height: 96rpx; line-height: 96rpx;
  background: #fff; color: #E05353; font-size: 30rpx;
  border: 2rpx solid #F3C9C9; border-radius: 16rpx;
}
</style>
