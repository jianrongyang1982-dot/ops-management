import axios, { type AxiosInstance, type AxiosRequestConfig } from 'axios'
import { ElMessage, ElMessageBox } from 'element-plus'
import router from '../router'
import i18n, { currentLocale } from '../i18n'
import { useUserStore } from '../stores/user'

const instance: AxiosInstance = axios.create({
  baseURL: '/api',
  // 订货单等大范围聚合查询可能超过 30 秒，放宽到 5 分钟
  timeout: 300000,
})

// ---------------------------------------------------------------------------
// 令牌
// ---------------------------------------------------------------------------
const TOKEN_KEY = 'token'
// 登出跳转去重：并发 401 只提示/跳转一次
let kickedOut = false

/** 统一读取令牌：localStorage 为唯一真源，pinia store 同源写入，避免刷新后丢失。 */
function readToken(): string {
  try {
    return localStorage.getItem(TOKEN_KEY) || ''
  } catch {
    return ''
  }
}

function writeToken(token: string) {
  try {
    if (token) localStorage.setItem(TOKEN_KEY, token)
    else localStorage.removeItem(TOKEN_KEY)
  } catch { /* 隐私模式等场景忽略 */ }
  // 同步 pinia store：附件预览/下载、报障详情页上传等组件读的是 userStore.token，
  // 续期/登出若只改 localStorage，它们会继续带旧令牌。store 不 import api，无循环依赖。
  try {
    const store = useUserStore()
    if (store.token !== token) store.setToken(token)
  } catch { /* pinia 尚未初始化时忽略，localStorage 仍是真源 */ }
}

/** 当前令牌（供其它模块读取，避免各自写 localStorage 键名） */
export function getToken(): string {
  return readToken()
}

export function setToken(token: string) {
  // 重新登录成功后解除「已登出」标记，否则同一会话再次掉线不会跳转
  if (token) kickedOut = false
  writeToken(token)
}

export function clearToken() {
  writeToken('')
}

/** 登录页地址：hash 模式下同样是 /login，路由会自动拼成 #/login */
const LOGIN_PATH = '/login'
const API_AUTH = '/auth'

// ---------------------------------------------------------------------------
// 令牌过期判定 / 强制重新登录
// ---------------------------------------------------------------------------
/** 解码 JWT 的 exp（毫秒）；解码失败返回 null。 */
function decodeExp(token: string): number | null {
  try {
    const parts = token.split('.')
    if (parts.length < 2) return null
    let s = parts[1].replace(/-/g, '+').replace(/_/g, '/')
    s += '='.repeat((4 - (s.length % 4)) % 4)
    const bin = atob(s)
    const bytes = Uint8Array.from(bin, (c) => c.charCodeAt(0))
    const payload = JSON.parse(new TextDecoder('utf-8').decode(bytes))
    return typeof payload.exp === 'number' ? payload.exp * 1000 : null
  } catch {
    return null
  }
}

/** 当前令牌是否已过期（无令牌或已过 exp 均视为过期；无法解析则交由后端判定）。 */
export function isTokenExpired(token?: string): boolean {
  const t = token ?? readToken()
  if (!t) return true
  const exp = decodeExp(t)
  if (exp == null) return false
  return Date.now() >= exp
}

/**
 * 强制重新登录：清空本地登录态，弹出「登录已过期，请重新登录」提示，
 * 用户确认后跳回登录页。并发触发时只提示一次（kickedOut 去重）。
 */
export function forceRelogin() {
  if (kickedOut) return
  kickedOut = true
  clearToken()
  try { localStorage.removeItem('user') } catch { /* ignore */ }
  if (router.currentRoute.value.path === LOGIN_PATH) return
  const title = (i18n.global as any).t('home.sessionExpiredTitle')
  const msg = (i18n.global as any).t('home.sessionExpiredTip')
  const btn = (i18n.global as any).t('home.relogin')
  ElMessageBox.alert(msg, title, {
    confirmButtonText: btn,
    type: 'warning',
    showClose: false,
    closeOnClickModal: false,
    closeOnPressEscape: false,
  })
    .then(() => { router.replace(LOGIN_PATH) })
    .catch(() => { router.replace(LOGIN_PATH) })
}

interface RetryConfig extends AxiosRequestConfig {
  _retried?: boolean
}

// 会话续期去重：并发多个 401 只触发一次续期
let renewing: Promise<boolean> | null = null

