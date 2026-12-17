<template>
  <div class="list-page settings-page">
    <div class="notice-bar">
      <el-icon><InfoFilled /></el-icon>
      <span>{{ t('settings.tip') }}</span>
    </div>

    <div class="settings-grid">
      <!-- 主题风格 -->
      <div class="table-card setting-card">
        <div class="setting-card-title">{{ t('settings.themeStyle') }}</div>
        <div class="theme-options">
          <div v-for="o in themeOptions" :key="o.value" class="theme-option"
            :class="{ active: form.theme === o.value }" @click="form.theme = o.value as any">
            <div class="theme-preview" :class="'tp-' + o.value">
              <div class="tp-side"></div>
              <div class="tp-main"><div class="tp-header"></div><div class="tp-body"></div></div>
            </div>
            <span>{{ o.label }}</span>
            <el-icon v-if="form.theme === o.value" class="opt-check"><CircleCheckFilled /></el-icon>
          </div>
        </div>
      </div>

      <!-- 菜单布局 -->
      <div class="table-card setting-card">
        <div class="setting-card-title">{{ t('settings.menuLayout') }}</div>
        <div class="layout-options">
          <div v-for="o in layoutOptions" :key="o.value" class="layout-option"
            :class="{ active: form.menuLayout === o.value }" @click="form.menuLayout = o.value; form.menuStyle = o.value">
            <div class="layout-preview" :class="'lp-' + o.value">
              <div class="lp-bar"></div><div class="lp-side"></div><div class="lp-main"></div>
            </div>
            <span>{{ o.label }}</span>
          </div>
        </div>
      </div>

      <!-- 系统主题色 -->
      <div class="table-card setting-card">
        <div class="setting-card-title">{{ t('settings.primaryColor') }}</div>
        <div class="color-options">
          <el-tooltip v-for="c in presetColors" :key="c.value" :content="c.label" placement="top">
            <span class="color-dot" :style="{ background: c.value }"
              :class="{ active: primaryColor === c.value }" @click="pickColor(c.value)">
              <el-icon v-if="primaryColor === c.value"><Check /></el-icon>
            </span>
          </el-tooltip>
          <el-color-picker v-model="customColor" @change="pickColor" />
        </div>
      </div>

      <!-- 盒子样式 -->
      <div class="table-card setting-card">
        <div class="setting-card-title">{{ t('settings.boxStyle') }}</div>
        <el-radio-group v-model="form.boxStyle">
          <el-radio-button value="border">{{ t('settings.border') }}</el-radio-button>
          <el-radio-button value="shadow">{{ t('settings.shadow') }}</el-radio-button>
        </el-radio-group>
      </div>

      <!-- 容器宽度 -->
      <div class="table-card setting-card">
        <div class="setting-card-title">{{ t('settings.containerWidth') }}</div>
        <el-radio-group v-model="form.containerWidth">
          <el-radio-button value="full">{{ t('settings.full') }}</el-radio-button>
          <el-radio-button value="fixed">{{ t('settings.fixed') }}</el-radio-button>
        </el-radio-group>
      </div>

      <!-- 尺寸与圆角 -->
      <div class="table-card setting-card">
        <div class="setting-card-title">{{ t('settings.sizeRadius') }}</div>
        <div class="setting-row">
          <span class="setting-row-label">{{ t('settings.componentSize') }}</span>
          <el-radio-group v-model="form.componentSize">
            <el-radio-button value="large">{{ t('settings.large') }}</el-radio-button>
            <el-radio-button value="default">{{ t('settings.default') }}</el-radio-button>
            <el-radio-button value="small">{{ t('settings.small') }}</el-radio-button>
          </el-radio-group>
        </div>
        <div class="setting-row">
          <span class="setting-row-label">{{ t('settings.menuWidth') }}</span>
          <el-input-number v-model="form.menuWidth" :min="160" :max="300" :step="10" />
        </div>
        <div class="setting-row">
          <span class="setting-row-label">{{ t('settings.radius') }}</span>
          <el-slider v-model="form.radius" :min="0" :max="16" style="width:180px" />
        </div>
      </div>

      <!-- 基础配置 -->
      <div class="table-card setting-card setting-card-wide">
        <div class="setting-card-title">{{ t('settings.basicConfig') }}</div>
        <div class="switch-grid">
          <div v-for="item in switchItems" :key="item.key" class="switch-item">
            <div class="switch-item-label">{{ t(item.i18n) }}</div>
            <el-switch v-model="(form as any)[item.key]" />
          </div>
        </div>
        <div class="setting-row" style="margin-top:16px">
          <span class="setting-row-label">{{ t('settings.tabStyle') }}</span>
          <el-radio-group v-model="form.tabStyle">
            <el-radio-button value="card">{{ t('settings.tabCard') }}</el-radio-button>
            <el-radio-button value="line">{{ t('settings.tabLine') }}</el-radio-button>
          </el-radio-group>
          <span class="setting-row-label" style="margin-left:24px">{{ t('settings.pageAnimation') }}</span>
          <el-select v-model="form.pageAnimation" style="width:140px">
            <el-option :label="t('settings.animNone')" value="none" />
            <el-option :label="t('settings.animFade')" value="fade" />
            <el-option :label="t('settings.animSlide')" value="slide" />
          </el-select>
        </div>
      </div>
    </div>

    <div class="settings-footer">
      <el-button class="footer-back" @click="exitSettings"><el-icon><Back /></el-icon> {{ t('settings.back') }}</el-button>
      <el-button @click="resetSettings"><el-icon><RefreshRight /></el-icon> {{ t('settings.reset') }}</el-button>
      <el-button type="primary" :loading="saving" @click="save"><el-icon><Check /></el-icon> {{ t('settings.save') }}</el-button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage } from 'element-plus'
