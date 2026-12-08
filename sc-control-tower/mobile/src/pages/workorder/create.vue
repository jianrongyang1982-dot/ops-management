<template>
  <view class="page">
    <view class="card">
      <view class="form-item">
        <text class="label">标题 <text class="required">*</text></text>
        <input v-model="form.title" class="input" placeholder="请输入问题标题" />
      </view>
      <view class="form-item">
        <text class="label">类型</text>
        <view class="radio-row">
          <view class="radio" :class="{ on: form.issue_type === 1 }" @tap="form.issue_type = 1">需求</view>
          <view class="radio" :class="{ on: form.issue_type === 2 }" @tap="form.issue_type = 2">BUG</view>
        </view>
      </view>
      <view class="form-item">
        <text class="label">模块</text>
        <input v-model="form.module" class="input" placeholder="如：库存管理" />
      </view>
      <view class="form-item">
        <text class="label">优先级</text>
        <view class="radio-row">
          <view v-for="p in priorities" :key="p.v" class="radio" :class="{ on: form.priority === p.v }" @tap="form.priority = p.v">{{ p.label }}</view>
        </view>
      </view>
      <view class="form-item">
        <text class="label">问题描述 <text class="required">*</text></text>
        <textarea v-model="form.description" class="textarea" placeholder="请详细描述问题" :maxlength="2000" />
      </view>
      <view class="form-item">
        <text class="label">附件图片</text>
        <view class="images">
          <view v-for="(img, i) in images" :key="i" class="img-wrap">
            <image :src="img" class="img" mode="aspectFill" @tap="previewImg(i)" />
            <text class="img-del" @tap="removeImg(i)">×</text>
          </view>
          <view class="img-add" @tap="chooseImage">+</view>
        </view>
      </view>
    </view>
    <button class="submit" :loading="submitting" :disabled="submitting" @tap="submit">提交申请</button>
  </view>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { issueApi, uploadAttachment } from '../../api'

const priorities = [
  { v: 1, label: '紧急' }, { v: 2, label: '高' }, { v: 3, label: '中' }, { v: 4, label: '低' },
]
const form = ref({ title: '', issue_type: 2, module: '', priority: 3, description: '' })
const images = ref<string[]>([])
const submitting = ref(false)

function chooseImage() {
  uni.chooseImage({
    count: 5 - images.value.length,
    sizeType: ['compressed'],
    sourceType: ['album', 'camera'],
    success: (res) => { images.value = [...images.value, ...res.tempFilePaths].slice(0, 5) },
  })
}
function previewImg(i: number) { uni.previewImage({ urls: images.value, current: i }) }
function removeImg(i: number) { images.value.splice(i, 1) }

async function submit() {
  if (!form.value.title.trim() || !form.value.description.trim()) {
    uni.showToast({ title: '请填写标题和问题描述', icon: 'none' }); return
  }
  submitting.value = true
  try {
    // 先创建工单（JSON），再逐张上传附件到该工单
    const res: any = await issueApi.create({
      title: form.value.title.trim(),
      description: form.value.description.trim(),
      issue_type: form.value.issue_type,
      module: form.value.module.trim() || '移动端',
      priority: form.value.priority,
    })
    const issueId = res.id
    if (issueId && images.value.length) {
      for (const path of images.value) {
        try { await uploadAttachment(issueId, path) } catch { /* 单张失败不影响建单 */ }
      }
    }
    uni.showToast({ title: '提交成功', icon: 'success' })
    setTimeout(() => uni.navigateBack(), 600)
  } catch { /* ignore */ } finally { submitting.value = false }
}
</script>

<style scoped>
.page { min-height: 100vh; background: #F4F5FA; padding: 24rpx 28rpx 60rpx; }
.card { background: #fff; border-radius: 20rpx; padding: 8rpx 28rpx; }
.form-item { padding: 24rpx 0; border-bottom: 2rpx solid #F2F3F8; }
.form-item:last-child { border-bottom: none; }
.label { display: block; font-size: 27rpx; color: #4B5060; margin-bottom: 16rpx; }
.required { color: #E05353; }
.input { width: 100%; font-size: 28rpx; color: #1F2330; }
.textarea { width: 100%; height: 200rpx; font-size: 28rpx; color: #1F2330; }
.radio-row { display: flex; gap: 16rpx; }
.radio { padding: 12rpx 32rpx; border-radius: 12rpx; background: #F4F5FA; color: #8A90A2; font-size: 26rpx; }
.radio.on { background: #EEEBFF; color: #6B5CE7; font-weight: 600; }
.images { display: flex; flex-wrap: wrap; gap: 16rpx; }
.img-wrap { position: relative; }
.img { width: 140rpx; height: 140rpx; border-radius: 12rpx; }
.img-del { position: absolute; top: -10rpx; right: -10rpx; width: 36rpx; height: 36rpx; line-height: 32rpx; text-align: center; background: #E05353; color: #fff; border-radius: 50%; font-size: 24rpx; }
.img-add { width: 140rpx; height: 140rpx; border: 2rpx dashed #C9CDD9; border-radius: 12rpx; display: flex; align-items: center; justify-content: center; font-size: 56rpx; color: #B0B5C3; }
.submit { margin-top: 32rpx; height: 96rpx; line-height: 96rpx; background: #6B5CE7; color: #fff; font-size: 30rpx; border-radius: 16rpx; }
</style>
