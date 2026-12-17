/**
 * MMS 2027 OTB · 类别价格带设定 + 商品企划增强 API
 * 复用统一 axios 实例（baseURL /api）。
 */
import api from './index'

const BASE = '/otb-planning'

export const otbPriceBandApi = {
  // 品牌下拉（当前 BU 下）
  brands: (buCode = '') => api.get(`${BASE}/price-band/brands`, { params: { buCode } }),

  // 品类树（品类→大类→中类→小类）
  tree: (buCode = '', brand = '') => api.get(`${BASE}/price-band/tree`, { params: { buCode, brand } }),

  // 某树节点下所有小类的设定行（无设定则值为空）
  rows: (params: { fiscalYear: string; buCode: string; brand: string; nodeId?: string }) =>
    api.get(`${BASE}/price-band/rows`, { params }),

  // 批量保存设定
  save: (payload: { fiscalYear: string; buCode: string; brand: string; rows: any[] }) =>
    api.post(`${BASE}/price-band/save`, payload),

  // 删除一条设定
  remove: (id: number) => api.delete(`${BASE}/price-band/${id}`),

  // 价格带设定：Excel 模板 / 导入
  bandTemplate: (params: { fiscalYear: string; buCode: string; brand: string; nodeId?: string }) =>
    api.get(`${BASE}/price-band/import-template`, { params, responseType: 'blob' }),
  bandImport: (file: File, params: { fiscalYear: string; buCode: string; brand: string }) => {
    const fd = new FormData()
    fd.append('file', file)
    return api.post(`${BASE}/price-band/import`, fd, {
      params,
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },

  // 商品企划：按品类自动初始化（从价格带设定带出 价格带/均价）
  initFromBand: (payload: { fiscalYear: string; buCode: string; brand: string; categoryId: string }) =>
    api.post(`${BASE}/plan/init-from-band`, payload),

  // 商品企划：Excel 模板 / 导入
  planTemplate: () => api.get(`${BASE}/plan/import-template`, { responseType: 'blob' }),
  planImport: (file: File, params: { fiscalYear: string; buCode: string; brand: string }) => {
    const fd = new FormData()
    fd.append('file', file)
    return api.post(`${BASE}/plan/import`, fd, {
      params,
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },
}

export default otbPriceBandApi
