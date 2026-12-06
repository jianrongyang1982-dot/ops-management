<script setup lang="ts">
import { onLaunch } from '@dcloudio/uni-app'
import { useAuthStore } from './stores/auth'
import { checkAppUpdate } from './utils/appUpdate'

onLaunch(() => {
  const auth = useAuthStore()
  auth.restore()
  // App 端启动时静默检查版本；H5 / 小程序端为空操作
  checkAppUpdate(true)
})
</script>

<style>
/* 全局样式：沿用截图中的紫色主题 + 浅灰背景 */
page {
  background: #F4F5FA;
  color: #1F2330;
  font-family: -apple-system, BlinkMacSystemFont, 'Helvetica Neue', 'PingFang SC', 'Microsoft YaHei', sans-serif;
  font-size: 28rpx;
  --u-primary: #6B5CE7;
  --u-primary-dark: #5748D6;
  --u-ink: #1F2330;
  --u-muted: #8A90A2;
  --u-card: #FFFFFF;
  --u-border: #EEF0F6;
}
view, text, input, button { box-sizing: border-box; }
button::after { border: none; }
</style>