import { InfoFilled, CircleCheckFilled, Check, RefreshRight, Back } from '@element-plus/icons-vue'
import { useAppStore, type UiSettings } from '../../stores/app'
import { navigate } from '../../utils/navigate'
import { HOME_PATH } from '../../utils/views'

const { t } = useI18n()
const appStore = useAppStore()

const DEFAULT: UiSettings = {
  theme: 'light', menuLayout: 'vertical', menuStyle: 'vertical', boxStyle: 'border',
  containerWidth: 'full', componentSize: 'default', menuWidth: 210, radius: 6,
  showTags: true, showBreadcrumb: true, showFold: true, showRefresh: true,
  showSearch: true, showFullscreen: true, showNotification: true, showLanguage: true,
  showProgress: false, showLogo: true, weakMode: false, grayMode: false,
  watermark: false, guide: false, aiAssistant: false, tabStyle: 'card', pageAnimation: 'none',
}

const form = ref<UiSettings>({ ...DEFAULT })
const saving = ref(false)
const customColor = ref('#409eff')
const primaryColor = computed(() => appStore.primaryColor)

const themeOptions = [
  { value: 'light', label: '浅色' },
  { value: 'dark', label: '深色' },
  { value: 'system', label: '系统' },
]
const layoutOptions = [
  { value: 'vertical', label: '垂直' },
  { value: 'horizontal', label: '水平' },
  { value: 'mix', label: '混合' },
  { value: 'double', label: '双列' },
]
const presetColors = [
  { value: '#409eff', label: '默认蓝' },
  { value: '#0bbd87', label: '薄荷绿' },
  { value: '#67c23a', label: '青草绿' },
  { value: '#e6a23c', label: '活力橙' },
  { value: '#f56c6c', label: '热情红' },
  { value: '#909399', label: '高级灰' },
  { value: '#722ed1', label: '优雅紫' },
]

const switchItems = [
  { key: 'showTags', i18n: 'settings.sShowTags' },
  { key: 'showBreadcrumb', i18n: 'settings.sBreadcrumb' },
  { key: 'showFold', i18n: 'settings.sFold' },
  { key: 'showRefresh', i18n: 'settings.sRefresh' },
  { key: 'showSearch', i18n: 'settings.sSearch' },
  { key: 'showFullscreen', i18n: 'settings.sFullscreen' },
  { key: 'showNotification', i18n: 'settings.sNotification' },
  { key: 'showLanguage', i18n: 'settings.sLanguage' },
  { key: 'showProgress', i18n: 'settings.sProgress' },
  { key: 'showLogo', i18n: 'settings.sLogo' },
  { key: 'weakMode', i18n: 'settings.sWeak' },
  { key: 'grayMode', i18n: 'settings.sGray' },
  { key: 'watermark', i18n: 'settings.sWatermark' },
  { key: 'guide', i18n: 'settings.sGuide' },
  { key: 'aiAssistant', i18n: 'settings.sAI' },
]

function pickColor(value: string) {
  if (!value) return
  appStore.setPrimaryColor(value)
  customColor.value = value
}

