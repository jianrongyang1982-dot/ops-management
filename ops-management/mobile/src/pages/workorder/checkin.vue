<template>
  <view class="page">
    <view class="card">
      <view class="card-head"><text class="card-title">到场打卡</text></view>
      <view class="form-item">
        <text class="label">选择工单 <text class="required">*</text></text>
        <picker :range="issueLabels" :value="issueIndex" @change="onIssueChange">
          <view class="picker">{{ issueIndex >= 0 ? issueLabels[issueIndex] : '请选择待处理工单' }}</view>
        </picker>
      </view>
      <view class="form-item">
        <text class="label">当前位置</text>
        <view class="location">
          <text v-if="location.address">{{ location.address }}</text>
          <text v-else class="muted">{{ locating ? '定位中…' : '未获取位置' }}</text>
          <text class="refresh" @tap="getLocation">重新定位</text>
        </view>
        <text v-if="location.lng" class="coord">{{ location.lng }}, {{ location.lat }}</text>
      </view>
      <view class="form-item">
        <text class="label">打卡备注</text>
        <textarea v-model="remark" class="textarea" placeholder="如：已到达现场，开始处理" />
      </view>
      <view class="form-item">
        <text class="label">现场照片（可选）</text>
        <view class="images">
          <view v-for="(img, i) in images" :key="i" class="img-wrap">
            <image :src="img" class="img" mode="aspectFill" />
            <text class="img-del" @tap="images.splice(i, 1)">×</text>
          </view>
          <view class="img-add" @tap="chooseImage">+</view>
        </view>
      </view>
    </view>
    <button class="submit" :loading="submitting" :disabled="submitting" @tap="submit">确认打卡</button>
    <view class="note">打卡记录将作为附件提交到所选工单，含坐标与备注，可在 PC 端工单详情查看。</view>
  </view>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { onShow } from '@dcloudio/uni-app'
import { issueApi, uploadAttachment } from '../../api'

const issues = ref<any[]>([])
const issueLabels = ref<string[]>([])
const issueIndex = ref(-1)
const location = ref({ address: '', lng: '', lat: '' })
const locating = ref(false)
const remark = ref('')
const images = ref<string[]>([])
const submitting = ref(false)

function onIssueChange(e: any) { issueIndex.value = Number(e.detail.value) }

async function loadIssues() {
  try {
    const res: any = await issueApi.list({ scope: 'assigned', status: 2, page: 1, page_size: 50 })
    issues.value = res.items || []
    issueLabels.value = issues.value.map((i) => `${i.issue_no} ${i.title}`)
    if (issues.value.length) issueIndex.value = 0
  } catch { /* ignore */ }
}

function getLocation() {
  locating.value = true
  uni.getLocation({
    type: 'gcj02',
    success: (res) => {
      location.value.lng = String(res.longitude)
      location.value.lat = String(res.latitude)
      location.value.address = `坐标 ${res.longitude.toFixed(5)}, ${res.latitude.toFixed(5)}`
      // 逆地理编码在 App/小程序需配 key，这里用坐标展示，备注可补充地址
    },
    fail: () => { uni.showToast({ title: '定位失败，请检查权限', icon: 'none' }) },
    complete: () => { locating.value = false },
  })
}

function chooseImage() {
  uni.chooseImage({ count: 3 - images.value.length, sizeType: ['compressed'], sourceType: ['camera', 'album'],
    success: (res) => { images.value = [...images.value, ...res.tempFilePaths].slice(0, 3) } })
}

async function submit() {
  if (issueIndex.value < 0) { uni.showToast({ title: '请选择工单', icon: 'none' }); return }
  const issue = issues.value[issueIndex.value]
  submitting.value = true
  try {
    // 用现有接口落地：打卡信息写入工单处理备注
    const content = `【到场打卡】${remark.value || '已到达现场'}${location.value.lng ? ` | 位置：${location.value.lng},${location.value.lat}` : ''}`
    if (issue.status === 2) await issueApi.start(issue.id)
    await issueApi.process(issue.id, content)
    for (const path of images.value) {
      try { await uploadAttachment(issue.id, path) } catch { /* 单张失败不影响打卡 */ }
    }
    uni.showToast({ title: '打卡成功', icon: 'success' })
    setTimeout(() => uni.navigateBack(), 600)
  } catch { /* ignore */ } finally { submitting.value = false }
}

onShow(() => { loadIssues(); getLocation() })
</script>

<style scoped>
.page { min-height: 100vh; background: #F4F5FA; padding: 24rpx 28rpx 60rpx; }
.card { background: #fff; border-radius: 20rpx; padding: 12rpx 28rpx; }
.card-head { margin-bottom: 8rpx; }
.card-title { font-size: 30rpx; font-weight: 700; color: #1F2330; }
.form-item { padding: 24rpx 0; border-bottom: 2rpx solid #F2F3F8; }
.form-item:last-child { border-bottom: none; }
.label { display: block; font-size: 27rpx; color: #4B5060; margin-bottom: 16rpx; }
.required { color: #E05353; }
.picker { padding: 20rpx; background: #F8F9FC; border-radius: 12rpx; font-size: 28rpx; color: #1F2330; }
.location { display: flex; align-items: center; justify-content: space-between; font-size: 26rpx; color: #4B5060; }
.muted { color: #B0B5C3; }
.refresh { color: #6B5CE7; font-size: 25rpx; }
.coord { display: block; margin-top: 10rpx; font-size: 22rpx; color: #9AA0B0; }
.textarea { width: 100%; height: 160rpx; font-size: 28rpx; }
.images { display: flex; flex-wrap: wrap; gap: 16rpx; }
.img { width: 140rpx; height: 140rpx; border-radius: 12rpx; }
.img-wrap { position: relative; }
.img-del { position: absolute; top: -10rpx; right: -10rpx; width: 36rpx; height: 36rpx; line-height: 32rpx; text-align: center; background: #E05353; color: #fff; border-radius: 50%; font-size: 24rpx; }
.img-add { width: 140rpx; height: 140rpx; border: 2rpx dashed #C9CDD9; border-radius: 12rpx; display: flex; align-items: center; justify-content: center; font-size: 56rpx; color: #B0B5C3; }
.submit { margin-top: 32rpx; height: 96rpx; line-height: 96rpx; background: #6B5CE7; color: #fff; font-size: 30rpx; border-radius: 16rpx; }
.note { margin-top: 20rpx; font-size: 22rpx; color: #9AA0B0; line-height: 1.6; }
</style>
