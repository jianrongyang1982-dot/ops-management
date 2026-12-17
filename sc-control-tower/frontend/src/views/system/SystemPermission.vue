<template>
  <div class="list-page" v-loading="loading">
    <div class="table-card perm-card">
      <el-tabs v-model="tab" class="perm-tabs">
        <el-tab-pane :label="t('perm.roleTab')" name="role">
          <div class="table-toolbar">
            <div class="table-toolbar-left">
              <el-button v-action="'create'" type="primary" size="small" @click="openRole()">{{ t('perm.addRole') }}</el-button>
            </div>
            <div class="table-toolbar-right">
              <el-tooltip :content="t('common.refresh')" placement="top">
                <span class="table-toolbar-icon" @click="loadRoles"><el-icon><Refresh /></el-icon></span>
              </el-tooltip>
            </div>
          </div>
          <div class="table-flex">
            <el-table :data="rolePaged" size="small" border stripe height="100%">
              <el-table-column type="index" :label="t('perm.sn')" :index="roleIndexMethod" width="66" align="center" />
              <el-table-column prop="role_code" :label="t('perm.roleCode')" width="150" />
              <el-table-column :label="t('perm.roleName')" min-width="180">
                <template #default="{ row }">{{ isZh ? row.role_name : (row.role_name_en || row.role_name) }}</template>
              </el-table-column>
              <el-table-column prop="remark" :label="t('perm.remark')" min-width="200" />
              <el-table-column :label="t('perm.admin')" width="100" align="center">
                <template #default="{ row }"><el-tag v-if="row.is_admin" type="warning" size="small">{{ t('common.yes') }}</el-tag><span v-else>-</span></template>
              </el-table-column>
              <el-table-column prop="menu_count" :label="t('perm.menuCount')" width="100" align="center" />
              <el-table-column prop="user_count" :label="t('perm.userCount')" width="100" align="center" />
              <el-table-column :label="t('common.action')" width="230" align="center">
                <template #default="{ row }">
                  <el-tooltip :content="t('perm.actionConfig')" placement="top">
                    <el-button link class="op-btn" @click="openRoleMenus(row)"><el-icon><Setting /></el-icon></el-button>
                  </el-tooltip>
                  <el-tooltip :content="t('common.edit')" placement="top">
                    <el-button link class="op-btn" @click="openRole(row)"><el-icon><EditPen /></el-icon></el-button>
                  </el-tooltip>
                  <el-tooltip :content="t('common.delete')" placement="top">
                    <el-button link class="op-btn is-del" @click="delRole(row)"><el-icon><Delete /></el-icon></el-button>
                  </el-tooltip>
                </template>
              </el-table-column>
            </el-table>
          </div>
          <div class="pager">
            <el-pagination
              v-model:current-page="rolePage" v-model:page-size="rolePageSize"
              :total="roles.length" :page-sizes="[20, 50, 100, 200]"
              layout="total, sizes, prev, pager, next, jumper"
              @size-change="onRoleSizeChange" @current-change="onRolePageChange"
            />
          </div>
        </el-tab-pane>

        <el-tab-pane :label="t('perm.userTab')" name="user">
          <div class="table-toolbar">
            <div class="table-toolbar-left">
              <el-input v-model="userKw" size="small" :placeholder="t('perm.userSearch')" style="width:260px" clearable @keyup.enter="loadUsers" />
              <el-button v-action="'query'" size="small" @click="loadUsers">{{ t('common.search') }}</el-button>
            </div>
            <div class="table-toolbar-right">
              <el-button v-action="'assign'" size="small" type="primary" @click="openUser()">{{ t('perm.assignRole') }}</el-button>
            </div>
          </div>
          <div class="table-flex">
            <el-table :data="users" size="small" border stripe height="100%">
              <el-table-column type="index" :label="t('perm.sn')" :index="userIndexMethod" width="66" align="center" />
              <el-table-column prop="usercode" :label="t('perm.usercode')" width="180" />
              <el-table-column prop="accountname" :label="t('perm.username')" min-width="200" />
              <el-table-column :label="t('perm.roles')" min-width="260">
                <template #default="{ row }">
                  <el-tag v-for="r in row.roles" :key="r" size="small" class="role-tag">{{ roleName(r) }}</el-tag>
                  <span v-if="!row.roles.length">-</span>
                </template>
              </el-table-column>
              <el-table-column :label="t('common.action')" width="120" align="center">
                <template #default="{ row }">
                  <el-tooltip :content="t('perm.assignRole')" placement="top">
                    <el-button link class="op-btn" @click="openUser(row)"><el-icon><User /></el-icon></el-button>
                  </el-tooltip>
                </template>
              </el-table-column>
            </el-table>
          </div>
          <div class="pager">
            <el-pagination
              v-model:current-page="userPage" v-model:page-size="userPageSize"
              :total="userTotal" :page-sizes="[20, 50, 100, 200]"
              layout="total, sizes, prev, pager, next, jumper"
              @size-change="onUserSizeChange" @current-change="loadUsers"
            />
          </div>
        </el-tab-pane>
      </el-tabs>
    </div>

    <!-- 角色编辑 -->
    <el-dialog v-model="roleVisible" :title="roleForm.id ? t('perm.editRole') : t('perm.addRole')" width="520px" destroy-on-close>
      <el-form :model="roleForm" label-width="120px" size="small">
        <el-form-item :label="t('perm.roleCode')" required><el-input v-model="roleForm.role_code" :disabled="!!roleForm.id" /></el-form-item>
        <el-form-item :label="t('perm.roleName')" required><el-input v-model="roleForm.role_name" /></el-form-item>
        <el-form-item :label="t('perm.roleNameEn')"><el-input v-model="roleForm.role_name_en" /></el-form-item>
        <el-form-item :label="t('perm.remark')"><el-input v-model="roleForm.remark" type="textarea" :rows="2" /></el-form-item>
        <el-form-item :label="t('perm.admin')"><el-switch v-model="roleForm.is_admin" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="roleVisible=false">{{ t('common.cancel') }}</el-button>
        <el-button v-action="'save'" type="primary" :loading="saving" @click="saveRole">{{ t('common.save') }}</el-button>
      </template>
    </el-dialog>

    <!-- 角色菜单 + 功能权限授权 -->
    <el-dialog v-model="menuVisible" :title="t('perm.actionConfigFor') + currentRoleName" width="900px" top="6vh" destroy-on-close>
      <el-alert v-if="roleIsAdmin" :title="t('perm.adminTip')" type="info" :closable="false" show-icon style="margin-bottom:10px" />
      <div v-else class="action-hint">{{ t('perm.actionHint') }}</div>
      <div v-loading="menuLoading" class="menu-tree">
        <div v-for="g in menuGroups" :key="g.code" class="menu-group">
          <div class="menu-group-title">
            <el-checkbox
              class="all-check"
              :model-value="groupState(g).ok"
              :indeterminate="groupState(g).indeterminate"
              :disabled="roleIsAdmin"
              @change="(v: any) => onGroupAll(g, !!v)"
            >{{ t('common.selectAll') }}</el-checkbox>
            <span class="group-name">{{ isZh ? g.name : (g.name_en || g.name) }}</span>
          </div>
          <div class="menu-items">
            <div v-for="m in g.menus" :key="m.code" class="menu-row" :style="{ marginLeft: ((m._level || 1) - 1) * 18 + 'px' }">
              <el-checkbox v-model="menuChecked[m.code]" class="menu-check" :disabled="roleIsAdmin"
                           @change="(v: any) => onMenuToggle(m.code, !!v)">
                {{ (m._level > 1 ? '└ ' : '') + (isZh ? m.name : (m.name_en || m.name)) }}
              </el-checkbox>
              <el-checkbox-group v-if="menuActionDefs(m.code).length" v-model="actionChecked[m.code]" class="menu-actions" size="small"
                                 :disabled="roleIsAdmin || !menuChecked[m.code]">
                <el-checkbox v-for="a in menuActionDefs(m.code)" :key="a.code" :value="a.code">{{ actionLabel(a) }}</el-checkbox>
              </el-checkbox-group>
              <span v-else class="menu-no-action">{{ isZh ? '（无按钮）' : '(no buttons)' }}</span>
              <el-checkbox
                v-if="rowSelectable(m)"
                class="row-all"
                :model-value="rowState(m).ok"
                :indeterminate="rowState(m).indeterminate"
                :disabled="roleIsAdmin"
                @change="(v: any) => onRowAll(m, !!v)"
              >{{ t('common.selectAll') }}</el-checkbox>
            </div>
          </div>
        </div>
      </div>
      <template #footer>
        <el-button @click="menuVisible=false">{{ t('common.cancel') }}</el-button>
        <el-button v-action="'save'" type="primary" :loading="saving" :disabled="roleIsAdmin" @click="saveRoleMenus">{{ t('common.save') }}</el-button>
      </template>
    </el-dialog>

    <!-- 员工角色分配 -->
    <el-dialog v-model="userVisible" :title="t('perm.assignRoleFor') + ' ' + userForm.usercode" width="480px" destroy-on-close>
      <el-form label-width="100px" size="small">
        <el-form-item :label="t('perm.usercode')" required><el-input v-model="userForm.usercode" :disabled="!!userForm._edit" /></el-form-item>
        <el-form-item :label="t('perm.roles')">
          <el-checkbox-group v-model="userForm.role_codes">
            <el-checkbox v-for="r in roles" :key="r.role_code" :value="r.role_code">{{ roleName(r.role_code) }}</el-checkbox>
          </el-checkbox-group>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="userVisible=false">{{ t('common.cancel') }}</el-button>
        <el-button v-action="'save'" type="primary" :loading="saving" @click="saveUserRoles">{{ t('common.save') }}</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useAppStore } from '../../stores/app'
