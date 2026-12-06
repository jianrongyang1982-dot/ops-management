<template>
  <view class="page">
    <view class="card">
      <view class="card-head">
        <text class="card-title">服务地址</text>
        <text class="card-sub">修改后立即生效，App 无需重启</text>
      </view>

      <view class="field">
        <text class="label">协议</text>
        <view class="seg">
          <text
            class="seg-item"
            :class="{ active: form.protocol === 'http' }"
            @tap="form.protocol = 'http'"
          >HTTP</text>
          <text
            class="seg-item"
            :class="{ active: form.protocol === 'https' }"
            @tap="form.protocol = 'https'"
          >HTTPS</text>
        </view>
      </view>

      <view class="field">
        <text class="label">服务地址</text>
        <input
          v-model="form.host"
          class="input"
          type="text"
          placeholder="192.168.3.59 或 api.example.com"
          placeholder-class="placeholder"
        />
      </view>
      <view v-if="isAndroidApp" class="quick-hosts">
        <text class="quick-host" @tap="useHost('10.0.2.2')">模拟器用 10.0.2.2</text>
        <text class="quick-host" @tap="useHost('192.168.3.59')">局域网 192.168.3.59</text>
      </view>
      <view v-if="loopbackWarning" class="warn">
        <text>{{ loopbackWarning }}</text>
      </view>

      <view class="field">
        <text class="label">端口号</text>
        <input
          v-model="form.port"
          class="input"
          type="number"
          placeholder="8001"
          placeholder-class="placeholder"
        />
      </view>

      <view class="field">
        <text class="label">接口前缀</text>
        <input
          v-model="form.prefix"
          class="input"
          type="text"
          placeholder="/api"
          placeholder-class="placeholder"
        />
      </view>

      <view class="preview">
        <text class="preview-label">当前请求地址</text>
        <text class="preview-url">{{ preview }}</text>
      </view>
    </view>

    <view class="actions">
      <button class="btn ghost" :loading="testing" :disabled="testing" @tap="testConnection">测试连接</button>
      <button class="btn primary" @tap="save">保存配置</button>
    </view>

    <text class="reset" @tap="fillDefault">恢复默认地址</text>

    <view class="note">
      <text>Android 模拟器用 10.0.2.2 访问电脑；真机用电脑局域网 IP，手机与电脑需在同一网络。</text>
      <text>127.0.0.1 在模拟器里指向模拟器自身，不要使用。</text>
      <text>H5 默认走同域 /api 代理，通常不需要修改。</text>
    </view>
  </view>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue'
import { useAuthStore } from '../../stores/auth'
import {
  buildApiBase,
  getApiBase,
  getDefaultServerConfig,
  getServerConfig,
  normalizeServerConfig,
  saveServerConfig,
  type ServerConfig,
} from '../../utils/config'

const auth = useAuthStore()
const form = ref<ServerConfig>(getServerConfig())
const testing = ref(false)
const preview = computed(() => buildApiBase(form.value))

let requireHost = true
// #ifdef H5
requireHost = false
// #endif

const isAndroidApp = ref(false)
// #ifdef APP-PLUS
isAndroidApp.value = String((plus.os as any).name || '').toLowerCase() === 'android'
// #endif

function isLoopback(host: string): boolean {
  return ['127.0.0.1', 'localhost', '0.0.0.0'].includes(String(host || '').trim().toLowerCase())
}

const loopbackWarning = computed(() => {
  if (!isAndroidApp.value || !isLoopback(form.value.host)) return ''
  return '127.0.0.1 在模拟器中指向模拟器自身，请改用 10.0.2.2 或电脑局域网 IP。'
})

function useHost(host: string) {
  form.value.host = host
}

function toast(title: string) {
  uni.showToast({ title, icon: 'none', duration: 2200 })
}

function validate(): string {
  const cfg = normalizeServerConfig(form.value)
  if (requireHost && !cfg.host) return '请填写服务地址'
  if (isAndroidApp.value && isLoopback(cfg.host)) {
    return '模拟器请用 10.0.2.2 或电脑局域网 IP，不能用 127.0.0.1'
  }
  if (cfg.host && !/^[a-zA-Z0-9.-]+$/.test(cfg.host)) return '服务地址格式不正确'
  if (cfg.port && !/^\d+$/.test(cfg.port)) return '端口号必须是数字'
  if (cfg.port && (Number(cfg.port) < 1 || Number(cfg.port) > 65535)) return '端口号范围 1-65535'
  if (!cfg.prefix.startsWith('/')) return '接口前缀必须以 / 开头'
  return ''
}

