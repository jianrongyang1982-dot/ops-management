<template>
  <div class="layout" :class="['layout-' + layoutMode, { 'sidebar-collapsed': appStore.sidebarCollapsed }]">
    <aside class="sidebar" v-if="layoutMode !== 'horizontal'">
      <!-- 点击 Logo：收起所有已展开的菜单分组（见 collapseAllGroups） -->
      <div class="sidebar-logo" v-if="ui.showLogo" @click="collapseAllGroups"
           :title="t('home.collapseMenus')">
        <img :src="westlakeLogo" alt="WEST LAKE" class="logo-img" :class="{ collapsed: appStore.sidebarCollapsed }" />
      </div>
      <div v-loading="menuLoading" class="sidebar-menu">
        <!-- 垂直布局：完整树形菜单。注意不能加 router 属性：那会推路由改地址 -->
        <el-menu
          v-if="layoutMode === 'vertical'"
          ref="menuRef"
          :default-active="activeMenu"
          :default-openeds="openGroups"
          :collapse="appStore.sidebarCollapsed"
          :collapse-transition="false"
          @select="onMenuSelect"
          background-color="transparent"
          :text-color="appStore.theme === 'dark' ? '#cfd3dc' : '#4d5057'"
          active-text-color="var(--el-color-primary)"
        >
          <el-sub-menu v-for="g in menuGroups" :key="g.code" :index="g.code + '-group'">
            <template #title>
              <el-icon><component :is="menuIcon(g.menus[0]?.icon)" /></el-icon><span>{{ groupName(g) }}</span>
            </template>
            <MenuNode :nodes="g.menus" />
          </el-sub-menu>
          <el-menu-item v-for="m in flatMenus" :key="m.code" :index="m.path">
            <el-icon><component :is="menuIcon(m.icon)" /></el-icon><span>{{ menuName(m) }}</span>
          </el-menu-item>
        </el-menu>

        <!-- 混合布局侧边：仅当前分组的子菜单 -->
        <el-menu
          v-else-if="layoutMode === 'mix'"
          :default-active="activeMenu"
          :collapse="appStore.sidebarCollapsed"
          :collapse-transition="false"
          @select="onMenuSelect"
          background-color="transparent"
          :text-color="appStore.theme === 'dark' ? '#cfd3dc' : '#4d5057'"
          active-text-color="var(--el-color-primary)"
        >
          <MenuNode :nodes="currentGroupMenus" />
        </el-menu>

        <!-- 双列布局：左侧分组 + 右侧该分组菜单 -->
        <div v-else-if="layoutMode === 'double'" class="dual-menu">
          <div class="dual-groups">
            <button v-for="g in menuGroups" :key="g.code"
              class="dual-group" :class="{ active: activeGroup === g.code }"
              @click="activeGroup = g.code">
              <el-icon><component :is="menuIcon(g.menus[0]?.icon)" /></el-icon>
              <span>{{ groupName(g) }}</span>
            </button>
          </div>
          <div class="dual-children">
            <template v-if="currentGroupLeaves.length">
              <div v-for="m in currentGroupLeaves" :key="m.code"
                class="dual-child" :class="{ active: activePath === m.path }"
                @click="goPage(m.path)">
                <el-icon><component :is="menuIcon(m.icon)" /></el-icon><span>{{ menuName(m) }}</span>
              </div>
            </template>
            <div v-else class="dual-child flat" v-for="m in flatMenus" :key="m.code"
              :class="{ active: activePath === m.path }" @click="goPage(m.path)">
              <el-icon><component :is="menuIcon(m.icon)" /></el-icon><span>{{ menuName(m) }}</span>
            </div>
          </div>
        </div>
      </div>
    </aside>

    <div class="main-area">
      <!-- 水平布局：顶部横向菜单 -->
      <div v-if="layoutMode === 'horizontal'" class="top-menu">
        <div v-if="ui.showLogo" class="top-menu-logo">
          <img :src="westlakeLogo" alt="WEST LAKE" class="logo-img" />
        </div>
        <el-menu
          class="top-el-menu" mode="horizontal" :default-active="activeMenu"
          @select="onMenuSelect" background-color="transparent"
          :text-color="appStore.theme === 'dark' ? '#cfd3dc' : '#4d5057'"
          active-text-color="var(--el-color-primary)"
        >
          <el-menu-item :index="HOME_PATH">{{ t('home.homeTab') }}</el-menu-item>
          <el-sub-menu v-for="g in menuGroups" :key="g.code" :index="g.code + '-group'">
            <template #title>{{ groupName(g) }}</template>
            <MenuNode :nodes="g.menus" />
          </el-sub-menu>
          <el-menu-item v-for="m in flatMenus" :key="m.code" :index="m.path">{{ menuName(m) }}</el-menu-item>
        </el-menu>
      </div>

      <!-- 混合布局：顶部分组菜单（点击切换侧边子菜单） -->
      <div v-else-if="layoutMode === 'mix'" class="top-menu">
        <div v-if="ui.showLogo" class="top-menu-logo">
          <img :src="westlakeLogo" alt="WEST LAKE" class="logo-img" />
        </div>
        <div class="mix-groups">
          <button v-for="g in allMenuGroups" :key="g.code"
            class="mix-group" :class="{ active: activeGroup === g.code }"
            @click="onMixGroupClick(g)">
            <el-icon><component :is="menuIcon(g.menus[0]?.icon)" /></el-icon><span>{{ groupName(g) }}</span>
          </button>
        </div>
      </div>

      <!-- 顶部工具栏 -->
      <div class="header">
        <div class="header-left">
          <el-tooltip v-if="ui.showFold" :content="t('home.toggleSidebar')" placement="bottom">
            <el-button link class="header-icon-btn" @click="appStore.toggleSidebar">
              <el-icon><component :is="appStore.sidebarCollapsed ? Expand : Fold" /></el-icon>
            </el-button>
          </el-tooltip>
          <el-tooltip v-if="ui.showRefresh" :content="t('home.refresh')" placement="bottom">
            <el-button link class="header-icon-btn" @click="refreshPage">
              <el-icon><RefreshRight /></el-icon>
            </el-button>
          </el-tooltip>
          <el-breadcrumb v-if="ui.showBreadcrumb" separator="/" class="breadcrumb">
            <el-breadcrumb-item class="breadcrumb-home" @click="goPage(HOME_PATH)">{{ t('home.homeTab') }}</el-breadcrumb-item>
            <el-breadcrumb-item v-if="currentGroup">{{ currentGroup }}</el-breadcrumb-item>
            <el-breadcrumb-item v-if="currentParent">{{ currentParent }}</el-breadcrumb-item>
            <el-breadcrumb-item>{{ pageTitle }}</el-breadcrumb-item>
          </el-breadcrumb>
        </div>
        <div class="header-right">
          <el-input v-if="ui.showSearch" v-model="searchKey" class="header-search" size="small" :placeholder="t('home.searchMenu')" clearable @keyup.enter="onSearch">
            <template #prefix><el-icon><Search /></el-icon></template>
          </el-input>
          <el-tooltip v-if="ui.showFullscreen" :content="t('home.fullscreen')" placement="bottom">
            <el-button link class="header-icon-btn" @click="toggleFullscreen"><el-icon><FullScreen /></el-icon></el-button>
          </el-tooltip>
          <el-tooltip :content="t('settings.title')" placement="bottom">
            <el-button link class="header-icon-btn" @click="goPage('/system/settings')"><el-icon><Setting /></el-icon></el-button>
          </el-tooltip>
          <el-popover v-if="ui.showNotification" placement="bottom-end" :width="360" trigger="click" @show="loadMessages">
            <template #reference>
              <el-button link class="header-icon-btn msg-btn">
                <el-icon><Bell /></el-icon>
                <span v-if="unread > 0" class="badge">{{ unread > 99 ? '99+' : unread }}</span>
              </el-button>
            </template>
            <div class="msg-panel">
              <div class="msg-head">
                <span>{{ t('issue.messages') }}</span>
                <el-button link type="primary" size="small" @click="readAll">{{ t('issue.readAll') }}</el-button>
              </div>
              <div v-if="messages.length === 0" class="msg-empty">{{ t('issue.noMessages') }}</div>
              <div v-for="m in messages" :key="m.id" class="msg-item" :class="{ unread: !m.is_read }" @click="openMessage(m)">
                <div class="msg-title">{{ m.title }}</div>
                <div class="msg-content">{{ m.content }}</div>
                <div class="msg-time">{{ m.created_time }}</div>
              </div>
            </div>
          </el-popover>
          <el-tooltip :content="t('home.theme')" placement="bottom">
            <el-button link class="header-icon-btn" @click="toggleTheme">
              <el-icon><component :is="appStore.theme === 'dark' ? Sunny : Moon" /></el-icon>
            </el-button>
          </el-tooltip>
          <el-dropdown v-if="ui.showLanguage" @command="switchLang" trigger="click">
            <el-button link class="header-icon-btn"><el-icon><Goods /></el-icon></el-button>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="zhCN" :disabled="appStore.lang === 'zhCN'">简体中文</el-dropdown-item>
                <el-dropdown-item command="enUS" :disabled="appStore.lang === 'enUS'">English</el-dropdown-item>
                <el-dropdown-item command="ar" :disabled="appStore.lang === 'ar'">العربية</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
          <el-dropdown @command="onUserCommand" trigger="click">
            <span class="user-trigger">
              <el-avatar :size="26" style="background:var(--el-color-primary)">{{ (user.display_name || user.accountname || 'U').slice(0,1) }}</el-avatar>
              <span v-if="!appStore.sidebarCollapsed" class="user-name">{{ user.display_name || user.accountname || t('home.user') }}</span>
              <el-icon><ArrowDown /></el-icon>
            </span>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="password"><el-icon><Lock /></el-icon>{{ t('sys.changePwd') }}</el-dropdown-item>
                <el-dropdown-item command="settings"><el-icon><Setting /></el-icon>{{ t('settings.title') }}</el-dropdown-item>
                <el-dropdown-item command="sync" :loading="syncing"><el-icon><Refresh /></el-icon>{{ t('home.syncNow') }}</el-dropdown-item>
                <el-dropdown-item command="log"><el-icon><Document /></el-icon>{{ t('home.viewLog') }}</el-dropdown-item>
                <el-dropdown-item command="logout" divided><el-icon><SwitchButton /></el-icon>{{ t('home.logout') }}</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </div>

      <div v-if="ui.showProgress" class="top-progress" :style="{ width: progress + '%' }"></div>
      <TagsView
        v-if="ui.showTags"
        :class="'tags-' + ui.tabStyle"
        :items="tagItems"
        :active="activePath"
        @change="openTag"
        @close="closeTag"
        @close-all="closeAllTags"
        @close-other="closeOtherTags"
        @favorite="openFavoriteConfig"
        :is-favorited="isCurrentFavorited"
        @toggle-favorite="toggleFavorite"
      />
      <!--
        内容区：不用 router-view，直接按 activePath 渲染组件。
        这样点击菜单只切换组件、地址栏完全不动。
        :key 用路径保证切页时组件重建；viewReloadKey 用于「刷新」按钮强制重挂。
      -->
      <div class="content">
        <keep-alive>
          <component
            :is="currentView"
            v-if="currentView"
            :key="activePath + '#' + viewReloadKey"
            :route-params="activeParams"
          />
        </keep-alive>
        <div v-if="viewMissing" class="view-missing">
          <el-empty :description="t('home.pageMissing')" />
        </div>
      </div>
    </div>

    <!-- 飞驼请求日志 -->
    <el-dialog v-model="logVisible" :title="t('home.logTitle')" width="900px" top="5vh">
      <div v-loading="logLoading">
        <pre class="log-content">{{ logContent || t('home.logEmpty') }}</pre>
      </div>
      <template #footer>
        <el-button @click="logVisible=false">{{ t('common.cancel') }}</el-button>
        <el-button type="primary" @click="loadLog">{{ t('common.confirm') }}</el-button>
      </template>
    </el-dialog>

    <FavoriteConfig v-model="favVisible" @saved="onFavSaved" />
  </div>
