<template>
  <template v-for="n in nodes" :key="n.code">
    <!-- 有子节点 = 文件夹（可展开，不限层级） -->
    <el-sub-menu v-if="n.children && n.children.length" :index="n.code + '-sub'">
      <template #title>
        <el-icon v-if="n.icon"><component :is="menuIcon(n.icon)" /></el-icon>
        <span>{{ label(n) }}</span>
      </template>
      <MenuNode :nodes="n.children" />
    </el-sub-menu>
    <!-- 叶子 = 可点击页面 -->
    <el-menu-item v-else :index="n.path">
      <el-icon v-if="n.icon"><component :is="menuIcon(n.icon)" /></el-icon>
      <span>{{ label(n) }}</span>
    </el-menu-item>
  </template>
</template>

<script setup lang="ts">
import { useAppStore } from '../stores/app'
import { menuIcon } from '../utils/menuIcons'
import { MENU_ITEM_AR } from '../i18n/menuAr'

// 递归自引用：Element Plus 的 el-sub-menu 天然支持无限级嵌套
defineOptions({ name: 'MenuNode' })
defineProps<{ nodes: any[] }>()

const appStore = useAppStore()

function label(n: any) {
  if (appStore.lang === 'ar') return MENU_ITEM_AR[n.code] || n.name_en || n.name
  return appStore.lang === 'zhCN' ? n.name : (n.name_en || n.name)
}
</script>