async function renewSession(): Promise<boolean> {
  if (renewing) return renewing
  renewing = (async () => {
    try {
      // 后端用同一令牌续签，成功后整体替换本地令牌
      const res: any = await instance.post(`${API_AUTH}/refresh`, null, { _retried: true } as RetryConfig)
      const next = res?.access_token || res?.token || ''
      if (!next) return false
      writeToken(next)
      return true
    } catch {
      return false
    } finally {
      renewing = null
    }
  })()
  return renewing
}

instance.interceptors.request.use((config) => {
  const token = readToken()
  if (token) {
    // 覆盖而不是追加，避免重复触发时出现两个 Authorization 头
    config.headers.Authorization = `Bearer ${token}`
  }
  // 告知后端当前语言，便于返回对应语言的文案（状态/星期等）
  const lang = currentLocale()
  config.headers['Accept-Language'] = lang === 'zhCN' ? 'zh-CN' : (lang === 'ar' ? 'ar' : 'en-US')

  // 只读查询（原 GET/DELETE 带参数）统一改为「POST + JSON body + 方法覆盖头」：
  // 不再把参数打包进 ?q=JSON，URL 干净、body 为标准 JSON（对齐企业接口风格）。
  // 后端 PostBodyAsGetMiddleware 会在路由匹配前把它还原为 GET/DELETE + query 参数，
  // 既有 156 个路由签名零改动。需回退旧的 ?q=JSON(GET) 方案时，把下面开关置 false 即可。
  const USE_POST_BODY = true
  const method = String(config.method || 'get').toLowerCase()
  if ((method === 'get' || method === 'delete') && config.params) {
    const params = config.params
    let packed: Record<string, unknown> | null = null
    const strip = (obj: Record<string, unknown>) => {
      const out: Record<string, unknown> = {}
      Object.keys(obj || {}).forEach((k) => {
        const v = obj[k]
        if (v !== undefined && v !== null) out[k] = v
      })
      return out
    }
    if (Array.isArray(params)) {
      packed = null
    } else if (typeof params === 'object' && params !== null) {
      const clean = strip(params as Record<string, unknown>)
      if (Object.keys(clean).length) packed = clean
    }
    if (packed && USE_POST_BODY) {
      // 改为 POST + 标准 JSON body，并用方法覆盖头告知后端还原为原方法
      config.method = 'post'
      config.data = packed
      config.params = undefined
      config.headers['X-HTTP-Method-Override'] = method.toUpperCase()
    } else if (packed) {
      // 回退方案：?q=JSON（GET）
      config.params = { q: JSON.stringify(packed) }
      config.paramsSerializer = (p: Record<string, string>) => {
        const search = new URLSearchParams()
        Object.keys(p).forEach((k) => search.append(k, p[k]))
        return search.toString()
      }
    } else {
      config.params = undefined
    }
  }
  return config
})

instance.interceptors.response.use(
  (res) => res.data,
  async (err) => {
    const status = err.response?.status
    const detail = err.response?.data?.detail
    const url = String(err.config?.url || '')
    const isLogin = url.includes(`${API_AUTH}/login`)
    const isRefresh = url.includes(`${API_AUTH}/refresh`)
    const cfg = (err.config || {}) as RetryConfig

    // 401：先把令牌静默续期重试一次，避免用户操作中途被踢回登录页
    if (status === 401 && !isLogin && !isRefresh && !cfg._retried) {
      cfg._retried = true
      const ok = await renewSession()
      if (ok) {
        cfg.headers = { ...(cfg.headers || {}), Authorization: `Bearer ${readToken()}` }
        return instance.request(cfg)
      }
    }

    if (status === 401 && !isLogin) {
      // 令牌已失效（过期或无效）：清空登录态并明确提示用户重新登录
      forceRelogin()
    } else {
      ElMessage.error(typeof detail === 'string' ? detail : (err.message || (i18n.global as any).t('common.tip')))
    }
    return Promise.reject(err)
  }
)

/**
 * 响应拦截器已把 res.data 解包，故所有请求方法实际返回的是业务数据而非 AxiosResponse。
 * 这里用类型断言把返回类型修正为 Promise<any>，使调用方无需逐个标注。
 */
export interface ApiClient {
  get(url: string, config?: AxiosRequestConfig): Promise<any>
  delete(url: string, config?: AxiosRequestConfig): Promise<any>
  post(url: string, data?: any, config?: AxiosRequestConfig): Promise<any>
  put(url: string, data?: any, config?: AxiosRequestConfig): Promise<any>
  patch(url: string, data?: any, config?: AxiosRequestConfig): Promise<any>
  request(config: AxiosRequestConfig): Promise<any>
  defaults: AxiosInstance['defaults']
  interceptors: AxiosInstance['interceptors']
}

const api = instance as ApiClient
export default api
