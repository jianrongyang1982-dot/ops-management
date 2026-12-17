<template>
  <div class="list-page query-page">
    <div class="target-split">
      <!-- 左：岗位树，可折叠；收起时由边缘箭头弹出；与右侧查询框同高 -->
      <div v-show="treeVisible" class="tree-pane">
        <div class="tree-head">
          <span>{{ t('personnel.treeTitle') }}</span>
          <el-tooltip :content="t('personnel.collapseTree')" placement="top">
            <span class="tree-toggle" @click="treeVisible = false"><el-icon><ArrowLeft /></el-icon></span>
          </el-tooltip>
        </div>
        <div class="tree-search">
          <el-input v-model="treeFilter" :placeholder="t('personnel.treeFilterPh')" clearable size="small">
            <template #prefix><el-icon><Search /></el-icon></template>
          </el-input>
        </div>
        <div class="tree-body">
          <div class="tree-all" :class="{ active: !selectedCode }" @click="selectAll">
            <el-icon><Files /></el-icon><span>{{ t('personnel.all') }}</span><span class="tree-count">{{ totalAccounts }}</span>
          </div>
          <el-tree
            ref="treeRef" :data="treeData" node-key="postcode"
            :props="{ label: 'label', children: 'children' }"
            :filter-node-method="filterNode" highlight-current :expand-on-click-node="false"
            :default-expanded-keys="expandedKeys" @node-click="onNodeClick"
          >
            <template #default="{ data }">
              <span class="tree-node">
                <span class="tree-node-label" :title="data.label">{{ data.label }}</span>
                <span class="tree-node-count">{{ data.count }}</span>
              </span>
            </template>
          </el-tree>
          <div v-if="!treeData.length" class="tree-empty">{{ t('personnel.treeEmpty') }}</div>
        </div>
      </div>
      <el-tooltip v-if="!treeVisible" :content="t('personnel.expandTree')" placement="right">
        <span class="tree-open-handle" @click="treeVisible = true"><el-icon><ArrowRight /></el-icon></span>
      </el-tooltip>

      <!-- 右：查询区 + 表格 -->
      <div class="right-pane">
        <div class="search-card">
          <el-form :inline="true" @submit.prevent>
            <el-form-item :label="t('personnel.kw')">
              <el-input
                v-model="keyword" :placeholder="t('personnel.kwPh')" clearable
                style="width: 220px" @keyup.enter="onSearch"
              />
            </el-form-item>
            <el-form-item :label="t('personnel.type')">
              <el-select v-model="accounttype" clearable :placeholder="t('personnel.typeAll')" style="width: 140px">
                <el-option v-for="o in typeOpts" :key="o.value" :label="o.label" :value="o.value" />
              </el-select>
            </el-form-item>
            <el-form-item :label="t('personnel.status')">
              <el-select v-model="status" clearable :placeholder="t('personnel.statusAll')" style="width: 120px">
                <el-option :label="t('personnel.statusOn')" :value="1" />
                <el-option :label="t('personnel.statusOff')" :value="0" />
              </el-select>
            </el-form-item>
            <el-form-item v-if="selectedPath" :label="t('personnel.treeTitle')">
              <el-tag closable size="small" effect="plain" @close="selectAll">{{ selectedPath }}</el-tag>
            </el-form-item>
          </el-form>
          <div class="search-card-actions">
            <el-button v-action="'query'" type="primary" :loading="loading" @click="onSearch">
              <el-icon><Search /></el-icon> {{ t('common.search') }}
            </el-button>
            <el-button @click="resetSearch"><el-icon><Refresh /></el-icon> {{ t('common.reset') }}</el-button>
          </div>
        </div>

        <div class="table-card">
          <div class="table-toolbar">
            <div class="table-toolbar-left">
              <span class="muted">{{ t('personnel.tip') }}</span>
            </div>
            <div class="table-toolbar-right">
              <span class="muted">{{ t('personnel.total', { n: total }) }}</span>
            </div>
          </div>

          <div class="table-flex">
            <el-table :data="rows" v-loading="loading" border stripe size="small" height="100%">
              <el-table-column type="index" :label="t('personnel.seq')" :index="indexMethod" width="60" align="center" fixed />
              <el-table-column prop="usercode" :label="t('personnel.colUser')" width="120" fixed show-overflow-tooltip />
              <el-table-column prop="accountname" :label="t('personnel.colName')" width="160" show-overflow-tooltip>
                <template #default="{ row }">{{ row.accountname || '—' }}</template>
              </el-table-column>
              <el-table-column :label="t('personnel.colAccType')" width="110" align="center">
                <template #default="{ row }">
                  <el-tag size="small" :type="row.accounttype === 9 ? 'info' : (row.accounttype === 1 ? 'warning' : 'success')" effect="plain">
                    {{ row.accounttype_label }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column :label="t('personnel.colStaffType')" min-width="150">
                <template #default="{ row }">
                  <template v-if="row.staff_types.length">
                    <el-tag v-for="s in row.staff_types" :key="s" size="small" type="warning" class="cell-tag">{{ s }}</el-tag>
                  </template>
                  <span v-else class="muted">—</span>
                </template>
              </el-table-column>
              <el-table-column :label="t('personnel.colPost')" min-width="240">
                <template #default="{ row }">
                  <template v-if="row.posts.length">
                    <el-tag v-for="p in row.posts" :key="p" size="small" class="cell-tag">{{ p }}</el-tag>
                  </template>
                  <span v-else class="muted">—</span>
                </template>
              </el-table-column>
              <el-table-column :label="t('personnel.colDept')" min-width="220">
                <template #default="{ row }">
                  <template v-if="row.depts && row.depts.length">
                    <el-tag v-for="d in row.depts" :key="d.deptcode" size="small" type="success" class="cell-tag">
                      {{ d.deptcode }} {{ d.deptname }}
                    </el-tag>
                  </template>
                  <span v-else class="muted">—</span>
                </template>
              </el-table-column>
              <el-table-column :label="t('personnel.colShopScope')" min-width="220">
                <template #default="{ row }">
                  <template v-if="row.depts && row.depts.length">
                    <div v-for="d in row.depts" :key="d.deptcode" class="scope-line">
                      <span class="scope-dept">{{ d.deptcode }}</span>
                      <el-tooltip placement="top" effect="dark" :disabled="!d.all && !d.shop_count">
                        <template #content>
                          <div class="scope-tip">
                            <div class="scope-tip-title">{{ d.deptcode }} {{ d.deptname }}</div>
                            <div v-if="d.all">{{ t('personnel.shopAllDesc') }}</div>
                            <div v-else-if="d.shop_count" class="scope-tip-list">
                              <span v-for="s in d.shops" :key="s" class="scope-tip-item">{{ s }}</span>
                            </div>
                          </div>
                        </template>
                        <el-tag size="small" :type="d.all ? 'warning' : 'info'" effect="plain">
                          {{ d.all ? t('personnel.shopAll') : (d.shop_count ? t('personnel.shopCount', { n: d.shop_count }) : t('personnel.shopNone')) }}
                        </el-tag>
                      </el-tooltip>
                    </div>
                  </template>
                  <span v-else class="muted">—</span>
                </template>
              </el-table-column>
              <el-table-column :label="t('personnel.colStatus')" width="90" align="center">
                <template #default="{ row }">
                  <el-tag size="small" :type="row.status === 1 ? 'success' : 'danger'">
                    {{ row.status === 1 ? t('personnel.statusOn') : t('personnel.statusOff') }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column :label="t('personnel.action')" width="120" align="center" fixed="right">
                <template #default="{ row }">
                  <el-button v-action="'reset_pwd'"
                    link type="primary" :loading="resetting === row.usercode"
                    :disabled="!row.usercode" @click="resetPwd(row)"
                  >
                    <el-icon><Key /></el-icon> {{ t('personnel.resetPwd') }}
                  </el-button>
                </template>
              </el-table-column>
            </el-table>
          </div>

          <div class="pager">
            <el-pagination
              v-model:current-page="page" v-model:page-size="pageSize"
              :total="total" :page-sizes="[20, 50, 100, 200]"
              layout="total, sizes, prev, pager, next, jumper"
              @size-change="onSizeChange" @current-change="loadData"
            />
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, nextTick, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search, Refresh, Key, Files, ArrowLeft, ArrowRight } from '@element-plus/icons-vue'
import { personnelApi } from '../../api/personnel'

const { t } = useI18n()

const keyword = ref('')
const accounttype = ref<number | ''>('')
const status = ref<number | ''>('')
const rows = ref<any[]>([])
const loading = ref(false)
const resetting = ref('')
const page = ref(1)
const pageSize = ref(20)
const total = ref(0)

// ---- 左侧岗位树 ----
interface PostNode { postcode: string; label: string; count: number; parentcode: string; children?: PostNode[] }
const treeVisible = ref(true)
const treeFilter = ref('')
const treeRef = ref<any>(null)
const positionItems = ref<any[]>([])
const totalAccounts = ref(0)
const selectedCode = ref('')
const selectedPath = ref('')
const selectedCodes = ref<string[]>([])

/** 由扁平岗位列表按 parentcode 组装成树 */
const treeData = computed<PostNode[]>(() => {
  const map = new Map<string, PostNode>()
  positionItems.value.forEach((x) => {
    map.set(x.postcode, { postcode: x.postcode, label: x.postname, count: x.count || 0, parentcode: String(x.parentcode || ''), children: [] })
  })
  const roots: PostNode[] = []
  map.forEach((node) => {
    const pc = node.parentcode
    if (pc && pc !== '0' && map.has(pc)) map.get(pc)!.children!.push(node)
    else roots.push(node)
  })
  return roots
})
const expandedKeys = computed(() => treeData.value.map((n) => n.postcode))

watch(treeFilter, (v) => treeRef.value?.filter(v))
watch(treeData, async (nodes) => {
  await nextTick()
  nodes.forEach((n) => {
    const node = treeRef.value?.getNode(n.postcode)
    if (node) node.expanded = true
  })
})
function filterNode(value: string, data: PostNode): boolean {
  if (!value) return true
  return String(data.label || '').toLowerCase().includes(value.toLowerCase())
}
/** 收集某节点 + 全部下级的岗位编码 */
function collectSubtree(data: PostNode): string[] {
  const out: string[] = []
  const walk = (n: PostNode) => {
    out.push(n.postcode)
    ;(n.children || []).forEach(walk)
  }
  walk(data)
  return out
}
function onNodeClick(data: PostNode) {
  selectedCode.value = data.postcode
  selectedCodes.value = collectSubtree(data)
  const parentName = treeData.value.find((n) => n.postcode === data.parentcode)?.label
  selectedPath.value = parentName ? `${parentName} / ${data.label}` : data.label
  page.value = 1
  loadData()
}
function selectAll() {
  selectedCode.value = ''
  selectedCodes.value = []
  selectedPath.value = ''
  treeRef.value?.setCurrentKey(null)
  page.value = 1
  loadData()
}

/** 账号类型下拉（与 ucsdb.account.accounttype 字典一致） */
const typeOpts = computed(() => [
  { value: 0, label: t('personnel.typeNormal') },
  { value: 1, label: t('personnel.typeTemp') },
  { value: 9, label: t('personnel.typeSystem') },
])

function indexMethod(i: number) {
  return (page.value - 1) * pageSize.value + i + 1
}
function onSizeChange() {
  page.value = 1
  loadData()
}
function onSearch() {
  page.value = 1
  loadData()
}
function resetSearch() {
  keyword.value = ''
  accounttype.value = ''
  status.value = ''
  selectAll()
}

async function loadData() {
  loading.value = true
  try {
    const params: any = {
      keyword: keyword.value.trim(),
      page: page.value,
      page_size: pageSize.value,
    }
    // 空值不发送，避免后端把空串当参数（422）
    if (accounttype.value !== '') params.accounttype = accounttype.value
    if (status.value !== '') params.status = status.value
    if (selectedCodes.value.length) params.postcodes = selectedCodes.value.join(',')
    const res: any = await personnelApi.list(params)
    rows.value = res.items || []
    total.value = res.total || 0
  } finally {
    loading.value = false
  }
}

async function loadPositions() {
  try {
    const res: any = await personnelApi.positions()
    positionItems.value = res.items || []
    totalAccounts.value = res.total_accounts || 0
  } catch {
    positionItems.value = []
  }
}

async function resetPwd(row: any) {
  try {
    await ElMessageBox.confirm(
      t('personnel.resetConfirm', { name: row.accountname || row.usercode, code: row.usercode }),
      t('common.tip'),
      { type: 'warning' },
    )
  } catch {
    return
  }
  resetting.value = row.usercode
  try {
    const res: any = await personnelApi.resetPassword(row.usercode)
    ElMessage.success(t('personnel.resetOk', { pwd: res.default_password || '123456' }))
  } catch (e: any) {
    ElMessage.error((t('personnel.resetFailed') || '') + (e?.message || ''))
  } finally {
    resetting.value = ''
  }
}

onMounted(async () => {
  await loadPositions()
  loadData()
})
</script>

<style scoped>
.muted { color: var(--el-text-color-secondary); font-size: 12px; }
.cell-tag { margin: 1px 4px 1px 0; }
.scope-line { display: flex; align-items: center; gap: 4px; margin: 1px 0; }
.scope-dept { font-size: 11px; color: var(--el-text-color-secondary); min-width: 42px; }
.scope-tip { max-width: 340px; }
.scope-tip-title { font-weight: 600; margin-bottom: 4px; }
.scope-tip-list { display: flex; flex-wrap: wrap; gap: 4px; max-height: 200px; overflow: auto; }
.scope-tip-item { display: inline-block; padding: 1px 6px; border-radius: 4px; background: rgba(255, 255, 255, 0.14); font-size: 12px; }
.query-page { overflow: hidden; }

/* 左右分栏：左树可折叠且与右侧查询框同高，右侧 查询区 + 表格 纵向排列 */
.target-split { flex: 1; min-height: 0; display: flex; gap: 10px; position: relative; }
.right-pane { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 12px; min-height: 0; }
.tree-pane {
  width: 240px; flex: 0 0 240px; display: flex; flex-direction: column;
  background: var(--fa-surface, #fff); border: 1px solid var(--fa-border, #e6e8ec);
  border-radius: 6px; box-shadow: var(--fa-shadow-card); overflow: hidden;
}
.tree-head {
  height: 38px; flex: 0 0 38px; display: flex; align-items: center; justify-content: space-between;
  padding: 0 10px; font-weight: 600; font-size: 13px;
  border-bottom: 1px solid var(--fa-border, #e6e8ec);
}
.tree-toggle { cursor: pointer; display: inline-flex; align-items: center; justify-content: center; width: 24px; height: 24px; border-radius: 4px; color: var(--el-text-color-secondary); }
.tree-toggle:hover { color: var(--el-color-primary); background: var(--el-fill-color-light); }
.tree-open-handle {
  position: absolute; left: 0; top: 50%; transform: translateY(-50%); z-index: 5;
  width: 18px; height: 44px; display: inline-flex; align-items: center; justify-content: center;
  border: 1px solid var(--fa-border, #e6e8ec); border-left: none; border-radius: 0 4px 4px 0;
  background: var(--fa-surface, #fff); color: var(--el-text-color-secondary); cursor: pointer;
  box-shadow: var(--fa-shadow-card);
}
.tree-open-handle:hover { color: var(--el-color-primary); }
.tree-search { padding: 8px; }
.tree-body { flex: 1; min-height: 0; overflow: auto; padding: 0 4px 8px; }
.tree-all {
  display: flex; align-items: center; gap: 6px; padding: 6px 10px; border-radius: 4px;
  font-size: 13px; cursor: pointer; margin-bottom: 2px;
}
.tree-all:hover, .tree-all.active { background: var(--el-fill-color-light); color: var(--el-color-primary); }
.tree-count, .tree-node-count { margin-left: auto; font-size: 11px; color: var(--el-text-color-secondary); }
.tree-node { display: flex; align-items: center; gap: 6px; width: 100%; padding-right: 6px; font-size: 13px; }
.tree-node-label { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.tree-empty { text-align: center; color: var(--el-text-color-secondary); font-size: 12px; padding: 16px 0; }
</style>
