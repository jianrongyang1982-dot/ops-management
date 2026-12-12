/**
 * 数据权限管理（系统管理 → 数据权限管理）
 * 人员维度的品类 / 品牌授权，全局生效。
 */
import api from './index'

const BASE = '/data-permission'

export const dataPermissionApi = {
  /** 人员下拉（账号 / 姓名模糊检索） */
  users: (keyword = '') => api.get(`${BASE}/users`, { params: { keyword } }),
  /** 品类下拉 */
  categories: (keyword = '') => api.get(`${BASE}/categories`, { params: { keyword } }),
  /** 品牌下拉 */
  brands: (keyword = '') => api.get(`${BASE}/brands`, { params: { keyword } }),
  /** 已配置人员列表（分页） */
  list: (keyword = '', page = 1, page_size = 20) =>
    api.get(`${BASE}/list`, { params: { keyword, page, page_size } }),
  /** 单人授权明细（编辑回显） */
  detail: (usercode: string) => api.get(`${BASE}/user`, { params: { usercode } }),
  /** 覆盖式保存 */
  save: (data: { usercode: string; categories: any[]; brands: any[] }) => api.post(`${BASE}/save`, data),
  /** 清空某人员授权 */
  remove: (usercode: string) => api.delete(`${BASE}/user`, { params: { usercode } }),
}
