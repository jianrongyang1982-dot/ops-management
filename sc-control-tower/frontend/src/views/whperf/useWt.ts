/**
 * whperf 轻量双语（zh/en）助手。
 * 不依赖全局 i18n 词典，页面内直接 wt('中文','English')，避免大词典漏键。
 * 阿拉伯语等其它语言回退到英文。
 */
import { computed } from 'vue'
import { useAppStore } from '../../stores/app'

export function useWt() {
  const appStore = useAppStore()
  const isZh = computed(() => appStore.lang === 'zhCN')
  const wt = (zh: string, en: string) => (isZh.value ? zh : en)
  return { wt, isZh }
}
