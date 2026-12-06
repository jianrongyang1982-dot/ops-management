/**
 * API 基址配置
 * - H5 开发：默认走 vite proxy 的相对路径 /api
 * - App 模拟器/真机：默认走局域网地址，可在「配置中心」修改
 * - 配置中心保存后立即生效，不需要重启 App
 */
export type ServerProtocol = 'http' | 'https'

export interface ServerConfig {
  protocol: ServerProtocol
  host: string
  port: string
  prefix: string
}

const SERVER_CONFIG_KEY = 'mobile_server_config'
const DEFAULT_PREFIX = '/api'

const ENV_API_BASE = String(import.meta.env.VITE_API_BASE || '').trim().replace(/\/+$/, '')

function defaultServerConfig(): ServerConfig {
  // #ifdef APP-PLUS
  return { protocol: 'http', host: '192.168.3.59', port: '8001', prefix: DEFAULT_PREFIX }
  // #endif
  return { protocol: 'http', host: '', port: '', prefix: DEFAULT_PREFIX }
}

function normalizePrefix(value: any): string {
  let prefix = String(value || '').trim()
  if (!prefix) return DEFAULT_PREFIX
  if (!prefix.startsWith('/')) prefix = `/${prefix}`
  return prefix.replace(/\/+$/, '') || DEFAULT_PREFIX
}

function parseBase(base: string): ServerConfig | null {
  const text = String(base || '').trim()
  const match = text.match(/^(https?):\/\/([^/:]+)(?::(\d+))?(\/.*)?$/i)
  if (!match) return null
  return {
    protocol: match[1].toLowerCase() === 'https' ? 'https' : 'http',
    host: match[2],
    port: match[3] || '',
    prefix: normalizePrefix(match[4] || DEFAULT_PREFIX),
  }
}

/** 统一清洗用户输入：允许直接粘贴 http://host:port/api */
export function normalizeServerConfig(input: ServerConfig): ServerConfig {
  let protocol: ServerProtocol = input.protocol === 'https' ? 'https' : 'http'
  let host = String(input.host || '').trim()
  let port = String(input.port || '').trim()
  let prefix = normalizePrefix(input.prefix)

  const pasted = host.match(/^(https?):\/\/([^/:]+)(?::(\d+))?(\/.*)?$/i)
  if (pasted) {
    protocol = pasted[1].toLowerCase() === 'https' ? 'https' : 'http'
    host = pasted[2]
    if (pasted[3] && !port) port = pasted[3]
    if (pasted[4]) prefix = normalizePrefix(pasted[4])
  } else {
    host = host.replace(/\/.*$/, '')
    const hostPort = host.match(/^([^:]+):(\d+)$/)
    if (hostPort) {
      host = hostPort[1]
      if (!port) port = hostPort[2]
    }
  }

  return { protocol, host, port, prefix }
}

export function getServerConfig(): ServerConfig {
  try {
    const raw = uni.getStorageSync(SERVER_CONFIG_KEY)
    if (raw) {
      const obj = typeof raw === 'string' ? JSON.parse(raw) : raw
      if (obj && typeof obj === 'object') {
        return normalizeServerConfig({
          protocol: obj.protocol === 'https' ? 'https' : 'http',
          host: obj.host || '',
          port: obj.port || '',
          prefix: obj.prefix || DEFAULT_PREFIX,
        })
      }
    }
  } catch { /* 配置损坏时回退默认值 */ }

  if (ENV_API_BASE) {
    const fromEnv = parseBase(ENV_API_BASE)
    if (fromEnv) return fromEnv
  }
  return defaultServerConfig()
}

export function getDefaultServerConfig(): ServerConfig {
  return defaultServerConfig()
}

export function saveServerConfig(input: ServerConfig): ServerConfig {
  const cfg = normalizeServerConfig(input)
  uni.setStorageSync(SERVER_CONFIG_KEY, JSON.stringify(cfg))
  return cfg
}

export function resetServerConfig(): ServerConfig {
  uni.removeStorageSync(SERVER_CONFIG_KEY)
  return getServerConfig()
}

export function hasCustomServer(): boolean {
  try {
    return !!uni.getStorageSync(SERVER_CONFIG_KEY)
  } catch { return false }
}

export function buildApiBase(input: ServerConfig): string {
  const cfg = normalizeServerConfig(input)
  if (!cfg.host) return cfg.prefix || DEFAULT_PREFIX
  const port = cfg.port ? `:${cfg.port}` : ''
  return `${cfg.protocol}://${cfg.host}${port}${cfg.prefix}`
}

/** 当前生效的 API 基址：用户配置 > 构建环境变量 > 平台默认 */
export function getApiBase(): string {
  if (hasCustomServer()) return buildApiBase(getServerConfig())
  if (ENV_API_BASE) return ENV_API_BASE
  return buildApiBase(defaultServerConfig())
}

/** 当前服务源地址，例如 http://192.168.3.59:8001 */
export function getApiOrigin(): string {
  const base = getApiBase()
  const match = base.match(/^(https?:\/\/[^/]+)/i)
  return match ? match[1] : ''
}

/** 是否显示 mock 数据提示（截图中的原型说明） */
export const SHOW_PROTOCOL_NOTE = false
