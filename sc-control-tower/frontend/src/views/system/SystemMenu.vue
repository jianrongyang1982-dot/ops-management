<template>
  <div class="list-page">
    <div class="search-card">
      <el-form :inline="true" @submit.prevent="load">
        <el-form-item :label="L.kw">
          <el-input v-model="kw" :placeholder="L.kwPh" clearable style="width: 260px" @keyup.enter="load" />
        </el-form-item>
      </el-form>
      <div class="search-card-actions">
        <el-button @click="reload"><el-icon><Refresh /></el-icon> {{ t('common.reset') }}</el-button>
        <el-button type="primary" :loading="loading" @click="load"><el-icon><Search /></el-icon> {{ t('common.search') }}</el-button>
      </div>
    </div>

    <div class="table-card" v-loading="loading">
      <div class="table-toolbar">
        <div class="table-toolbar-left">
          <span class="muted">{{ L.tip }}</span>
        </div>
        <div class="table-toolbar-right">
          <el-tooltip :content="L.refresh" placement="top">
            <span class="table-toolbar-icon" @click="load"><el-icon><Refresh /></el-icon></span>
          </el-tooltip>
        </div>
      </div>

      <div class="table-flex">
        <div class="mc-scroll">
          <el-empty v-if="!groups.length" :description="L.empty" />
          <div v-for="g in groups" :key="g.code" class="mc-group">
            <div class="mc-group-head">
              <span class="mc-group-name">{{ isZh ? g.name : (g.name_en || g.name) }}</span>
              <span class="mc-group-code">{{ g.code }}</span>
              <span class="mc-group-sort">
                <span class="mc-lbl">{{ L.groupSort }}</span>
                <el-input-number v-model="g.editSort" :min="0" :max="9999" size="small" controls-position="right" style="width: 110px" />
                <el-button size="small" :loading="savingKey === ('g:' + g.code)" @click="saveGroupSort(g)">{{ t('common.save') }}</el-button>
              </span>
            </div>

            <el-table :data="g.menus" size="small" border stripe>
              <el-table-column type="index" :label="L.seq" width="60" align="center" />
              <el-table-column :label="L.menuCode" min-width="220">
                <template #default="{ row }"><el-input v-model="row.editCode" size="small" /></template>
              </el-table-column>
              <el-table-column :label="L.menuName" min-width="150">
                <template #default="{ row }"><el-input v-model="row.editName" size="small" /></template>
              </el-table-column>
              <el-table-column :label="L.menuNameEn" min-width="170">
                <template #default="{ row }"><el-input v-model="row.editNameEn" size="small" /></template>
              </el-table-column>
              <el-table-column :label="L.menuSort" width="130">
                <template #default="{ row }">
                  <el-input-number v-model="row.editSort" :min="0" :max="9999" size="small" controls-position="right" style="width: 100px" />
                </template>
              </el-table-column>
              <el-table-column :label="L.status" width="90" align="center">
                <template #default="{ row }">
                  <el-tag size="small" :type="row.status ? 'success' : 'info'">{{ row.status ? L.enabled : L.disabled }}</el-tag>
                </template>
              </el-table-column>
              <el-table-column :label="t('common.action')" width="90" align="center">
                <template #default="{ row }">
                  <el-tooltip :content="t('common.save')" placement="top">
                    <el-button link type="primary" class="op-btn" :loading="savingKey === String(row.id)" @click="saveRow(row)">
                      <el-icon><Check /></el-icon>
                    </el-button>
                  </el-tooltip>
                </template>
              </el-table-column>
            </el-table>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage } from 'element-plus'
import { Search, Refresh, Check } from '@element-plus/icons-vue'
import { useAppStore } from '../../stores/app'
import api from '../../api'

const { t, locale } = useI18n()
const appStore = useAppStore()
const isZh = computed(() => appStore.lang === 'zhCN')