</template>

<script setup lang="ts">
import { computed, ref, watch, onMounted, onUnmounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import {
  Goods, ArrowDown, Refresh, RefreshRight, Document, Bell,
  Fold, Expand, Search, FullScreen, Moon, Sunny, Lock, SwitchButton, Setting,
} from '@element-plus/icons-vue'
import TagsView from '../../components/TagsView.vue'
import FavoriteConfig from '../../components/FavoriteConfig.vue'
import MenuNode from '../../components/MenuNode.vue'
import westlakeLogo from '../../assets/westlake-logo.png'
import { menuIcon } from '../../utils/menuIcons'
import { HOME_PATH, resolveView, viewParams } from '../../utils/views'
import api, { forceRelogin, isTokenExpired } from '../../api'
import { setLocale, currentLocale } from '../../i18n'
import { MENU_ITEM_AR, MENU_GROUP_AR } from '../../i18n/menuAr'
import { useAppStore } from '../../stores/app'
import { useUserStore } from '../../stores/user'
import { useMenuStore } from '../../stores/menu'

const { t, locale } = useI18n()
const route = useRoute()
const router = useRouter()
const appStore = useAppStore()
const userStore = useUserStore()

/**
 * 当前显示的页面路径（内存态）。
 *
 * 地址栏固定为 #/page，点击菜单时只改这个值、不再调用 router.push，
 * 因此地址栏绝对不会变化。标签页、面包屑、菜单高亮、keep-alive 全部以它为准。
 */
const activePath = ref<string>(HOME_PATH)
const activeMenu = computed(() => activePath.value)
/** 详情页参数（如 /issue/detail/:id 里的 id） */
const activeParams = ref<Record<string, string>>({})

const user = computed(() => userStore.user)
const ui = computed(() => appStore.settings as any)
const progress = ref(0)

// ---- 菜单布局：vertical / horizontal / mix / double ----
const layoutMode = computed(() => (ui.value.menuLayout as string) || 'vertical')
const allMenuGroups = ref<any[]>([])
const activeGroup = ref('')
const currentGroupMenus = computed(() => {
  const g = allMenuGroups.value.find((x) => x.code === activeGroup.value)
  return g ? (g.menus || []) : []
})
/** 递归展开成叶子页面（双列布局用），文件夹不下发点击 */
function flattenLeaves(nodes: any[]): any[] {
  const out: any[] = []
  for (const n of nodes || []) {
    if (n.children && n.children.length) out.push(...flattenLeaves(n.children))
    else if (n.path) out.push(n)
  }
  return out
}
const currentGroupLeaves = computed(() => flattenLeaves(currentGroupMenus.value))

/** 递归查找节点下（任意深度）匹配 path 的菜单，返回 {menu,parent,group} */
function findInNode(node, path, parent, group) {
  for (const c of (node.children || [])) {
    if (c.path === path) return { menu: c, parent: node, group }
    const deep = findInNode(c, path, node, group)
    if (deep) return deep
  }
  return null
}
/** 在整棵菜单树（含多级子菜单）中按 path 定位 */
function findMenuInTree(path) {
  for (const g of allMenuGroups.value) {
    for (const root of (g.menus || [])) {
      if (root.path === path) return { menu: root, parent: null, group: g }
      const deep = findInNode(root, path, root, g)
      if (deep) return deep
    }
  }
  return null
}

// 顶部进度条：切换页面时的简易加载动画
function runProgress() {
  if (!ui.value.showProgress) return
  progress.value = 10
  const t1 = setTimeout(() => { progress.value = 70 }, 120)
  const t2 = setTimeout(() => { progress.value = 100 }, 360)
  const t3 = setTimeout(() => { progress.value = 0 }, 560)
  void t1; void t2; void t3
}

// ---------------------------------------------------------------------------
// 视图切换（核心）
// ---------------------------------------------------------------------------
/** 当前页面组件；未登记的菜单显示「页面不存在」占位 */
const currentView = computed(() => resolveView(activePath.value))
const viewMissing = computed(() => !currentView.value)

/**
 * 切换到某个菜单页面。地址栏不动。
 * @param path 菜单路径，如 /master/brand
 */
function goPage(path: string) {
  if (!path) return
  const next = path.startsWith('/') ? path : '/' + path
  if (next === activePath.value) return
  // 记住进入「界面风格设置」前的页面，供设置页「返回」使用
  if (next.includes('system/settings') && activePath.value !== next) {
    try { sessionStorage.setItem('settingsReturnPath', activePath.value) } catch { /* ignore */ }
  }
  activePath.value = next
  activeParams.value = viewParams(next)
  appStore.setActivePath(next)
  runProgress()
}

/** 记录最后访问的菜单，刷新后还原 */
function rememberPath(path: string) {
  try { sessionStorage.setItem('lastMenuPath', path); } catch { /* ignore */ }
}

/**
 * el-menu 的 select 回调。
 * 菜单项的 index 就是菜单路径（如 /master/brand），这里只切内存态，不碰路由。
 */
function onMenuSelect(index: string) {
  if (!index || index.endsWith('-group') || index.endsWith('-sub')) return
  goPage(index)
}

/**
 * 子页面跳转约定：地址栏固定后不能再 router.push（会离开 Home 并丢失目标页）。
 * 子页面改为派发 window 事件 `app:navigate { path }`，由 Home 统一切换内部视图。
 */
function onNavigateEvent(e: Event) {
  const path = (e as CustomEvent).detail?.path
  if (typeof path === 'string' && path) goPage(path)
}

// 与 i18n 同步（兼容仍直接调用 setLocale 的旧代码）
watch(() => appStore.lang, (v) => { if (currentLocale() !== v) setLocale(v) })
watch(locale, (v) => { if (appStore.lang !== v) appStore.setLang(v as any) }, { immediate: true })

// ---- 动态菜单（按权限） ----
const menuLoading = ref(false)
const menuGroups = ref([])
const flatMenus = ref([])
const openGroups = ref([])
const searchKey = ref('')
/** 垂直布局的 el-menu 实例：点击 Logo 时用它逐个关闭分组 */
const menuRef = ref<any>(null)

/**
 * 点击侧边栏 Logo：收起所有已展开的菜单分组。
 *
 * 必须用 el-menu 的 close(index) 逐个关闭，不能只把 openGroups 置空——
 * openGroups 只是 :default-openeds 的初始值，用户手动展开过的分组不会同步进来。
 * 侧边栏处于折叠（仅图标）状态时先展开，否则菜单本就不可见，收起没有意义。
 */
function collapseAllGroups() {
  if (appStore.sidebarCollapsed) {
    appStore.toggleSidebar()
    return
  }
  for (const g of menuGroups.value) {
    menuRef.value?.close?.(g.code + '-group')
  }
  openGroups.value = []
}

const langLabel = computed(() => {
  if (appStore.lang === 'zhCN') return '简体中文'
  if (appStore.lang === 'ar') return 'العربية'
  return 'English'
})
function menuName(m: any) {
  if (appStore.lang === 'ar') return MENU_ITEM_AR[m.code] || m.name_en || m.name
  return appStore.lang === 'zhCN' ? m.name : (m.name_en || m.name)
}
function groupName(g: any) {
  if (appStore.lang === 'ar') return MENU_GROUP_AR[g.code] || g.name_en || g.name
  return appStore.lang === 'zhCN' ? g.name : (g.name_en || g.name)
}

/**
 * 只有 1 个菜单的分组，侧边/双列布局默认会被「拉平」成一级菜单项以省一层展开。
 * 但业务上明确要求以分组形式呈现的（如「订单管理」下只有「订货单查询」一项），
 * 登记在此强制保留分组层级，否则分组名不会出现在菜单里。
 */
const FORCE_GROUP_CODES = ['order-group']
function isForceGroup(g) { return FORCE_GROUP_CODES.includes(g.code) }

async function loadMenus() {
  menuLoading.value = true
  try {
    const res: any = await api.get('/menu/my-menus')
    const groups = (res.groups || []).filter((g) => g.code !== 'home')
    allMenuGroups.value = groups
    menuGroups.value = groups.filter((g) => (g.menus || []).length > 1 || isForceGroup(g) || (g.menus || []).some((m) => (m.children || []).length))
    flatMenus.value = groups
      .filter((g) => (g.menus || []).length === 1 && !isForceGroup(g))
      .map((g) => g.menus[0])
    openGroups.value = menuGroups.value.map((g) => g.code + '-group')
    // 混合/双列布局默认激活分组：当前页面所在分组，否则第一个
    if (!activeGroup.value || !allMenuGroups.value.some((g) => g.code === activeGroup.value)) {
      const hit = findMenuInTree(activePath.value)
      activeGroup.value = hit ? hit.group.code : (groups[0]?.code || '')
    }
    syncGroupByRoute()
  } catch (e) {
    menuGroups.value = []
    flatMenus.value = []
    allMenuGroups.value = []
  } finally {
    menuLoading.value = false
  }
}

const currentGroup = computed(() => {
  const hit = findMenuInTree(activePath.value)
  return hit ? groupName(hit.group) : ''
})
/** 当前页面所属的父文件夹名（三级面包屑用） */
const currentParent = computed(() => {
  const hit = findMenuInTree(activePath.value)
  return hit && hit.parent ? menuName(hit.parent) : ''
})

// 混合/双列布局：根据当前页面同步激活分组
function syncGroupByRoute() {
  const hit = findMenuInTree(activePath.value)
  if (hit) activeGroup.value = hit.group.code
}
// 点击顶部分组：切换激活分组并跳到该分组第一个叶子页面
function onMixGroupClick(g) {
  activeGroup.value = g.code
  const first = flattenLeaves(g.menus || [])[0]
  if (first) goPage(first.path)
}

function onSearch() {
  const k = searchKey.value.trim().toLowerCase()
  if (!k) return
  const all = allMenuGroups.value.flatMap((g) => flattenLeaves(g.menus || []))
  const hit = all.find((m) => (m.name || '').toLowerCase().includes(k) || (m.name_en || '').toLowerCase().includes(k) || (m.path || '').toLowerCase().includes(k))
  if (hit) goPage(hit.path)
  else ElMessage.warning(t('home.noMenuFound'))
}

/** 顶部刷新按钮：只重挂当前页面组件，不改地址 */
const viewReloadKey = ref(0)
function refreshPage() {
  viewReloadKey.value += 1
  runProgress()
}
function toggleFullscreen() {
  if (!document.fullscreenElement) document.documentElement.requestFullscreen?.()
  else document.exitFullscreen?.()
}
function toggleTheme() {
  appStore.setTheme(appStore.theme === 'dark' ? 'light' : 'dark')
}

// 路径 -> 标题（标签与页头共用）
function titleOf(path) {
  if (path === HOME_PATH) return t('home.homeTab')
  if (path.includes('otb/dashboard')) return t('otb.dashboard')
  if (path.includes('otb/category')) return t('otb.category')
  if (path.includes('otb/brand-category')) return t('otb.brandCategory')
  if (path.includes('otb/brand')) return t('otb.brandTitle')
  if (path.includes('otb/sales-curve')) return t('otb.salesCurve')
  if (path.includes('otb/replenishment')) return t('otb.replenishment')
  if (path.includes('bu/definition')) return t('bu.definition')
  if (path.includes('bu/brand')) return t('bu.brand')
  if (path.includes('/issue/my')) return t('issue.myIssues')
  if (path.includes('/issue/monitor')) return t('issue.monitor')
  if (path.includes('/issue/assigned')) return t('issue.assignedToMe')
  if (path.includes('/issue/roles')) return t('issue.roleConfig')
  if (path.includes('/issue/create')) return t('issue.createTitle')
  if (path.includes('/issue/detail')) return t('issue.detailTitle')
  if (path.includes('system/login-log')) return t('sys.loginLog')
  if (path.includes('system/online-users')) return t('sys.onlineUsers')
  if (path.includes('system/operation-log')) return t('sys.operationLog')
  if (path.includes('system/change-password')) return t('sys.changePwd')
  if (path.includes('system/permission')) return t('perm.title')
  if (path.includes('system/settings')) return t('settings.title')
  if (path.includes('notice/publish')) return t('notice.publish')
  if (path.includes('notice/manage')) return t('notice.manage')
  if (path.includes('notice/list')) return t('notice.list')
  if (path.includes('dashboard')) return t('home.dashboard')
  for (const m of flatMenus.value) if (m.path === path) return menuName(m)
  const hit = findMenuInTree(path)
  if (hit) return menuName(hit.menu)
  return t('home.containerTracking')
}
const pageTitle = computed(() => titleOf(activePath.value))

/**
 * 初始页面：优先还原上次查看的页面，其次读取 ?to= 兼容旧链接，最后回首页。
 * 地址栏始终是 #/page（或带 ?to=），不影响后续点击菜单。
 */
function resolveInitialPath(): string {
  // 1) 旧链接兼容：/master/brand -> /page?to=/master/brand
  const to = route.query.to
  if (typeof to === 'string' && to.startsWith('/')) {
    return to
  }
  // 2) 刷新还原：记住最后一次点击的菜单
  let last = ''
  try { last = sessionStorage.getItem('lastMenuPath') || '' } catch { last = '' }
  if (last && resolveView(last)) return last
  return HOME_PATH
}

function initActivePath() {
  const path = resolveInitialPath()
  activePath.value = path
  activeParams.value = viewParams(path)
  appStore.setActivePath(path)
  rememberPath(path)
  // 清掉 ?to=，避免地址栏残留旧路径参数
  if (route.query.to) router.replace('/page')
}

// ---- 顶部多标签页 ----
const tags = ref([{ path: HOME_PATH, fixed: true }])
const tagItems = computed(() => tags.value.map((tag) => ({
  path: tag.path,
  fixed: tag.fixed,
  title: titleOf(tag.path),
})))

watch(activePath, (path) => {
  if (!path) return
  if (!tags.value.some((tag) => tag.path === path)) tags.value.push({ path, fixed: false })
  syncGroupByRoute()
  rememberPath(path)
})

/**
 * 页面内部跳转：业务页（如采购目标分解的「分配」）可通过 appStore.setActivePath()
 * 直接切到另一个菜单，这里把 store 的变化同步到本地 activePath。
 */
watch(() => appStore.activePath, (path) => {
  if (path && path !== activePath.value) goPage(path)
})

function openTag(path) {
  if (path) goPage(path)
}
function closeTag(path) {
  const idx = tags.value.findIndex((tag) => tag.path === path)
  if (idx < 0 || tags.value[idx].fixed) return
  tags.value.splice(idx, 1)
  if (activePath.value === path) {
    const next = tags.value[idx - 1] || tags.value[idx]
    if (next) goPage(next.path)
  }
}
function closeAllTags() {
  tags.value = tags.value.filter((tag) => tag.fixed)
  if (activePath.value !== HOME_PATH) goPage(HOME_PATH)
}
function closeOtherTags() {
  const current = tags.value.find((tag) => tag.path === activePath.value)
  tags.value = tags.value.filter((tag) => tag.fixed || tag.path === activePath.value)
  if (!tags.value.find((tag) => tag.path === activePath.value) && current) tags.value.unshift(current)
}

// ---- 收藏夹配置 / 星标切换 ----
const favVisible = ref(false)
const favoriteCodes = ref([])
const isCurrentFavorited = computed(() => favoriteCodes.value.includes(activePath.value))

async function loadFavorites() {
  try {
    const res: any = await api.get('/menu/my-favorites')
    favoriteCodes.value = (res.items || []).map((x) => x.code)
  } catch (e) {
    favoriteCodes.value = []
  }
}
async function toggleFavorite() {
  const code = activePath.value
  if (code === HOME_PATH) return
  const set = new Set(favoriteCodes.value)
  if (set.has(code)) set.delete(code)
  else set.add(code)
  try {
    const res: any = await api.post('/menu/my-favorites', { menu_codes: [...set] })
    favoriteCodes.value = (res.items || []).map((x) => x.code)
    window.dispatchEvent(new CustomEvent('favorites-changed'))
  } catch (e) { /* api 拦截器已提示 */ }
}
function openFavoriteConfig() { favVisible.value = true }
async function onFavSaved() {
  await loadFavorites()
  window.dispatchEvent(new CustomEvent('favorites-changed'))
}

const syncing = ref(false)
function switchLang(lang: string) { setLocale(lang as any) }

function onUserCommand(cmd) {
  if (cmd === 'password') goPage('/system/change-password')
  else if (cmd === 'settings') goPage('/system/settings')
  else if (cmd === 'sync') runSync()
  else if (cmd === 'log') openLog()
  else if (cmd === 'logout') logout()
}

function logout() {
  userStore.logout()
  try { sessionStorage.removeItem('lastMenuPath') } catch { /* ignore */ }
  router.push('/login')
}
async function runSync() {
  syncing.value = true
  try {
    const res: any = await api.post('/sync/run')
    ElMessage.success(t('home.syncResult', { scanned: res.scanned, synced: res.synced, failed: res.failed }))
  } finally {
    syncing.value = false
  }
}

// 站内消息
const messages = ref([])
const unread = ref(0)
async function loadMessages() {
  try {
    const res: any = await api.get('/issue/messages', { params: { page: 1, page_size: 20 } })
    messages.value = res.items || []
    unread.value = res.unread || 0
  } catch (e) { messages.value = [] }
}
async function readAll() {
  await api.post('/issue/messages/read-all')
  await loadMessages()
}
async function openMessage(m) {
  if (!m.is_read) {
    await api.post(`/issue/messages/${m.id}/read`)
    await loadMessages()
  }
  if (m.issue_id) goPage(`/issue/detail/${m.issue_id}`)
  else goPage('/issue/my')
}
function pollMessages() {
  api.get('/issue/messages', { params: { page: 1, page_size: 1 } })
    .then((res: any) => { unread.value = res.unread || 0 })
    .catch(() => {})
}
let msgTimer = null
// 长时间未使用后重新回到系统（切回标签页/窗口聚焦）时，主动检测令牌是否过期
function checkSession() {
  if (isTokenExpired()) forceRelogin()
}
function onVisibilityChange() {
  if (document.visibilityState === 'visible') checkSession()
}
onMounted(() => {
  appStore.applyPreferences()
  checkSession()
  // 主题为 system 时跟随系统切换
  if (appStore.settings.theme === 'system') {
    window.matchMedia?.('(prefers-color-scheme: dark)').addEventListener?.('change', () => {
      appStore.setTheme(appStore.resolveThemeMode())
    })
  }
  loadMenus(); loadFavorites(); pollMessages()
  useMenuStore().loadActionPermissions()
  msgTimer = setInterval(pollMessages, 60000)
  initActivePath()
  window.addEventListener('app:navigate', onNavigateEvent)
  window.addEventListener('focus', checkSession)
  document.addEventListener('visibilitychange', onVisibilityChange)
})
onUnmounted(() => {
  if (msgTimer) clearInterval(msgTimer)
  window.removeEventListener('app:navigate', onNavigateEvent)
  window.removeEventListener('focus', checkSession)
  document.removeEventListener('visibilitychange', onVisibilityChange)
})

// 飞驼请求日志
const logVisible = ref(false)
const logLoading = ref(false)
const logContent = ref('')
async function openLog() {
  logVisible.value = true
  await loadLog()
}
async function loadLog() {
  logLoading.value = true
  try {
    const res: any = await api.get('/sync/log', { params: { lines: 300 } })
    logContent.value = res.content || ''
  } finally {
    logLoading.value = false
  }
}
</script>

<style scoped>
.view-missing { flex: 1; display: flex; align-items: center; justify-content: center; }
.breadcrumb-home { cursor: pointer; }
.breadcrumb-home:hover :deep(.el-breadcrumb__inner) { color: var(--el-color-primary); }
.log-content { background: #1e1e1e; color: #d4d4d4; padding: 16px; border-radius: 6px; font-family: var(--font-mono); font-size: 12px; line-height: 1.6; max-height: 65vh; overflow: auto; white-space: pre-wrap; word-break: break-all; margin: 0; }
.msg-btn { position: relative; }
.badge { position: absolute; top: -4px; right: -2px; background: #f56c6c; color: #fff; font-size: 10px; line-height: 14px; min-width: 14px; height: 14px; border-radius: 7px; padding: 0 3px; text-align: center; }
.msg-panel { max-height: 420px; overflow-y: auto; }
.msg-head { display: flex; justify-content: space-between; align-items: center; padding-bottom: 8px; border-bottom: 1px solid #ebeef5; font-weight: 500; }
.msg-item { padding: 10px 4px; border-bottom: 1px solid #f0f2f5; cursor: pointer; }
.msg-item:hover { background: #f5f7fa; }
.msg-item.unread .msg-title { color: #409eff; }
.msg-title { font-size: 13px; font-weight: 500; color: #303133; }
.msg-content { font-size: 12px; color: #606266; margin-top: 3px; line-height: 1.5; }
.msg-time { font-size: 11px; color: #909399; margin-top: 4px; }
.msg-empty { text-align: center; color: #909399; padding: 24px 0; font-size: 12px; }
.user-trigger { display: flex; align-items: center; gap: 6px; cursor: pointer; padding: 4px 6px; border-radius: 4px; outline: none; }
.user-trigger:hover { background: #f5f7fa; }
.user-name { font-size: 12px; color: #606266; max-width: 90px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
</style>
