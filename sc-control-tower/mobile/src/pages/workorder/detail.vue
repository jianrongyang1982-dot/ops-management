<template>
  <view class="page">
    <view v-if="detail.id">
      <!-- 基本信息 -->
      <view class="card">
        <view class="head">
          <text class="no">{{ detail.issue_no }}</text>
          <text class="status" :class="'s' + detail.status">{{ detail.status_name }}</text>
        </view>
        <text class="title">{{ detail.title }}</text>
        <view class="meta">
          <text>提交人：{{ detail.reporter_name || detail.reporter }}</text>
          <text>处理人：{{ detail.assignee_name || '未指派' }}</text>
          <text>创建时间：{{ fmt(detail.created_time) }}</text>
        </view>
        <view class="desc">{{ detail.description }}</view>
      </view>

      <!-- 附件 -->
      <view class="card" v-if="detail.attachments && detail.attachments.length">
        <view class="card-head"><text class="card-title">附件（{{ detail.attachments.length }}）</text></view>
        <view v-for="a in detail.attachments" :key="a.id" class="attach">
          <text>📎 {{ a.file_name }}</text>
          <text class="attach-btn" @tap="preview(a.id)">预览</text>
        </view>
      </view>

      <!-- 处理记录 -->
      <view class="card" v-if="detail.logs && detail.logs.length">
        <view class="card-head"><text class="card-title">处理记录</text></view>
        <view v-for="(l, i) in detail.logs" :key="i" class="log">
          <view class="log-dot"></view>
          <view class="log-body">
            <text class="log-action">{{ l.action_name }} · {{ l.operator_name }}</text>
            <text class="log-content">{{ l.content }}</text>
            <text class="log-time">{{ fmt(l.created_time) }}</text>
          </view>
        </view>
      </view>

      <!-- 操作按钮 -->
      <view class="actions" v-if="canStart || canProcess || canVerify || canCancel">
        <button v-if="canStart" class="btn primary" @tap="doAction('start')">接手处理</button>
        <button v-if="canProcess" class="btn primary" @tap="doProcess">提交结果</button>
        <button v-if="canVerify" class="btn primary" @tap="doVerify(true)">验收通过</button>
        <button v-if="canVerify" class="btn warn" @tap="doVerify(false)">退回重处理</button>
        <button v-if="canCancel" class="btn plain" @tap="doCancel">撤回申请</button>
      </view>
    </view>
    <view v-else class="empty">加载中…</view>
  </view>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { onLoad } from '@dcloudio/uni-app'
import { issueApi } from '../../api'
import { useAuthStore } from '../../stores/auth'

const auth = useAuthStore()
const detail = ref<any>({})
const myRole = ref<any>({})

const canStart = computed(() => detail.value.status === 2 && detail.value.assignee === auth.user?.usercode)
const canProcess = computed(() => detail.value.status === 3 && detail.value.assignee === auth.user?.usercode)
const canVerify = computed(() => detail.value.status === 4 && detail.value.reporter === auth.user?.usercode)
const canCancel = computed(() => [1, 2].includes(detail.value.status) && detail.value.reporter === auth.user?.usercode)

function fmt(v: string) { return v ? String(v).slice(0, 16) : '' }

async function load(id: number) {
  try {
    const [d, r] = await Promise.all([
      issueApi.detail(id),
      issueApi.myRole().catch(() => ({})),
    ])
    detail.value = d
    myRole.value = r
  } catch { /* ignore */ }
}

async function doAction(action: string) {
  try {
    await issueApi.start(detail.value.id)
    uni.showToast({ title: '已接手', icon: 'success' })
    await load(detail.value.id)
  } catch { /* ignore */ }
}

function doProcess() {
  uni.showModal({
    title: '提交处理结果',
    editable: true,
    placeholderText: '请输入处理说明',
    success: async (res) => {
      if (res.confirm && res.content) {
        try { await issueApi.process(detail.value.id, res.content); uni.showToast({ title: '已提交', icon: 'success' }); await load(detail.value.id) } catch { /* ignore */ }
      }
    },
  })
}

