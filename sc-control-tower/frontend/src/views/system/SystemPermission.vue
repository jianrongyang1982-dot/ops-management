<template>
  <div class="list-page" v-loading="loading">
    <div class="table-card perm-card">
      <el-tabs v-model="tab" class="perm-tabs">
        <el-tab-pane :label="t('perm.roleTab')" name="role">
          <div class="table-toolbar">
            <div class="table-toolbar-left">
              <el-button type="primary" size="small" @click="openRole()">{{ t('perm.addRole') }}</el-button>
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
                  <el-tooltip :content="t('perm.configMenu')" placement="top">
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
              <el-button size="small" @click="loadUsers">{{ t('common.search') }}</el-button>
            </div>
            <div class="table-toolbar-right">
              <el-button size="small" type="primary" @click="openUser()">{{ t('perm.assignRole') }}</el-button>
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
        <el-button type="primary" :loading="saving" @click="saveRole">{{ t('common.save') }}</el-button>
      </template>
    </el-dialog>

    <!-- 角色菜单授权 -->
    <el-dialog v-model="menuVisible" :title="t('perm.configMenuFor') + ' ' + currentRoleName" width="760px" top="8vh" destroy-on-close>
      <div v-loading="menuLoading" class="menu-tree">
        <div v-for="g in menuGroups" :key="g.code" class="menu-group">
          <div class="menu-group-title">{{ isZh ? g.name : (g.name_en || g.name) }}</div>
          <div class="menu-items">
            <el-checkbox v-for="m in g.menus" :key="m.code" v-model="menuChecked[m.code]" class="menu-check"
                         :style="{ marginLeft: ((m._level || 1) - 1) * 18 + 'px' }">
              {{ (m._level > 1 ? '└ ' : '') + (isZh ? m.name : (m.name_en || m.name)) }}
            </el-checkbox>
          </div>
        </div>
      </div>
      <template #footer>
        <el-button @click="menuVisible=false">{{ t('common.cancel') }}</el-button>
        <el-button type="primary" :loading="saving" @click="saveRoleMenus">{{ t('common.save') }}</el-button>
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
        <el-button type="primary" :loading="saving" @click="saveUserRoles">{{ t('common.save') }}</el-button>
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

/** 把多级菜单树按层级展平为一维（带 _level），供授权勾选；文件夹本身也可勾选授权 */
function flattenMenu(nodes: any[], level = 1): any[] {
  const out: any[] = []
  for (const n of nodes || []) {
    out.push({ ...n, _level: level })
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
  menuVisible.value = true
  menuLoading.value = true
  try {
    const [menuRes, checkedRes]: any[] = await Promise.all([
      api.get('/menu/my-menus'),
      api.get('/menu/role-menus', { params: { role_code: row.role_code } }),
    ])
    const groups = (menuRes.groups || []).map((g: any) => ({ ...g, menus: flattenMenu(g.menus || []) }))
    menuGroups.value = groups
    const set = new Set(checkedRes.items || [])
    menuChecked.value = {}
    menuGroups.value.forEach((g) => g.menus.forEach((m) => { menuChecked.value[m.code] = set.has(m.code) }))
  } catch (e) {
    menuGroups.value = []
  } finally { menuLoading.value = false }
}

async function saveRoleMenus() {
  saving.value = true
  try {
    const codes = Object.keys(menuChecked.value).filter((c) => menuChecked.value[c])
    await api.post('/menu/role-menus', { role_code: currentRole.value, menu_codes: codes })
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

onMounted(async () => { await loadRoles(); await loadUsers() })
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
.menu-group-title { font-weight: 600; color: #303133; font-size: 13px; margin-bottom: 8px; }
.menu-items { display: flex; flex-wrap: wrap; gap: 6px 18px; }
.menu-check { margin-right: 0; }
</style>
