<template>
  <view class="page">
    <view class="list">
      <view v-for="r in reports" :key="r.code" class="row" :class="{ disabled: !r.ready }" @tap="open(r)">
        <view class="row-main">
          <text class="title">{{ r.name }}</text>
          <text class="tip">{{ r.ready ? (r.tip || '点击查看数据') : 'SQL 待配置' }}</text>
        </view>
        <text class="arrow">›</text>
      </view>
    </view>
    <view v-if="!reports.length && !loading" class="empty">暂无可用报表</view>
  </view>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { onLoad, onShow } from '@dcloudio/uni-app'
import { reportApi } from '../../api'

const reports = ref<any[]>([])
const loading = ref(false)
const mineOnly = ref(false)

function open(r: any) {
  if (!r.ready) { uni.showToast({ title: '该报表暂未配置', icon: 'none' }); return }
  uni.navigateTo({ url: `/pages/report/view?code=${r.code}&name=${encodeURIComponent(r.name)}` })
}

async function load() {
  loading.value = true
  try {
    const res: any = await reportApi.configs('zhCN')
    let list = res.items || []
    if (mineOnly.value) list = list.filter((r: any) => r.ready).slice(0, 5)
    reports.value = list
  } catch { /* ignore */ } finally { loading.value = false }
}

onLoad((opt: any) => { mineOnly.value = opt?.mine === '1' })
onShow(load)
</script>

<style scoped>
.page { min-height: 100vh; background: #F4F5FA; }
.list { padding: 20rpx 28rpx; }
.row { display: flex; align-items: center; background: #fff; border-radius: 18rpx; padding: 28rpx; margin-bottom: 16rpx; }
.row.disabled { opacity: 0.55; }
.row-main { flex: 1; }
.title { display: block; font-size: 29rpx; font-weight: 600; color: #1F2330; }
.tip { display: block; font-size: 23rpx; color: #9AA0B0; margin-top: 8rpx; }
.arrow { color: #C4C8D4; font-size: 32rpx; }
.empty { text-align: center; color: #B0B5C3; padding: 160rpx 0; font-size: 26rpx; }
</style>
