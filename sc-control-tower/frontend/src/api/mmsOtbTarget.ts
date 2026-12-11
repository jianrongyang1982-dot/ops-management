/**
 * MMS 2027 OTB 采买目标 API
 * 复用统一 axios 实例（baseURL /api，令牌与错误提示由拦截器统一处理）。
 */
import api from './index'

const BASE = '/mms-otb-target'

export const mmsOtbApi = {
  state: (fiscalYear = 2027) => api.get(`${BASE}/state`, { params: { fiscalYear } }),
  cell: (sheet: string, cellKey: string, value: any, fiscalYear = 2027) =>
    api.post(`${BASE}/cell`, { sheet, cellKey, value, fiscalYear }),
  allocate: (cat: string, q: number, fiscalYear = 2027) =>
    api.post(`${BASE}/allocate`, { cat, q, fiscalYear }),
  carry: (cat: string, q: number, fiscalYear = 2027) =>
    api.post(`${BASE}/carry`, { cat, q, fiscalYear }),
  reset: (fiscalYear = 2027) => api.post(`${BASE}/reset`, { fiscalYear }),
  owners: () => api.get(`${BASE}/owners`),
  saveOwners: (items: Array<{ usercode: string; userName: string; category: string }>) =>
    api.post(`${BASE}/owners`, { items }),
  audit: (limit = 200) => api.get(`${BASE}/audit`, { params: { limit } }),
  publish: (fiscalYear = 2027) => api.post(`${BASE}/publish`, { fiscalYear }),
  storeDemo: (fiscalYear = 2027) => api.post(`${BASE}/store-targets/demo`, { fiscalYear }),
  storeScreenshot: (fiscalYear = 2027) => api.post(`${BASE}/store-targets/screenshot`, { fiscalYear }),
  importStoreTargets: (rows: number[][], bu = 'MMS', fileName = '', fiscalYear = 2027) =>
    api.post(`${BASE}/store-targets/import`, { rows, bu, fileName, fiscalYear }),
}

export default mmsOtbApi
