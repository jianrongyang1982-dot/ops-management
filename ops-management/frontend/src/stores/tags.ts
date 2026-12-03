import { defineStore } from 'pinia'
import { ref, computed } from 'vue'

export interface TagItem {
  path: string
  title: string
  fixed: boolean
}

/** 顶部多标签页导航状态（本阶段不持久化，与既有行为一致）。 */
export const useTagsStore = defineStore('tags', () => {
  const tags = ref<TagItem[]>([{ path: '/home', title: '首页', fixed: true }])

  const paths = computed(() => tags.value.map((t) => t.path))

  function add(path: string, title: string) {
    if (!path || path === '/login') return
    if (!tags.value.some((t) => t.path === path)) {
      tags.value.push({ path, title, fixed: false })
    }
  }

  function updateTitles(getTitle: (path: string) => string) {
    tags.value.forEach((t) => { t.title = getTitle(t.path) })
  }

  function remove(path: string): number {
    const idx = tags.value.findIndex((t) => t.path === path)
    if (idx < 0 || tags.value[idx].fixed) return -1
    tags.value.splice(idx, 1)
    return idx
  }

  function closeAll() {
    tags.value = tags.value.filter((t) => t.fixed)
  }

  function closeOther(path: string) {
    const current = tags.value.find((t) => t.path === path)
    tags.value = tags.value.filter((t) => t.fixed || t.path === path)
    if (!tags.value.some((t) => t.path === path) && current) tags.value.unshift(current)
  }

  return { tags, paths, add, updateTitles, remove, closeAll, closeOther }
})
