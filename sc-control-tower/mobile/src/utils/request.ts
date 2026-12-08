/**
 * 统一请求封装
 * - 自动携带 Bearer token
 * - 401 静默续期一次（refresh）后重试
 * - 429 限流/锁定提示后端文案
 */
import { getApiBase } from './config'
import { useAuthStore } from '../stores/auth'

interface RequestOptions {
  url: string
  method?: 'GET' | 'POST' | 'PUT' | 'DELETE'
  data?: any
  params?: Record<string, any>
  header?: Record<string, string>
  silent?: boolean
}

let renewing: Promise<boolean> | null = null

async function renewToken(): Promise<boolean> {
  if (renewing) return renewing
  renewing = (async () => {
    const auth = useAuthStore()
    try {
      const res: any = await rawRequest({
        url: '/auth/refresh',
        method: 'POST',
        header: { Authorization: `Bearer ${auth.token}` },
        silent: true,
      })
      const next = res?.access_token || res?.token || ''
      if (!next) return false
      auth.setToken(next)
      return true
    } catch {
      return false
    } finally {
      renewing = null
    }
  })()
  return renewing
}

function buildUrl(url: string, params?: Record<string, any>): string {
  const full = url.startsWith('http') ? url : `${getApiBase()}${url}`
  const query: string[] = []
  for (const [k, v] of Object.entries(params || {})) {
    if (v === undefined || v === null || v === '') continue
    query.push(`${encodeURIComponent(k)}=${encodeURIComponent(String(v))}`)
  }
  return query.length ? `${full}${full.includes('?') ? '&' : '?'}${query.join('&')}` : full
}

function rawRequest(opts: RequestOptions & { _retried?: boolean }): Promise<any> {
  const auth = useAuthStore()
  const header: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(opts.header || {}),
  }
  if (auth.token && !header.Authorization) {
    header.Authorization = `Bearer ${auth.token}`
  }
  return new Promise((resolve, reject) => {
    uni.request({
      url: buildUrl(opts.url, opts.params),
      method: opts.method || 'GET',
      data: opts.data,
      header,
      success: async (res: any) => {
        const status = res.statusCode
        const body = res.data
        // 401：静默续期后重试一次；refresh 本身失败则跳登录
        if (status === 401 && !opts._retried && !opts.url.includes('/auth/refresh')) {
          const ok = await renewToken()
          if (ok) {
            resolve(await rawRequest({ ...opts, _retried: true }))
            return
          }
          auth.logout()
          reject(new Error('登录已过期，请重新登录'))
          return
        }
        if (status >= 200 && status < 300) {
          resolve(body)
          return
        }
        const detail = body?.detail || body?.error || `请求失败（${status}）`
        if (status === 401 && !opts.silent) auth.logout()
        if (!opts.silent) {
          uni.showToast({ title: String(detail).slice(0, 40), icon: 'none', duration: 2500 })
        }
        reject(new Error(String(detail)))
      },
      fail: (err: any) => {
        if (!opts.silent) uni.showToast({ title: '网络异常，请检查连接', icon: 'none' })
        reject(err)
      },
    })
  })
}

export const request = {
  get: (url: string, params?: Record<string, any>, silent = false) => rawRequest({ url, method: 'GET', params, silent }),
  post: (url: string, data?: any, silent = false) => rawRequest({ url, method: 'POST', data, silent }),
  put: (url: string, data?: any, silent = false) => rawRequest({ url, method: 'PUT', data, silent }),
  delete: (url: string, params?: Record<string, any>, silent = false) => rawRequest({ url, method: 'DELETE', params, silent }),
  raw: rawRequest,
}