import { Setting, EditPen, Delete, User, Refresh } from '@element-plus/icons-vue'
import api from '../../api'

const { t } = useI18n()
const appStore = useAppStore()
const isZh = computed(() => appStore.lang === 'zhCN')
const loading = ref(false)
const saving = ref(false)
const tab = ref('role')
interface RoleRow { id?: number | null; role_code: string; role_name: string; role_name_en?: string; remark?: string; is_admin?: boolean; status?: number; menu_count?: number; user_count?: number }
interface MenuNode { code: string; name: string; name_en?: string; menus: any[] }
const roles = ref<RoleRow[]>([])
const rolePage = ref(1)
const rolePageSize = ref(20)
const rolePaged = computed(() => {
  const start = (rolePage.value - 1) * rolePageSize.value
  return roles.value.slice(start, start + rolePageSize.value)
})
function roleIndexMethod(i: number) { return (rolePage.value - 1) * rolePageSize.value + i + 1 }
function onRoleSizeChange() { rolePage.value = 1 }
function onRolePageChange() { /* rolePaged 随 rolePage 自动切片 */ }

const roleVisible = ref(false)
const roleForm = ref<RoleRow>({ id: null, role_code: '', role_name: '', role_name_en: '', remark: '', is_admin: false, status: 1 })

