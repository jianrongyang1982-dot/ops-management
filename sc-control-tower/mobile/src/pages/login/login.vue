<template>
  <view class="login-page">
    <!-- 顶部：Logo + 标题（截图紫色渐变区） -->
    <view class="login-hero">
      <text class="server-entry" @tap="goServerConfig">服务器设置</text>
      <view class="hero-logo"><text class="hero-logo-text">F</text></view>
      <text class="hero-title">供应链控制塔</text>
      <text class="hero-subtitle">SC Control Tower · 移动工作台</text>
      <text class="hero-server">服务：{{ serverLabel }}</text>
    </view>

    <!-- 白色登录卡片 -->
    <view class="login-card">
      <text class="card-title">账号登录</text>

      <view class="field">
        <text class="field-icon">👤</text>
        <input
          v-model="form.usercode"
          class="field-input"
          type="text"
          placeholder="请输入账号"
          placeholder-class="field-placeholder"
          :adjust-position="false"
        />
        <text v-if="form.usercode" class="field-clear" @tap="form.usercode = ''">×</text>
      </view>

      <view class="field">
        <text class="field-icon">🔒</text>
        <input
          v-model="form.password"
          class="field-input"
          :password="!showPwd"
          placeholder="请输入密码"
          placeholder-class="field-placeholder"
          :adjust-position="false"
          @confirm="doLogin"
        />
        <text class="field-eye" @tap="showPwd = !showPwd">{{ showPwd ? '◉' : '◎' }}</text>
      </view>

      <view class="form-extras">
        <label class="remember" @tap="remember = !remember">
          <view class="checkbox" :class="{ checked: remember }">{{ remember ? '✓' : '' }}</view>
          <text>记住密码</text>
        </label>
        <text class="forgot" @tap="forgot">忘记密码?</text>
      </view>

      <button class="login-btn" :loading="loading" :disabled="loading" @tap="doLogin">
        {{ loading ? '登录中…' : '登录' }}
      </button>

      <text v-if="tip" class="tip">{{ tip }}</text>
    </view>
  </view>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { onShow } from '@dcloudio/uni-app'
import { authApi } from '../../api'
import { useAuthStore } from '../../stores/auth'
import { stage1Hash } from '../../utils/sha256'
import { getApiBase } from '../../utils/config'

const auth = useAuthStore()
const form = ref({ usercode: '', password: '' })
const remember = ref(false)
const showPwd = ref(false)
const loading = ref(false)
const tip = ref('')
const serverLabel = ref(getApiBase())

onShow(() => {
  serverLabel.value = getApiBase()
})

onMounted(() => {
  // 已登录用户刷新页面时直接进入工作台，避免回到登录页
  if (auth.isLogged) {
    uni.reLaunch({ url: '/pages/workbench/workbench' })
    return
  }
  const saved = auth.getSavedAccount()
  if (saved.remember) {
    form.value.usercode = saved.usercode
    form.value.password = saved.password
    remember.value = true
  }
})

async function doLogin() {
  const usercode = form.value.usercode.trim()
  if (!usercode || !form.value.password) {
    uni.showToast({ title: '请输入账号和密码', icon: 'none' })
    return
  }
  loading.value = true
  tip.value = ''
  try {
    // 第一层哈希：sha256(usercode_明文)，明文不出设备
    const hash = await stage1Hash(usercode, form.value.password)
    const res: any = await authApi.login(usercode, hash)
    auth.setToken(res.access_token)
    auth.setUser({
      usercode: res.usercode,
      accountname: res.accountname,
      display_name: res.display_name,
    })
    auth.saveAccount(usercode, form.value.password, remember.value)
    uni.showToast({ title: '登录成功', icon: 'success' })
    setTimeout(() => uni.reLaunch({ url: '/pages/workbench/workbench' }), 600)
  } catch (e: any) {
    tip.value = e?.message || e?.errMsg || '登录失败，请检查账号密码'
  } finally {
    loading.value = false
  }
}

function goServerConfig() {
  uni.navigateTo({ url: '/pages/setting/server' })
}

function forgot() {
  uni.showModal({
    title: '忘记密码',
    content: '请联系系统管理员重置密码',
    showCancel: false,
  })
}
</script>

<style scoped>
.login-page { min-height: 100vh; background: #F4F5FA; }

.login-hero {
  position: relative;
  height: 520rpx;
  background: linear-gradient(160deg, #7B6CF0 0%, #6B5CE7 55%, #5748D6 100%);
  display: flex;
  flex-direction: column;
  align-items: center;
  padding-top: 140rpx;
}
.server-entry {
  position: absolute; top: 80rpx; right: 32rpx;
  padding: 8rpx 16rpx; border-radius: 20rpx;
  color: rgba(255,255,255,0.92); font-size: 23rpx;
  background: rgba(255,255,255,0.14);
}
.hero-logo {
  width: 128rpx; height: 128rpx;
  background: linear-gradient(145deg, #A99DF8, #806FF0);
  border-radius: 32rpx;
  display: flex; align-items: center; justify-content: center;
  box-shadow: 0 12rpx 30rpx rgba(40, 20, 120, 0.25);
}
.hero-logo-text { color: #fff; font-size: 64rpx; font-weight: 800; }
.hero-title { margin-top: 32rpx; color: #fff; font-size: 44rpx; font-weight: 700; letter-spacing: 2rpx; }
.hero-subtitle { margin-top: 12rpx; color: rgba(255,255,255,0.82); font-size: 24rpx; }
.hero-server { margin-top: 16rpx; color: rgba(255,255,255,0.58); font-size: 21rpx; }

.login-card {
  margin: -60rpx 40rpx 0;
  background: #fff;
  border-radius: 28rpx;
  padding: 48rpx 40rpx 40rpx;
  box-shadow: 0 16rpx 48rpx rgba(60, 50, 140, 0.10);
}
.card-title { display: block; font-size: 34rpx; font-weight: 700; color: #1F2330; margin-bottom: 40rpx; }

.field {
  height: 96rpx;
  border: 2rpx solid #EBEDF5;
  border-radius: 16rpx;
  display: flex; align-items: center;
  padding: 0 24rpx;
  margin-bottom: 28rpx;
  background: #FCFCFE;
}
.field-icon { font-size: 32rpx; margin-right: 18rpx; }
.field-input { flex: 1; font-size: 28rpx; color: #1F2330; }
.field-placeholder { color: #B0B5C3; }
.field-clear, .field-eye { font-size: 34rpx; color: #9AA0B0; padding: 0 8rpx; }

.form-extras { display: flex; align-items: center; justify-content: space-between; margin: 8rpx 0 40rpx; }
.remember { display: flex; align-items: center; font-size: 26rpx; color: #6B7280; }
.checkbox {
  width: 32rpx; height: 32rpx; border: 2rpx solid #C9CDD9; border-radius: 8rpx;
  margin-right: 12rpx; display: flex; align-items: center; justify-content: center;
  color: #fff; font-size: 22rpx;
}
.checkbox.checked { background: #6B5CE7; border-color: #6B5CE7; }
.forgot { font-size: 26rpx; color: #6B5CE7; }

.login-btn {
  width: 100%; height: 96rpx; line-height: 96rpx;
  background: linear-gradient(135deg, #7B6CF0, #6B5CE7);
  color: #fff; font-size: 32rpx; font-weight: 600; letter-spacing: 4rpx;
  border-radius: 16rpx;
  box-shadow: 0 12rpx 24rpx rgba(107, 92, 231, 0.28);
}
.tip { display: block; margin-top: 24rpx; text-align: center; color: #E05353; font-size: 24rpx; }
</style>
