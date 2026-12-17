<template>
  <div class="list-page">
    <div class="notice-bar">
      <el-icon><InfoFilled /></el-icon>
      <span>{{ t('notice.publishTip') }}</span>
    </div>

    <div class="table-card publish-card">
      <el-form :model="form" label-width="110px">
        <el-form-item :label="t('notice.title')" required>
          <el-input v-model="form.title" :placeholder="t('notice.titlePlaceholder')" maxlength="200" />
        </el-form-item>

        <el-form-item :label="t('notice.publishMode')">
          <el-radio-group v-model="form.publish_mode">
            <el-radio-button :value="1">{{ t('notice.immediate') }}</el-radio-button>
            <el-radio-button :value="2">{{ t('notice.scheduled') }}</el-radio-button>
          </el-radio-group>
          <el-date-picker v-if="form.publish_mode === 2" v-model="form.scheduled_time"
            type="datetime" :placeholder="t('notice.scheduledPlaceholder')"
            value-format="YYYY-MM-DD HH:mm:ss" style="margin-left:12px" />
        </el-form-item>

        <el-form-item :label="t('notice.receiverScope')">
          <div class="scope-box">
            <div class="scope-tip">{{ t('notice.scopeTip') }}</div>
            <div class="scope-row">
              <div class="scope-label">{{ t('notice.scopeAll') }}</div>
              <div class="scope-control">
                <el-switch v-model="scopeAll" @change="onScopeAllChange" />
                <span class="scope-hint">{{ t('notice.scopeAllHint') }}</span>
              </div>
            </div>
            <div class="scope-row">
              <div class="scope-label">{{ t('notice.scopeDept') }}</div>
              <div class="scope-control">
                <el-select v-model="deptSelected" multiple filterable collapse-tags collapse-tags-tooltip
                  :placeholder="t('notice.scopeDeptHint')" :disabled="scopeAll" style="width:100%">
                  <el-option v-for="d in departments" :key="d.value" :label="d.label" :value="d.value" />
                </el-select>
              </div>
            </div>
            <div class="scope-row">
              <div class="scope-label">{{ t('notice.scopeRole') }}</div>
              <div class="scope-control">
                <el-select v-model="roleSelected" multiple filterable collapse-tags collapse-tags-tooltip
                  :placeholder="t('notice.scopeRoleHint')" :disabled="scopeAll" style="width:100%">
                  <el-option v-for="r in roles" :key="r.value" :label="r.label" :value="r.value" />
                </el-select>
              </div>
            </div>
            <div class="scope-row">
              <div class="scope-label">{{ t('notice.scopeUser') }}</div>
              <div class="scope-control">
                <el-select v-model="userSelected" multiple filterable remote collapse-tags collapse-tags-tooltip
                  :remote-method="searchUsers" :loading="userLoading" :placeholder="t('notice.scopeUserHint')"
                  :disabled="scopeAll" style="width:100%">
                  <el-option v-for="u in userOptions" :key="u.value" :label="`${u.label} (${u.value})`" :value="u.value" />
                </el-select>
              </div>
            </div>
          </div>
        </el-form-item>

        <el-form-item :label="t('notice.content')" required>
          <RichTextEditor v-model="form.content" :max-length="20000" />
        </el-form-item>
      </el-form>

      <div class="publish-footer">
        <el-button v-action="'preview'" @click="preview"><el-icon><View /></el-icon> {{ t('notice.preview') }}</el-button>
        <el-button v-action="'create'" type="primary" :loading="saving" @click="submit">
          <el-icon><Promotion /></el-icon> {{ form.publish_mode === 2 ? t('notice.scheduledSubmit') : t('notice.immediateSubmit') }}
        </el-button>
      </div>
    </div>

    <el-dialog v-model="previewVisible" :title="t('notice.preview')" width="760px">
      <h2 style="margin:0 0 12px">{{ form.title || t('notice.title') }}</h2>
      <div class="preview-meta">
        {{ t('notice.publishMode') }}: {{ form.publish_mode === 2 ? t('notice.scheduled') : t('notice.immediate') }}
        &nbsp;·&nbsp; {{ t('notice.receiverScope') }}: {{ scopeSummary }}
      </div>
      <div class="preview-content" v-html="form.content"></div>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage } from 'element-plus'
import { InfoFilled, View, Promotion } from '@element-plus/icons-vue'
import RichTextEditor from '../../components/RichTextEditor.vue'
import api from '../../api'

const { t } = useI18n()

interface Option { value: string; label: string }
interface ScopeItem { scope_type: string; scope_value: string; scope_name: string }