const menuVisible = ref(false)
const menuLoading = ref(false)
const menuGroups = ref<MenuNode[]>([])
const menuChecked = ref<Record<string, boolean>>({})
const currentRole = ref('')
const roleIsAdmin = ref(false)

interface ActionDef { code: string; name: string; name_en?: string }
const actionDefs = ref<ActionDef[]>([])
const actionMap = ref<Record<string, string[]>>({})
const actionChecked = ref<Record<string, string[]>>({})
const actionDefByCode = computed<Record<string, ActionDef>>(() => {
  const m: Record<string, ActionDef> = {}
  for (const a of actionDefs.value) m[a.code] = a
  return m
})

/** 某菜单实际拥有的按钮定义（按后端返回的 per-menu 映射过滤） */
function menuActionDefs(code: string): ActionDef[] {
  const codes = actionMap.value[code] || []
  return codes.map((c) => actionDefByCode.value[c]).filter(Boolean) as ActionDef[]
}

function actionLabel(a: ActionDef) { return isZh.value ? a.name : (a.name_en || a.name) }

/** 勾选菜单时默认授予该菜单原有的全部按钮，取消菜单时清空按钮 */
function onMenuToggle(code: string, checked: boolean) {
  actionChecked.value[code] = checked ? menuActionDefs(code).map((a) => a.code) : []
}

/** 某菜单的按钮编码列表 */
function actionsOf(code: string): string[] {
  return menuActionDefs(code).map((a) => a.code)
}

/** 单个菜单是否「全选」：菜单已勾 且 其全部按钮都已勾（无按钮时只看菜单） */
function codeFully(code: string): boolean {
  if (!menuChecked.value[code]) return false
  const acts = actionsOf(code)
  if (!acts.length) return true
  const picked = actionChecked.value[code] || []
  return acts.every((a) => picked.includes(a))
}

/** 单个菜单是否有任何勾选（菜单或任一按钮） */
function codeAny(code: string): boolean {
  return !!menuChecked.value[code] || (actionChecked.value[code] || []).length > 0
}

/** 一批菜单编码的全选/半选状态 */
function scopeState(codes: string[]) {
  let fully = 0
  let any = 0
  for (const c of codes) {
    if (codeFully(c)) fully++
    if (codeAny(c)) any++
  }
  const ok = codes.length > 0 && fully === codes.length
  const indeterminate = !ok && any > 0
  return { ok, indeterminate }
}

