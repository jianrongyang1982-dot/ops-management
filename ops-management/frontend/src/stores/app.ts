import { defineStore } from 'pinia'
import { ref } from 'vue'

export type LangCode = 'zhCN' | 'enUS' | 'ar'
export type ThemeMode = 'light' | 'dark' | 'system'

/** 界面风格设置项 */
export interface UiSettings {
  theme: ThemeMode            // 主题风格：light/dark/system
  menuLayout: string          // 菜单布局：vertical/horizontal/mix/double
  menuStyle: string           // 菜单风格
  boxStyle: string            // 盒子样式：border/shadow
  containerWidth: string      // 容器宽度：full/fixed
  componentSize: string       // 组件尺寸：large/default/small
  menuWidth: number           // 菜单宽度(px)
  radius: number              // 自定义圆角(px)
  showTags: boolean           // 多标签栏
  showBreadcrumb: boolean     // 全局面包屑导航
  showFold: boolean           // 折叠按钮
  showRefresh: boolean        // 重载按钮
  showSearch: boolean         // 全局菜单搜索
  showFullscreen: boolean     // 全屏切换
  showNotification: boolean   // 通知入口
  showLanguage: boolean       // 多语言
  showProgress: boolean       // 顶部进度条
  showLogo: boolean           // Logo 与系统标题
  weakMode: boolean           // 色弱模式
  grayMode: boolean           // 灰色模式
  watermark: boolean          // 全局水印
  guide: boolean              // 新手引导
  aiAssistant: boolean        // AI 助手入口
  tabStyle: string            // 标签页风格
  pageAnimation: string       // 页面切换动画
}

const DEFAULT_SETTINGS: UiSettings = {
  theme: 'light',
  menuLayout: 'vertical',
  menuStyle: 'vertical',
  boxStyle: 'border',
  containerWidth: 'full',
  componentSize: 'default',
  menuWidth: 210,
  radius: 6,
  showTags: true,
  showBreadcrumb: true,
  showFold: true,
  showRefresh: true,
  showSearch: true,
  showFullscreen: true,
  showNotification: true,
  showLanguage: true,
  showProgress: false,
  showLogo: true,
  weakMode: false,
  grayMode: false,
  watermark: false,
  guide: false,
  aiAssistant: false,
  tabStyle: 'card',
  pageAnimation: 'none',
}

function loadSettings(): UiSettings {
  try {
    const raw = localStorage.getItem('uiSettings')
    if (raw) return { ...DEFAULT_SETTINGS, ...JSON.parse(raw) }
  } catch { /* ignore */ }
  return { ...DEFAULT_SETTINGS }
}

/** 全局界面偏好：语言、主题、侧边栏折叠、主题色、界面风格设置。 */
export const useAppStore = defineStore('app', () => {
  const lang = ref<LangCode>((localStorage.getItem('lang') as LangCode) || 'zhCN')
  const theme = ref<'light' | 'dark'>((localStorage.getItem('theme') as 'light' | 'dark') || 'light')
  const sidebarCollapsed = ref(false)
  const primaryColor = ref(localStorage.getItem('primaryColor') || '#409eff')
  const settings = ref<UiSettings>(loadSettings())

  /**
   * 当前显示的菜单路径（如 /inventory/in-transit）。
   *
   * 地址栏固定为 #/page，菜单切换不走路由，所以需要一个共享状态告诉
   * 各业务页面「我现在是哪个菜单」——ReportQuery 用它推导报表编码就是典型场景。
   */
  const activePath = ref<string>('/page')

  function setActivePath(path: string) {
    activePath.value = path || '/page'
  }

  function setLang(value: LangCode) {
    lang.value = value
    localStorage.setItem('lang', value)
  }

  function setTheme(value: 'light' | 'dark') {
    theme.value = value
    localStorage.setItem('theme', value)
    document.documentElement.classList.toggle('dark', value === 'dark')
  }

  /** 依据 settings.theme 解析出实际明暗模式（system 跟随系统） */
  function resolveThemeMode(): 'light' | 'dark' {
    const m = settings.value.theme
    if (m === 'system') {
      return window.matchMedia?.('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'
    }
    return m
  }

  function toggleSidebar() {
    sidebarCollapsed.value = !sidebarCollapsed.value
  }

  function setPrimaryColor(value: string) {
    primaryColor.value = value
    localStorage.setItem('primaryColor', value)
    document.documentElement.style.setProperty('--el-color-primary', value)
  }

  function saveSettings(next: UiSettings) {
    settings.value = { ...next }
    localStorage.setItem('uiSettings', JSON.stringify(settings.value))
    // 主题风格同步到实际明暗
    setTheme(resolveThemeMode())
    applyPreferences()
  }

  function applyPreferences() {
    const s = settings.value
    const root = document.documentElement
    root.classList.toggle('dark', theme.value === 'dark')
    root.style.setProperty('--el-color-primary', primaryColor.value)
    root.style.setProperty('--app-radius', `${s.radius}px`)
    root.style.setProperty('--app-menu-width', `${s.menuWidth}px`)
    root.classList.toggle('ui-gray', s.grayMode)
    root.classList.toggle('ui-weak', s.weakMode)
    root.classList.toggle('ui-shadow', s.boxStyle === 'shadow')
    root.classList.toggle('ui-bordered', s.boxStyle === 'border')
    root.classList.toggle('ui-container-fixed', s.containerWidth === 'fixed')
  }

  return {
    lang, theme, sidebarCollapsed, primaryColor, settings,
    activePath, setActivePath,
    setLang, setTheme, resolveThemeMode, toggleSidebar, setPrimaryColor,
    saveSettings, applyPreferences,
  }
})
