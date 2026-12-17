import { watchEffect, type Directive, type DirectiveBinding } from 'vue'
import { useMenuStore } from '@/stores/menu'
import { useAppStore } from '@/stores/app'

/**
 * 按钮(功能)权限指令。
 * 用法：
 *   v-action="'menu_code:action'"        // 例：v-action="'container/list:export'"
 *   v-action="'action'"                  // 只写动作，菜单取「当前页面」(appStore.activePath)，推荐用于共用组件
 *   v-action="['menu_code', 'action']"
 *   v-action="{ menu: 'menu_code', action: 'query' }"
 * 修饰符：
 *   .disable  → 无权限时禁用元素（默认是隐藏 display:none）
 *
 * 说明：本指令只负责界面呈现层的显隐；真正的鉴权必须由后端接口把关。
 */
function parse(binding: DirectiveBinding): { menu: string; action: string } {
  const v = binding.value
  if (typeof v === 'string') {
    const idx = v.indexOf(':')
    if (idx === -1) {
      // 无冒号：视为「仅动作」，菜单取当前页面
      return { menu: '', action: v.trim() }
    }
    return { menu: v.slice(0, idx).trim(), action: v.slice(idx + 1).trim() }
  }
  if (Array.isArray(v)) {
    return { menu: String(v[0] ?? ''), action: String(v[1] ?? '') }
  }
  if (v && typeof v === 'object') {
    return { menu: String((v as any).menu ?? ''), action: String((v as any).action ?? '') }
  }
  return { menu: '', action: '' }
}

function apply(el: HTMLElement, binding: DirectiveBinding) {
  const store = useMenuStore()
  const app = useAppStore()
  const parsed = parse(binding)
  const action = parsed.action
  // 未显式指定菜单时，回退到当前活动页面路径（= 菜单编码）
  const menu = parsed.menu || (app.activePath || '')
  if (!action) return
  const ok = store.hasAction(menu, action)
  if (binding.modifiers.disable) {
    ;(el as HTMLButtonElement).disabled = !ok
    el.classList.toggle('is-action-disabled', !ok)
  } else {
    el.style.display = ok ? '' : 'none'
  }
}

// 记录每个元素对应的响应式副作用，便于卸载时清理
const stops = new WeakMap<HTMLElement, () => void>()

export const vAction: Directive<HTMLElement> = {
  mounted(el, binding) {
    // watchEffect 会追踪 store 的动作权限状态，权限加载完成后自动刷新显隐
    const stop = watchEffect(() => apply(el, binding))
    stops.set(el, stop)
  },
  updated(el, binding) {
    // 指令值变化（如菜单编码动态改变）时重新判定
    apply(el, binding)
  },
  unmounted(el) {
    const stop = stops.get(el)
    if (stop) { stop(); stops.delete(el) }
  },
}

export default vAction
