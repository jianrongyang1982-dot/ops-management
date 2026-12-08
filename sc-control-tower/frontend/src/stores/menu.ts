import { defineStore } from 'pinia'
import { ref } from 'vue'
import api from '@/api'

export interface MenuItem {
  code: string
  name: string
  name_en?: string
  path: string
  icon?: string
  group_code?: string
}

export interface MenuGroup {
  code: string
  name: string
  name_en?: string
  menus: MenuItem[]
}

/** 动态菜单与个人收藏夹。未分配角色时后端默认返回全量菜单。 */
export const useMenuStore = defineStore('menu', () => {
  const groups = ref<MenuGroup[]>([])
  const loading = ref(false)
  const favoriteCodes = ref<string[]>([])

  async function loadMenus() {
    loading.value = true
    try {
      const res: any = await api.get('/menu/my-menus')
      groups.value = (res.groups || []).filter((g: MenuGroup) => g.code !== 'home')
    } catch {
      groups.value = []
    } finally {
      loading.value = false
    }
  }

  async function loadFavorites() {
    try {
      const res: any = await api.get('/menu/my-favorites')
      favoriteCodes.value = (res.items || []).map((x: MenuItem) => x.code)
    } catch {
      favoriteCodes.value = []
    }
  }

  async function toggleFavorite(code: string) {
    const set = new Set(favoriteCodes.value)
    if (set.has(code)) set.delete(code)
    else set.add(code)
    try {
      const res: any = await api.post('/menu/my-favorites', { menu_codes: [...set] })
      favoriteCodes.value = (res.items || []).map((x: MenuItem) => x.code)
    } catch {
      // api 拦截器已提示
    }
  }

  function isFavorite(code: string) {
    return favoriteCodes.value.includes(code)
  }

  return { groups, loading, favoriteCodes, loadMenus, loadFavorites, toggleFavorite, isFavorite }
})
