/**
 * 商品补货 · 商品发货明细 API
 * 复用统一 axios 实例（baseURL /api）。
 */
import api from './index'

const BASE = '/otb-product-shipment'

export interface PsQuery {
  brand?: string
  category?: string
  ship_type?: string
  load_start?: string
  load_end?: string
  page?: number
  page_size?: number
}

export const otbProductShipmentApi = {
  // 列表（过滤 + 分页）
  list: (params: PsQuery) => api.get(`${BASE}/list`, { params }),

  // 下拉选项（品牌 / 品类 / 发货类型）
  filterOptions: () => api.get(`${BASE}/filter-options`),

  // 导入模板下载
  template: () => api.get(`${BASE}/template`, { responseType: 'blob' }),

  // Excel 导入
  importFile: (file: File) => {
    const fd = new FormData()
    fd.append('file', file)
    return api.post(`${BASE}/import`, fd, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },

  // 导出当前筛选结果
  export: (params: PsQuery) => api.get(`${BASE}/export`, { params, responseType: 'blob' }),
}

export default otbProductShipmentApi