/** 对一批菜单编码整体勾选/取消（同时处理菜单授权与按钮） */
function applyScope(codes: string[], on: boolean) {
  for (const c of codes) {
    menuChecked.value[c] = on
    actionChecked.value[c] = on ? actionsOf(c) : []
  }
}

/** 某行的子树菜单编码（自身 + 所有下级） */
function rowCodes(m: any): string[] {
  return m._codes && m._codes.length ? m._codes : [m.code]
}

/** 行级全选状态（含该行自身及其所有下级菜单/按钮） */
function rowState(m: any) {
  return scopeState(rowCodes(m))
}

/** 行级全选：勾上/取消该行整棵子树 */
function onRowAll(m: any, on: boolean) {
  applyScope(rowCodes(m), on)
}

/** 该行是否有可全选的内容（有按钮或有下级菜单） */
function rowSelectable(m: any): boolean {
  return rowCodes(m).length > 1 || actionsOf(m.code).length > 0
}

/** 分组（一级菜单）下的全部菜单编码 */
function groupCodes(g: any): string[] {
  const set = new Set<string>()
  for (const m of g.menus) for (const c of rowCodes(m)) set.add(c)
  return Array.from(set)
}

/** 一级菜单（整组）全选状态 */
function groupState(g: any) {
  return scopeState(groupCodes(g))
}

/** 一级菜单（整组）全选：勾上/取消该组全部菜单及按钮 */
function onGroupAll(g: any, on: boolean) {
  applyScope(groupCodes(g), on)
}

/** 收集某个树节点的全部子孙菜单编码（含自身） */
function subtreeCodes(node: any): string[] {
  const out: string[] = [node.code]
  for (const ch of (node.children || [])) out.push(...subtreeCodes(ch))
  return out
}

/** 把多级菜单树按层级展平为一维（带 _level、_codes），供授权勾选；文件夹本身也可勾选授权 */
function flattenMenu(nodes: any[], level = 1): any[] {
  const out: any[] = []
  for (const n of nodes || []) {
    out.push({ ...n, _level: level, _codes: subtreeCodes(n) })
    if (n.children && n.children.length) out.push(...flattenMenu(n.children, level + 1))
  }
  return out
}

interface UserRow { usercode: string; accountname?: string; roles: string[] }
const users = ref<UserRow[]>([])
const userTotal = ref(0)
const userPage = ref(1)
const userPageSize = ref(20)
const userKw = ref('')
function userIndexMethod(i: number) { return (userPage.value - 1) * userPageSize.value + i + 1 }
function onUserSizeChange() { userPage.value = 1; loadUsers() }
const userVisible = ref(false)
const userForm = ref({ usercode: '', role_codes: [] as string[], _edit: false })

const currentRoleName = computed(() => {
  const r = roles.value.find((x) => x.role_code === currentRole.value)
  return r ? (isZh.value ? r.role_name : (r.role_name_en || r.role_name)) : currentRole.value
})

function roleName(code: string) {
  const r = roles.value.find((x) => x.role_code === code)
  return r ? (isZh.value ? r.role_name : (r.role_name_en || r.role_name)) : code
}

async function loadRoles() {
  loading.value = true
  try {
    const res: any = await api.get('/menu/roles')
    roles.value = res.items || []
  } finally { loading.value = false }
}

async function loadUsers() {
  loading.value = true
  try {
    const res: any = await api.get('/menu/users', { params: { keyword: userKw.value, page: userPage.value, page_size: userPageSize.value } })
    users.value = res.items || []
    userTotal.value = res.total || 0
  } finally { loading.value = false }
}

function openRole(row?: RoleRow) {
  roleForm.value = row
    ? { ...row }
    : { id: null, role_code: '', role_name: '', role_name_en: '', remark: '', is_admin: false, status: 1 }
  roleVisible.value = true
}

async function saveRole() {
  saving.value = true
  try {
    const f = roleForm.value
    if (f.id) {
      await api.put(`/menu/roles/${f.id}`, f)
    } else {
      await api.post('/menu/roles', f)
    }
    ElMessage.success(t('common.saved'))
    roleVisible.value = false
    await loadRoles()
  } finally { saving.value = false }
}

async function delRole(row: RoleRow) {
  await ElMessageBox.confirm(t('perm.deleteConfirm', { name: row.role_name }), t('common.tip'), { type: 'warning' })
  await api.delete(`/menu/roles/${row.id}`)
  ElMessage.success(t('common.deleted'))
  await loadRoles()
}

