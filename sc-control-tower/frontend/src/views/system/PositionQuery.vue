<template>
  <div class="list-page">
    <div class="search-card">
      <el-form :inline="true" @submit.prevent>
        <el-form-item :label="t('position.kw')">
          <el-input
            v-model="keyword" :placeholder="t('position.kwPh')" clearable
            style="width: 260px" @keyup.enter="loadData"
          >
            <template #prefix><el-icon><Search /></el-icon></template>
          </el-input>
        </el-form-item>
      </el-form>
      <div class="search-card-actions">
        <el-button type="primary" :loading="loading" @click="loadData">
          <el-icon><Search /></el-icon> {{ t('common.search') }}
        </el-button>
        <el-button @click="resetSearch"><el-icon><Refresh /></el-icon> {{ t('common.reset') }}</el-button>
      </div>
    </div>

    <div class="table-card">
      <div class="table-toolbar">
        <div class="table-toolbar-left">
          <span class="muted">{{ t('position.readonlyTip') }}</span>
        </div>
        <div class="table-toolbar-right">
          <span class="muted">{{ t('position.total', { n: total }) }}</span>
        </div>
      </div>

      <div class="tree-flex" v-loading="loading">
        <el-tree
          ref="treeRef"
          :data="treeData" node-key="postcode"
          :props="{ label: 'label', children: 'children' }"
          :default-expand-all="true" :expand-on-click-node="false"
          :filter-node-method="filterNode"
        >
          <template #default="{ data }">
            <span class="post-node">
              <el-icon class="post-icon" :class="data.isdir ? 'is-dir' : 'is-leaf'">
                <FolderOpened v-if="data.isdir" /><User v-else />
              </el-icon>
              <span class="post-code">{{ data.postcode }}</span>
              <span class="post-name">- {{ data.postname }}</span>
              <el-tag v-if="data.isdir" size="small" type="info" effect="plain" class="post-tag">{{ t('position.dir') }}</el-tag>
              <el-tag v-if="data.status !== 1" size="small" type="danger" effect="plain" class="post-tag">{{ t('position.disabled') }}</el-tag>
            </span>
          </template>
        </el-tree>
        <div v-if="!treeData.length && !loading" class="tree-empty">{{ t('position.empty') }}</div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, nextTick, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { Search, Refresh, FolderOpened, User } from '@element-plus/icons-vue'
import { personnelApi } from '../../api/personnel'

const { t } = useI18n()

const keyword = ref('')
const rows = ref<any[]>([])
const loading = ref(false)
const total = ref(0)
const treeRef = ref<any>(null)

function buildTree(list: any[]) {
  const map = new Map<string, any>()
  list.forEach((x) => {
    map.set(x.postcode, { ...x, label: `${x.postcode} - ${x.postname}`, children: [] })
  })
  const roots: any[] = []
  map.forEach((node) => {
    const pc = String(node.parentcode || '')
    if (pc && pc !== '0' && map.has(pc)) map.get(pc)!.children.push(node)
    else roots.push(node)
  })
  return roots
}

const treeData = computed(() => buildTree(rows.value))

function filterNode(value: string, data: any): boolean {
  if (!value) return true
  const v = value.toLowerCase()
  return String(data.label || '').toLowerCase().includes(v)
}
watch(keyword, (v) => treeRef.value?.filter(v))

async function loadData() {
  loading.value = true
  try {
    const res: any = await personnelApi.positions()
    rows.value = res.items || []
    total.value = res.total || rows.value.length
    await nextTick()
    treeRef.value?.filter(keyword.value)
  } finally {
    loading.value = false
  }
}

function resetSearch() {
  keyword.value = ''
  loadData()
}

onMounted(loadData)
</script>

<style scoped>
.muted { color: var(--el-text-color-secondary); font-size: 12px; }
.tree-flex { flex: 1; min-height: 0; overflow: auto; padding: 10px 14px; }
.post-node { display: inline-flex; align-items: center; gap: 6px; font-size: 13px; }
.post-icon.is-dir { color: var(--el-color-primary); }
.post-icon.is-leaf { color: var(--el-text-color-secondary); }
.post-code { font-weight: 600; }
.post-name { color: var(--el-text-color-regular); }
.post-tag { margin-left: 6px; }
.tree-empty { text-align: center; color: var(--el-text-color-secondary); font-size: 13px; padding: 24px 0; }
</style>
