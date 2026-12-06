<template>
  <view class="page">
    <view class="brand">
      <view class="logo"><text>F</text></view>
      <text class="name">运营管理系统</text>
      <text class="version">版本 1.0.0</text>
    </view>
    <view class="card">
      <view class="row"><text>系统名称</text><text>运营管理系统移动端</text></view>
      <view class="row"><text>技术支持</text><text>IT 部门</text></view>
      <view class="row"><text>数据服务</text><text>企业 ERP / WMS</text></view>
    </view>
    <view class="copyright">© 2026 运营管理系统</view>
  </view>
</template>

<script setup lang="ts"></script>

<style scoped>
.page { min-height: 100vh; background: #F4F5FA; padding: 60rpx 28rpx; }
.brand { display: flex; flex-direction: column; align-items: center; }
.logo { width: 128rpx; height: 128rpx; border-radius: 32rpx; background: linear-gradient(145deg, #A99DF8, #6B5CE7); display: flex; align-items: center; justify-content: center; }
.logo text { color: #fff; font-size: 64rpx; font-weight: 800; }
.name { margin-top: 24rpx; font-size: 34rpx; font-weight: 700; color: #1F2330; }
.version { margin-top: 8rpx; font-size: 24rpx; color: #9AA0B0; }
.card { margin-top: 60rpx; background: #fff; border-radius: 20rpx; padding: 8rpx 28rpx; }
.row { display: flex; justify-content: space-between; min-height: 96rpx; align-items: center; border-bottom: 2rpx solid #F2F3F8; font-size: 27rpx; }
.row:last-child { border-bottom: none; }
.row text:first-child { color: #9AA0B0; }
.row text:last-child { color: #1F2330; }
.copyright { text-align: center; margin-top: 80rpx; font-size: 22rpx; color: #B0B5C3; }
</style>