function testConnection() {
  const err = validate()
  if (err) return toast(err)

  const base = buildApiBase(form.value)
  testing.value = true
  uni.request({
    url: `${base}/app/version`,
    method: 'GET',
    data: { platform: 'android', version: '0.0.0', code: 0, wgt: '0.0.0' },
    timeout: 6000,
    success: (res: any) => {
      if (res.statusCode === 200) toast('连接成功')
      else toast(`服务已响应（HTTP ${res.statusCode}）`)
    },
    fail: (e: any) => toast(e?.errMsg || '连接失败，请检查地址和端口'),
    complete: () => { testing.value = false },
  })
}

function save() {
  const err = validate()
  if (err) return toast(err)

  const cfg = normalizeServerConfig(form.value)
  const before = getApiBase()
  const after = buildApiBase(cfg)

  const apply = () => {
    form.value = saveServerConfig(cfg)
    uni.showToast({ title: '配置已保存', icon: 'success' })
    if (auth.isLogged && before !== after) {
      setTimeout(() => auth.logout(), 700)
    } else {
      setTimeout(() => uni.navigateBack(), 500)
    }
  }

  if (auth.isLogged && before !== after) {
    uni.showModal({
      title: '服务地址已变更',
      content: '保存后需要重新登录，是否继续？',
      success: (res) => { if (res.confirm) apply() },
    })
    return
  }
  apply()
}

function fillDefault() {
  form.value = getDefaultServerConfig()
  toast('已填入默认地址，保存后生效')
}
</script>

<style scoped>
.page { min-height: 100vh; background: #F4F5FA; padding: 24rpx 28rpx 60rpx; }

.card {
  background: #fff; border-radius: 24rpx; padding: 32rpx 28rpx;
  box-shadow: 0 6rpx 20rpx rgba(60, 50, 140, 0.04);
}
.card-head { margin-bottom: 12rpx; }
.card-title { display: block; font-size: 32rpx; font-weight: 700; color: #1F2330; }
.card-sub { display: block; margin-top: 8rpx; font-size: 23rpx; color: #9AA0B0; }

.field {
  display: flex; align-items: center; min-height: 100rpx;
  border-bottom: 2rpx solid #F2F3F8;
}
.field:last-of-type { border-bottom: none; }
.label { width: 160rpx; font-size: 27rpx; color: #6B7280; }
.input { flex: 1; font-size: 28rpx; color: #1F2330; text-align: right; }
.placeholder { color: #B0B5C3; }

.quick-hosts {
  display: flex; flex-wrap: wrap; gap: 12rpx;
  padding: 0 0 20rpx 160rpx;
}
.quick-host {
  padding: 8rpx 18rpx; border-radius: 20rpx;
  background: #F0EDFF; color: #6B5CE7; font-size: 21rpx;
}
.warn {
  margin: 0 0 20rpx 160rpx; padding: 16rpx 20rpx;
  background: #FFF6E8; border-radius: 12rpx;
}
.warn text { font-size: 22rpx; line-height: 1.6; color: #B7791F; }

.seg {
  flex: 1; display: flex; justify-content: flex-end; gap: 12rpx;
}
.seg-item {
  padding: 10rpx 28rpx; border-radius: 12rpx;
  font-size: 24rpx; color: #8A90A2; background: #F4F5FA;
}
.seg-item.active { color: #fff; background: #6B5CE7; }

.preview {
  margin-top: 24rpx; padding: 20rpx 24rpx;
  background: #F7F6FF; border-radius: 16rpx;
}
.preview-label { display: block; font-size: 22rpx; color: #8A90A2; }
.preview-url {
  display: block; margin-top: 8rpx;
  font-size: 24rpx; color: #534AB7; word-break: break-all;
}

.actions { display: flex; gap: 20rpx; margin-top: 32rpx; }
.btn {
  flex: 1; height: 92rpx; line-height: 92rpx;
  border-radius: 16rpx; font-size: 29rpx;
}
.btn.ghost { background: #fff; color: #6B5CE7; border: 2rpx solid #DCD8FB; }
.btn.primary {
  background: linear-gradient(135deg, #7B6CF0, #6B5CE7);
  color: #fff; font-weight: 600;
}

.reset {
  display: block; margin-top: 28rpx; text-align: center;
  font-size: 25rpx; color: #6B5CE7;
}

.note {
  margin-top: 40rpx; padding: 24rpx;
  background: #fff; border-radius: 16rpx;
}
.note text {
  display: block; font-size: 23rpx; line-height: 1.7; color: #9AA0B0;
}
</style>
