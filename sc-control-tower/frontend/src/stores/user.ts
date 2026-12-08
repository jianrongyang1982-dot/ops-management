import { defineStore } from 'pinia'
import { ref, computed } from 'vue'

export interface CurrentUser {
  usercode?: string
  display_name?: string
  accountname?: string
  account_id?: number | string
  [key: string]: any
}

function readUser(): CurrentUser {
  try {
    return JSON.parse(localStorage.getItem('user') || '{}') || {}
  } catch {
    return {}
  }
}

/** 用户认证状态：token 与当前用户，替换各页面直接读写 localStorage。 */
export const useUserStore = defineStore('user', () => {
  const token = ref<string>(localStorage.getItem('token') || '')
  const user = ref<CurrentUser>(readUser())

  const isLogged = computed(() => !!token.value)
  const displayName = computed(() => user.value.display_name || user.value.accountname || user.value.usercode || '')

  function setToken(value: string) {
    token.value = value || ''
    if (token.value) localStorage.setItem('token', token.value)
    else localStorage.removeItem('token')
  }

  function setUser(value: CurrentUser) {
    user.value = value || {}
    localStorage.setItem('user', JSON.stringify(user.value))
  }

  function logout() {
    token.value = ''
    user.value = {}
    localStorage.removeItem('token')
    localStorage.removeItem('user')
  }

  return { token, user, isLogged, displayName, setToken, setUser, logout }
})