async function openRoleMenus(row: RoleRow) {
  currentRole.value = row.role_code || ''
  roleIsAdmin.value = !!row.is_admin
  menuVisible.value = true
  menuLoading.value = true
  try {
    const reqs: any[] = [
      api.get('/menu/my-menus'),
      api.get('/menu/role-menus', { params: { role_code: row.role_code } }),
    ]
    // 管理员无需读取/配置动作权限
    if (!row.is_admin) {
      reqs.push(api.get('/menu/role-menu-actions', { params: { role_code: row.role_code } }))
    }
    const [menuRes, checkedRes, actionRes]: any[] = await Promise.all(reqs)
    const groups = (menuRes.groups || []).map((g: any) => ({ ...g, menus: flattenMenu(g.menus || []) }))
    menuGroups.value = groups
    const set = new Set(checkedRes.items || [])
    menuChecked.value = {}
    actionChecked.value = {}
    menuGroups.value.forEach((g) => g.menus.forEach((m) => {
      menuChecked.value[m.code] = set.has(m.code)
      actionChecked.value[m.code] = []
    }))
    // 回填已配置的动作权限
    for (const it of (actionRes?.items || [])) {
      if (!actionChecked.value[it.menu_code]) actionChecked.value[it.menu_code] = []
      if (!actionChecked.value[it.menu_code].includes(it.action_code)) {
        actionChecked.value[it.menu_code].push(it.action_code)
      }
    }
  } catch (e) {
    menuGroups.value = []
  } finally { menuLoading.value = false }
}

async function saveRoleMenus() {
  saving.value = true
  try {
    const codes = Object.keys(menuChecked.value).filter((c) => menuChecked.value[c])
    await api.post('/menu/role-menus', { role_code: currentRole.value, menu_codes: codes })
    // 保存按钮权限：仅保留已勾选菜单下的动作
    const items: { menu_code: string; action_code: string }[] = []
    for (const mc of codes) {
      for (const ac of (actionChecked.value[mc] || [])) items.push({ menu_code: mc, action_code: ac })
    }
    await api.post('/menu/role-menu-actions', { role_code: currentRole.value, items })
    ElMessage.success(t('common.saved'))
    menuVisible.value = false
    await loadRoles()
  } finally { saving.value = false }
}

function openUser(row?: UserRow) {
  userForm.value = row
    ? { usercode: row.usercode, role_codes: [...(row.roles || [])], _edit: true }
    : { usercode: '', role_codes: [], _edit: false }
  userVisible.value = true
}

async function saveUserRoles() {
  saving.value = true
  try {
    await api.post('/menu/user-roles', userForm.value)
    ElMessage.success(t('common.saved'))
    userVisible.value = false
    await loadUsers()
  } finally { saving.value = false }
}

onMounted(async () => {
  await Promise.all([loadRoles(), loadUsers(), loadActionCatalog()])
})

async function loadActionCatalog() {
  try {
    const res: any = await api.get('/menu/actions-catalog')
    actionDefs.value = res.items || []
    actionMap.value = res.map || {}
  } catch (e) { actionDefs.value = []; actionMap.value = {} }
}
</script>

<style scoped>
.perm-card { padding: var(--fa-space-3) var(--fa-space-4); }
.perm-tabs { flex: 1; min-height: 0; display: flex; flex-direction: column; }
.perm-tabs :deep(.el-tabs__header) { margin-bottom: 12px; flex-shrink: 0; }
.perm-tabs :deep(.el-tabs__content) { flex: 1; min-height: 0; }
.perm-tabs :deep(.el-tab-pane) { height: 100%; display: flex; flex-direction: column; }
.role-tag { margin-right: 6px; }
.menu-tree { max-height: 55vh; overflow: auto; }
.menu-group { border-bottom: 1px solid #f0f2f5; padding: 10px 0; }
.menu-group-title { display: flex; align-items: center; gap: 8px; font-weight: 600; color: #303133; font-size: 13px; margin-bottom: 8px; }
.menu-group-title .all-check { font-weight: 400; }
.group-name { font-weight: 600; }
.row-all { margin-left: 8px; font-size: 12px; }
.menu-items { display: flex; flex-direction: column; gap: 4px; }
.menu-row { display: flex; align-items: center; flex-wrap: wrap; gap: 4px 12px; }
.menu-check { margin-right: 0; min-width: 240px; }
.menu-actions { display: inline-flex; flex-wrap: wrap; gap: 0 12px; }
.menu-actions :deep(.el-checkbox) { margin-right: 0; }
.menu-no-action { color: #c0c4cc; font-size: 12px; }
.action-hint { color: #909399; font-size: 12px; margin-bottom: 8px; }
</style>
