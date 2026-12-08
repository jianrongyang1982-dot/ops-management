<template>
  <view class="page">
    <view class="card">
      <view class="form-item">
        <text class="label">原密码</text>
        <input v-model="form.old" class="input" :password="true" placeholder="请输入原密码" />
      </view>
      <view class="form-item">
        <text class="label">新密码</text>
        <input v-model="form.new" class="input" :password="true" placeholder="请输入新密码" />
      </view>
      <view class="form-item">
        <text class="label">确认密码</text>
        <input v-model="form.confirm" class="input" :password="true" placeholder="请再次输入新密码" />
      </view>
    </view>
    <button class="submit" :loading="submitting" :disabled="submitting" @tap="submit">确认修改</button>
    <view class="note">密码在设备本地做第一层 SHA-256 哈希后传输，明文不会离开设备。修改成功后需重新登录。</view>
  </view>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { authApi } from '../../api'
import { useAuthStore } from '../../stores/auth'
import { stage1Hash } from '../../utils/sha256'

const auth = useAuthStore()
const form = ref({ old: '', new: '', confirm: '' })
const submitting = ref(false)

async function submit() {
  if (!form.value.old || !form.value.new || !form.value.confirm) {
    uni.showToast({ title: '请填写完整', icon: 'none' }); return
  }
  if (form.value.new !== form.value.confirm) {
    uni.showToast({ title: '两次输入的新密码不一致', icon: 'none' }); return
  }
  submitting.value = true
  try {
    const uc = auth.user?.usercode || ''
    const [oldL1, newL1, confirmL1] = await Promise.all([
      stage1Hash(uc, form.value.old),
      stage1Hash(uc, form.value.new),
      stage1Hash(uc, form.value.confirm),
    ])
    await authApi.changePassword(oldL1, newL1, confirmL1)
    uni.showToast({ title: '修改成功，请重新登录', icon: 'success' })
    setTimeout(() => auth.logout(), 800)
  } catch { /* ignore */ } finally { submitting.value = false }
}
</script>

<style scoped>
.page { min-height: 100vh; background: #F4F5FA; padding: 24rpx 28rpx; }
.card { background: #fff; border-radius: 20rpx; padding: 8rpx 28rpx; }
.form-item { padding: 24rpx 0; border-bottom: 2rpx solid #F2F3F8; }
.form-item:last-child { border-bottom: none; }
.label { display: block; font-size: 27rpx; color: #4B5060; margin-bottom: 16rpx; }
.input { width: 100%; font-size: 28rpx; color: #1F2330; }
.submit { margin-top: 32rpx; height: 96rpx; line-height: 96rpx; background: #6B5CE7; color: #fff; font-size: 30rpx; border-radius: 16rpx; }
.note { margin-top: 24rpx; font-size: 23rpx; color: #B0B5C3; line-height: 1.6; }
</style>
