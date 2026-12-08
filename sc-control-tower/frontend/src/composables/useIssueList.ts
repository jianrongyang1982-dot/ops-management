import { ref, onMounted, type Ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRouter } from 'vue-router'
import api from '../api'

export type IssueScope = 'my' | 'monitor' | 'assigned'

export interface IssueRow {
  id: number; issue_no: string; issue_type: number; issue_type_name: string;
  title: string; module: string; priority: number; priority_name: string;
  status: number; status_name: string; reporter_name?: string; assignee_name?: string;
  created_time: string; assigned_time?: string; [key: string]: any;
}

/** 工单列表页共用逻辑。scope: my / monitor / assigned */
export function useIssueList(scope: IssueScope) {
  const { t } = useI18n()
  const router = useRouter()
  const rows = ref<IssueRow[]>([])
  const total = ref(0)
  const page = ref(1)
  const pageSize = ref(50)
  const loading = ref(false)
  const keyword = ref('')
  const status = ref<number | null>(null)
  const issueType = ref<number | null>(null)
  const priority = ref<number | null>(null)
  const role = ref<Record<string, any>>({})
  const counts = ref<Record<string, number>>({})

  async function loadRole() {
    try { role.value = await api.get('/issue/my-role') as any } catch { role.value = {} }
  }
  async function loadCounts() {
    try { counts.value = await api.get('/issue/dashboard', { params: { scope } }) as any }
    catch { counts.value = {} }
  }
  async function loadData() {
    loading.value = true
    try {
      const res: any = await api.get('/issue/list', {
        params: {
          scope, keyword: keyword.value || undefined, status: status.value,
          issue_type: issueType.value, priority: priority.value,
          page: page.value, page_size: pageSize.value,
        },
      })
      rows.value = res.items || []
      total.value = res.total || 0
    } finally { loading.value = false }
  }
  function reset() {
    keyword.value = ''
    status.value = null
    issueType.value = null
    priority.value = null
    page.value = 1
    loadData()
  }
  function openDetail(id: number) { router.push(`/issue/detail/${id}`) }
  function onChanged() { loadData(); loadCounts() }

  // 统一的状态/优先级展示映射
  function statusName(s: number) {
    return ({ 1: t('issue.pending'), 2: t('issue.assigned'), 3: t('issue.processing'),
      4: t('issue.verify'), 5: t('issue.closed'), 6: t('issue.cancelled') } as Record<number, string>)[s] || ''
  }
  function priorityName(p: number) { return t(`issue.p${p}`) }
  function priorityTag(p: number) {
    return ({ 1: 'danger', 2: 'warning', 3: 'primary', 4: 'info' } as Record<number, string>)[p] || 'info'
  }
  function statusTag(s: number) {
    return ({ 1: 'warning', 2: 'primary', 3: 'primary', 4: 'warning', 5: 'success', 6: 'info' } as Record<number, string>)[s] || 'info'
  }

  onMounted(async () => {
    await loadRole()
    await Promise.all([loadData(), loadCounts()])
  })

  return {
    t, rows, total, page, pageSize, loading, keyword, status, issueType, priority,
    role, counts, loadData, loadCounts, reset, openDetail, onChanged,
    statusName, priorityName, priorityTag, statusTag,
  }
}
