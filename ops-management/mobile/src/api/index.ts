import { request } from '../utils/request'
import { getApiBase } from '../utils/config'

// ---- 认证 ----
export const authApi = {
  login: (usercode: string, password: string) => request.post('/auth/login', { usercode, password }, true),
  me: () => request.get('/auth/me', {}, true),
  changePassword: (old_password: string, new_password: string, confirm_password: string) =>
    request.post('/system/change-password', { old_password, new_password, confirm_password }),
}

// ---- 我的角色/统计 ----
export const issueApi = {
  myRole: () => request.get('/issue/my-role'),
  dashboard: (scope = 'my') => request.get('/issue/dashboard', { scope }),
  list: (params: { scope?: string; status?: number; keyword?: string; page?: number; page_size?: number }) =>
    request.get('/issue/list', params),
  detail: (id: number) => request.get(`/issue/${id}`),
  create: (data: any) => request.post('/issue/create', data),
  start: (id: number) => request.post(`/issue/${id}/start`),
  process: (id: number, content: string) => request.post(`/issue/${id}/process`, { content }),
  verify: (id: number, passed: boolean, remark = '') => request.post(`/issue/${id}/verify`, { passed, remark }),
  cancel: (id: number, remark = '') => request.post(`/issue/${id}/cancel`, { remark }),
  messages: (params: { unread_only?: boolean; page?: number; page_size?: number }) =>
    request.get('/issue/messages', params),
  markMessageRead: (id: number) => request.post(`/issue/messages/${id}/read`),
  markAllRead: () => request.post('/issue/messages/read-all'),
}

// ---- 通知公告 ----
export const noticeApi = {
  list: (params: { title?: string; is_read?: number; page?: number; page_size?: number }) =>
    request.get('/notice/my/list', params),
  unreadCount: () => request.get('/notice/my/unread-count', {}, true),
  detail: (id: number) => request.get(`/notice/my/${id}`),
  markRead: (id: number) => request.post(`/notice/my/${id}/read`),
  markAllRead: () => request.post('/notice/my/read-all'),
}

// ---- 报表 ----
export const reportApi = {
  configs: (lang = 'zhCN') => request.get('/report/configs', { lang }),
  query: (code: string, params: Record<string, any>) => request.get(`/report/${code}/query`, params),
  queryAll: (code: string, params: Record<string, any>) => request.get(`/report/${code}/query-all`, params),
}

// ---- 附件上传 ----
export function uploadAttachment(issueId: number, filePath: string): Promise<any> {
  const auth = useAuthStoreShim()
  return new Promise((resolve, reject) => {
    uni.uploadFile({
      url: uploadUrl(`/issue/upload`),
      filePath,
      name: 'file',
      formData: { issue_id: String(issueId) },
      header: { Authorization: `Bearer ${auth}` },
      success: (res) => {
        try { resolve(JSON.parse(res.data)) } catch { reject(new Error('上传响应异常')) }
      },
      fail: reject,
    })
  })
}

function useAuthStoreShim(): string {
  // 避免在 api 顶层 import store 造成循环，运行时读取
  try {
    return uni.getStorageSync('mobile_token') || ''
  } catch { return '' }
}

function uploadUrl(path: string): string {
  return `${getApiBase()}${path}`
}
