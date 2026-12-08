/**
 * App 启动检查更新
 * - 只读取后端 /api/app/version 发布的版本清单
 * - wgt：下载后校验 sha256，再 plus.runtime.install，重启生效
 * - APK：下载后交给 plus.runtime.install 唤起系统安装
 * - store：跳转 App Store，不做热更新
 */
import { request } from './request'
import { getApiOrigin } from './config'
import { sha256Bytes } from './sha256'

interface VersionInfo {
  update: boolean
  latest: string
  versionCode: number
  type: 'wgt' | 'full' | 'store' | string
  url: string
  sha256: string
  force: boolean
  note: string
}

interface CurrentInfo {
  platform: string
  nativeVersion: string
  nativeCode: number
  wgtVersion: string
}

function resolveUrl(url: string): string {
  if (/^https?:\/\//i.test(url)) return url
  const origin = getApiOrigin()
  return `${origin}${url.startsWith('/') ? url : `/${url}`}`
}

async function fetchVersion(info: CurrentInfo): Promise<VersionInfo> {
  return await request.get(
    '/app/version',
    {
      platform: info.platform,
      version: info.nativeVersion,
      code: info.nativeCode,
      wgt: info.wgtVersion,
    },
    true,
  ) as VersionInfo
}

// #ifdef APP-PLUS
function currentInfo(): Promise<CurrentInfo> {
  return new Promise((resolve) => {
    let platform = 'android'
    let nativeVersion = ''
    let nativeCode = 0
    try {
      platform = String((plus.os as any).name || 'android').toLowerCase()
      const runtime = plus.runtime as any
      nativeVersion = String(runtime.version || '')
      nativeCode = Number(runtime.versionCode || 0)
      const fallback = (): void => resolve({
        platform,
        nativeVersion,
        nativeCode,
        wgtVersion: nativeVersion,
      })
      runtime.getProperty(runtime.appid, (widget: any) => {
        resolve({
          platform,
          nativeVersion,
          nativeCode,
          wgtVersion: String(widget?.version || nativeVersion),
        })
      }, fallback)
    } catch {
      resolve({ platform, nativeVersion, nativeCode, wgtVersion: nativeVersion })
    }
  })
}

function downloadFile(url: string): Promise<string> {
  return new Promise((resolve, reject) => {
    uni.downloadFile({
      url,
      success: (res: any) => {
        if (res.statusCode === 200 && res.tempFilePath) resolve(res.tempFilePath)
        else reject(new Error(`下载失败（HTTP ${res.statusCode}）`))
      },
      fail: (err: any) => reject(new Error(err?.errMsg || '下载失败')),
    })
  })
}

function fileSha256(filePath: string): Promise<string> {
  return new Promise((resolve, reject) => {
    plus.io.resolveLocalFileSystemURL(filePath, (entry: any) => {
      entry.file((file: any) => {
        const reader = new (plus.io as any).FileReader()
        reader.onloadend = () => {
          try {
            resolve(sha256Bytes(new Uint8Array(reader.result as ArrayBuffer)))
          } catch (e) {
            reject(e)
          }
        }
        reader.onerror = () => reject(new Error('读取更新包失败'))
        reader.readAsArrayBuffer(file)
      }, () => reject(new Error('读取更新包失败')))
    }, () => reject(new Error('更新包路径无效')))
  })
}

function installPackage(filePath: string, force: boolean): Promise<void> {
  return new Promise((resolve, reject) => {
    plus.runtime.install(
      filePath,
      { force },
      () => resolve(),
      (err: any) => reject(new Error(err?.message || err?.errMsg || '安装失败')),
    )
  })
}

function confirm(title: string, content: string, showCancel: boolean): Promise<boolean> {
  return new Promise((resolve) => {
    uni.showModal({
      title,
      content,
      showCancel,
      success: (res: any) => resolve(!!res.confirm),
      fail: () => resolve(false),
    })
  })
}

async function checkOnApp(silent: boolean): Promise<void> {
  const info = await currentInfo()
  const latest = await fetchVersion(info)
  if (!latest?.update || !latest.url) {
    if (!silent) uni.showToast({ title: '当前已是最新版本', icon: 'none' })
    return
  }

  if (latest.type === 'store') {
    const ok = await confirm('发现新版本', latest.note || `最新版本 ${latest.latest}`, true)
    if (ok && latest.url) plus.runtime.openURL(latest.url)
    return
  }

  const promptKey = `mobile_update_prompt_${latest.latest}`
  if (!latest.force && uni.getStorageSync(promptKey)) return
  const ok = await confirm(
    '发现新版本',
    latest.note || `最新版本 ${latest.latest}，是否立即更新？`,
    !latest.force,
  )
  if (!ok) {
    if (!latest.force) uni.setStorageSync(promptKey, '1')
    return
  }

  uni.showLoading({ title: '下载中…', mask: true })
  try {
    const filePath = await downloadFile(resolveUrl(latest.url))
    const expected = String(latest.sha256 || '').trim().toLowerCase()
    if (expected) {
      const actual = await fileSha256(filePath)
      if (actual.toLowerCase() !== expected) throw new Error('更新包校验失败，已取消更新')
    }
    uni.hideLoading()

    if (latest.type === 'wgt') {
      await installPackage(filePath, false)
      const restart = await confirm('更新完成', '新版本将在重启后生效，是否立即重启？', true)
      if (restart) plus.runtime.restart()
    } else {
      installPackage(filePath, false).catch(() => undefined)
      await confirm('更新包已下载', '即将进入系统安装界面，请按提示完成安装。', false)
    }
    uni.removeStorageSync(promptKey)
  } catch (e: any) {
    uni.hideLoading()
    uni.showToast({ title: e?.message || '更新失败', icon: 'none', duration: 3000 })
  }
}
// #endif

export async function checkAppUpdate(silent = true): Promise<void> {
  // #ifdef APP-PLUS
  try {
    await checkOnApp(silent)
  } catch {
    // 检查更新失败不能影响正常进入 App
  }
  // #endif
}