function doVerify(passed: boolean) {
  uni.showModal({
    title: passed ? '验收通过' : '退回重处理',
    editable: true,
    placeholderText: '备注（可选）',
    success: async (res) => {
      if (res.confirm) {
        try { await issueApi.verify(detail.value.id, passed, res.content || ''); uni.showToast({ title: '操作成功', icon: 'success' }); await load(detail.value.id) } catch { /* ignore */ }
      }
    },
  })
}

function doCancel() {
  uni.showModal({
    title: '撤回申请',
    editable: true,
    placeholderText: '撤回原因（可选）',
    success: async (res) => {
      if (res.confirm) {
        try { await issueApi.cancel(detail.value.id, res.content || ''); uni.showToast({ title: '已撤回', icon: 'success' }); await load(detail.value.id) } catch { /* ignore */ }
      }
    },
  })
}

function preview(id: number) {
  uni.showToast({ title: '附件预览请在 PC 端查看', icon: 'none' })
}

onLoad((opt: any) => { if (opt?.id) load(Number(opt.id)) })
</script>

<style scoped>
.page { min-height: 100vh; background: #F4F5FA; padding: 24rpx 28rpx 40rpx; }
.card { background: #fff; border-radius: 20rpx; padding: 28rpx; margin-bottom: 20rpx; }
.head { display: flex; align-items: center; justify-content: space-between; }
.no { font-size: 24rpx; color: #9AA0B0; }
.status { font-size: 22rpx; padding: 4rpx 16rpx; border-radius: 20rpx; background: #F0F1F6; color: #8A90A2; }
.s1, .s2 { background: #FFF3E6; color: #E89B3C; } .s3 { background: #E8F2FF; color: #4A90E2; }
.s4 { background: #EEEBFF; color: #6B5CE7; } .s5 { background: #E8F7F1; color: #3BAE82; }
.title { display: block; font-size: 32rpx; font-weight: 700; color: #1F2330; margin-top: 16rpx; }
.meta { display: flex; flex-direction: column; gap: 8rpx; margin-top: 20rpx; }
.meta text { font-size: 25rpx; color: #8A90A2; }
.desc { margin-top: 20rpx; padding-top: 20rpx; border-top: 2rpx solid #F2F3F8; font-size: 27rpx; color: #4B5060; line-height: 1.6; }
.card-head { margin-bottom: 16rpx; }
.card-title { font-size: 28rpx; font-weight: 700; color: #1F2330; }
.attach { display: flex; align-items: center; justify-content: space-between; padding: 16rpx 0; border-bottom: 2rpx solid #F2F3F8; font-size: 26rpx; color: #4B5060; }
.attach-btn { color: #6B5CE7; font-size: 24rpx; }
.log { display: flex; margin-bottom: 20rpx; }
.log-dot { width: 16rpx; height: 16rpx; border-radius: 50%; background: #6B5CE7; margin-top: 10rpx; margin-right: 20rpx; flex-shrink: 0; }
.log-body { flex: 1; display: flex; flex-direction: column; }
.log-action { font-size: 26rpx; color: #343949; font-weight: 600; }
.log-content { font-size: 25rpx; color: #6B7280; margin-top: 6rpx; }
.log-time { font-size: 22rpx; color: #B0B5C3; margin-top: 6rpx; }
.actions { display: flex; flex-direction: column; gap: 16rpx; padding: 20rpx 0; }
.btn { height: 88rpx; line-height: 88rpx; border-radius: 14rpx; font-size: 28rpx; }
.primary { background: #6B5CE7; color: #fff; }
.warn { background: #FFF3E6; color: #E89B3C; }
.plain { background: #fff; color: #8A90A2; border: 2rpx solid #E8EAF2; }
.empty { text-align: center; color: #B0B5C3; padding: 120rpx 0; }
</style>
