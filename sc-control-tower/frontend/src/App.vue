<template>
  <el-config-provider :locale="elLocale">
    <router-view />
  </el-config-provider>
</template>

<script setup lang="ts">
import { computed, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import zhCn from 'element-plus/es/locale/lang/zh-cn'
import en from 'element-plus/es/locale/lang/en'
import ar from 'element-plus/es/locale/lang/ar'

const { locale } = useI18n()
// Element Plus 组件（分页器、空数据、日期选择器等）文案跟随语言切换
const elLocale = computed(() => {
  if (locale.value === 'ar') return ar
  if (locale.value === 'enUS') return en
  return zhCn
})

/**
 * 语言 -> 书写方向 / lang 属性。
 * 阿语（ar）切换为 RTL，其余为 LTR；写入 <html> 供全局 CSS 与浏览器排版使用。
 */
const dirOf = (v: string) => (v === 'ar' ? 'rtl' : 'ltr')
const htmlLangOf = (v: string) => (v === 'ar' ? 'ar' : v === 'enUS' ? 'en' : 'zh-CN')

watch(
  locale,
  (v) => {
    const el = document.documentElement
    el.setAttribute('dir', dirOf(v as string))
    el.setAttribute('lang', htmlLangOf(v as string))
  },
  { immediate: true },
)
</script>

<style>
</style>
