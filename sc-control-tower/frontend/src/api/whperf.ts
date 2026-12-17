/**
 * 仓库计效管理（物流绩效）API
 * 复用统一 axios 实例（baseURL /api，响应已由拦截器解包）。
 */
import api from './index'

const BASE = '/whperf'

export const whperfApi = {
  // 主体（BU）与主体系数 k0
  buOptions: (enabledOnly = true) => api.get(`${BASE}/bu/options`, { params: { enabled_only: enabledOnly } }),
  setK0: (bu_code: string, k0: number) => api.put(`${BASE}/bu/k0`, { bu_code, k0 }),

  // BU-仓库对照
  bwList: (params: Record<string, any> = {}) => api.get(`${BASE}/bu-warehouse/list`, { params }),
  bwCreate: (data: Record<string, any>) => api.post(`${BASE}/bu-warehouse`, data),
  bwUpdate: (id: number, data: Record<string, any>) => api.put(`${BASE}/bu-warehouse/${id}`, data),
  bwDelete: (id: number) => api.delete(`${BASE}/bu-warehouse/${id}`),

  // 岗位级别
  gradeList: (enabledOnly = false) => api.get(`${BASE}/grade/list`, { params: { enabled_only: enabledOnly } }),
  gradeCreate: (data: Record<string, any>) => api.post(`${BASE}/grade`, data),
  gradeUpdate: (id: number, data: Record<string, any>) => api.put(`${BASE}/grade/${id}`, data),
  gradeDelete: (id: number) => api.delete(`${BASE}/grade/${id}`),

  // 岗位系数（只读）
  coefficientList: (params: Record<string, any> = {}) => api.get(`${BASE}/coefficient/list`, { params }),

  // 月度绩效池
  poolList: (params: Record<string, any> = {}) => api.get(`${BASE}/pool/list`, { params }),
  poolPreview: (data: Record<string, any>) => api.post(`${BASE}/pool/preview`, data),
  poolUpsert: (data: Record<string, any>) => api.post(`${BASE}/pool`, data),
  poolSync: (data: Record<string, any>) => api.post(`${BASE}/pool/sync`, data),

  // 工资测算（预览）
  payrollPreview: (params: Record<string, any> = {}) => api.get(`${BASE}/payroll/preview`, { params }),

  // 待确认项
  pending: () => api.get(`${BASE}/pending`),

  // ---- 第二阶段：明细数据层 ----
  postOptions: () => api.get(`${BASE}/meta/post-options`),

  // 员工定级
  empList: (params: Record<string, any> = {}) => api.get(`${BASE}/employee/list`, { params }),
  empCreate: (data: Record<string, any>) => api.post(`${BASE}/employee`, data),
  empUpdate: (id: number, data: Record<string, any>) => api.put(`${BASE}/employee/${id}`, data),
  empDelete: (id: number) => api.delete(`${BASE}/employee/${id}`),

  // 作业小组与成员
  teamList: (params: Record<string, any> = {}) => api.get(`${BASE}/team/list`, { params }),
  teamCreate: (data: Record<string, any>) => api.post(`${BASE}/team`, data),
  teamUpdate: (id: number, data: Record<string, any>) => api.put(`${BASE}/team/${id}`, data),
  teamDelete: (id: number) => api.delete(`${BASE}/team/${id}`),
  teamMembers: (teamId: number) => api.get(`${BASE}/team/${teamId}/members`),
  teamMembersSave: (teamId: number, items: any[]) => api.post(`${BASE}/team/${teamId}/members`, { items }),

  // 考勤与月度系数
  attList: (params: Record<string, any> = {}) => api.get(`${BASE}/attendance/list`, { params }),
  attSave: (data: Record<string, any>) => api.post(`${BASE}/attendance`, data),
  attDelete: (id: number) => api.delete(`${BASE}/attendance/${id}`),
  attFactorPreview: (data: Record<string, any>) => api.post(`${BASE}/attendance/factor-preview`, data),
  attTemplate: () => api.get(`${BASE}/attendance/template`, { responseType: 'blob' }),
  attImport: (file: File) => {
    const fd = new FormData(); fd.append('file', file)
    return api.post(`${BASE}/attendance/import`, fd, { headers: { 'Content-Type': 'multipart/form-data' } })
  },

  // 作业量
  wlList: (params: Record<string, any> = {}) => api.get(`${BASE}/workload/list`, { params }),
  wlCreate: (data: Record<string, any>) => api.post(`${BASE}/workload`, data),
  wlUpdate: (id: number, data: Record<string, any>) => api.put(`${BASE}/workload/${id}`, data),
  wlDelete: (id: number) => api.delete(`${BASE}/workload/${id}`),
  wlTemplate: () => api.get(`${BASE}/workload/template`, { responseType: 'blob' }),
  wlImport: (file: File) => {
    const fd = new FormData(); fd.append('file', file)
    return api.post(`${BASE}/workload/import`, fd, { headers: { 'Content-Type': 'multipart/form-data' } })
  },
}