function resetSettings() {
  form.value = { ...DEFAULT }
  pickColor('#409eff')
}

function save() {
  saving.value = true
  try {
    appStore.saveSettings({ ...form.value })
    ElMessage.success(t('settings.saved'))
  } finally {
    saving.value = false
  }
}

/** 返回进入设置前的页面；无记录则回首页 */
function exitSettings() {
  let back = ''
  try { back = sessionStorage.getItem('settingsReturnPath') || '' } catch { back = '' }
  navigate(back && !back.includes('system/settings') ? back : HOME_PATH)
}

onMounted(() => {
  form.value = { ...DEFAULT, ...appStore.settings }
  customColor.value = appStore.primaryColor
})
</script>

<style scoped>
.settings-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 16px; }
.setting-card { padding: 18px; }
.setting-card-wide { grid-column: 1 / -1; }
.setting-card-title { font-size: 14px; font-weight: 600; color: #303133; margin-bottom: 16px; }
.theme-options, .layout-options { display: flex; gap: 16px; flex-wrap: wrap; }
.theme-option, .layout-option {
  width: 96px; cursor: pointer; text-align: center; font-size: 12px; color: #606266; position: relative;
}
.theme-option.active, .layout-option.active { color: var(--el-color-primary); font-weight: 600; }
.opt-check { position: absolute; top: -6px; right: 2px; color: var(--el-color-primary); font-size: 16px; }
.theme-preview { height: 58px; border: 1px solid #dcdfe6; border-radius: 4px; display: flex; overflow: hidden; margin-bottom: 6px; }
.theme-option.active .theme-preview { border-color: var(--el-color-primary); }
.tp-side { width: 26px; background: #f0f2f5; }
.tp-main { flex: 1; display: flex; flex-direction: column; }
.tp-header { height: 12px; background: #e6e8eb; }
.tp-body { flex: 1; background: #fff; }
.tp-dark .tp-side { background: #1f2023; }
.tp-dark .tp-header { background: #2b2d31; }
.tp-dark .tp-body { background: #303133; }
.tp-system .tp-side { background: linear-gradient(90deg, #f0f2f5 50%, #1f2023 50%); }
.tp-system .tp-header { background: linear-gradient(90deg, #e6e8eb 50%, #2b2d31 50%); }
.tp-system .tp-body { background: linear-gradient(90deg, #fff 50%, #303133 50%); }
.layout-preview { height: 52px; border: 1px solid #dcdfe6; border-radius: 4px; position: relative; overflow: hidden; margin-bottom: 6px; background: #fafafa; }
.layout-option.active .layout-preview { border-color: var(--el-color-primary); }
.lp-bar { position: absolute; top: 0; left: 0; right: 0; height: 10px; background: var(--el-color-primary); opacity: .75; }
.lp-side { position: absolute; top: 10px; left: 0; bottom: 0; width: 22px; background: #d9dde3; }
.lp-main { position: absolute; top: 10px; left: 22px; right: 0; bottom: 0; background: #fff; }
.lp-horizontal .lp-side { display: none; }
.lp-horizontal .lp-main { left: 0; }
.lp-horizontal .lp-bar { height: 18px; }
.lp-horizontal .lp-main { top: 18px; }
.lp-mix .lp-side { background: var(--el-color-primary); opacity: .55; }
.lp-double .lp-side { width: 14px; border-right: 1px solid #c0c4cc; }
.lp-double .lp-main { left: 14px; }
.color-options { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }
.color-dot { width: 28px; height: 28px; border-radius: 50%; display: inline-flex; align-items: center; justify-content: center; cursor: pointer; color: #fff; font-size: 14px; border: 2px solid transparent; }
.color-dot.active { border-color: #303133; box-shadow: 0 0 0 2px #fff inset; }
.setting-row { display: flex; align-items: center; margin-bottom: 14px; gap: 8px; flex-wrap: wrap; }
.setting-row-label { font-size: 13px; color: #606266; min-width: 80px; }
.switch-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px 20px; }
.switch-item { display: flex; align-items: center; justify-content: space-between; padding: 8px 10px; border: 1px solid #ebeef5; border-radius: 4px; }
.switch-item-label { font-size: 13px; color: #606266; }
.settings-footer { display: flex; justify-content: flex-end; gap: 12px; margin-top: 16px; padding: 16px; background: #fff; border-radius: 4px; }
.settings-footer .footer-back { margin-right: auto; }
</style>
