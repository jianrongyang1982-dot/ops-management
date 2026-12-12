/**
 * 人员查询（系统管理 → 人员查询）
 * 管理员查询 ERP 人员账号 / 岗位，并重置密码。
 */
import api from './index'

const BASE = '/system'

export const personnelApi = {
  /** 人员列表（服务端分页） */
  list: (params: {
    keyword?: string
    accounttype?: number | ''
    status?: number | ''
    page?: number
    page_size?: number
  }) => api.get(`${BASE}/personnel`, { params }),
  /** 重置密码为统一初始密码 */
  resetPassword: (usercode: string) => api.post(`${BASE}/personnel/reset-password`, { usercode }),
  /** 岗位查询（只读） */
  positions: (keyword = '') => api.get(`${BASE}/positions`, { params: { keyword } }),
}