const form = reactive({ title: '', content: '', publish_mode: 1, scheduled_time: '' })
const scopeAll = ref(false)
const deptSelected = ref<string[]>([])
const roleSelected = ref<string[]>([])
const userSelected = ref<string[]>([])
const departments = ref<Option[]>([])
const roles = ref<Option[]>([])
const userOptions = ref<Option[]>([])
const userLoading = ref(false)
const saving = ref(false)
const previewVisible = ref(false)

const scopeSummary = computed(() => {
  const parts: string[] = []
  if (scopeAll.value) parts.push(t('notice.scopeAll'))
  if (deptSelected.value.length) parts.push(`${t('notice.scopeDept')}×${deptSelected.value.length}`)
  if (roleSelected.value.length) parts.push(`${t('notice.scopeRole')}×${roleSelected.value.length}`)
  if (userSelected.value.length) parts.push(`${t('notice.scopeUser')}×${userSelected.value.length}`)
  return parts.join('、') || t('notice.scopeNone')
})

function onScopeAllChange() {
  if (scopeAll.value) {
    deptSelected.value = []
    roleSelected.value = []
    userSelected.value = []
  }
}

async function searchUsers(keyword: string) {
  if (!keyword) { userOptions.value = []; return }
  userLoading.value = true
  try {
    const res: any = await api.get('/notice/users', { params: { keyword, limit: 100 } })
    userOptions.value = res.items || []
  } catch { userOptions.value = [] }
  finally { userLoading.value = false }
}

function buildScopes(): ScopeItem[] {
  const scopes: ScopeItem[] = []
  if (scopeAll.value) scopes.push({ scope_type: 'all', scope_value: '', scope_name: t('notice.scopeAll') })
  for (const v of deptSelected.value) {
    const opt = departments.value.find((d) => d.value === v)
    scopes.push({ scope_type: 'dept', scope_value: v, scope_name: opt?.label || v })
  }
  for (const v of roleSelected.value) {
    const opt = roles.value.find((r) => r.value === v)
    scopes.push({ scope_type: 'role', scope_value: v, scope_name: opt?.label || v })
  }
  for (const v of userSelected.value) {
    const opt = userOptions.value.find((u) => u.value === v)
    scopes.push({ scope_type: 'user', scope_value: v, scope_name: opt?.label || v })
  }
  return scopes
}

function preview() { previewVisible.value = true }

async function submit() {
  if (!form.title.trim()) { ElMessage.warning(t('notice.titleRequired')); return }
  if (!form.content || form.content.trim() === '<br>') { ElMessage.warning(t('notice.contentRequired')); return }
  if (form.publish_mode === 2 && !form.scheduled_time) { ElMessage.warning(t('notice.scheduledRequired')); return }
  const scopes = buildScopes()
  if (!scopeAll.value && scopes.length === 0) { ElMessage.warning(t('notice.scopeRequired')); return }
  saving.value = true
  try {
    const res: any = await api.post('/notice/create', {
      title: form.title, content: form.content,
      publish_mode: form.publish_mode, scheduled_time: form.scheduled_time || null,
      scopes,
    })
    ElMessage.success(t('notice.publishResult', { n: res.receivers || 0 }))
    form.title = ''; form.content = ''; form.scheduled_time = ''
    scopeAll.value = false; deptSelected.value = []; roleSelected.value = []; userSelected.value = []
  } finally { saving.value = false }
}

async function loadOptions() {
  try {
    const [d, r] = await Promise.all([
      api.get('/notice/departments'),
      api.get('/notice/roles'),
    ]) as any[]
    departments.value = d.items || []
    roles.value = r.items || []
  } catch { /* 拦截器已提示 */ }
}

onMounted(() => { loadOptions() })
</script>

<style scoped>
.publish-card { padding: 20px; }
.scope-box { width: 100%; border: 1px solid #ebeef5; border-radius: 4px; padding: 12px; background: #fafafa; }
.scope-tip { font-size: 12px; color: #909399; margin-bottom: 10px; }
.scope-row { display: flex; align-items: flex-start; margin-bottom: 8px; }
.scope-label { width: 90px; flex-shrink: 0; font-size: 13px; color: #606266; line-height: 32px; }
.scope-control { flex: 1; }
.scope-hint { font-size: 12px; color: #909399; margin-left: 8px; }
.publish-footer { display: flex; justify-content: flex-end; gap: 12px; margin-top: 16px; padding-top: 16px; border-top: 1px solid #ebeef5; }
.preview-meta { font-size: 12px; color: #909399; margin-bottom: 16px; }
.preview-content { border: 1px solid #ebeef5; border-radius: 4px; padding: 16px; min-height: 200px; line-height: 1.8; }
</style>
