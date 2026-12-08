/**
 * 子页面跳转工具。
 *
 * 地址栏固定为 #/page，菜单切换由 Home 内部维护的 activePath 驱动，
 * 子页面不能直接 router.push（那样会离开 Home 并丢掉目标页面）。
 * 统一改为派发 window 事件，由 Home 监听后切换内部视图。
 *
 * 示例：
 *   navigate('/issue/create')
 *   navigate(`/issue/detail/${id}`)
 */
export function navigate(path: string) {
  if (!path) return
  window.dispatchEvent(new CustomEvent('app:navigate', { detail: { path } }))
}
