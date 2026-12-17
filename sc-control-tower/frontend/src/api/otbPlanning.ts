/**
 * MMS 2027 OTB 编制系统 · 十菜单 API
 * 复用统一 axios 实例（baseURL /api，响应已由拦截器解包为业务数据）。
 */
import api from './index'

const BASE = '/otb-planning'

export const otbPlanningApi = {
  // 1 OTB门店
  shopList: (params: { keyword?: string; country?: string } = {}) => api.get(`${BASE}/shop/list`, { params }),
  shopSync: () => api.post(`${BASE}/shop/sync`),
  shopCreate: (data: Record<string, any>) => api.post(`${BASE}/shop`, { data }),
  shopUpdate: (id: number, data: Record<string, any>) => api.put(`${BASE}/shop/${id}`, { data }),
  shopDelete: (id: number) => api.delete(`${BASE}/shop/${id}`),
  shopExport: () => api.get(`${BASE}/shop/export`, { responseType: 'blob' }),
  shopLookups: () => api.get(`${BASE}/shop/lookups`),
  shopTemplate: () => api.get(`${BASE}/shop/import-template`, { responseType: 'blob' }),
  shopImport: (file: File) => {
    const fd = new FormData()
    fd.append('file', file)
    return api.post(`${BASE}/shop/import`, fd, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },

  // 2 币种转换
  currencyList: () => api.get(`${BASE}/currency/list`),
  currencySync: () => api.post(`${BASE}/currency/sync`),
  currencyCreate: (data: Record<string, any>) => api.post(`${BASE}/currency`, { data }),
  currencyUpdate: (id: number, data: Record<string, any>) => api.put(`${BASE}/currency/${id}`, { data }),
  currencyDelete: (id: number) => api.delete(`${BASE}/currency/${id}`),
  currencyExport: () => api.get(`${BASE}/currency/export`, { responseType: 'blob' }),

  // 国家税率
  taxList: () => api.get(`${BASE}/tax/list`),
  taxCreate: (data: Record<string, any>) => api.post(`${BASE}/tax`, { data }),
  taxUpdate: (id: number, data: Record<string, any>) => api.put(`${BASE}/tax/${id}`, { data }),
  taxDelete: (id: number) => api.delete(`${BASE}/tax/${id}`),
  taxExport: () => api.get(`${BASE}/tax/export`, { responseType: 'blob' }),

  // OTB参数维护（售罄率/折扣率）
  paramList: (fiscalYear = '') => api.get(`${BASE}/param/list`, { params: { fiscalYear } }),
  paramEffective: (fiscalYear = 'FY2027', buCode = '') =>
    api.get(`${BASE}/param/effective`, { params: { fiscalYear, buCode } }),
  paramCreate: (data: Record<string, any>) => api.post(`${BASE}/param`, { data }),
  paramUpdate: (id: number, data: Record<string, any>) => api.put(`${BASE}/param/${id}`, { data }),
  paramDelete: (id: number) => api.delete(`${BASE}/param/${id}`),
  paramExport: (fiscalYear = '') => api.get(`${BASE}/param/export`, { params: { fiscalYear }, responseType: 'blob' }),

  // 3 业务财年
  buOptions: () => api.get(`${BASE}/fiscal/bu-options`),
  fiscalList: () => api.get(`${BASE}/fiscal/list`),
  fiscalCreate: (data: Record<string, any>) => api.post(`${BASE}/fiscal`, { data }),
  fiscalUpdate: (id: number, data: Record<string, any>) => api.put(`${BASE}/fiscal/${id}`, { data }),

  // 品牌季节设定（品牌 × 财年 × 季节标注 + 起止日期）
  brandSeasonBrands: () => api.get(`${BASE}/brand-season/brands`),
  brandSeasonList: (fiscalYear = '', brandCode = '') =>
    api.get(`${BASE}/brand-season/list`, { params: { fiscalYear, brandCode } }),
  brandSeasonCreate: (data: Record<string, any>) => api.post(`${BASE}/brand-season`, { data }),
  brandSeasonUpdate: (id: number, data: Record<string, any>) => api.put(`${BASE}/brand-season/${id}`, { data }),
  brandSeasonDelete: (id: number) => api.delete(`${BASE}/brand-season/${id}`),

  // 4 品类人员
  ownerUsers: (keyword = '') => api.get(`${BASE}/owner/users`, { params: { keyword } }),
  ownerPositions: (usercode: string) => api.get(`${BASE}/owner/positions`, { params: { usercode } }),
  ownerList: (fiscalYear: string, buCode = '') => api.get(`${BASE}/owner/list`, { params: { fiscalYear, buCode } }),
  ownerSave: (payload: { usercode: string; fiscalYear: string; buCode: string; categories: any[] }) =>
    api.post(`${BASE}/owner/save`, payload),

  // 5 商品企划
  planList: (fiscalYear: string, buCode = '', brand = '', season = '') => api.get(`${BASE}/plan/list`, { params: { fiscalYear, buCode, brand, season } }),
  planAutoPreview: (fiscalYear: string, buCode = '') =>
    api.get(`${BASE}/plan/auto-preview`, { params: { fiscalYear, buCode } }),
  planAutoGenerate: (fiscalYear: string, buCode: string) =>
    api.post(`${BASE}/plan/auto-generate`, { fiscalYear, buCode }),
  planCreate: (data: Record<string, any>) => api.post(`${BASE}/plan`, { data }),
  planUpdate: (id: number, data: Record<string, any>) => api.put(`${BASE}/plan/${id}`, { data }),
  planDelete: (id: number) => api.delete(`${BASE}/plan/${id}`),

  // 6 销售目标制定（国家 × 品牌）
  salesStep1: (fiscalYear: string, brand = '') =>
    api.get(`${BASE}/sales/step1`, { params: { fiscalYear, brand } }),
  salesFromShops: (fiscalYear: string) => api.post(`${BASE}/sales/generate-from-shops`, { fiscalYear }),
  salesImport: (file: File, fiscalYear: string) => {
    const fd = new FormData()
    fd.append('file', file)
    return api.post(`${BASE}/sales/import`, fd, {
      params: { fiscalYear },
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },
  salesConfirm: (fiscalYear: string) => api.post(`${BASE}/sales/confirm`, { fiscalYear }),
  salesGenerateTotal: (fiscalYear: string) => api.post(`${BASE}/sales/generate-total`, { fiscalYear }),
  salesExport: (fiscalYear: string, brand = '') =>
    api.get(`${BASE}/sales/export`, { params: { fiscalYear, brand }, responseType: 'blob' }),

  // 销售目标查询（按国家 × 品牌展示未税 + 含税）
  salesQueryList: (fiscalYear: string, brand = '') =>
    api.get(`${BASE}/sales-query/list`, { params: { fiscalYear, brand } }),
  salesQueryExport: (fiscalYear: string, brand = '') =>
    api.get(`${BASE}/sales-query/export`, { params: { fiscalYear, brand }, responseType: 'blob' }),

  // 7 门店销售目标
  shopTargetList: (fiscalYear: string) => api.get(`${BASE}/shop-target/list`, { params: { fiscalYear } }),
  shopTargetImport: (file: File, fiscalYear: string) => {
    const fd = new FormData()
    fd.append('file', file)
    return api.post(`${BASE}/shop-target/import`, fd, {
      params: { fiscalYear },
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },
  shopTargetConfirm: (fiscalYear: string, id?: number) =>
    api.post(`${BASE}/shop-target/confirm`, { fiscalYear, id }),
  shopTargetExport: (fiscalYear: string) =>
    api.get(`${BASE}/shop-target/export`, { params: { fiscalYear }, responseType: 'blob' }),

  // 门店销售查询（逐门店：未税原币 + 含税 AED 万元两种口径）
  shopTargetQueryList: (fiscalYear: string) =>
    api.get(`${BASE}/shop-target/query/list`, { params: { fiscalYear } }),
  shopTargetQueryExport: (fiscalYear: string) =>
    api.get(`${BASE}/shop-target/query/export`, { params: { fiscalYear }, responseType: 'blob' }),

  // 通用单元格编辑：field 形如 country.m3 / sales.q1_share / purchase.q1_total
  cell: (payload: { id: number; field: string; value: any }) => api.post(`${BASE}/cell`, payload),

  // 8 销售分解
  salesSplitLines: (fiscalYear: string, buCode: string) =>
    api.get(`${BASE}/sales-split/lines`, { params: { fiscalYear, buCode } }),
  salesSplitInit: (fiscalYear: string, buCode: string) =>
    api.post(`${BASE}/sales-split/init`, { fiscalYear, buCode }),
  salesSplitConfirm: (fiscalYear: string, buCode: string) =>
    api.post(`${BASE}/sales-split/confirm`, { fiscalYear, buCode }),
  salesSplitConfirmQuarter: (fiscalYear: string, buCode: string, q: number) =>
    api.post(`${BASE}/sales-split/confirm-quarter`, { fiscalYear, buCode, extra: { q } }),
  salesSplitUnconfirmQuarter: (fiscalYear: string, buCode: string, q: number) =>
    api.post(`${BASE}/sales-split/unconfirm-quarter`, { fiscalYear, buCode, extra: { q } }),
  salesSplitExport: (fiscalYear: string, buCode: string) =>
    api.get(`${BASE}/sales-split/export`, { params: { fiscalYear, buCode }, responseType: 'blob' }),

  // 8b 销售分解 · 季节模型（任意 N 季，按品牌季节设定动态列；旧 q1~q4 列后端双写兼容）
  salesSplitSeasonLines: (fiscalYear: string, buCode: string) =>
    api.get(`${BASE}/sales-split/season/lines`, { params: { fiscalYear, buCode } }),
  salesSplitSeasonInit: (fiscalYear: string, buCode: string) =>
    api.post(`${BASE}/sales-split/season/init`, { fiscalYear, buCode }),
  salesSplitSeasonCell: (fiscalYear: string, buCode: string, lineId: number, seasonCode: string, share: number) =>
    api.post(`${BASE}/sales-split/season/cell`, { fiscalYear, buCode, extra: { lineId, seasonCode, share } }),
  salesSplitSeasonConfirm: (fiscalYear: string, buCode: string, seasonCode: string) =>
    api.post(`${BASE}/sales-split/season/confirm`, { fiscalYear, buCode, extra: { seasonCode } }),
  salesSplitSeasonUnconfirm: (fiscalYear: string, buCode: string, seasonCode: string) =>
    api.post(`${BASE}/sales-split/season/unconfirm`, { fiscalYear, buCode, extra: { seasonCode } }),

  // 9 采购分解
  purchaseTable: (table: 'a' | 'b' | 'c', fiscalYear: string, buCode: string) =>
    api.get(`${BASE}/purchase-split/table-${table}`, { params: { fiscalYear, buCode } }),
  purchaseInit: (fiscalYear: string, buCode: string, ratios?: number[]) =>
    api.post(`${BASE}/purchase-split/init`, { fiscalYear, buCode, extra: { ratios } }),
  purchaseConfirm: (fiscalYear: string, buCode: string) =>
    api.post(`${BASE}/purchase-split/confirm`, { fiscalYear, buCode }),
  purchaseConfirmQuarter: (fiscalYear: string, buCode: string, q: number) =>
    api.post(`${BASE}/purchase-split/confirm-quarter`, { fiscalYear, buCode, extra: { q } }),
  purchaseUnconfirmQuarter: (fiscalYear: string, buCode: string, q: number) =>
    api.post(`${BASE}/purchase-split/unconfirm-quarter`, { fiscalYear, buCode, extra: { q } }),
  purchaseConfirmPartQuarter: (fiscalYear: string, buCode: string, q: number, part: 'new' | 'old') =>
    api.post(`${BASE}/purchase-split/confirm-part-quarter`, { fiscalYear, buCode, extra: { q, part } }),
  purchaseUnconfirmPartQuarter: (fiscalYear: string, buCode: string, q: number, part: 'new' | 'old') =>
    api.post(`${BASE}/purchase-split/unconfirm-part-quarter`, { fiscalYear, buCode, extra: { q, part } }),
  purchaseAllocate: (fiscalYear: string, buCode: string, categoryid: string, q: number) =>
    api.post(`${BASE}/purchase-split/allocate`, { fiscalYear, buCode, extra: { categoryid, q } }),
  purchaseExport: (fiscalYear: string, buCode: string, table: string) =>
    api.get(`${BASE}/purchase-split/export`, { params: { fiscalYear, buCode, table }, responseType: 'blob' }),

  // 9b 采购分解 · 季节模型（任意 N 季动态列；一次返回 A/B/C 三表 + 季节清单 + 销售门禁）
  purchaseSeasonAll: (fiscalYear: string, buCode: string) =>
    api.get(`${BASE}/purchase-split/season/all`, { params: { fiscalYear, buCode } }),
  purchaseSeasonInit: (fiscalYear: string, buCode: string) =>
    api.post(`${BASE}/purchase-split/season/init`, { fiscalYear, buCode }),
  purchaseSeasonCell: (fiscalYear: string, buCode: string, lineId: number, seasonCode: string, ratio: number) =>
    api.post(`${BASE}/purchase-split/season/cell`, { fiscalYear, buCode, extra: { lineId, seasonCode, ratio } }),
  purchaseSeasonConfirmPart: (fiscalYear: string, buCode: string, seasonCode: string, part: 'new' | 'old') =>
    api.post(`${BASE}/purchase-split/season/confirm-part`, { fiscalYear, buCode, extra: { seasonCode, part } }),
  purchaseSeasonUnconfirmPart: (fiscalYear: string, buCode: string, seasonCode: string, part: 'new' | 'old') =>
    api.post(`${BASE}/purchase-split/season/unconfirm-part`, { fiscalYear, buCode, extra: { seasonCode, part } }),
  purchaseSeasonAllocate: (fiscalYear: string, buCode: string, categoryid: string, seasonCode: string) =>
    api.post(`${BASE}/purchase-split/season/allocate`, { fiscalYear, buCode, extra: { categoryid, seasonCode } }),

  // 10 品类规划
  categoryPlanState: (fiscalYear: string, buCode: string, categoryId: string) =>
    api.get(`${BASE}/category-plan/state`, { params: { fiscalYear, buCode, categoryId } }),
  categoryPlanInit: (fiscalYear: string, buCode: string, categoryId: string) =>
    api.post(`${BASE}/category-plan/init`, { fiscalYear, buCode, extra: { categoryId } }),
  categoryPlanCell: (payload: {
    field: string
    value: any
    fiscalYear: string
    buCode: string
    categoryId: string
  }) => api.post(`${BASE}/category-plan/cell`, payload),
  categoryPlanCarry: (fiscalYear: string, buCode: string, categoryId: string, q: number) =>
    api.post(`${BASE}/category-plan/carry`, { fiscalYear, buCode, extra: { categoryId, q } }),

  // 通用
  audit: (module?: string, limit = 200) => api.get(`${BASE}/audit`, { params: { module, limit } }),
  publish: (fiscalYear: string) => api.post(`${BASE}/publish`, { fiscalYear }),
}

/** 触发浏览器下载（blob 响应）。 */
export function downloadBlob(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  document.body.appendChild(a)
  a.click()
  document.body.removeChild(a)
  URL.revokeObjectURL(url)
}

export default otbPlanningApi
