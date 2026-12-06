<template>
  <view class="page">
    <view class="card">
      <view class="card-head"><text class="card-title">成果拍照</text></view>
      <view class="form-item">
        <text class="label">选择工单 <text class="required">*</text></text>
        <picker :range="issueLabels" :value="issueIndex" @change="onIssueChange">
          <view class="picker">{{ issueIndex >= 0 ? issueLabels[issueIndex] : '请选择处理中工单' }}</view>
        </picker>
      </view>
      <view class="form-item">
        <text class="label">成果照片（{{ images.length }}/9）</text>
        <view class="images">
          <view v-for="(img, i) in images" :key="i" class="img-wrap">
            <image :src="img" class="img" mode="aspectFill" @tap="preview(i)" />
            <text class="img-del" @tap="images.splice(i, 1)">×</text>
          </view>
          <view class="img-add" @tap="chooseImage">+</view>
        </view>
      </view>
      <view class="form-item">
        <text class="label">成果说明</text>
        <textarea v-model="remark" class="textarea" placeholder="如：设备已修复，现场清理完毕" />
      </view>
    </view>
    <button class="submit" :loading="submitting" :disabled="submitting" @tap="submit">提交成果</button>
    <view class="note">照片将上传到所选工单的附件，可在 PC 端工单详情查看。</view>
  </view>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { onShow } from '@dcloudio/uni-app'
import { issueApi, uploadAttachment } from '../../api'

const issues = ref<any[]>([])
const issueLabels = ref<string[]>([])
const issueIndex = ref(-1)
const images = ref<string[]>([])
const remark = ref('')
const submitting = ref(false)

function onIssueChange(e: any) { issueIndex.value = Number(e.detail.value) }
function preview(i: number) { uni.previewImage({ urls: images.value, current: i }) }

async function loadIssues() {
  try {
    const res: any = await issueApi.list({ scope: 'assigned', status: 3, page: 1, page_size: 50 })
    issues.value = res.items || []
    issueLabels.value = issues.value.map((i) => `${i.issue_no} ${i.title}`)
    if (issues.value.length) issueIndex.value = 0
  } catch { /* ignore */ }
}

function chooseImage() {
  uni.chooseImage({ count: 9 - images.value.length, sizeType: ['compressed'], sourceType: ['camera', 'album'],
    success: (res) => { images.value = [...images.value, ...res.tempFilePaths].slice(0, 9) } })
}

async function submit() {
  if (issueIndex.value < 0) { uni.showToast({ title: '请选择工单', icon: 'none' }); return }
  if (!images.value.length) { uni.showToast({ title: '请至少拍摄一张成果照片', icon: 'none' }); return }
  const issue = issues.value[issueIndex.value]
  submitting.value = true
  try {
    let ok = 0
    for (const path of images.value) {
      try { await uploadAttachment(issue.id, path); ok++ } catch { /* continue */ }
    }
    if (remark.value) {
      try { await issueApi.process(issue.id, `【成果提交】${remark.value}（共 ${ok} 张照片）`) } catch { /* ignore */ }
    }
    uni.showToast({ title: `已上传 ${ok} 张照片`, icon: 'success' })
    setTimeout(() => uni.navigateBack(), 600)
  } catch { /* ignore */ } finally { submitting.value = false }
}

onShow(loadIssues)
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
.textarea { width: 100%; height: 160rpx; font-size: 28rpx; }
.images { display: flex; flex-wrap: wrap; gap: 16rpx; }
.img { width: 160rpx; height: 160rpx; border-radius: 12rpx; }
.img-wrap { position: relative; }
.img-del { position: absolute; top: -10rpx; right: -10rpx; width: 36rpx; height: 36rpx; line-height: 32rpx; text-align: center; background: #E05353; color: #fff; border-radius: 50%; font-size: 24rpx; }
.img-add { width: 160rpx; height: 160rpx; border: 2rpx dashed #C9CDD9; border-radius: 12rpx; display: flex; align-items: center; justify-content: center; font-size: 56rpx; color: #B0B5C3; }
.submit { margin-top: 32rpx; height: 96rpx; line-height: 96rpx; background: #6B5CE7; color: #fff; font-size: 30rpx; border-radius: 16rpx; }
.note { margin-top: 20rpx; font-size: 22rpx; color: #9AA0B0; line-height: 1.6; }
</style>
