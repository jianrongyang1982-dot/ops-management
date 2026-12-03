import { createRouter, createWebHashHistory } from 'vue-router'
import Login from '../views/auth/Login.vue'
import Home from '../views/layout/Home.vue'

/**
 * 关键设计：登录后地址栏固定为 #/page，点击菜单绝不改地址。
 *
 * 因为地址栏只有 /login 与 /page 两个路由，菜单切换完全发生在 Home 内部
 * （由 Home 维护内存中的 activePath，用 <component :is> 渲染对应页面）。
 * 因此这里不需要再为每个业务页面注册路由。
 *
 * 页面组件登记表放在 utils/views.ts，Home 依据此表把菜单路径映射到组件。
 */
const routes = [
  { path: '/login', name: 'Login', component: Login },
  // 所有业务路径统一落到 Home；多余路径参数由 Home 读取并还原为内部视图
  { path: '/page', name: 'Home', component: Home },
  { path: '/:rest(.*)*', name: 'HomeFallback', component: Home },
]

const router = createRouter({
  // hash 模式：地址栏形如 #/page，刷新不会 404，也不依赖后端 history fallback
  history: createWebHashHistory(),
  routes,
})

/**
 * 兼容旧链接：改造前地址是 /master/brand、/report/inventory-ledger 这类 history 路径，
 * 现在地址栏固定为 #/page。若用户从收藏夹点开旧地址，后端会回落到 index.html，
 * 这里把 pathname 收进 ?to=，由 Home 读取后跳到对应内部页面（地址栏仍只有 #/page）。
 */
function migrateLegacyPath() {
  const legacy = window.location.pathname.replace(/^\/+|\/+$/g, '')
  if (!legacy || window.location.hash) return
  // 首页与登录页无需转换
  if (legacy === 'page' || legacy === 'home' || legacy === 'login') return
  router.replace({ path: '/page', query: { to: '/' + legacy } })
}

router.beforeEach((to, from, next) => {
  const token = localStorage.getItem('token')
  if (to.path !== '/login' && !token) {
    // 未登录：清掉残留路径，避免刷新后又带着 ?to= 回到登录页
    next({ path: '/login', query: {} })
  } else if (to.path === '/login' && token) {
    // 已登录还访问登录页：直接进首页
    next('/page')
  } else {
    next()
  }
})

migrateLegacyPath()

export default router
