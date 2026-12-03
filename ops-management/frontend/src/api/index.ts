import axios, { type AxiosInstance, type AxiosRequestConfig } from 'axios'
import { ElMessage } from 'element-plus'
import router from '../router'
import i18n, { currentLocale } from '../i18n'

const instance: AxiosInstance = axios.create({
  baseURL: '/api',
  // 订货单等大范围聚合查询可能超过 30 秒，放宽到 5 分钟
  timeout: 300000,
})

instance.interceptors.request.use((config) => {
  const token = localStorage.getItem('token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  // 告知后端当前语言，便于返回对应语言的文案（状态/星期等）
  const lang = currentLocale()
  config.headers['Accept-Language'] = lang === 'zhCN' ? 'zh-CN' : (lang === 'ar' ? 'ar' : 'en-US')

  // GET/DELETE 统一以 JSON 打包传参：params -> ?q={"a":1,"b":"x"}
  // 浏览器 GET 请求无法携带 body，故以 query 中的 JSON 字符串作为载体，
  // 由后端中间件展开为标准 query 参数（接口签名零改动）。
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
    if (packed) {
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
  (err) => {
    const status = err.response?.status
    const detail = err.response?.data?.detail
    const url = String(err.config?.url || '')
    const isLogin = url.includes('/auth/login')
    if (status === 401 && !isLogin) {
      localStorage.removeItem('token')
      router.push('/login')
      ElMessage.error((i18n.global as any).t('home.sessionExpired'))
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
