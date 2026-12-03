<template>
  <!--
    通用可折叠左侧面板：默认收起，宽度为 0，切换按钮悬浮在内容左边缘；展开时按钮浮在面板内。
    用法：
      <CollapsibleSidePanel v-model:open="open" :width="260">
        ...任意内容（树、筛选、列表等）...
      </CollapsibleSidePanel>
  -->
  <aside
    class="collapsible-side-panel"
    :class="{ 'is-open': open }"
    :style="{ '--panel-width': width + 'px' }"
  >
    <el-tooltip
      :content="open ? t('common.closeSidePanel') : t('common.openSidePanel')"
      placement="right"
    >
      <button
        type="button"
        class="panel-toggle"
        :title="open ? t('common.closeSidePanel') : t('common.openSidePanel')"
        :aria-label="open ? t('common.closeSidePanel') : t('common.openSidePanel')"
        @click="toggle"
      >
        <el-icon v-if="open"><ArrowLeft /></el-icon>
        <el-icon v-else><ArrowRight /></el-icon>
      </button>
    </el-tooltip>

    <div v-show="open" class="panel-content">
      <slot />
    </div>
  </aside>
</template>

<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import { ArrowLeft, ArrowRight } from '@element-plus/icons-vue'

/**
 * 通用可折叠侧栏，后续任何需要左侧面板的页面都可以直接复用。
 * - open: 是否展开，支持 v-model:open
 * - width: 展开时面板总宽度（切换按钮覆盖在面板内，不额外占位）
 */
const props = withDefaults(defineProps<{
  open?: boolean
  width?: number
}>(), {
  open: false,
  width: 260,
})

const emit = defineEmits<{
  'update:open': [value: boolean]
}>()

const { t } = useI18n()

function toggle() {
  emit('update:open', !props.open)
}
</script>

<style scoped>
.collapsible-side-panel {
  position: relative;
  flex-shrink: 0;
  width: 0;
  min-width: 0;
  height: 100%;
  overflow: visible;
  transition: width 0.18s ease, margin-right 0.18s ease;
}
.collapsible-side-panel.is-open {
  width: var(--panel-width);
  margin-right: 12px;
}
.panel-toggle {
  position: absolute;
  left: 0;
  top: 10px;
  z-index: 5;
  width: 18px;
  height: 28px;
  padding: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  border: 1px solid var(--fa-border, #e6e8ec);
  border-left: none;
  border-radius: 0 5px 5px 0;
  background: var(--fa-surface, #fff);
  color: var(--fa-text-2, #4b5563);
  cursor: pointer;
}
/* 展开时按钮浮在面板右上角，不占用额外宽度 */
.collapsible-side-panel.is-open .panel-toggle {
  left: auto;
  right: 4px;
  top: 4px;
  width: 24px;
  height: 24px;
  border: 1px solid var(--fa-border, #e6e8ec);
  border-radius: 4px;
}
.panel-toggle:hover {
  color: var(--el-color-primary);
  background: var(--fa-surface-2, #fafbfc);
}
.panel-content {
  width: 100%;
  height: 100%;
  overflow: hidden;
  border: 1px solid var(--fa-border, #e6e8ec);
  border-radius: var(--fa-radius-xs, 6px);
  background: var(--fa-surface, #fff);
}
</style>