const ZH = {
  kw: '关键字', kwPh: '菜单号 / 名称 / 分组',
  tip: '可修改菜单号(menu_code)、名称与每组/每个菜单的序号；改菜单号会自动同步路由与角色授权。',
  refresh: '刷新',
  empty: '暂无菜单',
  groupSort: '组排序', seq: '序号',
  menuCode: '菜单号', menuName: '菜单名称', menuNameEn: '英文名', menuSort: '菜单排序',
  status: '状态', enabled: '启用', disabled: '停用',
  loadFail: '菜单加载失败', saveFail: '保存失败',
}
const EN: typeof ZH = {
  kw: 'Keyword', kwPh: 'Menu code / name / group',
  tip: 'Edit menu code, names and per-group / per-menu order. Changing a code syncs route and role grants automatically.',
  refresh: 'Refresh',
  empty: 'No menus',
  groupSort: 'Group Order', seq: 'No.',
  menuCode: 'Menu Code', menuName: 'Menu Name', menuNameEn: 'English Name', menuSort: 'Menu Order',
  status: 'Status', enabled: 'Enabled', disabled: 'Disabled',
  loadFail: 'Failed to load menus', saveFail: 'Save failed',
}
const L = computed(() => (locale.value === 'zhCN' ? ZH : EN))

interface MenuRow {
  id: number
  code: string
  name: string
  name_en: string
  group_code: string
  group_name: string
  group_name_en: string
  group_sort: number
  sort_no: number
  status: number
  editCode: string
  editName: string
  editNameEn: string
  editSort: number
}
interface GroupRow {
  code: string
  name: string
  name_en: string
  sort: number
  editSort: number
  menus: MenuRow[]
}

const groups = ref<GroupRow[]>([])
const kw = ref('')
const loading = ref(false)
const savingKey = ref('')

function buildGroups(items: any[]): GroupRow[] {
  const map: Record<string, GroupRow> = {}
  const order: string[] = []
  for (const it of items) {
    const key = it.group_code || ''
    if (!map[key]) {
      map[key] = {
        code: key, name: it.group_name, name_en: it.group_name_en,
        sort: it.group_sort, editSort: it.group_sort, menus: [],
      }
      order.push(key)
    }
    map[key].menus.push({
      id: it.id, code: it.code, name: it.name, name_en: it.name_en,
      group_code: it.group_code, group_name: it.group_name, group_name_en: it.group_name_en,
      group_sort: it.group_sort, sort_no: it.sort_no, status: it.status,
      editCode: it.code, editName: it.name, editNameEn: it.name_en || '', editSort: it.sort_no,
    })
  }
  return order.map((k) => map[k])
}

async function load() {
  loading.value = true
  try {
    const res: any = await api.get('/menu/all-items')
    let items: any[] = res.items || []
    const k = kw.value.trim().toLowerCase()
    if (k) {
      items = items.filter((it) => {
        const hay = `${it.code} ${it.name} ${it.name_en || ''} ${it.group_name || ''} ${it.group_name_en || ''}`.toLowerCase()
        return hay.includes(k)
      })
    }
    groups.value = buildGroups(items)
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || e?.message || L.value.loadFail)
  } finally {
    loading.value = false
  }
}

function reload() {
  kw.value = ''
  load()
}

async function saveRow(row: MenuRow) {
  savingKey.value = String(row.id)
  try {
    await api.put(`/menu/item/${row.id}`, {
      menu_code: row.editCode, menu_name: row.editName,
      menu_name_en: row.editNameEn, sort_no: row.editSort,
    })
    ElMessage.success(t('common.saved'))
    await load()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || e?.message || L.value.saveFail)
  } finally {
    savingKey.value = ''
  }
}

async function saveGroupSort(g: GroupRow) {
  const first = g.menus[0]
  if (!first) return
  savingKey.value = 'g:' + g.code
  try {
    await api.put(`/menu/item/${first.id}`, { group_sort: g.editSort })
    ElMessage.success(t('common.saved'))
    await load()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || e?.message || L.value.saveFail)
  } finally {
    savingKey.value = ''
  }
}

onMounted(load)
</script>

<style scoped>
.muted { color: var(--el-text-color-secondary); font-size: 12px; }
.mc-scroll { height: 100%; overflow: auto; padding: 4px; }
.mc-group { margin-bottom: 14px; }
.mc-group-head {
  display: flex; align-items: center; gap: 10px;
  padding: 6px 8px; background: var(--el-fill-color-light, #f5f7fa);
  border: 1px solid var(--el-border-color-lighter, #ebeef5); border-radius: 4px;
}
.mc-group-name { font-weight: 600; font-size: 14px; color: var(--el-text-color-primary, #303133); }
.mc-group-code { font-family: monospace; font-size: 12px; color: var(--el-text-color-secondary); }
.mc-group-sort { margin-left: auto; display: flex; align-items: center; gap: 8px; }
.mc-lbl { font-size: 12px; color: var(--el-text-color-secondary); }
</style>
