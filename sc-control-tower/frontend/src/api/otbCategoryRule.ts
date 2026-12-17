/**
 * 品类规则（原「品类分解」页）API
 * 复用统一 axios 实例（baseURL /api）。
 */
import api from './index'

const BASE = '/otb-category-rule'

export const otbCategoryRuleApi = {
  // 品牌下拉（当前 BU 下）
  brands: (buCode = '') => api.get(`${BASE}/brands`, { params: { buCode } }),

  // 品类下拉（按人员品类数据权限过滤）
  categories: (buCode = '', brand = '') => api.get(`${BASE}/categories`, { params: { buCode, brand } }),

  // 品类规则行（按财年 × 季度隔离）
  rows: (params: { fiscalYear: string; quarter: string; buCode: string; brand: string; categoryId: string }) =>
    api.get(`${BASE}/rows`, { params }),

  // 季度新老品确认状态与金额
  confirm: (params: { fiscalYear: string; buCode: string; categoryId: string }) =>
    api.get(`${BASE}/confirm`, { params }),

  // 自动引入（商品企划 + 类别价格带设定），落到指定季度
  importFromPlan: (payload: { fiscalYear: string; quarter: string; buCode: string; brand: string; categoryId: string }) =>
    api.post(`${BASE}/import`, payload),

  // 保存（Strategy / 价格带 / 均价）
  save: (payload: { fiscalYear: string; buCode: string; brand: string; categoryId: string; rows: any[] }) =>
    api.post(`${BASE}/save`, payload),

  // 删除行
  remove: (id: number) => api.delete(`${BASE}/${id}`),
}

export default otbCategoryRuleApi
