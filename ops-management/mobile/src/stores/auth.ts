import { defineStore } from 'pinia'
import { ref, computed } from 'vue'

const TOKEN_KEY = 'mobile_token'
const USER_KEY = 'mobile_user'
const SAVED_ACCOUNT_KEY = 'mobile_saved_account'

interface AuthUser {
  usercode: string
  accountname: string
  display_name?: string
}

export const useAuthStore = defineStore('auth', () => {
  const token = ref('')
  const user = ref<AuthUser | null>(null)
  const isLogged = computed(() => !!token.value)

  function restore() {
    try {
      token.value = uni.getStorageSync(TOKEN_KEY) || ''
      const raw = uni.getStorageSync(USER_KEY)
      user.value = raw ? JSON.parse(raw) : null
    } catch { /* ignore */ }
  }

  function setToken(value: string) {
    token.value = value || ''
    uni.setStorageSync(TOKEN_KEY, token.value)
  }

  function setUser(value: AuthUser | null) {
    user.value = value
    uni.setStorageSync(USER_KEY, value ? JSON.stringify(value) : '')
  }

  function getSavedAccount(): { usercode: string; password: string; remember: boolean } {
    try {
      const raw = uni.getStorageSync(SAVED_ACCOUNT_KEY)
      const obj = raw ? JSON.parse(raw) : {}
      return { usercode: obj.usercode || '', password: obj.password || '', remember: !!obj.remember }
    } catch { return { usercode: '', password: '', remember: false } }
  }

  function saveAccount(usercode: string, password: string, remember: boolean) {
    if (remember) {
      uni.setStorageSync(SAVED_ACCOUNT_KEY, JSON.stringify({ usercode, password, remember: true }))
    } else {
      uni.removeStorageSync(SAVED_ACCOUNT_KEY)
    }
  }

  function logout() {
    token.value = ''
    user.value = null
    uni.removeStorageSync(TOKEN_KEY)
    uni.removeStorageSync(USER_KEY)
    uni.reLaunch({ url: '/pages/login/login' })
  }

  return { token, user, isLogged, restore, setToken, setUser, getSavedAccount, saveAccount, logout }
})
