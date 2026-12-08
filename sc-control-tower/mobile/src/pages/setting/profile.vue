<template>
  <view class="page">
    <view class="card">
      <view class="row"><text class="label">账号</text><text class="value">{{ auth.user?.usercode || '-' }}</text></view>
      <view class="row"><text class="label">姓名</text><text class="value">{{ auth.user?.accountname || '-' }}</text></view>
      <view class="row"><text class="label">部门</text><text class="value">{{ role.deptname || '-' }}</text></view>
      <view class="row"><text class="label">岗位</text><text class="value">{{ role.postname || '-' }}</text></view>
      <view class="row"><text class="label">角色</text><text class="value">{{ roleText }}</text></view>
    </view>
    <view class="note">个人信息来自 ERP 主数据，如需修改请联系管理员。</view>
  </view>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { onShow } from '@dcloudio/uni-app'
import { issueApi } from '../../api'
import { useAuthStore } from '../../stores/auth'

const auth = useAuthStore()
const role = ref<any>({})
const roleText = computed(() => (role.value.roles || []).join('、') || '-')

onShow(async () => {
  try { role.value = await issueApi.myRole() } catch { /* ignore */ }
})
</script>

<style scoped>
.page { min-height: 100vh; background: #F4F5FA; padding: 24rpx 28rpx; }
.card { background: #fff; border-radius: 20rpx; padding: 8rpx 28rpx; }
.row { display: flex; align-items: center; justify-content: space-between; min-height: 96rpx; border-bottom: 2rpx solid #F2F3F8; }
.row:last-child { border-bottom: none; }
.label { font-size: 27rpx; color: #9AA0B0; }
.value { font-size: 28rpx; color: #1F2330; }
.note { margin-top: 24rpx; font-size: 23rpx; color: #B0B5C3; }
</style>
